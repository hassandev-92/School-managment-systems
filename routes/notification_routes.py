from flask import Blueprint
from controllers.notification_controller import (
    get_notifications, get_unread_count, mark_as_read,
    mark_all_as_read, delete_notification,
)
from middleware.auth import token_required

notification_bp = Blueprint("notifications", __name__, url_prefix="/api/notifications")


@notification_bp.route("", methods=["GET"], strict_slashes=False)
@token_required
def list_all():
    return get_notifications()


@notification_bp.route("/unread-count", methods=["GET"])
@token_required
def unread_count():
    return get_unread_count()


@notification_bp.route("/<notification_id>/read", methods=["PUT"])
@token_required
def read_one(notification_id):
    return mark_as_read(notification_id)


@notification_bp.route("/read-all", methods=["PUT"])
@token_required
def read_all():
    return mark_all_as_read()


@notification_bp.route("/<notification_id>", methods=["DELETE"])
@token_required
def delete(notification_id):
    return delete_notification(notification_id)