TITLE_MAX = 100
MESSAGE_MAX = 1000


def validate_announcement(data):
    """Validate announcement data. Returns a tuple: (clean_data, errors)."""
    errors = {}
    clean = {}
    for field, maximum in (("title", TITLE_MAX), ("message", MESSAGE_MAX)):
        value = str(data.get(field) or "").strip()
        if not value:
            errors[field] = f"{field} is required"
        elif len(value) > maximum:
            errors[field] = f"{field} must be at most {maximum} characters"
        clean[field] = value
    return clean, errors


def announcement_to_json(doc):
    """Convert _id to a string 'id'."""
    doc["id"] = str(doc.pop("_id"))
    return doc
