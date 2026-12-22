import re
from datetime import datetime

# These field names must match the frontend forms exactly
ALLOWED_DEPARTMENTS = [
    "Science", "Mathematics", "English", "Urdu", "Islamiat",
    "Computer Science", "Social Studies", "Arts", "Physical Education",
]
ALLOWED_GENDERS = ["Male", "Female", "Other"]
ALLOWED_STATUSES = ["pending", "approved", "rejected"]

TEXT_FIELDS = [
    "name", "email", "phone", "department",
    "qualification", "gender", "joining_date", "address",
]
REQUIRED_TEXT_FIELDS = ["name", "email", "phone", "qualification"]

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_PATTERN = re.compile(r"^\+?[0-9\- ]{10,15}$")


def _clean_skills(raw):
    """Accept a list or a comma separated string. Returns a list without duplicates."""
    if isinstance(raw, str):
        raw = raw.split(",")
    if not isinstance(raw, list):
        return []
    skills = []
    for item in raw:
        skill = str(item).strip()
        if skill and skill.lower() not in [s.lower() for s in skills]:
            skills.append(skill)
    return skills


def validate_teacher(data, require_department, require_password):
    """Validate teacher data. Returns a tuple: (clean_data, errors)."""
    errors = {}
    clean = {}

    # Convert text fields to strings and trim extra spaces
    for field in TEXT_FIELDS:
        value = data.get(field, "")
        clean[field] = str(value).strip() if value is not None else ""

    for field in REQUIRED_TEXT_FIELDS:
        if not clean[field]:
            errors[field] = f"{field} is required"

    if clean["email"]:
        clean["email"] = clean["email"].lower()
        if not EMAIL_PATTERN.match(clean["email"]):
            errors["email"] = "Invalid email format"

    if clean["phone"] and not PHONE_PATTERN.match(clean["phone"]):
        errors["phone"] = "Phone must be 10 to 15 digits (+, - and spaces allowed)"

    # Department is decided by the admin, so it may be empty for pending teachers
    if require_department and not clean["department"]:
        errors["department"] = "department is required"
    elif clean["department"] and clean["department"] not in ALLOWED_DEPARTMENTS:
        errors["department"] = "Invalid department"

    if clean["gender"] and clean["gender"] not in ALLOWED_GENDERS:
        errors["gender"] = "Gender must be Male, Female or Other"

    if clean["joining_date"]:
        try:
            datetime.strptime(clean["joining_date"], "%Y-%m-%d")
        except ValueError:
            errors["joining_date"] = "Date must be in YYYY-MM-DD format"

    clean["skills"] = _clean_skills(data.get("skills", []))
    if not clean["skills"]:
        errors["skills"] = "At least one skill is required"

    password = str(data.get("password") or "")
    if not password and require_password:
        errors["password"] = "password is required"
    elif password and len(password) < 6:
        errors["password"] = "Password must be at least 6 characters"
    clean["password"] = password  # the controller hashes it and removes this key

    return clean, errors


def teacher_to_json(doc):
    """Convert _id to a string 'id' and never send the password hash out."""
    doc["id"] = str(doc.pop("_id"))
    doc.pop("password_hash", None)
    return doc