from flask import Blueprint, request, jsonify
from functools import wraps
import os
from models import Ticket
from db import session

admin_bp = Blueprint("admin", __name__)

ADMIN_TOKEN = os.getenv("ADMIN_TOKEN", "change_this")

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get("Authorization")
        if token != f"Bearer {ADMIN_TOKEN}":
            return jsonify({"error": "Unauthorized"}), 401
        return f(*args, **kwargs)
    return decorated

@admin_bp.route("/tickets", methods=["GET"])
@admin_required
def list_tickets():
    tickets = session.query(Ticket).filter_by(status="pending").all()
    return jsonify([
        {
            "id": t.id,
            "phone": t.user.phone if t.user else None,
            "summary": t.summary,
            "created_at": str(t.created_at)
        }
        for t in tickets
    ])


