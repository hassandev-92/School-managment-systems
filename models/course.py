import re
from models.teacher import ALLOWED_DEPARTMENTS

COURSE_CODE_PATTERN = re.compile(r"^[A-Z0-9\-]{2,15}$")  # e.g. SCI-101


def validate_course(data):
    """Validate course data. Returns a tuple: (clean_data, errors)."""
    errors = {}
    clean = {}

    for field in ["course_code", "name", "department", "description"]:
        value = data.get(field, "")
        clean[field] = str(value).strip() if value is not None else ""

    for field in ["course_code", "name", "department"]:
        if not clean[field]:
            errors[field] = f"{field} is required"

    # Course code is stored in uppercase
    clean["course_code"] = clean["course_code"].upper()
    if clean["course_code"] and not COURSE_CODE_PATTERN.match(clean["course_code"]):
        errors["course_code"] = "Course code must be 2 to 15 letters, digits or dashes (e.g. SCI-101)"

    if clean["department"] and clean["department"] not in ALLOWED_DEPARTMENTS:
        errors["department"] = "Invalid department"

    # Credit hours is optional, a whole number from 1 to 6
    raw = data.get("credit_hours")
    clean["credit_hours"] = None
    if raw not in (None, ""):
        try:
            hours = int(raw)
            if 1 <= hours <= 6:
                clean["credit_hours"] = hours
            else:
                errors["credit_hours"] = "Credit hours must be between 1 and 6"
        except (ValueError, TypeError):
            errors["credit_hours"] = "Credit hours must be a number"

    return clean, errors


def course_to_json(doc):
    """Convert _id (ObjectId) into a plain string 'id' for the frontend."""
    doc["id"] = str(doc.pop("_id"))
    return doc