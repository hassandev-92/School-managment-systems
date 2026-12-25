
from flask import Flask, jsonify
from flask_cors import CORS

from config.database import client
from models.teacher import ALLOWED_DEPARTMENTS

# Import Blueprints
from routes.auth_routes import auth_bp
from routes.admin_routes import admin_bp
from routes.teacher_routes import teacher_bp
from routes.course_routes import course_bp
from routes.dashboard_routes import dashboard_bp
from routes.announcement_routes import announcement_bp


# Initialize Flask App
app = Flask(__name__)

# Enable CORS for React Frontend
CORS(app)


# Register Blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(teacher_bp)
app.register_blueprint(course_bp)
app.register_blueprint(dashboard_bp)
app.register_blueprint(announcement_bp)


# Home Route
@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "success": True,
        "message": "SMS Backend is running"
    }), 200


# Departments API
@app.route("/api/departments", methods=["GET"])
def departments():
    return jsonify({
        "success": True,
        "data": ALLOWED_DEPARTMENTS
    }), 200


# Database Connection Test
@app.route("/test-db", methods=["GET"])
def test_db():
    try:
        client.admin.command("ping")

        return jsonify({
            "success": True,
            "message": "MongoDB Atlas connected"
        }), 200

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


# Run Application
if __name__ == "__main__":
    app.run(debug=True)
