from bson import ObjectId
from bson.errors import InvalidId
from flask import g, jsonify, request
from config.database import db
from models.notification import build_notification, notification_to_json
from utils.pagination import get_pagination, pagination_info

notifications = db["notifications"]


def _error(message, status, errors=None):
    body = {"success": False, "message": message}
    if errors:
        body["errors"] = errors
    return jsonify(body), status


# Other controllers will call this to send a notification
def create_notification(recipient_id, title, message, notification_type):
    notifications.insert_one(
        build_notification(recipient_id, title, message, notification_type)
    )


def get_notifications():
    page, limit, errors = get_pagination(request.args)
    if errors:
        return _error("Validation failed", 400, errors)

    query = {"recipient_id": g.user["sub"]}  # Only my notifications
    total = notifications.count_documents(query)
    docs = list(
        notifications.find(query)
        .sort([("created_at", -1), ("_id", -1)])
        .skip((page - 1) * limit)
        .limit(limit)
    )
    data = [notification_to_json(d) for d in docs]
    return jsonify({
        "success": True,
        "count": len(data),
        "data": data,
        **pagination_info(total, page, limit),
    }), 200


def get_unread_count():
    count = notifications.count_documents(
        {"recipient_id": g.user["sub"], "is_read": False}
    )
    return jsonify({"success": True, "unread_count": count}), 200


def mark_as_read(notification_id):
    try:
        oid = ObjectId(notification_id)
    except (InvalidId, TypeError):
        return _error("Invalid notification id", 400)

    result = notifications.update_one(
        {"_id": oid, "recipient_id": g.user["sub"]},
        {"$set": {"is_read": True}},
    )
    if result.matched_count == 0:
        return _error("Notification not found", 404)
    return jsonify({"success": True, "message": "Notification marked as read"}), 200


def mark_all_as_read():
    notifications.update_many(
        {"recipient_id": g.user["sub"], "is_read": False},
        {"$set": {"is_read": True}},
    )
    return jsonify({"success": True, "message": "All notifications marked as read"}), 200


def delete_notification(notification_id):
    try:
        oid = ObjectId(notification_id)
    except (InvalidId, TypeError):
        return _error("Invalid notification id", 400)

    result = notifications.delete_one({"_id": oid, "recipient_id": g.user["sub"]})
    if result.deleted_count == 0:
        return _error("Notification not found", 404)
    return jsonify({"success": True, "message": "Notification deleted successfully"}), 200