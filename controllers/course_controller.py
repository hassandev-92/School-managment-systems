import re
from datetime import datetime
from bson import ObjectId
from bson.errors import InvalidId
from flask import g, jsonify, request
from config.database import db
from models.course import validate_course, course_to_json
from models.teacher import ALLOWED_DEPARTMENTS
from utils.pagination import get_pagination, pagination_info
from utils.search import build_search_query

courses = db["courses"]  # MongoDB collections
teachers = db["teachers"]


def _now():
    return datetime.now().isoformat(timespec="seconds")


def _parse_id(value):
    """Convert a string id to ObjectId. Returns None if the id is invalid."""
    try:
        return ObjectId(value)
    except (InvalidId, TypeError):
        return None


def _error(message, status, errors=None):
    body = {"success": False, "message": message}
    if errors:
        body["errors"] = errors
    return jsonify(body), status


def _teacher_names(docs):
    """Return {teacher_id: name} for all teachers used by these courses (one query)."""
    ids = []
    for d in docs:
        oid = _parse_id(d.get("teacher_id"))
        if oid:
            ids.append(oid)
    if not ids:
        return {}
    return {str(t["_id"]): t.get("name", "") for t in teachers.find({"_id": {"$in": ids}})}


def _to_json(doc, names):
    """Course JSON with the assigned teacher's id and name (or None)."""
    data = course_to_json(doc)
    tid = data.get("teacher_id")
    data["teacher"] = {"id": tid, "name": names.get(tid, "")} if tid else None
    return data


# ---------- ADD (admin, POST) ----------
def add_course():
    data = request.get_json(silent=True)
    if not data:
        return _error("Request body must be valid JSON", 400)

    clean, errors = validate_course(data)
    if errors:
        return _error("Validation failed", 400, errors)

    if courses.find_one({"course_code": clean["course_code"]}):
        return _error("Validation failed", 409, {"course_code": "Course code already exists"})

    clean["teacher_id"] = None  # Assigned later by the admin
    clean["created_at"] = _now()
    courses.insert_one(clean)  # This also adds _id to the clean dict
    return jsonify({
        "success": True,
        "message": "Course added successfully",
        "data": _to_json(clean, {}),
    }), 201


# ---------- VIEW ALL + SEARCH (admin, GET) ----------
# Filters: ?department=Science  ?unassigned=true  ?teacher_id=<id>
# Search:  ?search=math  (course code, course name, department, assigned teacher's name)
# Pagination: ?page=1&limit=10
def get_courses():
    query = {}

    department = request.args.get("department", "").strip()
    if department:
        if department not in ALLOWED_DEPARTMENTS:
            return _error("Invalid department filter", 400)
        query["department"] = department

    if request.args.get("unassigned", "").lower() == "true":
        query["teacher_id"] = None
    elif request.args.get("teacher_id"):
        query["teacher_id"] = request.args.get("teacher_id").strip()

    # Search (works together with the filters above)
    search_query, search_errors = build_search_query(
        request.args, ["course_code", "name", "department"]
    )
    if search_errors:
        return _error("Validation failed", 400, search_errors)
    if search_query:
        # Also match courses whose assigned teacher's name matches the search
        search = request.args.get("search").strip()
        matched = teachers.find(
            {"name": {"$regex": re.escape(search), "$options": "i"}}, {"_id": 1}
        )
        teacher_ids = [str(t["_id"]) for t in matched]
        if teacher_ids:
            search_query["$or"].append({"teacher_id": {"$in": teacher_ids}})
        query.update(search_query)

    page, limit, errors = get_pagination(request.args)
    if errors:
        return _error("Validation failed", 400, errors)

    total = courses.count_documents(query)
    docs = list(
        courses.find(query)
        .sort("course_code", 1)
        .skip((page - 1) * limit)
        .limit(limit)
    )
    names = _teacher_names(docs)
    data = [_to_json(d, names) for d in docs]
    return jsonify({
        "success": True,
        "count": len(data),
        "data": data,
        **pagination_info(total, page, limit),
    }), 200


# ---------- VIEW MY COURSES (teacher, GET) ----------
def my_courses():
    docs = list(courses.find({"teacher_id": g.user["sub"]}).sort("course_code", 1))
    names = _teacher_names(docs)
    data = [_to_json(d, names) for d in docs]
    return jsonify({"success": True, "count": len(data), "data": data}), 200


# ---------- VIEW ONE (admin, or the assigned teacher) ----------
def get_course(course_id):
    oid = _parse_id(course_id)
    if oid is None:
        return _error("Invalid course id", 400)

    doc = courses.find_one({"_id": oid})
    if not doc:
        return _error("Course not found", 404)

    if g.user["role"] != "admin" and doc.get("teacher_id") != g.user["sub"]:
        return _error("Access denied", 403)

    return jsonify({"success": True, "data": _to_json(doc, _teacher_names([doc]))}), 200


# ---------- UPDATE (admin, PUT) ----------
def update_course(course_id):
    oid = _parse_id(course_id)
    if oid is None:
        return _error("Invalid course id", 400)
    if not courses.find_one({"_id": oid}):
        return _error("Course not found", 404)

    data = request.get_json(silent=True)
    if not data:
        return _error("Request body must be valid JSON", 400)

    clean, errors = validate_course(data)
    if errors:
        return _error("Validation failed", 400, errors)

    if courses.find_one({"course_code": clean["course_code"], "_id": {"$ne": oid}}):
        return _error("Validation failed", 409, {"course_code": "Course code already exists"})

    courses.update_one({"_id": oid}, {"$set": clean})  # teacher_id is not touched here
    updated = courses.find_one({"_id": oid})
    return jsonify({
        "success": True,
        "message": "Course updated successfully",
        "data": _to_json(updated, _teacher_names([updated])),
    }), 200


# ---------- DELETE (admin) ----------
def delete_course(course_id):
    oid = _parse_id(course_id)
    if oid is None:
        return _error("Invalid course id", 400)

    doc = courses.find_one({"_id": oid})
    if not doc:
        return _error("Course not found", 404)

    # Remove the course from the teacher's assigned_courses list
    teacher_oid = _parse_id(doc.get("teacher_id"))
    if teacher_oid:
        teachers.update_one({"_id": teacher_oid}, {"$pull": {"assigned_courses": str(oid)}})

    courses.delete_one({"_id": oid})
    return jsonify({"success": True, "message": "Course deleted successfully"}), 200


# ---------- ASSIGN TEACHER (admin, PUT) ----------
def assign_teacher(course_id):
    oid = _parse_id(course_id)
    if oid is None:
        return _error("Invalid course id", 400)

    course = courses.find_one({"_id": oid})
    if not course:
        return _error("Course not found", 404)

    data = request.get_json(silent=True) or {}
    teacher_id = str(data.get("teacher_id", "")).strip()
    teacher_oid = _parse_id(teacher_id)
    if teacher_oid is None:
        return _error("Validation failed", 400, {"teacher_id": "Select a valid teacher"})

    teacher = teachers.find_one({"_id": teacher_oid})
    if not teacher:
        return _error("Teacher not found", 404)
    if teacher.get("status") != "approved":
        return _error("Only approved teachers can be assigned courses", 400)

    # If another teacher had this course, remove it from their list
    old_oid = _parse_id(course.get("teacher_id"))
    if old_oid and old_oid != teacher_oid:
        teachers.update_one({"_id": old_oid}, {"$pull": {"assigned_courses": str(oid)}})

    courses.update_one({"_id": oid}, {"$set": {"teacher_id": teacher_id}})
    teachers.update_one({"_id": teacher_oid}, {"$addToSet": {"assigned_courses": str(oid)}})

    updated = courses.find_one({"_id": oid})
    return jsonify({
        "success": True,
        "message": "Teacher assigned successfully",
        "data": _to_json(updated, _teacher_names([updated])),
    }), 200


# ---------- UNASSIGN TEACHER (admin, PUT) ----------
def unassign_teacher(course_id):
    oid = _parse_id(course_id)
    if oid is None:
        return _error("Invalid course id", 400)

    course = courses.find_one({"_id": oid})
    if not course:
        return _error("Course not found", 404)
    if not course.get("teacher_id"):
        return _error("This course has no teacher assigned", 400)

    teacher_oid = _parse_id(course["teacher_id"])
    if teacher_oid:
        teachers.update_one({"_id": teacher_oid}, {"$pull": {"assigned_courses": str(oid)}})
    courses.update_one({"_id": oid}, {"$set": {"teacher_id": None}})

    updated = courses.find_one({"_id": oid})
    return jsonify({
        "success": True,
        "message": "Teacher unassigned successfully",
        "data": _to_json(updated, {}),
    }), 200