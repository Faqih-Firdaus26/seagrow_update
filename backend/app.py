"""
SeaGrow Backend - app.py
Flask API + Firebase Realtime Database + MySQL bridge
Sensor: pH, Salinitas, Suhu Air (via LoRa ESP32)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from datetime import timedelta
from flask import Flask
from flask_cors import CORS
from dotenv import load_dotenv

load_dotenv()


def create_app() -> Flask:
    app = Flask(__name__)

    # ── JWT Config ──
    app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY", "seagrow-secret-2025")
    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=8)

    # ── MySQL Config ──
    mysql_user = os.getenv("MYSQL_USER", "root")
    mysql_pass = os.getenv("MYSQL_PASSWORD", "")
    mysql_host = os.getenv("MYSQL_HOST", "localhost")
    mysql_port = os.getenv("MYSQL_PORT", "3306")
    mysql_db   = os.getenv("MYSQL_DB", "seagrow")

    app.config["SQLALCHEMY_DATABASE_URI"] = (
        f"mysql+pymysql://{mysql_user}:{mysql_pass}@{mysql_host}:{mysql_port}/{mysql_db}"
    )
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    from extensions import jwt, db
    jwt.init_app(app)
    db.init_app(app)

    # ── Create tables ──
    with app.app_context():
        from models import (  # noqa: F401
            User, SensorReading, ControlLog, Schedule, DryingSession,
        )
        db.create_all()
        _seed_users(db)

    # ── Register Blueprints ──
    from api.sensor import sensor_bp
    from api.auth import auth_bp
    from api.control import control_bp
    from api.schedule import schedule_bp

    app.register_blueprint(auth_bp,     url_prefix="/api/auth")
    app.register_blueprint(sensor_bp,   url_prefix="/api/sensor")
    app.register_blueprint(control_bp,  url_prefix="/api/control")
    app.register_blueprint(schedule_bp, url_prefix="/api/schedule")

    CORS(app,
         resources={r"/api/*": {"origins": "*"}},
         supports_credentials=True,
         allow_headers=["Content-Type", "Authorization"],
         methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"])

    @app.errorhandler(Exception)
    def handle_exception(e):
        import traceback
        from flask import jsonify
        traceback.print_exc()
        response = jsonify({"success": False, "message": str(e) or "Internal server error"})
        response.status_code = 500
        response.headers["Access-Control-Allow-Origin"] = "*"
        return response

    # ── Init Firebase ──
    from services.firebase_service import init_firebase
    init_firebase()

    # ── Scheduler siklus budidaya (jemur 10 harian + panen otomatis) ──
    from services.scheduler import init_scheduler
    init_scheduler(app)

    return app


def _seed_users(db):
    """Buat user default jika tabel users masih kosong."""
    from models import User
    if User.query.first() is None:
        admin = User(username="admin", role="admin")
        admin.set_password("admin123")
        operator = User(username="operator", role="operator")
        operator.set_password("operator123")
        db.session.add_all([admin, operator])
        db.session.commit()
        print("🌱 Default users created: admin, operator")


if __name__ == "__main__":
    print("🌊 SeaGrow Backend")
    print("📡 http://localhost:5001")

    # Menandai bahwa reloader Werkzeug akan aktif, supaya scheduler tahu dirinya
    # sedang di proses pengawas atau di proses anak. Tanpa ini scheduler jalan
    # dobel dan jaring bisa terangkat dua kali. Lihat services/scheduler.py.
    os.environ["SEAGROW_RELOADER"] = "1"

    app = create_app()
    app.run(debug=True, host="0.0.0.0", port=5001)
