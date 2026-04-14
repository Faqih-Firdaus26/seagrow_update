"""
models.py - SQLAlchemy models untuk SeaGrow
"""
from datetime import datetime
from extensions import db
from werkzeug.security import generate_password_hash, check_password_hash


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="operator")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "role": self.role,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class SensorReading(db.Model):
    __tablename__ = "sensor_readings"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    device_id = db.Column(db.String(50), nullable=False, default="SEAGROW-T001", index=True)
    message_id = db.Column(db.Integer, nullable=True)
    ph = db.Column(db.Float, nullable=True)
    salinity = db.Column(db.Float, nullable=True)
    temp_c = db.Column(db.Float, nullable=True)
    temp_f = db.Column(db.Float, nullable=True)
    voltage_ph = db.Column(db.Float, nullable=True)
    voltage_sal = db.Column(db.Float, nullable=True)
    rssi = db.Column(db.Integer, nullable=True)
    error_count = db.Column(db.Integer, default=0)
    lora_status = db.Column(db.String(20), default="online")
    status = db.Column(db.String(20), default="online")
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    def to_dict(self):
        return {
            "id": self.id,
            "deviceId": self.device_id,
            "messageId": self.message_id,
            "pH": self.ph,
            "salinity": self.salinity,
            "tempC": self.temp_c,
            "tempF": self.temp_f,
            "voltagePH": self.voltage_ph,
            "voltageSal": self.voltage_sal,
            "rssi": self.rssi,
            "errorCount": self.error_count,
            "loraStatus": self.lora_status,
            "status": self.status,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }


class ControlLog(db.Model):
    __tablename__ = "control_logs"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    device_id = db.Column(db.String(50), nullable=False, default="SEAGROW-T001")
    action = db.Column(db.String(20), nullable=False)
    duration_sec = db.Column(db.Integer, default=0)
    mode = db.Column(db.String(20), default="manual")
    triggered_by = db.Column(db.String(50), default="manual")
    status = db.Column(db.String(20), default="pending")
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "deviceId": self.device_id,
            "action": self.action,
            "durationSec": self.duration_sec,
            "mode": self.mode,
            "triggeredBy": self.triggered_by,
            "status": self.status,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }
