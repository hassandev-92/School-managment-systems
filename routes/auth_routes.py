from flask import Blueprint
from controllers.auth_controller import change_password, login, me, update_profile
from controllers.teacher_controller import register_teacher
from middleware.auth import token_required

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.route("/login", methods=["POST"])
def login_route():
    return login()


@auth_bp.route("/register", methods=["POST"])
def register_route():
    return register_teacher()  # Public: no token needed


@auth_bp.route("/me", methods=["GET"])
@token_required
def me_route():
    return me()


@auth_bp.route("/profile", methods=["PUT"])
@token_required
def update_profile_route():
    return update_profile()


@auth_bp.route("/change-password", methods=["PUT"])
@token_required
def change_password_route():
    return change_password()
