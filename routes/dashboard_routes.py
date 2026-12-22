from flask import Blueprint, g, jsonify
from controllers.dashboard_controller import teacher_dashboard, admin_dashboard
from middleware.auth import admin_required, token_required

# All dashboard endpoints start with /api/dashboard
dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")


@dashboard_bp.route("/teacher", methods=["GET"])
@token_required
def teacher():
    if g.user["role"] != "teacher":
        return jsonify({"success": False, "message": "Teacher access required"}), 403
    return teacher_dashboard()


@dashboard_bp.route("/admin", methods=["GET"])
@admin_required
def admin():
    return admin_dashboard()