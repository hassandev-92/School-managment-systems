from datetime import datetime
from bson import ObjectId
from bson.errors import InvalidId
from flask import jsonify, request
from werkzeug.security import generate_password_hash
from config.database import db
from models.teacher import (
    validate_teacher, teacher_to_json, ALLOWED_DEPARTMENTS, ALLOWED_STATUSES
)
from utils.pagination import get_pagination, pagination_info
from utils.search import build_search_query

teachers = db["teachers"]  # MongoDB collections
admins = db["admins"]
courses = db["courses"]


def _now():
    return datetime.now().isoformat(timespec="seconds")


def _parse_id(teacher_id):
    """Convert a string id to ObjectId. Returns None if the id is invalid."""
    try:
        return ObjectId(teacher_id)
    except (InvalidId, TypeError):
        return None


def _error(message, status, errors=None):
    """Build a standard error response."""
    body = {"success": False, "message": message}
    if errors:
        body["errors"] = errors
    return jsonify(body), status


def _email_taken(email, exclude_id=None):
    """An email can belong to only one account (admin or teacher)."""
    if admins.find_one({"email": email}):
        return True
    query = {"email": email}
    if exclude_id is not None:
        query["_id"] = {"$ne": exclude_id}
    return teachers.find_one(query) is not None


def _create_teacher(data, status, require_department):
    """Shared by self-registration (pending) and admin Add Teacher (approved)."""
    if not data:
        return _error("Request body must be valid JSON", 400)

    clean, errors = validate_teacher(
        data, require_department=require_department, require_password=True
    )
    if errors:
        return _error("Validation failed", 400, errors)

    if _email_taken(clean["email"]):
        return _error("Validation failed", 409, {"email": "Email already exists"})

    clean["password_hash"] = generate_password_hash(clean.pop("password"))
    clean["status"] = status
    clean["assigned_courses"] = []  # Filled when the admin assigns courses
    clean["created_at"] = _now()

    teachers.insert_one(clean)  # This also adds _id to the clean dict
    return clean


# ---------- REGISTER (public, POST) ----------
def register_teacher():
    data = request.get_json(silent=True)
    if isinstance(data, dict):
        data = dict(data)
        data.pop("department", None)  # Only the admin decides the department
    result = _create_teacher(data, status="pending", require_department=False)
    if isinstance(result, tuple):  # an error response
        return result
    return jsonify({
        "success": True,
        "message": "Registration submitted. Please wait for the principal's approval.",
        "data": teacher_to_json(result),
    }), 201


# ---------- ADD (admin, POST) ----------
def add_teacher():
    result = _create_teacher(
        request.get_json(silent=True), status="approved", require_department=True
    )
    if isinstance(result, tuple):
        return result
    return jsonify({
        "success": True,
        "message": "Teacher added successfully",
        "data": teacher_to_json(result),
    }), 201


# ---------- VIEW ALL + SEARCH (GET) ----------
# ?status=approved&search=ali&page=1&limit=10
def get_teachers():
    query = {}
    status = request.args.get("status", "").strip().lower()
    if status:
        if status not in ALLOWED_STATUSES:
            return _error("Invalid status filter", 400)
        query["status"] = status

    # Search by name, email or department (works together with the status filter)
    search_query, search_errors = build_search_query(
        request.args, ["name", "email", "department"]
    )
    if search_errors:
        return _error("Validation failed", 400, search_errors)
    query.update(search_query)

    page, limit, errors = get_pagination(request.args)
    if errors:
        return _error("Validation failed", 400, errors)

    total = teachers.count_documents(query)
    cursor = (
        teachers.find(query)
        .sort([("name", 1), ("_id", 1)])  # _id keeps the order stable when names match
        .skip((page - 1) * limit)
        .limit(limit)
    )
    docs = [teacher_to_json(t) for t in cursor]
    return jsonify({
        "success": True,
        "count": len(docs),
        "data": docs,
        **pagination_info(total, page, limit),
    }), 200


# ---------- VIEW PENDING (GET) ----------
def get_pending_teachers():
    docs = [teacher_to_json(t) for t in teachers.find({"status": "pending"}).sort("created_at", 1)]
    return jsonify({"success": True, "count": len(docs), "data": docs}), 200


# ---------- VIEW ONE (GET) ----------
def get_teacher(teacher_id):
    oid = _parse_id(teacher_id)
    if oid is None:
        return _error("Invalid teacher id", 400)

    doc = teachers.find_one({"_id": oid})
    if not doc:
        return _error("Teacher not found", 404)

    return jsonify({"success": True, "data": teacher_to_json(doc)}), 200


# ---------- UPDATE (PUT) ----------
def update_teacher(teacher_id):
    oid = _parse_id(teacher_id)
    if oid is None:
        return _error("Invalid teacher id", 400)

    existing = teachers.find_one({"_id": oid})
    if not existing:
        return _error("Teacher not found", 404)

    data = request.get_json(silent=True)
    if not data:
        return _error("Request body must be valid JSON", 400)

    # Department is required only for approved teachers
    clean, errors = validate_teacher(
        data,
        require_department=(existing.get("status") == "approved"),
        require_password=False,
    )
    if errors:
        return _error("Validation failed", 400, errors)

    if _email_taken(clean["email"], exclude_id=oid):
        return _error("Validation failed", 409, {"email": "Email already exists"})

    password = clean.pop("password")
    if password:  # Leave the password out of the body to keep the old one
        clean["password_hash"] = generate_password_hash(password)

    teachers.update_one({"_id": oid}, {"$set": clean})
    updated = teachers.find_one({"_id": oid})
    return jsonify({
        "success": True,
        "message": "Teacher updated successfully",
        "data": teacher_to_json(updated),
    }), 200


# ---------- APPROVE (admin, PUT) ----------
def approve_teacher(teacher_id):
    oid = _parse_id(teacher_id)
    if oid is None:
        return _error("Invalid teacher id", 400)

    doc = teachers.find_one({"_id": oid})
    if not doc:
        return _error("Teacher not found", 404)
    if doc.get("status") == "approved":
        return _error("Teacher is already approved", 400)

    data = request.get_json(silent=True) or {}
    department = str(data.get("department", "")).strip()
    if department not in ALLOWED_DEPARTMENTS:
        return _error("Validation failed", 400, {"department": "Select a valid department"})

    teachers.update_one(
        {"_id": oid},
        {"$set": {"status": "approved", "department": department, "approved_at": _now()}},
    )
    return jsonify({
        "success": True,
        "message": "Teacher approved successfully",
        "data": teacher_to_json(teachers.find_one({"_id": oid})),
    }), 200


# ---------- REJECT (admin, PUT) ----------
def reject_teacher(teacher_id):
    oid = _parse_id(teacher_id)
    if oid is None:
        return _error("Invalid teacher id", 400)

    doc = teachers.find_one({"_id": oid})
    if not doc:
        return _error("Teacher not found", 404)
    if doc.get("status") != "pending":
        return _error("Only pending requests can be rejected", 400)

    teachers.update_one({"_id": oid}, {"$set": {"status": "rejected"}})
    return jsonify({"success": True, "message": "Teacher request rejected"}), 200


# ---------- DELETE ----------
def delete_teacher(teacher_id):
    oid = _parse_id(teacher_id)
    if oid is None:
        return _error("Invalid teacher id", 400)

    result = teachers.delete_one({"_id": oid})
    if result.deleted_count == 0:
        return _error("Teacher not found", 404)

    # The deleted teacher's courses become unassigned
    courses.update_many({"teacher_id": str(oid)}, {"$set": {"teacher_id": None}})

    return jsonify({"success": True, "message": "Teacher deleted successfully"}), 200