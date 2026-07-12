"""
api/schedule.py - Jadwal & siklus budidaya SeaGrow.

GET    /api/schedule          → jadwal aktif (start_date + setelan) atau null
POST   /api/schedule          → mulai siklus baru { startDate, dryingHours?, motorSec?, intervalDays? }
PUT    /api/schedule/settings → ubah setelan siklus berjalan
DELETE /api/schedule          → reset (hapus semua jadwal & riwayat jemur)
GET    /api/schedule/status   → ringkasan siklus untuk dashboard (umur, jemur berikutnya, dll)
POST   /api/schedule/dry      → jemur SEKARANG (manual, di luar jadwal)
POST   /api/schedule/harvest  → panen SEKARANG (manual)
"""
from datetime import date

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from extensions import db
from models import Schedule, DryingSession
from services import cycle_service

schedule_bp = Blueprint("schedule", __name__)

# Batas yang disepakati: motor 20–30 detik, penjemuran 1–10 jam.
LIMITS = {
    "dryingHours":  (1, 10),
    "motorSec":     (20, 30),
    "intervalDays": (1, 30),
}


def ok(data=None, message="OK", status=200):
    return jsonify({"success": True, "message": message, "data": data}), status


def error(msg, status=400):
    return jsonify({"success": False, "message": msg}), status


def _validate(field: str, value, default: int) -> int:
    if value is None:
        return default
    try:
        v = int(value)
    except (TypeError, ValueError):
        raise ValueError(f"'{field}' harus berupa angka")
    lo, hi = LIMITS[field]
    if not (lo <= v <= hi):
        raise ValueError(f"'{field}' harus antara {lo} dan {hi}")
    return v


@schedule_bp.get("")
@jwt_required()
def get_schedule():
    row = cycle_service.active_schedule()
    if row is None:
        return ok(data=None, message="Belum ada siklus aktif")
    return ok(data=row.to_dict())


@schedule_bp.post("")
@jwt_required()
def set_schedule():
    data = request.get_json(silent=True) or {}
    raw = (data.get("startDate") or "").strip()
    if not raw:
        return error("Field 'startDate' wajib diisi (format YYYY-MM-DD)")

    try:
        start = date.fromisoformat(raw)
        drying   = _validate("dryingHours",  data.get("dryingHours"), 5)
        motor    = _validate("motorSec",     data.get("motorSec"), 25)
        interval = _validate("intervalDays", data.get("intervalDays"), 10)
    except ValueError as e:
        return error(str(e))

    # Satu siklus aktif saja — mulai siklus baru berarti membuang yang lama
    # beserta riwayat penjemurannya.
    DryingSession.query.delete()
    Schedule.query.delete()

    row = Schedule(
        start_date=start,
        drying_hours=drying,
        motor_sec=motor,
        interval_days=interval,
    )
    db.session.add(row)
    db.session.commit()

    return ok(data=row.to_dict(), message="Siklus budidaya dimulai", status=201)


@schedule_bp.put("/settings")
@jwt_required()
def update_settings():
    row = cycle_service.active_schedule()
    if row is None:
        return error("Belum ada siklus aktif", 404)

    data = request.get_json(silent=True) or {}
    try:
        row.drying_hours  = _validate("dryingHours",  data.get("dryingHours"),  row.drying_hours)
        row.motor_sec     = _validate("motorSec",     data.get("motorSec"),     row.motor_sec)
        row.interval_days = _validate("intervalDays", data.get("intervalDays"), row.interval_days)
    except ValueError as e:
        return error(str(e))

    db.session.commit()
    return ok(data=row.to_dict(), message="Setelan siklus diperbarui")


@schedule_bp.delete("")
@jwt_required()
def reset_schedule():
    DryingSession.query.delete()
    deleted = Schedule.query.delete()
    db.session.commit()
    return ok(data={"deleted": deleted}, message="Siklus direset")


@schedule_bp.get("/status")
@jwt_required()
def cycle_status():
    return ok(data=cycle_service.status())


@schedule_bp.post("/dry")
@jwt_required()
def dry_now():
    """Jemur manual — boleh kapan saja, tidak menunggu kelipatan 10 hari."""
    sch = cycle_service.active_schedule()
    if sch is None:
        return error("Belum ada siklus aktif. Isi tanggal tebar dulu.", 404)

    age = cycle_service.age_days(sch)
    result = cycle_service.start_drying(sch, age, triggered_by=get_jwt_identity() or "manual")
    if not result["ok"]:
        return error(result.get("reason", "Gagal mengirim perintah"), 502)

    return ok(data=result, message=f"Jaring diangkat untuk dijemur {sch.drying_hours} jam")


@schedule_bp.post("/harvest")
@jwt_required()
def harvest_now():
    """
    Panen manual. Dipakai user saat lewat hari ke-45 dan parameter tak pernah
    memenuhi — sesuai kesepakatan, sistem tidak memanen paksa sendiri.
    """
    sch = cycle_service.active_schedule()
    if sch is None:
        return error("Belum ada siklus aktif.", 404)

    result = cycle_service.start_harvest(sch, triggered_by=get_jwt_identity() or "manual")
    if not result["ok"]:
        return error(result.get("reason", "Gagal mengirim perintah"), 502)

    return ok(data=result, message="Jaring diangkat untuk panen. Siklus selesai.")
