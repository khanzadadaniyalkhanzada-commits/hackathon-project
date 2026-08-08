"""
app.py
------
Flask API + web interface for AI Smart Civic Services.

The web layer stays thin: it validates requests, delegates to the OOP layer
(ComplaintManager / StatisticsService) and returns JSON or renders templates.

Routes
    GET  /                       -> citizen complaint form
    GET  /admin                  -> admin dashboard
    POST /api/complaints         -> submit a complaint (runs AI, stores it)
    GET  /api/complaints         -> list/filter complaints
    POST /api/complaints/<id>/status -> update a complaint's status
    GET  /api/stats              -> dashboard statistics
    GET  /api/ai-info            -> AI explainability metadata
    GET  /health                 -> deployment health check
"""

import os
import uuid

from flask import Flask, render_template, request, jsonify, session
from werkzeug.utils import secure_filename

from src.complaint_manager import ComplaintManager
from src.analytics import StatisticsService
from src.assistant import CivicAssistant
from src.auth_manager import AuthManager
from src.ai_analyzer import CATEGORY_MODEL_PATH, PRIORITY_MODEL_PATH

app = Flask(__name__)
# Secret key signs the login session cookie. In production set SECRET_KEY as an
# env var (render.yaml generates one); the fallback is only for local dev.
app.secret_key = os.environ.get("SECRET_KEY", "dev-civic-secret-change-me")

# ---- Image upload config ----
UPLOAD_FOLDER = os.path.join(app.static_folder, "uploads")
ALLOWED_EXT = {"png", "jpg", "jpeg", "gif", "webp"}
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024   # 5 MB cap


def _save_image(file):
    """
    Validate and store an uploaded complaint photo.
    Returns a path relative to /static (e.g. 'uploads/ab12.jpg') or None.
    """
    if not file or not file.filename:
        return None
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in ALLOWED_EXT:
        raise ValueError("Only image files (png, jpg, jpeg, gif, webp) are allowed.")
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    fname = secure_filename(f"{uuid.uuid4().hex}.{ext}")
    file.save(os.path.join(UPLOAD_FOLDER, fname))
    return f"uploads/{fname}"


# ---------------------------------------------------------------------------
# Ensure models exist before first request (auto-train on cold start).
# ---------------------------------------------------------------------------
def _ensure_models():
    if not (os.path.exists(CATEGORY_MODEL_PATH) and os.path.exists(PRIORITY_MODEL_PATH)):
        print("Models not found - training now (first run only)...")
        import train_model
        train_model.main()


_ensure_models()

# One shared manager for the whole app (loads models + DB once).
manager = ComplaintManager()
assistant = CivicAssistant(manager)
auth = AuthManager()


def current_user():
    """Return the logged-in user dict from the session, or None."""
    uid = session.get("user_id")
    return auth.get_user(uid) if uid else None


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/admin")
def admin():
    return render_template("admin.html")


@app.route("/about")
def about():
    return render_template("about.html")


# ---------------------------------------------------------------------------
# Authentication (citizen accounts)
# ---------------------------------------------------------------------------
@app.route("/api/signup", methods=["POST"])
def signup():
    data = request.get_json(silent=True) or {}
    ok, result = auth.register(
        data.get("name", ""), data.get("email", ""), data.get("password", ""))
    if not ok:
        return jsonify({"ok": False, "error": result}), 400
    session["user_id"] = result["id"]          # log the new user in
    return jsonify({"ok": True, "user": result}), 201


@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    user = auth.authenticate(data.get("email", ""), data.get("password", ""))
    if not user:
        return jsonify({"ok": False, "error": "Invalid email or password."}), 401
    session["user_id"] = user["id"]
    return jsonify({"ok": True, "user": user})


@app.route("/api/logout", methods=["POST"])
def logout():
    session.pop("user_id", None)
    return jsonify({"ok": True})


@app.route("/api/me")
def me():
    """Return the currently logged-in user (or null)."""
    return jsonify({"ok": True, "user": current_user()})


# ---------------------------------------------------------------------------
# API
# ---------------------------------------------------------------------------
@app.route("/api/complaints", methods=["POST"])
def create_complaint():
    """
    Submit a complaint (with an optional photo).
    Accepts multipart/form-data (fields + image file) or JSON.
    """
    # Login is required to submit a complaint.
    user = current_user()
    if not user:
        return jsonify({"ok": False, "auth_required": True,
                        "error": "Please log in to submit a complaint."}), 401

    if request.content_type and "multipart/form-data" in request.content_type:
        fields = request.form
        image_file = request.files.get("image")
    else:
        fields = request.get_json(silent=True) or {}
        image_file = None
    try:
        image_path = _save_image(image_file) if image_file else None
        # Identity comes from the logged-in account, not the form (more secure).
        complaint = manager.submit_complaint(
            description=fields.get("description", ""),
            location=fields.get("location", "Unknown"),
            citizen_name=user["name"],
            citizen_contact=user["email"],
            image_path=image_path,
        )
        return jsonify({"ok": True, "complaint": complaint.to_dict()}), 201
    except ValueError as e:
        # invalid user input -> 400 with a friendly message
        return jsonify({"ok": False, "error": str(e)}), 400
    except Exception as e:  # last-resort guard so the API never 500s silently
        app.logger.exception("submit failed")
        return jsonify({"ok": False, "error": f"Something went wrong: {e}"}), 500


@app.route("/api/notifications")
def notifications():
    """Recent activity feed produced by NotificationManager."""
    return jsonify({"ok": True, "notifications": manager.recent_notifications(12)})


@app.route("/api/complaints", methods=["GET"])
def list_complaints():
    """List complaints with optional ?category=&priority=&status=&search=."""
    complaints = manager.list_complaints(
        category=request.args.get("category"),
        priority=request.args.get("priority"),
        status=request.args.get("status"),
        department=request.args.get("department"),
        search=request.args.get("search"),
    )
    return jsonify({"ok": True, "complaints": [c.to_dict() for c in complaints]})


@app.route("/api/complaints/<complaint_id>/status", methods=["POST"])
def update_status(complaint_id):
    data = request.get_json(silent=True) or {}
    status = data.get("status", "")
    if manager.update_status(complaint_id, status):
        return jsonify({"ok": True})
    return jsonify({"ok": False, "error": "Invalid status or complaint not found."}), 400


@app.route("/api/stats")
def stats():
    stats_service = StatisticsService(manager.all_complaints())
    return jsonify({"ok": True, "stats": stats_service.summary()})


@app.route("/api/chat", methods=["POST"])
def chat():
    """Civic Assistant: answer a natural-language question about the data."""
    data = request.get_json(silent=True) or {}
    try:
        reply = assistant.ask(data.get("message", ""))
        return jsonify({"ok": True, "reply": reply})
    except Exception:
        app.logger.exception("chat failed")
        return jsonify({"ok": True,
                        "reply": "Sorry, I couldn't process that. Please try again."})


@app.route("/api/ai-info")
def ai_info():
    """Explainability endpoint used by the UI + demo Q&A."""
    return jsonify({"ok": True, "ai": manager.ai.explain(),
                    "ready": manager.ai.is_ready})


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
