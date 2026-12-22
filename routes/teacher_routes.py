from flask import Blueprint, g, jsonify
from controllers.teacher_controller import (
    add_teacher, get_teachers, get_pending_teachers, get_teacher,
    update_teacher, approve_teacher, reject_teacher, delete_teacher,
)
from middleware.auth import admin_required, token_required

# All teacher endpoints start with /api/teachers
teacher_bp = Blueprint("teachers", __name__, url_prefix="/api/teachers")


@teacher_bp.route("", methods=["POST"], strict_slashes=False)
@admin_required
def add():
    return add_teacher()


@teacher_bp.route("", methods=["GET"], strict_slashes=False)
@admin_required
def list_all():
    return get_teachers()


@teacher_bp.route("/pending", methods=["GET"])
@admin_required
def list_pending():
    return get_pending_teachers()


@teacher_bp.route("/<teacher_id>", methods=["GET"])
@token_required
def get_one(teacher_id):
    # Admin can view anyone; a teacher can only view their own profile
    if g.user["role"] != "admin" and g.user["sub"] != teacher_id:
        return jsonify({"success": False, "message": "Access denied"}), 403
    return get_teacher(teacher_id)


@teacher_bp.route("/<teacher_id>", methods=["PUT"])
@admin_required
def update(teacher_id):
    return update_teacher(teacher_id)


@teacher_bp.route("/<teacher_id>/approve", methods=["PUT"])
@admin_required
def approve(teacher_id):
    return approve_teacher(teacher_id)


@teacher_bp.route("/<teacher_id>/reject", methods=["PUT"])
@admin_required
def reject(teacher_id):
    return reject_teacher(teacher_id)


@teacher_bp.route("/<teacher_id>", methods=["DELETE"])
@admin_required
def delete(teacher_id):
    return delete_teacher(teacher_id)