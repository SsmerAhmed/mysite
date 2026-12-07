# -*- coding: utf-8 -*-
from flask import Flask, request
import requests

app = Flask(__name__)

TOKEN = "PUT_YOUR_TOKEN_HERE"
PHONE_ID = "PUT_YOUR_PHONE_ID_HERE"
VERIFY_TOKEN = "samer007"

@app.route("/webhook", methods=["GET"])
def verify():
    if request.args.get("hub.verify_token") == VERIFY_TOKEN:
        return request.args.get("hub.challenge")
    return "wrong", 403

@app.route("/webhook", methods=["POST"])
def receive():
    data = request.json
    try:
        msg = data['entry'][0]['changes'][0]['value']['messages'][0]
        sender = msg['from']
        text = msg['text']['body'].lower()

        if "hi" in text or "hello" in text or "salam" in text:
            reply = "Ahlan ya Qaed, ana bot Samer. You want website or Python script?"
        elif "price" in text or "bkam" in text:
            reply = "Send me details and Samer will reply himself"
        else:
            reply = "Message received ya wahsh, Samer will reply soon"

        requests.post(
            f"https://graph.facebook.com/v21.0/{PHONE_ID}/messages",
            headers={"Authorization": f"Bearer {TOKEN}"},
            json={"messaging_product": "whatsapp", "to": sender, "text": {"body": reply}}
        )
    except Exception as e:
        print(e)
    return "ok", 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
