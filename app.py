from flask import Flask, request, jsonify

app = Flask(__name__)

VERIFY_TOKEN = "Jarvis AI"

@app.get("/")
def home():
    return jsonify({
        "status": "ok",
        "agent": "jarvis-ai-agent",
        "message": "Jarvis AI Agent is running on Vercel."
    })

@app.post("/chat")
def chat():
    data = request.get_json(silent=True) or {}
    prompt = data.get("prompt", "")
    return jsonify({
        "reply": f"Received: {prompt}" if prompt else "Send a JSON body with a 'prompt' field."
    })

@app.get("/webhook")
def webhook_verify():
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")

    if mode == "subscribe" and token == VERIFY_TOKEN:
        return str(challenge), 200

    return "Forbidden", 403
