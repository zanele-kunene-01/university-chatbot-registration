import os
import json
from flask import Flask, request, jsonify
from datetime import datetime
from models import User, Conversation, Message, Ticket
from nlu import predict_intent
from db import session
from admin import admin_bp
import requests

app = Flask(__name__)
app.register_blueprint(admin_bp, url_prefix="/admin")  # register admin routes

# Config
WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN")
WHATSAPP_PHONE_ID = os.getenv("WHATSAPP_PHONE_ID")
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN", "zee_verify_token")

# Load FAQs
FAQS_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "faqs.json")
with open(FAQS_PATH, "r", encoding="utf-8") as f:
    FAQS = json.load(f)

# Home route (for testing server)
@app.route("/")
def home():
    return "Zee Chatbot is running!"

# Webhook verification for Meta
@app.route("/webhook", methods=["GET"])
def webhook_verify():
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")
    if mode and token and mode == "subscribe" and token == VERIFY_TOKEN:
        return challenge, 200
    return "Verification failed", 403

# Webhook for incoming messages
@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.get_json()
    try:
        entry = data.get("entry", [])[0]
        changes = entry.get("changes", [])[0]
        value = changes.get("value", {})
        messages = value.get("messages", [])
        if not messages:
            return "no messages", 200
        msg = messages[0]
        from_number = msg.get("from")
        text = msg.get("text", {}).get("body", "")
    except Exception:
        return "bad payload", 400

    # Persist user & conversation
    user = session.query(User).filter_by(phone=from_number).first()
    if not user:
        user = User(phone=from_number)
        session.add(user)
        session.commit()
    conv = Conversation(user_id=user.id)
    session.add(conv)
    session.commit()
    message_record = Message(conv_id=conv.id, sender="user", text=text)
    session.add(message_record)
    session.commit()

    # NLU Prediction
    intent, confidence = predict_intent(text)
    if intent in FAQS and confidence >= 0.6:
        reply = FAQS[intent]["answer"]
    else:
        ticket = Ticket(user_id=user.id, summary=text)
        session.add(ticket)
        session.commit()
        reply = (
            "Hi — I’m Zee. I don’t have that info. "
            "I’ve created a ticket and admin will contact you. "
            "For urgent help email admin@university.ac.za"
        )

    # Send reply via WhatsApp
    send_whatsapp_message(from_number, reply)
    zmsg = Message(conv_id=conv.id, sender="zee", text=reply)
    session.add(zmsg)
    session.commit()

    # Ask for feedback
    feedback_prompt = "Please rate my help: 1 (Poor) - 5 (Excellent). Reply with a single number."
    send_whatsapp_message(from_number, feedback_prompt)

    return "OK", 200

# Helper function to send WhatsApp messages
def send_whatsapp_message(to_number, message_text):
    if not WHATSAPP_TOKEN or not WHATSAPP_PHONE_ID:
        print(f"Skipping WhatsApp send: token/phone ID missing. Message to {to_number}: {message_text}")
        return None
    url = f"https://graph.facebook.com/v17.0/{WHATSAPP_PHONE_ID}/messages"
    headers = {"Authorization": f"Bearer {WHATSAPP_TOKEN}", "Content-Type": "application/json"}
    payload = {
        "messaging_product": "whatsapp",
        "to": to_number,
        "type": "text",
        "text": {"body": message_text}
    }
    res = requests.post(url, headers=headers, json=payload)
    return res.status_code, res.text

# Start Flask app
if __name__ == "__main__":
    print("Starting Zee Chatbot Flask server...")
    app.run(debug=True, port=5000)


