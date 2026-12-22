from datetime import datetime


def build_notification(recipient_id, title, message, notification_type):
    """Make a new notification document."""
    return {
        "recipient_id": str(recipient_id),
        "title": title,
        "message": message,
        "type": notification_type,
        "is_read": False,
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }


def notification_to_json(doc):
    """Convert _id to a string 'id'."""
    doc["id"] = str(doc.pop("_id"))
    return doc