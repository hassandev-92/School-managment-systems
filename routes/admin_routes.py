
from flask import Blueprint
from controllers.admin_controller import (
    setup_status,
    setup_admin,
    admin_login
)

admin_bp = Blueprint(
    "admin",
    __name__,
    url_prefix="/api/admin"
)

@admin_bp.route("/setup-status", methods=["GET"])
def check_setup():
    return setup_status()

@admin_bp.route("/setup", methods=["POST"])
def create_first_admin():
    return setup_admin()

@admin_bp.route("/login", methods=["POST"])
def login_admin():
    return admin_login()
