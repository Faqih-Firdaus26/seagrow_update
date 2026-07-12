"""
services/firebase_service.py
Firebase Realtime Database bridge untuk SeaGrow.

Semua data dikelompokkan per perangkat di bawah /devices/<deviceId>/:

  /devices/SEAGROW-T001/sensorData/monitoring real time  → data sensor terbaru (overwrite)
  /devices/SEAGROW-T001/sensorData/history/<push_id>     → riwayat sensor (append)
  /devices/SEAGROW-T001/command/net                      → perintah stepper jaring
  /devices/SEAGROW-T001/stepper                          → heartbeat ESP32 stepper

Dulu sensorData berdiri sendiri di akar, terpisah dari command/net. Dikelompokkan
per perangkat begini, menambah alat kedua nanti cukup menambah satu cabang.

PENTING: path ini HARUS sama persis dengan frontend/src/config/firebase.ts. Kalau salah
satu diubah sendirian, dashboard membaca cabang kosong dan grafiknya diam tanpa error
apa pun — kegagalan yang paling sulit disadari.
"""
import os
from datetime import datetime

import firebase_admin
from firebase_admin import credentials, db as firebase_db

_initialized = False
DEFAULT_DEVICE = "SEAGROW-T001"

REALTIME_PATH = f"devices/{DEFAULT_DEVICE}/sensorData/monitoring real time"
HISTORY_PATH  = f"devices/{DEFAULT_DEVICE}/sensorData/history"


def init_firebase():
    global _initialized
    if _initialized:
        return

    key_path = os.getenv("FIREBASE_CRED_PATH", "")
    db_url   = os.getenv("FIREBASE_DB_URL", "")

    if not db_url or not key_path:
        print("⚠️  Firebase tidak dikonfigurasi. Set FIREBASE_CRED_PATH dan FIREBASE_DB_URL di .env")
        return

    if not os.path.exists(key_path):
        print(f"⚠️  Firebase key tidak ditemukan: '{key_path}'")
        return

    try:
        cred = credentials.Certificate(key_path)
        firebase_admin.initialize_app(cred, {"databaseURL": db_url})
        _initialized = True
        print(f"🔥 Firebase terhubung: {db_url}")
    except Exception as e:
        print(f"❌ Firebase init gagal: {e}")


def is_firebase_ready() -> bool:
    return _initialized


def _ref(path: str):
    if not _initialized:
        return None
    return firebase_db.reference(path)


# ─── Sensor Data ─────────────────────────────────────────────────────────────

def push_sensor_to_firebase(data: dict):
    """
    Simpan data sensor ke Firebase:
    1. devices/<id>/sensorData/monitoring real time  → overwrite (data terbaru)
    2. devices/<id>/sensorData/history/<push_id>     → append (riwayat)
    """
    ref_rt = _ref(REALTIME_PATH)
    if ref_rt is None:
        print("[Firebase] Tidak aktif, sensor tidak disimpan ke Firebase.")
        return

    payload = {
        "deviceId":   data.get("deviceId", DEFAULT_DEVICE),
        "messageId":  data.get("messageID", data.get("messageId", 0)),
        "pH":         data.get("pH", data.get("ph")),
        "salinity":   data.get("salinity"),
        "tempC":      data.get("tempC", data.get("temperature")),
        "tempF":      data.get("tempF"),
        "voltagePH":  data.get("voltagePH"),
        "voltageSal": data.get("voltageSal"),
        "rssi":       data.get("rssi"),
        "errorCount": data.get("errorCount", 0),
        "loraStatus": data.get("loraStatus", "online"),
        "status":     data.get("status", "online"),
        "timestamp":  datetime.now().isoformat(),
    }
    calibration = data.get("calibration")
    if isinstance(calibration, dict):
        payload["calibration"] = calibration
        # Duplicate critical fields at top level for lightweight frontend usage.
        if isinstance(calibration.get("calibrated"), dict):
            payload["calibrated"] = calibration["calibrated"]
        if isinstance(calibration.get("validation"), dict):
            payload["validation"] = calibration["validation"]

    try:
        # 1. Update realtime (overwrite)
        ref_rt.set(payload)

        # 2. Append ke history
        ref_hist = _ref(HISTORY_PATH)
        if ref_hist:
            ref_hist.push(payload)

        print(f"[Firebase] Sensor data pushed: pH={payload.get('pH')}, "
              f"Sal={payload.get('salinity')}, T={payload.get('tempC')}")
    except Exception as e:
        print(f"[Firebase] push_sensor_to_firebase error: {e}")


def get_latest_sensor() -> dict | None:
    """Baca data sensor terbaru dari Firebase."""
    ref = _ref(REALTIME_PATH)
    if ref is None:
        return None
    try:
        data = ref.get()
        return data
    except Exception as e:
        print(f"[Firebase] get_latest_sensor error: {e}")
        return None


def get_sensor_history(limit: int = 50) -> list:
    """Baca riwayat sensor dari Firebase (terbaru dulu)."""
    ref = _ref(HISTORY_PATH)
    if ref is None:
        return []
    try:
        data = ref.order_by_key().limit_to_last(limit).get()
        if not data:
            return []
        # Kembalikan sebagai list, dibalik agar terbaru dulu
        return list(reversed(list(data.values())))
    except Exception as e:
        print(f"[Firebase] get_sensor_history error: {e}")
        return []


# ─── Net Stepper Command ─────────────────────────────────────────────────────

def push_net_command(
    action: str,
    duration_sec: int,
    triggered_by: str = "manual",
    mode: str = "manual",
    device_id: str = DEFAULT_DEVICE,
    purpose: str = "manual",
    drying_hours: int = 0,
):
    """
    Tulis perintah stepper jaring ke /devices/<device_id>/command/net

    action  : 'lift' | 'lower' | 'stop'
    purpose : 'drying' | 'harvest' | 'manual'

    drying_hours penting untuk fail-safe: ESP32 menyimpan angka ini dan
    MENURUNKAN JARING SENDIRI setelah waktunya habis, memakai millis()-nya
    sendiri. Jadi kalau backend/WiFi mati di tengah penjemuran, jaring tetap
    turun dan benih tidak mati kekeringan. Backend TIDAK mengirim perintah
    'lower' susulan untuk penjemuran.

    commandId dipakai ESP32 untuk deduplikasi — tanpa itu, ESP32 yang polling
    akan mengeksekusi perintah yang sama berulang kali.
    """
    ref = _ref(f"devices/{device_id}/command/net")
    if ref is None:
        print("[Firebase] Tidak aktif, perintah net tidak dikirim.")
        return False
    try:
        now = datetime.now()
        ref.set({
            "commandId":   int(now.timestamp() * 1000),
            "action":      action,
            "purpose":     purpose,
            "motorSec":    duration_sec,
            "dryingHours": drying_hours,
            "durationSec": duration_sec,   # alias lama, dipertahankan
            "mode":        mode,
            "triggeredBy": triggered_by,
            "status":      "pending",
            "timestamp":   now.isoformat(),
        })
        extra = f", jemur {drying_hours} jam" if drying_hours else ""
        print(f"[Firebase] Net command: {action}/{purpose} (motor {duration_sec}s{extra}) by {triggered_by}")
        return True
    except Exception as e:
        print(f"[Firebase] push_net_command error: {e}")
        return False


def get_net_command_status(device_id: str = DEFAULT_DEVICE) -> dict:
    """Baca status command stepper dari Firebase."""
    ref = _ref(f"devices/{device_id}/command/net")
    if ref is None:
        return {"status": "unknown", "detail": "Firebase tidak aktif"}
    try:
        data = ref.get()
        if not data:
            return {"status": "idle", "detail": ""}
        return {
            "status":   data.get("status", "idle"),
            "action":   data.get("action", ""),
            "detail":   data.get("detail", ""),
            "duration": data.get("durationSec", 0),
        }
    except Exception as e:
        return {"status": "error", "detail": str(e)}


def set_net_command_status(status: str, detail: str = "", device_id: str = DEFAULT_DEVICE):
    """Update status command stepper."""
    ref = _ref(f"devices/{device_id}/command/net")
    if ref is None:
        return
    try:
        ref.update({"status": status, "detail": detail})
    except Exception as e:
        print(f"[Firebase] set_net_command_status error: {e}")
