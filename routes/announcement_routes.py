from flask import Blueprint
from controllers.announcement_controller import (
    add_announcement, get_announcements, delete_announcement,
)
from middleware.auth import token_required

# All announcement endpoints start with /api/announcements
announcement_bp = Blueprint("announcements", __name__, url_prefix="/api/announcements")


@announcement_bp.route("", methods=["POST"], strict_slashes=False)
@token_required
def add():
    return add_announcement()


@announcement_bp.route("", methods=["GET"], strict_slashes=False)
@token_required
def list_all():
    return get_announcements()


@announcement_bp.route("/<announcement_id>", methods=["DELETE"])
@token_required
def delete(announcement_id):
    return delete_announcement(announcement_id)