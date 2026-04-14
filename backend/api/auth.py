"""
api/auth.py - Autentikasi SeaGrow dashboard (MySQL)
POST /api/auth/login  → kembalikan JWT token
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token

auth_bp = Blueprint("auth", __name__)


@auth_bp.post("/login")
def login():
    from models import User

    data     = request.get_json(silent=True) or {}
    username = data.get("username", "")
    password = data.get("password", "")

    user = User.query.filter_by(username=username).first()
    if not user or not user.check_password(password):
        return jsonify({"success": False, "message": "Username atau password salah"}), 401

    token = create_access_token(identity=username)
    return jsonify({
        "success": True,
        "message": "Login berhasil",
        "data": {
            "token":    token,
            "username": user.username,
            "role":     user.role,
        },
    }), 200


@auth_bp.get("/me")
def me():
    from flask_jwt_extended import jwt_required, get_jwt_identity
    return jsonify({"success": True, "message": "OK"}), 200
