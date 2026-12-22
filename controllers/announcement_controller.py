from datetime import datetime
from bson import ObjectId
from bson.errors import InvalidId
from flask import g, jsonify, request
from config.database import db
from models.announcement import validate_announcement, announcement_to_json
from utils.pagination import get_pagination, pagination_info
from utils.search import build_search_query

announcements = db["announcements"]  # MongoDB collection


def _error(message, status, errors=None):
    body = {"success": False, "message": message}
    if errors:
        body["errors"] = errors
    return jsonify(body), status


# ---------- ADD (admin or teacher, POST) ----------
def add_announcement():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not data:
        return _error("Request body must be valid JSON", 400)

    clean, errors = validate_announcement(data)
    if errors:
        return _error("Validation failed", 400, errors)

    # Taken from the token, never from the request body
    clean["created_by"] = g.user["sub"]
    clean["role"] = g.user["role"]
    clean["created_at"] = datetime.now().isoformat(timespec="seconds")
    announcements.insert_one(clean)  # This also adds _id to the clean dict
    return jsonify({
        "success": True,
        "message": "Announcement created successfully",
        "data": announcement_to_json(clean),
    }), 201


# ---------- VIEW ALL + SEARCH (any logged-in user, GET) ----------
# ?page=1&limit=10&search=holiday
def get_announcements():
    page, limit, errors = get_pagination(request.args)
    if errors:
        return _error("Validation failed", 400, errors)

    query, search_errors = build_search_query(request.args, ["title", "message"])
    if search_errors:
        return _error("Validation failed", 400, search_errors)

    total = announcements.count_documents(query)
    docs = list(
        announcements.find(query)
        .sort([("created_at", -1), ("_id", -1)])  # Newest first
        .skip((page - 1) * limit)
        .limit(limit)
    )
    data = [announcement_to_json(d) for d in docs]
    return jsonify({
        "success": True,
        "count": len(data),
        "data": data,
        **pagination_info(total, page, limit),
    }), 200


# ---------- DELETE (admin: any, teacher: own only) ----------
def delete_announcement(announcement_id):
    try:
        oid = ObjectId(announcement_id)
    except (InvalidId, TypeError):
        return _error("Invalid announcement id", 400)

    doc = announcements.find_one({"_id": oid})
    if not doc:
        return _error("Announcement not found", 404)

    if g.user["role"] != "admin" and doc.get("created_by") != g.user["sub"]:
        return _error("You can delete only your own announcements", 403)

    announcements.delete_one({"_id": oid})
    return jsonify({"success": True, "message": "Announcement deleted successfully"}), 200