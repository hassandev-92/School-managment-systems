from getpass import getpass
from werkzeug.security import generate_password_hash
from config.database import db

admins = db["admins"]

name = input("Principal name: ").strip()
email = input("Principal email: ").strip().lower()
password = getpass("Password (min 6 chars, hidden while typing): ")

if not name or not email or len(password) < 6:
    print("Invalid input. Nothing saved.")
elif admins.find_one({"email": email}):
    print("This admin already exists.")
else:
    admins.insert_one({
        "name": name,
        "email": email,
        "password_hash": generate_password_hash(password),
        "role": "admin",
    })
    print("Admin created successfully.")