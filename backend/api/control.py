"""
api/control.py
Kontrol stepper motor jaring via Firebase.

POST /api/control/net/lift   → angkat jaring (manual harvest)
POST /api/control/net/lower  → turunkan jaring
POST /api/control/net/stop   → stop stepper
GET  /api/control/net/status → status stepper saat ini
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
from extensions import db
from models import ControlLog
from services.firebase_service import push_net_command, get_net_command_status, set_net_command_status

control_bp = Blueprint("control", __name__)

DEFAULT_DURATION = 30  # detik default


def ok(data=None, message="OK", status=200):
    return jsonify({"success": True, "message": message, "data": data}), status


def error(msg, status=400):
    return jsonify({"success": False, "message": msg}), status


@control_bp.post("/net/lift")
@jwt_required()
def net_lift():
    """Angkat jaring — manual harvest / panen."""
    body = request.get_json(silent=True) or {}
    duration = int(body.get("durationSec", DEFAULT_DURATION))
    duration = max(1, min(duration, 600))

    success = push_net_command(
        action="lift",
        duration_sec=duration,
        triggered_by=body.get("triggeredBy", "manual"),
        mode="manual",
    )
    if not success:
        return error("Firebase tidak aktif. Perintah tidak dapat dikirim.", 503)

    # Log ke MySQL
    log = ControlLog(action="lift", duration_sec=duration,
                     triggered_by=body.get("triggeredBy", "manual"), mode="manual")
    db.session.add(log)
    db.session.commit()

    return ok(
        data={"action": "lift", "durationSec": duration, "status": "pending"},
        message=f"Perintah angkat jaring ({duration}s) dikirim ke ESP32",
    )


@control_bp.post("/net/lower")
@jwt_required()
def net_lower():
    """Turunkan jaring."""
    body = request.get_json(silent=True) or {}
    duration = int(body.get("durationSec", DEFAULT_DURATION))
    duration = max(1, min(duration, 600))

    success = push_net_command(
        action="lower",
        duration_sec=duration,
        triggered_by=body.get("triggeredBy", "manual"),
        mode="manual",
    )
    if not success:
        return error("Firebase tidak aktif. Perintah tidak dapat dikirim.", 503)

    # Log ke MySQL
    log = ControlLog(action="lower", duration_sec=duration,
                     triggered_by=body.get("triggeredBy", "manual"), mode="manual")
    db.session.add(log)
    db.session.commit()

    return ok(
        data={"action": "lower", "durationSec": duration, "status": "pending"},
        message=f"Perintah turunkan jaring ({duration}s) dikirim ke ESP32",
    )


@control_bp.post("/net/stop")
@jwt_required()
def net_stop():
    """Stop stepper motor segera."""
    body = request.get_json(silent=True) or {}

    success = push_net_command(
        action="stop",
        duration_sec=0,
        triggered_by=body.get("triggeredBy", "manual"),
        mode="manual",
    )
    if not success:
        return error("Firebase tidak aktif.", 503)

    # Log ke MySQL
    log = ControlLog(action="stop", duration_sec=0,
                     triggered_by=body.get("triggeredBy", "manual"), mode="manual")
    db.session.add(log)
    db.session.commit()

    return ok(
        data={"action": "stop", "status": "pending"},
        message="Perintah stop dikirim ke ESP32",
    )


@control_bp.get("/net/status")
@jwt_required()
def net_status():
    """Cek status stepper saat ini dari Firebase."""
    status = get_net_command_status()
    return ok(data=status)


@control_bp.get("/logs")
@jwt_required()
def control_logs():
    """
    Riwayat perintah jaring dari MySQL — sumber data grafik "Aktivitas Panen".
    Filter opsional: ?action=lift untuk hanya mengambil aksi panen.
    """
    limit  = min(int(request.args.get("limit", 20)), 100)
    action = request.args.get("action")

    q = ControlLog.query
    if action:
        q = q.filter_by(action=action)

    rows = q.order_by(ControlLog.timestamp.desc(), ControlLog.id.desc()).limit(limit).all()
    return ok(data=[r.to_dict() for r in rows])
