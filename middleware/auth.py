import os
from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
from dotenv import load_dotenv
from flask import g, jsonify, request

load_dotenv()
JWT_SECRET = os.getenv("JWT_SECRET")
TOKEN_HOURS = 8


def create_token(user_id, role):
    """Create a signed JWT that expires after TOKEN_HOURS."""
    payload = {
        "sub": user_id,
        "role": role,
        "exp": datetime.now(timezone.utc) + timedelta(hours=TOKEN_HOURS),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


def _fail(message, status):
    return jsonify({"success": False, "message": message}), status


def token_required(func):
    """Allow the request only if a valid token is sent."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return _fail("Authorization token is missing", 401)
        token = header.split(" ", 1)[1]
        try:
            g.user = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        except jwt.ExpiredSignatureError:
            return _fail("Token has expired, please login again", 401)
        except jwt.InvalidTokenError:
            return _fail("Invalid token", 401)
        return func(*args, **kwargs)
    return wrapper


def admin_required(func):
    """Allow the request only if the logged-in user is an admin."""
    @wraps(func)
    @token_required
    def wrapper(*args, **kwargs):
        if g.user.get("role") != "admin":
            return _fail("Admin access required", 403)
        return func(*args, **kwargs)
    return wrapper