from flask import Flask, jsonify
from flask_cors import CORS
from config.database import client
from models.teacher import ALLOWED_DEPARTMENTS
from routes.auth_routes import auth_bp
from routes.teacher_routes import teacher_bp
from routes.course_routes import course_bp
from routes.dashboard_routes import dashboard_bp
from routes.announcement_routes import announcement_bp

app = Flask(__name__)
CORS(app)  # Allow the React frontend to call this API

app.register_blueprint(auth_bp)       # Login, register, me
app.register_blueprint(teacher_bp)    # Teacher management
app.register_blueprint(course_bp)     # Course management
app.register_blueprint(dashboard_bp)  # Dashboards
app.register_blueprint(announcement_bp)  # Announcements


@app.route("/", methods=["GET"])
def home():
    return jsonify({"message": "SMS Backend is running"})


@app.route("/api/departments", methods=["GET"])
def departments():
    # The frontend dropdown loads its options from here
    return jsonify({"success": True, "data": ALLOWED_DEPARTMENTS})


@app.route("/test-db", methods=["GET"])
def test_db():
    # Ping MongoDB Atlas to check the connection
    try:
        client.admin.command("ping")
        return jsonify({"message": "MongoDB Atlas connected"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True)