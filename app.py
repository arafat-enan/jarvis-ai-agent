from flask import Flask, jsonify, request

app = Flask(__name__)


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
