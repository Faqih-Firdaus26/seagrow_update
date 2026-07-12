"""
services/cycle_service.py
Otak siklus budidaya SeaGrow.

Alur satu siklus:
  hari 1            → benih ditebar (start_date diisi user)
  tiap 10 hari      → jaring diangkat, dijemur N jam, lalu TURUN SENDIRI oleh ESP32
  hari 30–45        → kalau parameter air memenuhi ambang → angkat panen, siklus selesai
  lewat hari 45     → tidak ada aksi otomatis; user panen manual dari dashboard

Modul ini hanya MEMUTUSKAN. Pengiriman perintah dilakukan lewat firebase_service,
dan penjadwalan waktunya oleh scheduler.py. Pemisahan ini disengaja supaya
keputusannya bisa diuji tanpa Firebase maupun scheduler.
"""
from datetime import date, datetime

from extensions import db
from models import Schedule, DryingSession, SensorReading, ControlLog
from services.firebase_service import push_net_command

# Ambang kualitas air Gracilaria sp. — sesuai README project.
THRESHOLDS = {
    "ph":       (6.5, 8.5),
    "salinity": (15000, 45000),   # ppm
    "temp":     (22.0, 32.0),     # °C
}

HARVEST_WINDOW = (30, 45)   # hari ke-30 s/d ke-45

# Toleransi keterlambatan penjemuran. Kalau backend mati di hari ke-10 dan baru
# hidup lagi di hari ke-12, penjemuran tetap dijalankan (telat 2 hari masih berguna).
# Lewat dari ini, penjemuran dilewati saja — mengangkat jaring di hari ke-17 untuk
# jadwal hari ke-10 tidak ada gunanya dan malah menggeser siklus.
CATCHUP_GRACE_DAYS = 2


def active_schedule() -> Schedule | None:
    """Siklus yang sedang berjalan (belum dipanen)."""
    return (
        Schedule.query
        .filter(Schedule.harvested_at.is_(None))
        .order_by(Schedule.id.desc())
        .first()
    )


def age_days(schedule: Schedule, today: date | None = None) -> int:
    """Umur benih dalam hari. Hari tebar = hari ke-1."""
    today = today or date.today()
    return (today - schedule.start_date).days + 1


def check_parameters() -> dict:
    """
    Bandingkan pembacaan sensor TERBARU dengan ambang.

    Sengaja memakai nilai MENTAH, bukan hasil kalibrasi ML: model kalibrasi yang
    ada sekarang masih rusak (suhu 27 °C → 3402 °C), jadi kalau dipakai di sini
    jaring tidak akan pernah terangkat. Titik sambung ML ada di ml_recommends().
    """
    # Urutkan juga berdasarkan id, bukan timestamp saja. Kolom DATETIME MySQL hanya
    # presisi DETIK, jadi dua pembacaan dalam detik yang sama punya timestamp identik
    # dan MySQL bebas memilih yang mana pun — bisa mengambil data yang sudah basi.
    # Untuk keputusan yang menggerakkan motor, itu tidak boleh dibiarkan.
    reading = (
        SensorReading.query
        .order_by(SensorReading.timestamp.desc(), SensorReading.id.desc())
        .first()
    )
    if reading is None:
        return {"ok": False, "reason": "Belum ada data sensor", "detail": {}}

    checks = {
        "ph":       (reading.ph,       *THRESHOLDS["ph"]),
        "salinity": (reading.salinity, *THRESHOLDS["salinity"]),
        "temp":     (reading.temp_c,   *THRESHOLDS["temp"]),
    }

    detail, failed = {}, []
    for name, (value, lo, hi) in checks.items():
        if value is None:
            detail[name] = {"value": None, "ok": False, "min": lo, "max": hi}
            failed.append(name)
            continue
        ok = lo <= value <= hi
        detail[name] = {"value": value, "ok": ok, "min": lo, "max": hi}
        if not ok:
            failed.append(name)

    return {
        "ok": not failed,
        "reason": "Semua parameter memenuhi ambang" if not failed
                  else f"Di luar ambang: {', '.join(failed)}",
        "detail": detail,
        "readingAt": reading.timestamp.isoformat() if reading.timestamp else None,
    }


def ml_recommends() -> dict:
    """
    Titik sambung rekomendasi ML.

    SENGAJA selalu meloloskan untuk sekarang. Model yang ada (trained_models.pkl)
    adalah model KALIBRASI sensor, bukan model rekomendasi panen — dia tidak pernah
    dilatih untuk menjawab "siap panen atau belum". Sesuai kesepakatan: kalau tidak
    ada rekomendasi ML, panen ditentukan oleh umur + ambang parameter saja.

    Untuk mengaktifkan nanti: kembalikan {"ok": False, ...} bila model menolak.
    Tidak ada bagian lain yang perlu diubah.
    """
    return {"ok": True, "available": False, "reason": "Model rekomendasi panen belum tersedia"}


def already_dried(schedule: Schedule, day_index: int) -> bool:
    return DryingSession.query.filter_by(
        schedule_id=schedule.id, day_index=day_index
    ).first() is not None


def start_drying(schedule: Schedule, day_index: int, triggered_by: str = "auto") -> dict:
    """
    Angkat jaring untuk menjemur. ESP32 yang akan menurunkannya sendiri setelah
    drying_hours — backend tidak mengirim perintah 'lower' susulan.
    """
    sent = push_net_command(
        action="lift",
        duration_sec=schedule.motor_sec,
        drying_hours=schedule.drying_hours,
        purpose="drying",
        triggered_by=triggered_by,
        mode="auto" if triggered_by == "auto" else "manual",
    )
    if not sent:
        return {"ok": False, "reason": "Gagal mengirim perintah ke Firebase"}

    db.session.add(DryingSession(
        schedule_id=schedule.id,
        day_index=day_index,
        drying_hours=schedule.drying_hours,
        triggered_by=triggered_by,
    ))
    db.session.add(ControlLog(
        action="lift", duration_sec=schedule.motor_sec,
        mode="auto" if triggered_by == "auto" else "manual",
        triggered_by=triggered_by, status="pending",
    ))
    db.session.commit()

    return {
        "ok": True,
        "action": "drying",
        "dayIndex": day_index,
        "dryingHours": schedule.drying_hours,
        "motorSec": schedule.motor_sec,
    }


def start_harvest(schedule: Schedule, triggered_by: str = "auto") -> dict:
    """Angkat jaring untuk panen. Jaring TIDAK diturunkan lagi — siklus selesai."""
    sent = push_net_command(
        action="lift",
        duration_sec=schedule.motor_sec,
        drying_hours=0,          # 0 = jangan turun sendiri; ini panen, bukan jemur
        purpose="harvest",
        triggered_by=triggered_by,
        mode="auto" if triggered_by == "auto" else "manual",
    )
    if not sent:
        return {"ok": False, "reason": "Gagal mengirim perintah ke Firebase"}

    schedule.harvested_at = datetime.utcnow()
    db.session.add(ControlLog(
        action="lift", duration_sec=schedule.motor_sec,
        mode="auto" if triggered_by == "auto" else "manual",
        triggered_by=f"{triggered_by}-harvest", status="pending",
    ))
    db.session.commit()

    return {"ok": True, "action": "harvest", "dayIndex": age_days(schedule)}


def evaluate(today: date | None = None) -> dict:
    """
    Dipanggil scheduler secara berkala. Memutuskan satu aksi (atau tidak sama sekali).

    Keputusan dibaca dari database, bukan dari memori proses. Jadi backend boleh
    mati-hidup tanpa kehilangan jejak: penjemuran yang terlewat akan disusul selama
    keterlambatannya masih dalam CATCHUP_GRACE_DAYS.
    """
    today = today or date.today()
    sch = active_schedule()
    if sch is None:
        return {"action": "none", "reason": "Tidak ada siklus aktif"}

    age = age_days(sch, today)
    if age < 1:
        return {"action": "none", "reason": "Tanggal tebar masih di masa depan"}

    lo, hi = HARVEST_WINDOW

    # ── Panen: umur masuk jendela + parameter lolos + ML tidak menolak ──
    if lo <= age <= hi:
        params = check_parameters()
        ml = ml_recommends()
        if params["ok"] and ml["ok"]:
            result = start_harvest(sch, triggered_by="auto")
            return {**result, "reason": "Umur & parameter memenuhi syarat panen", "age": age}

    # ── Penjemuran rutin ──
    # Tidak memakai `age % interval == 0` karena itu hanya cocok kalau backend
    # kebetulan hidup PERSIS di hari kelipatan. Kalau backend mati di hari ke-10 dan
    # baru hidup hari ke-12, syarat itu tidak pernah terpenuhi dan penjemuran hilang.
    # Jadi: ambil tonggak jadwal terakhir yang seharusnya sudah lewat, lalu kejar
    # kalau memang belum dijalankan dan belum terlalu basi.
    milestone = (age // sch.interval_days) * sch.interval_days
    if milestone >= sch.interval_days and not already_dried(sch, milestone):
        late = age - milestone
        if late <= CATCHUP_GRACE_DAYS:
            result = start_drying(sch, milestone, triggered_by="auto")
            reason = (f"Hari ke-{milestone}, jadwal penjemuran rutin" if late == 0
                      else f"Menyusul penjemuran hari ke-{milestone} (telat {late} hari)")
            return {**result, "reason": reason, "age": age}

    if age > hi:
        return {"action": "none", "age": age,
                "reason": f"Lewat hari ke-{hi}; parameter tak pernah memenuhi — panen manual oleh user"}

    return {"action": "none", "age": age, "reason": "Belum ada yang perlu dilakukan"}


def status(today: date | None = None) -> dict:
    """Ringkasan siklus untuk dashboard."""
    today = today or date.today()
    sch = active_schedule()
    if sch is None:
        last = Schedule.query.order_by(Schedule.id.desc()).first()
        return {
            "active": False,
            "lastHarvestedAt": last.harvested_at.isoformat() if last and last.harvested_at else None,
        }

    age = age_days(sch, today)
    lo, hi = HARVEST_WINDOW

    # Hari penjemuran berikutnya = kelipatan interval berikutnya yang belum dijalankan
    next_dry = None
    probe = age if age % sch.interval_days == 0 else (age // sch.interval_days + 1) * sch.interval_days
    while probe <= hi:
        if not already_dried(sch, probe):
            next_dry = probe
            break
        probe += sch.interval_days

    params = check_parameters()

    return {
        "active": True,
        "schedule": sch.to_dict(),
        "age": age,
        "harvestWindow": {"from": lo, "to": hi},
        "inHarvestWindow": lo <= age <= hi,
        "pastHarvestWindow": age > hi,
        "nextDryingDay": next_dry,
        "daysToNextDrying": (next_dry - age) if next_dry is not None else None,
        "parameters": params,
        "ml": ml_recommends(),
        "canHarvestNow": (lo <= age <= hi) and params["ok"],
        "dryingHistory": [
            d.to_dict() for d in DryingSession.query
            .filter_by(schedule_id=sch.id).order_by(DryingSession.day_index).all()
        ],
    }
