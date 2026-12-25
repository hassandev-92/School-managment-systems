
import os
import re
import hmac

from flask import request, jsonify
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)
from pymongo.errors import DuplicateKeyError, PyMongoError

from config.database import db, client
from middleware.auth import create_token


# ==========================================
# DATABASE COLLECTIONS
# ==========================================

admins = db["admins"]
setup_claims = db["setup_claims"]


# Unique email for every admin
admins.create_index("email", unique=True)


# ==========================================
# 1. CHECK FIRST ADMIN SETUP STATUS
# ==========================================

def setup_status():

    try:
        admin_exists = admins.find_one(
            {},
            {"_id": 1}
        )

        return jsonify({
            "success": True,
            "setup_required": admin_exists is None
        }), 200

    except PyMongoError:
        return jsonify({
            "success": False,
            "message": "Database error"
        }), 500


# ==========================================
# 2. CREATE FIRST ADMIN
# ==========================================

def setup_admin():

    # Check private setup key
    server_key = os.getenv("ADMIN_SETUP_KEY")
    provided_key = request.headers.get(
        "X-Admin-Setup-Key", ""
    )

    if not server_key:
        return jsonify({
            "success": False,
            "message": "Admin setup is not configured"
        }), 503

    if not provided_key or not hmac.compare_digest(
        server_key,
        provided_key
    ):
        return jsonify({
            "success": False,
            "message": "Unauthorized setup request"
        }), 401

    # Get request data
    data = request.get_json(silent=True) or {}

    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    # Validate fields
    if not name or not email or not password:
        return jsonify({
            "success": False,
            "message": "Name, email and password are required"
        }), 400

    if len(name) > 100:
        return jsonify({
            "success": False,
            "message": "Name is too long"
        }), 400

    if not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+",
        email
    ):
        return jsonify({
            "success": False,
            "message": "Invalid email address"
        }), 400

    if len(password) < 8 or len(password) > 128:
        return jsonify({
            "success": False,
            "message": "Password must be 8 to 128 characters"
        }), 400

    # Prepare admin document
    admin_data = {
        "name": name,
        "email": email,
        "password_hash": generate_password_hash(password),
        "role": "admin"
    }

    try:

        # Transaction ensures only one first admin
        # can be created successfully.
        with client.start_session() as session:

            with session.start_transaction():

                existing_admin = admins.find_one(
                    {},
                    {"_id": 1},
                    session=session
                )

                if existing_admin:
                    return jsonify({
                        "success": False,
                        "message": "Admin already exists. Please login."
                    }), 409

                # Atomic first-admin claim
                setup_claims.insert_one(
                    {"_id": "first_admin"},
                    session=session
                )

                result = admins.insert_one(
                    admin_data,
                    session=session
                )

                admin_id = str(result.inserted_id)

        return jsonify({
            "success": True,
            "message": "First admin created successfully",
            "admin": {
                "id": admin_id,
                "name": name,
                "email": email,
                "role": "admin"
            }
        }), 201

    except DuplicateKeyError:
        return jsonify({
            "success": False,
            "message": "Admin setup has already been completed"
        }), 409

    except PyMongoError:
        return jsonify({
            "success": False,
            "message": "Database operation failed"
        }), 500


# ==========================================
# 3. ADMIN LOGIN
# ==========================================

def admin_login():

    data = request.get_json(silent=True) or {}

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({
            "success": False,
            "message": "Email and password are required"
        }), 400

    try:

        # Find admin by email
        admin = admins.find_one({
            "email": email
        })

        if not admin:
            return jsonify({
                "success": False,
                "message": "Invalid email or password"
            }), 401

        # Verify password
        if not check_password_hash(
            admin["password_hash"],
            password
        ):
            return jsonify({
                "success": False,
                "message": "Invalid email or password"
            }), 401

        # Generate JWT token
        token = create_token(
            str(admin["_id"]),
            "admin"
        )

        return jsonify({
            "success": True,
            "message": "Admin login successful",
            "token": token,
            "admin": {
                "id": str(admin["_id"]),
                "name": admin["name"],
                "email": admin["email"],
                "role": admin["role"]
            }
        }), 200

    except PyMongoError:
        return jsonify({
            "success": False,
            "message": "Database operation failed"
        }), 500
