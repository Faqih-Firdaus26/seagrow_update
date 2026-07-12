"""
services/scheduler.py
Penjadwal otomatis SeaGrow (APScheduler).

Berjalan tiap 10 menit dan memanggil cycle_service.evaluate(). Interval 10 menit
sudah cukup karena keputusannya berbasis HARI, bukan menit — dan lebih hemat
daripada polling tiap detik.

Catatan penting soal ketahanan:
  - Keputusan dibaca dari database, bukan dari memori proses. Jadi kalau backend
    mati lalu hidup lagi, jadwal yang terlewat tetap dijalankan (catch-up).
  - evaluate() juga dipanggil sekali saat startup, supaya tidak perlu menunggu
    10 menit pertama.
"""
import os

from apscheduler.schedulers.background import BackgroundScheduler

_scheduler: BackgroundScheduler | None = None

CHECK_INTERVAL_MINUTES = 10


def _tick(app):
    from services import cycle_service
    with app.app_context():
        try:
            result = cycle_service.evaluate()
            if result.get("action") not in (None, "none"):
                print(f"[Scheduler] {result}")
        except Exception as e:
            # Scheduler tidak boleh mati gara-gara satu evaluasi gagal.
            print(f"[Scheduler] evaluate() error: {e}")


def init_scheduler(app):
    global _scheduler
    if _scheduler is not None:
        return _scheduler

    # Flask debug mode menjalankan proses DUA KALI (parent pengawas + child reloader).
    # Tanpa penjagaan ini scheduler jalan dobel — dan jaring bisa diangkat dua kali.
    #
    # `app.debug` TIDAK bisa dipakai di sini: saat create_app() berjalan, app.run(debug=True)
    # belum dieksekusi, jadi app.debug masih False di KEDUA proses. Yang membedakan
    # keduanya hanya WERKZEUG_RUN_MAIN — dan itu cuma ada di child.
    #
    # SEAGROW_RELOADER di-set oleh app.py sebelum app.run(). Di bawah Gunicorn variabel
    # itu tidak ada, sehingga scheduler tetap jalan normal (Gunicorn tidak punya reloader).
    reloader_active = os.environ.get("SEAGROW_RELOADER") == "1"
    is_reloader_child = os.environ.get("WERKZEUG_RUN_MAIN") == "true"

    if reloader_active and not is_reloader_child:
        print("[Scheduler] Proses pengawas reloader — scheduler tidak dijalankan di sini.")
        return None

    _scheduler = BackgroundScheduler(daemon=True, timezone="Asia/Jakarta")
    _scheduler.add_job(
        _tick, "interval",
        minutes=CHECK_INTERVAL_MINUTES,
        args=[app],
        id="seagrow_cycle",
        max_instances=1,
        coalesce=True,          # kalau sempat tertunda, jalankan sekali saja, bukan menumpuk
        replace_existing=True,
    )
    _scheduler.start()
    print(f"[Scheduler] Aktif — cek siklus tiap {CHECK_INTERVAL_MINUTES} menit")

    # Catch-up langsung saat startup.
    _tick(app)

    return _scheduler
