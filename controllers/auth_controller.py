from bson import ObjectId
from bson.errors import InvalidId
from flask import g, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash
from config.database import db
from middleware.auth import create_token
from models.teacher import EMAIL_PATTERN

admins = db["admins"]
teachers = db["teachers"]


def _user_json(user, role):
    return {
        "id": str(user["_id"]),
        "name": user.get("name", ""),
        "email": user["email"],
        "role": role,
    }


def _current_user():
    """Find the logged-in user. Returns (user, role, collection)."""
    role = g.user["role"]
    collection = admins if role == "admin" else teachers
    try:
        user = collection.find_one({"_id": ObjectId(g.user["sub"])})
    except InvalidId:
        user = None
    return user, role, collection


def _request_data():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def _not_found():
    return jsonify({"success": False, "message": "User not found"}), 404


def _invalid(errors):
    return jsonify({"success": False, "message": "Validation failed", "errors": errors}), 400


def login():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    if not email or not password:
        return jsonify({"success": False, "message": "Email and password are required"}), 400

    # Check admins first, then teachers
    user, role = admins.find_one({"email": email}), "admin"
    if not user:
        user, role = teachers.find_one({"email": email}), "teacher"

    if not user or not check_password_hash(user.get("password_hash", ""), password):
        return jsonify({"success": False, "message": "Invalid email or password"}), 401

    # Only approved teachers can login
    if role == "teacher":
        status = user.get("status")
        if status == "pending":
            return jsonify({"success": False, "message": "Your account is waiting for the principal's approval"}), 403
        if status != "approved":
            return jsonify({"success": False, "message": "Your registration was not approved"}), 403

    token = create_token(str(user["_id"]), role)
    return jsonify({
        "success": True,
        "message": "Login successful",
        "token": token,
        "user": _user_json(user, role),
    }), 200


def me():
    """Return the logged-in user's basic info from the token."""
    user, role, _ = _current_user()
    if not user:
        return _not_found()
    return jsonify({"success": True, "user": _user_json(user, role)}), 200


def update_profile():
    """Update only name and email. Role and other fields are ignored."""
    user, role, collection = _current_user()
    if not user:
        return _not_found()

    data = _request_data()
    name = str(data.get("name") or "").strip()
    email = str(data.get("email") or "").strip().lower()

    errors = {}
    if not name:
        errors["name"] = "name is required"
    if not email:
        errors["email"] = "email is required"
    elif not EMAIL_PATTERN.match(email):
        errors["email"] = "Invalid email format"
    else:
        # The email must not belong to any other admin or teacher
        query = {"email": email, "_id": {"$ne": user["_id"]}}
        if admins.find_one(query) or teachers.find_one(query):
            errors["email"] = "Email is already in use"
    if errors:
        return _invalid(errors)

    collection.update_one({"_id": user["_id"]}, {"$set": {"name": name, "email": email}})
    user.update({"name": name, "email": email})
    return jsonify({"success": True, "message": "Profile updated", "user": _user_json(user, role)}), 200


def change_password():
    user, _, collection = _current_user()
    if not user:
        return _not_found()

    data = _request_data()
    new_password = str(data.get("new_password") or "")

    errors = {}
    # Same rule as teacher registration
    if not new_password:
        errors["new_password"] = "new_password is required"
    elif len(new_password) < 6:
        errors["new_password"] = "Password must be at least 6 characters"
    if errors:
        return _invalid(errors)

    collection.update_one(
        {"_id": user["_id"]},
        {"$set": {"password_hash": generate_password_hash(new_password)}},
    )
    return jsonify({"success": True, "message": "Password changed successfully"}), 200
