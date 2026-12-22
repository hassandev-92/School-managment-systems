from flask import Blueprint, g, jsonify
from controllers.course_controller import (
    add_course, get_courses, my_courses, get_course,
    update_course, delete_course, assign_teacher, unassign_teacher,
)
from middleware.auth import admin_required, token_required

# All course endpoints start with /api/courses
course_bp = Blueprint("courses", __name__, url_prefix="/api/courses")


@course_bp.route("", methods=["POST"], strict_slashes=False)
@admin_required
def add():
    return add_course()


@course_bp.route("", methods=["GET"], strict_slashes=False)
@admin_required
def list_all():
    return get_courses()


@course_bp.route("/my", methods=["GET"])
@token_required
def mine():
    # Only teachers have courses assigned to them
    if g.user["role"] != "teacher":
        return jsonify({"success": False, "message": "Teacher access required"}), 403
    return my_courses()


@course_bp.route("/<course_id>", methods=["GET"])
@token_required
def get_one(course_id):
    return get_course(course_id)


@course_bp.route("/<course_id>", methods=["PUT"])
@admin_required
def update(course_id):
    return update_course(course_id)


@course_bp.route("/<course_id>", methods=["DELETE"])
@admin_required
def delete(course_id):
    return delete_course(course_id)


@course_bp.route("/<course_id>/assign", methods=["PUT"])
@admin_required
def assign(course_id):
    return assign_teacher(course_id)


@course_bp.route("/<course_id>/unassign", methods=["PUT"])
@admin_required
def unassign(course_id):
    return unassign_teacher(course_id)