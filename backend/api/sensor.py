"""
api/sensor.py
Endpoint sensor SeaGrow.

POST /api/sensor/reading   → ESP32/LoRa gateway kirim data sensor → disimpan ke Firebase + MySQL
GET  /api/sensor/latest    → baca data sensor terbaru dari MySQL
GET  /api/sensor/history   → baca riwayat sensor dari MySQL
GET  /api/sensor/status    → status Firebase & koneksi
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from extensions import db
from models import SensorReading
from services.firebase_service import (
    push_sensor_to_firebase,
    is_firebase_ready,
)
from services.ml_inference_service import ml_inference_service

sensor_bp = Blueprint("sensor", __name__)

OFFLINE_RESPONSE = {
    "deviceId":   "SEAGROW-T001",
    "messageId":  None,
    "pH":         None,
    "salinity":   None,
    "tempC":      None,
    "tempF":      None,
    "voltagePH":  None,
    "voltageSal": None,
    "rssi":       None,
    "errorCount": 0,
    "loraStatus": "offline",
    "status":     "offline",
    "timestamp":  None,
    "calibration": {
        "mlApplied": False,
        "reason": "No sensor data available",
        "raw": {"tempC": None, "salinity": None, "pH": None},
    },
}


def ok(data=None, message="OK", status=200):
    return jsonify({"success": True, "message": message, "data": data}), status


def error(msg, status=400):
    return jsonify({"success": False, "message": msg}), status


def _with_calibration(data: dict) -> dict:
    """Attach ML calibration block while preserving existing payload shape."""
    return ml_inference_service.calibrate_sensor_payload(data)


def _salinitas_ke_ppm(nilai):
    """
    Samakan satuan salinitas menjadi ppm.

    Ada pengirim yang melaporkan dalam ppt (mis. 31.3) dan ada yang dalam ppm (31300).
    Ambang panen memakai ppm (15.000–45.000), jadi nilai ppt yang lolos begitu saja
    akan SELALU dianggap di luar ambang — dan jaring tidak akan pernah terangkat.
    Kegagalan yang tidak menimbulkan error apa pun; cuma panen yang tak kunjung datang.

    Air payau di bawah 1000 ppm praktis air tawar murni — mustahil untuk tambak rumput
    laut. Jadi angka sekecil itu pasti satuannya ppt.
    """
    if nilai is None:
        return None
    try:
        n = float(nilai)
    except (TypeError, ValueError):
        return None
    return n * 1000 if n < 1000 else n


# ─── POST /api/sensor/reading ─────────────────────────────────────────────────

@sensor_bp.post("/reading")
def post_reading():
    """
    Dipanggil oleh ESP32 LoRa Gateway setiap kali ada data sensor masuk.
    Body JSON:
    {
        "deviceId":   "SEAGROW-T001",
        "messageID":  42,
        "pH":         7.8,
        "salinity":   30000,   (ppm)
        "tempC":      27.5,
        "tempF":      81.5,
        "voltagePH":  2.156,
        "voltageSal": 1.834,
        "rssi":       -65,
        "errorCount": 0,
        "loraStatus": "online",
        "status":     "online"
    }
    """
    data = request.get_json(silent=True) or {}

    # Minimal: salah satu field sensor harus ada
    has_sensor = any([
        data.get("pH") is not None,
        data.get("salinity") is not None,
        data.get("tempC") is not None,
        data.get("temperature") is not None,
    ])
    if not has_sensor:
        return error("Minimal satu field sensor harus ada: pH / salinity / tempC", 400)

    # Simpan data mentah ke MySQL untuk backward compatibility.
    reading = SensorReading(
        device_id=data.get("deviceId", "SEAGROW-T001"),
        message_id=data.get("messageID", data.get("messageId")),
        ph=data.get("pH", data.get("ph")),
        salinity=_salinitas_ke_ppm(data.get("salinity")),
        temp_c=data.get("tempC", data.get("temperature")),
        temp_f=data.get("tempF"),
        voltage_ph=data.get("voltagePH"),
        voltage_sal=data.get("voltageSal"),
        rssi=data.get("rssi"),
        error_count=data.get("errorCount", 0),
        lora_status=data.get("loraStatus", "online"),
        status=data.get("status", "online"),
    )
    db.session.add(reading)
    db.session.commit()

    # Build response payload yang seragam dengan endpoint GET.
    reading_payload = _with_calibration(reading.to_dict())

    # Push ke Firebase (realtime sync) dengan data + kalibrasi.
    push_sensor_to_firebase(reading_payload)

    return ok(
        data=reading_payload,
        message="Data sensor berhasil disimpan",
        status=201,
    )


# ─── GET /api/sensor/latest ───────────────────────────────────────────────────

@sensor_bp.get("/latest")
@jwt_required()
def get_latest():
    """Baca data sensor terbaru dari MySQL."""
    # id.desc() sebagai pemecah seri: DATETIME MySQL hanya presisi detik, jadi dua
    # pembacaan dalam detik yang sama bisa tertukar urutannya.
    reading = (
        SensorReading.query
        .order_by(SensorReading.timestamp.desc(), SensorReading.id.desc())
        .first()
    )
    if reading is None:
        return ok(data=OFFLINE_RESPONSE)
    return ok(data=_with_calibration(reading.to_dict()))


# ─── GET /api/sensor/history ─────────────────────────────────────────────────

@sensor_bp.get("/history")
@jwt_required()
def get_history():
    """Baca riwayat sensor dari MySQL (default 50 terakhir)."""
    limit = min(int(request.args.get("limit", 50)), 200)
    rows = (
        SensorReading.query
        .order_by(SensorReading.timestamp.desc(), SensorReading.id.desc())
        .limit(limit)
        .all()
    )
    return ok(data=[_with_calibration(r.to_dict()) for r in rows])


# ─── GET /api/sensor/status ───────────────────────────────────────────────────

@sensor_bp.get("/status")
def get_status():
    """Cek status koneksi Firebase backend."""
    return ok(data={
        "firebaseReady": is_firebase_ready(),
        "backendStatus": "online",
    })
