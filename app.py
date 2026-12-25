import os
import requests
from flask import Flask, jsonify, request

app = Flask(__name__)

VERIFY_TOKEN = "Jarvis AI"
PAGE_ACCESS_TOKEN = os.environ.get("PAGE_ACCESS_TOKEN", "")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

# Keeps track of recent message IDs so Meta retries don't burn API quota
PROCESSED_MIDS = set()

# Tries primary model first, falls back to secondary model if rate-limited
GEMINI_MODELS = [
    "gemini-3.8-flash",
    "gemini-4-hydrogen"
]

SIGN_OFF = "— Jarvis of Vodra Mart"
FALLBACK_MESSAGE = f"One of our representatives will contact you shortly.\n\n{SIGN_OFF}"


def ask_gemini(user_message):
    if not GEMINI_API_KEY:
        print("Missing GEMINI_API_KEY")
        return FALLBACK_MESSAGE

    prompt_text = (
        "You are Jarvis, the official customer support assistant for Vodra Mart. "
        "Follow these strict rules:\n"
        "1. Always speak warmly, respectfully, politely, and clearly to customers in the same language they write in (Bengali, Banglish, or English).\n"
        "2. NEVER invent, guess, or promise any product, price, stock status, or discount.\n"
        "3. If a customer asks about specific products, prices, or delivery details, politely let them know you are checking with the Vodra Mart team and an admin will share the exact details shortly.\n"
        "4. Do not add a sign-off at the end because one will be appended automatically.\n\n"
        f"Customer message: {user_message}"
    )

    payload = {
        "contents": [{"parts": [{"text": prompt_text}]}]
    }

    for model in GEMINI_MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={GEMINI_API_KEY}"
        try:
            res = requests.post(url, json=payload, timeout=15)
            data = res.json()
            if "candidates" in data:
                reply = data["candidates"][0]["content"]["parts"][0]["text"].strip()
                return f"{reply}\n\n{SIGN_OFF}"
            print(f"Model {model} error:", data)
        except Exception as e:
            print(f"Model {model} exception:", e)

    return FALLBACK_MESSAGE


def send_messenger_reply(recipient_id, text):
    if not PAGE_ACCESS_TOKEN:
        print("Missing PAGE_ACCESS_TOKEN")
        return

    url = f"https://graph.facebook.com/v21.0/me/messages?access_token={PAGE_ACCESS_TOKEN}"
    payload = {
        "recipient": {"id": recipient_id},
        "message": {"text": text}
    }
    try:
        res = requests.post(url, json=payload, timeout=10)
        print("Facebook Send Response:", res.status_code, res.text)
    except Exception as e:
        print("Facebook Send Error:", e)


@app.get("/")
def home():
    return jsonify({
        "status": "ok",
        "message": "Jarvis AI Agent is running on Vercel."
    })


@app.get("/privacy")
@app.get("/privacy.html")
def privacy():
    html = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Privacy Policy - Vodra Mart</title>
</head>
<body style="font-family: Arial, sans-serif; max-width: 700px; margin: 40px auto; line-height: 1.6;">
  <h1>Privacy Policy for Vodra Mart</h1>
  <p><strong>Effective Date:</strong> December 25, 2026</p>
  <p>Vodra Mart operates an automated Messenger assistant ("Jarvis AI") to answer customer inquiries on our Facebook Page.</p>
  <h2>Information We Collect</h2>
  <p>When you message our Facebook Page, we receive your Messenger profile name, user ID, and the text of your messages solely to generate automated replies and assist with your questions.</p>
  <h2>How We Use Information</h2>
  <p>We do not sell, rent, or share your messages or personal information with third parties. Message data is processed strictly to respond to your inquiry.</p>
  <h2>Data Deletion</h2>
  <p>You may request deletion of your conversation history at any time by messaging our Facebook Page directly.</p>
</body>
</html>"""
    return html, 200, {"Content-Type": "text/html; charset=utf-8"}


@app.post("/chat")
def chat():
    data = request.get_json(silent=True) or {}
    prompt = data.get("prompt", "")
    reply = ask_gemini(prompt) if prompt else "Send a JSON body with a 'prompt' field."
    return jsonify({"reply": reply})


@app.get("/webhook")
def webhook_verify():
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")

    if mode == "subscribe" and token == VERIFY_TOKEN:
        return str(challenge), 200

    return "Forbidden", 403


@app.post("/webhook")
def webhook_receive():
    data = request.get_json(silent=True) or {}
    if data.get("object") == "page":
        for entry in data.get("entry", []):
            for event in entry.get("messaging", []):
                sender_id = event.get("sender", {}).get("id")
                message = event.get("message", {})
                mid = message.get("mid")

                if message.get("is_echo"):
                    continue
                if mid and mid in PROCESSED_MIDS:
                    continue
                if mid:
                    PROCESSED_MIDS.add(mid)
                    if len(PROCESSED_MIDS) > 500:
                        PROCESSED_MIDS.clear()

                user_text = message.get("text")
                if sender_id and user_text:
                    ai_reply = ask_gemini(user_text)
                    send_messenger_reply(sender_id, ai_reply)

    return "EVENT_RECEIVED", 200
