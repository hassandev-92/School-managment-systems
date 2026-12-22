from bson import ObjectId
from bson.errors import InvalidId
from flask import g, jsonify
from config.database import db
from models.teacher import ALLOWED_DEPARTMENTS

teachers = db["teachers"]  # MongoDB collections
courses = db["courses"]


def _error(message, status):
    return jsonify({"success": False, "message": message}), status


# ---------- TEACHER DASHBOARD (teacher, GET) ----------
def teacher_dashboard():
    try:
        teacher = teachers.find_one({"_id": ObjectId(g.user["sub"])})
    except InvalidId:
        teacher = None
    if not teacher:
        return _error("Teacher not found", 404)

    my_courses = list(courses.find({"teacher_id": g.user["sub"]}).sort("course_code", 1))
    course_list = [
        {
            "id": str(c["_id"]),
            "course_code": c["course_code"],
            "name": c["name"],
            "department": c["department"],
            "credit_hours": c.get("credit_hours"),
        }
        for c in my_courses
    ]

    # Credit hours is optional, so skip courses that do not have it
    total_credit_hours = sum(c["credit_hours"] or 0 for c in course_list)

    return jsonify({
        "success": True,
        "data": {
            "profile": {
                "id": str(teacher["_id"]),
                "name": teacher.get("name", ""),
                "email": teacher.get("email", ""),
                "phone": teacher.get("phone", ""),
                "department": teacher.get("department", ""),
                "qualification": teacher.get("qualification", ""),
                "skills": teacher.get("skills", []),
                "status": teacher.get("status", ""),
            },
            "stats": {
                "total_courses": len(course_list),
                "total_credit_hours": total_credit_hours,
            },
            "courses": course_list,
        },
    }), 200


# ---------- ADMIN DASHBOARD (admin, GET) ----------
def admin_dashboard():
    # Teacher counts by status
    total_teachers = teachers.count_documents({})
    pending = teachers.count_documents({"status": "pending"})
    approved = teachers.count_documents({"status": "approved"})
    rejected = teachers.count_documents({"status": "rejected"})

    # Course counts
    total_courses = courses.count_documents({})
    unassigned = courses.count_documents({"teacher_id": None})

    # Department-wise counts (approved teachers only)
    departments = []
    for dept in ALLOWED_DEPARTMENTS:
        departments.append({
            "department": dept,
            "teachers": teachers.count_documents({"department": dept, "status": "approved"}),
            "courses": courses.count_documents({"department": dept}),
        })

    # Latest 5 pending requests (oldest first, so the longest waiting is on top)
    recent_pending = []
    for t in teachers.find({"status": "pending"}).sort("created_at", 1).limit(5):
        recent_pending.append({
            "id": str(t["_id"]),
            "name": t.get("name", ""),
            "email": t.get("email", ""),
            "qualification": t.get("qualification", ""),
            "skills": t.get("skills", []),
            "created_at": t.get("created_at", ""),
        })

    return jsonify({
        "success": True,
        "data": {
            "teachers": {
                "total": total_teachers,
                "pending": pending,
                "approved": approved,
                "rejected": rejected,
            },
            "courses": {
                "total": total_courses,
                "assigned": total_courses - unassigned,
                "unassigned": unassigned,
            },
            "departments": departments,
            "recent_pending": recent_pending,
        },
    }), 200