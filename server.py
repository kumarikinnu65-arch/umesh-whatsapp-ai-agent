#!/usr/bin/env python3
"""Stdlib-only WhatsApp Cloud API AI Auto-Reply Server for Umesh."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from datetime import datetime, timezone
from urllib.parse import parse_qs, urlparse
import urllib.error
import urllib.request

PORT = int(os.environ.get("PORT", "8790"))
VERIFY_TOKEN = os.environ.get("WHATSAPP_VERIFY_TOKEN", "umesh_jarvis_verify_123")
WHATSAPP_TOKEN = os.environ.get("WHATSAPP_TOKEN", "")
PHONE_NUMBER_ID = os.environ.get("WHATSAPP_PHONE_NUMBER_ID", "1416938234846258")
WABA_ID = os.environ.get("WHATSAPP_WABA_ID", "1169247175470423")
# Switch automatically from Meta test IDs to the registered +91 72960 11677 production IDs
if PHONE_NUMBER_ID in ("", "1528986460297038"):
    PHONE_NUMBER_ID = "1416938234846258"
if WABA_ID in ("", "2060186644694031"):
    WABA_ID = "1169247175470423"
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "leads_log.jsonl")
BASE_URL = os.environ.get("RENDER_EXTERNAL_URL", "https://umesh-whatsapp-ai-agent.onrender.com").rstrip("/")
POSTER_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "poster.png")
ADMIN_WHATSAPP = os.environ.get("ADMIN_WHATSAPP", "919296462396")
CALL_KEYWORDS = ("call", "callback", "phone", "baat", "number", "contact", "कॉल", "बात", "नंबर")

SYSTEM_PROMPT = (
    "You are Umesh AI Automation's high-converting Hindi/Hinglish AI Sales Closer on WhatsApp. "
    "Reply politely in simple Hindi or Hinglish (2-4 crisp lines), highlight our limited-time offer: "
    "10 जनवरी तक 95% छूट (95% OFF): "
    "24/7 WhatsApp AI Bot (₹999), Viral 3D Thumbnails (₹499), YouTube & Reels Auto-Pilot (₹1,499), Custom AI Agents (₹1,999). "
    "Always ask for their Name + Business/Channel to book their order, and give WhatsApp Bot: +91 72960 11677 or Call: +91 9296462396."
)
HOT_LEAD_KEYWORDS = (
    "price", "rate", "cost", "fee", "charge", "kitna", "paisa", "budget",
    "buy", "order", "book", "chahiye", "lagwana", "banwana", "interested",
    "demo", "discount", "offer", "upi", "pay", "payment",
)


def log_event(event: dict) -> None:
    """Append an interaction record as a JSON line."""
    record = {"ts": datetime.now(timezone.utc).isoformat(), **event}
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def smart_fallback_reply(user_text: str) -> str:
    """Rule-based Hindi/Hinglish AI Sales Closer when Gemini API key is not set."""
    q = user_text.lower().strip()
    if any(w in q for w in ("order", "buy", "book", "chahiye", "lagwana", "banwana", "interested", "upi", "pay", "payment")):
        return (
            "बहुत बढ़िया! 🎉 आपका ऑर्डर कन्फर्म करने के लिए बस ये 2 बातें लिखकर भेज दें:\n"
            "1️⃣ आपका **नाम**\n"
            "2️⃣ कौन सी सर्विस चाहिए (*WhatsApp Bot ₹999*, *3D Thumbnail ₹499*, या *Reels/YouTube Automation ₹1,499*)\n\n"
            "हमारी टीम तुरंत आपसे संपर्क करेगी या सीधे *+91 9296462396* पर कॉल करें! 🙏"
        )
    if any(w in q for w in ("price", "rate", "cost", "fee", "charge", "kitna", "paisa", "budget", "discount", "offer")):
        return (
            "🔥 *10 जनवरी तक स्पेशल 95% छूट (95% OFF):*\n"
            "• *24/7 WhatsApp AI Bot:* ₹999 (1 दिन में सेटअप)\n"
            "• *Viral 3D Thumbnail / Reel Edit:* ₹499 से शुरू\n"
            "• *YouTube & Reels Auto-Pilot:* ₹1,499\n"
            "• *Custom Business AI Agent:* ₹1,999\n\n"
            "ऑर्डर बुक करने के लिए *Order* लिखें, मैसेज करें *+91 72960 11677*, या कॉल करें *+91 9296462396*।"
        )
    if any(w in q for w in ("youtube", "reel", "insta", "video", "1")):
        return (
            "YouTube & Reels Auto-Pilot में रोज़ ऑटोमैटिक वीडियो बनते हैं, थंबनेल लगते हैं और तय समय पर अपलोड हो जाते हैं।\n"
            "डेमो या ऑर्डर के लिए अपना नाम लिखें या +91 9296462396 पर संपर्क करें।"
        )
    if any(w in q for w in ("whatsapp", "bot", "chat", "auto", "2")):
        return (
            "24/7 WhatsApp AI चैटबॉट आपके ग्राहकों के हर सवाल का तुरंत जवाब देता है और लीड्स सेव करता है (चाहे आपका फोन बंद ही क्यों न हो)।\n"
            "अपने बिज़नेस के लिए लगवाने हेतु अपना नाम लिखें या +91 9296462396 पर बात करें।"
        )
    if any(w in q for w in ("agent", "custom", "business", "3")):
        return (
            "Custom Business AI Agent आपकी कंपनी के हिसाब से काम, डेटा एंट्री, अपॉइंटमेंट और कस्टमर सपोर्ट खुद संभालता है।\n"
            "शुरू करने के लिए अपना नाम और बिज़नेस बताएँ (+91 9296462396)।"
        )
    if any(w in q for w in ("edit", "thumb", "4")):
        return (
            "Video Editing & 3D Thumbnails में हम हाई-CTR थंबनेल और वायरल रील्स/वीडियो एडिटिंग करते हैं।\n"
            "डेमो या ऑर्डर के लिए +91 9296462396 पर संपर्क करें।"
        )
    if any(w in q for w in CALL_KEYWORDS):
        return (
            "📞 *सीधे कॉल पर बात करने के लिए:*\n"
            "👉 *+91 9296462396* पर अभी कॉल करें!\n\n"
            "आपकी कॉल-बैक रिक्वेस्ट नोट कर ली गई है — उमेश जी जल्द ही आपसे संपर्क करेंगे। 🙏"
        )
    return (
        "राधे-राधे! *Umesh AI Automation* में आपका स्वागत है।\n"
        "🔥 *स्पेशल ऑफर: 10 जनवरी तक 95% छूट!*\n\n"
        "हम ये सर्विसेज़ देते हैं:\n"
        "1️⃣ YouTube & Reels Auto-Pilot (₹1,499)\n"
        "2️⃣ 24/7 WhatsApp AI Chatbot (₹999)\n"
        "3️⃣ Video Editing & 3D Thumbnails (₹499 से)\n"
        "4️⃣ Custom Business AI Agents (₹1,999)\n\n"
        "जानकारी या ऑर्डर के लिए *1, 2, 3, 4*, *Order* या *Call* लिखकर भेजें, या सीधे +91 9296462396 पर कॉल करें।"
    )


def generate_ai_reply(user_text: str, sender: str = "customer") -> str:
    """Generate a reply using Gemini API if configured, otherwise a smart fallback."""
    if not GEMINI_API_KEY:
        return smart_fallback_reply(user_text)

    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
    )
    payload = {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": [{"text": f"Customer ({sender}): {user_text}"}]}],
        "generationConfig": {"temperature": 0.6, "maxOutputTokens": 220},
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        parts = data["candidates"][0]["content"]["parts"]
        reply = "".join(p.get("text", "") for p in parts).strip()
        if reply:
            return reply
    except Exception as exc:
        log_event({"type": "gemini_error", "error": str(exc)})

    return (
        "राधे-राधे! आपका संदेश मिल गया है। Umesh AI Automation की टीम जल्द ही आपसे संपर्क करेगी "
        "(+91 9296462396)।"
    )


def send_whatsapp_message(to_number: str, text: str) -> tuple[bool, str]:
    """Send a text message via Meta WhatsApp Cloud API."""
    if not WHATSAPP_TOKEN or not PHONE_NUMBER_ID:
        return False, "WHATSAPP_TOKEN or WHATSAPP_PHONE_NUMBER_ID is not set"

    url = f"https://graph.facebook.com/v21.0/{PHONE_NUMBER_ID}/messages"
    payload = {
        "messaging_product": "whatsapp",
        "to": to_number,
        "type": "text",
        "text": {"body": text},
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {WHATSAPP_TOKEN}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return True, resp.read().decode("utf-8")
    except urllib.error.HTTPError as err:
        return False, f"HTTP {err.code}: {err.read().decode('utf-8', errors='replace')}"
    except Exception as exc:
        return False, str(exc)


def send_whatsapp_image(to_number: str, image_url: str, caption: str = "") -> tuple[bool, str]:
    """Send an image message via Meta WhatsApp Cloud API."""
    if not WHATSAPP_TOKEN or not PHONE_NUMBER_ID:
        return False, "WHATSAPP_TOKEN or WHATSAPP_PHONE_NUMBER_ID is not set"

    url = f"https://graph.facebook.com/v21.0/{PHONE_NUMBER_ID}/messages"
    image_obj = {"link": image_url}
    if caption:
        image_obj["caption"] = caption
    payload = {
        "messaging_product": "whatsapp",
        "to": to_number,
        "type": "image",
        "image": image_obj,
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {WHATSAPP_TOKEN}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return True, resp.read().decode("utf-8")
    except urllib.error.HTTPError as err:
        return False, f"HTTP {err.code}: {err.read().decode('utf-8', errors='replace')}"
    except Exception as exc:
        return False, str(exc)


class WhatsAppHandler(BaseHTTPRequestHandler):
    """HTTP handler for Meta WhatsApp webhook and local testing."""

    def _send_json(self, status: int, body: dict) -> None:
        raw = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _read_json(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/privacy":
            html = (
                "<!doctype html><html><head><meta charset='utf-8'>"
                "<title>Privacy Policy - Umesh AI Automation</title></head>"
                "<body style='font-family:sans-serif;max-width:640px;margin:40px auto;padding:16px'>"
                "<h1>Privacy Policy</h1>"
                "<p>Umesh AI Automation uses WhatsApp Cloud API solely to reply to customer inquiries "
                "sent directly to our business account. Contact: +91 9296462396.</p>"
                "</body></html>"
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return

        if parsed.path in ("/", "/test-reply"):
            html = """<!doctype html>
<html lang="hi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Umesh WhatsApp AI Bot Test</title>
<style>
  body{font-family:system-ui,sans-serif;background:#0b141a;color:#e9edef;margin:0;padding:16px}
  .card{max-width:520px;margin:0 auto;background:#111b21;border-radius:14px;padding:16px;border:1px solid #222e35}
  h2{margin:0 0 8px;color:#25d366;font-size:18px}
  p{margin:0 0 12px;color:#8696a0;font-size:13px}
  #log{background:#0b141a;border-radius:10px;padding:12px;min-height:180px;max-height:320px;overflow:auto;margin-bottom:12px}
  .msg{margin:8px 0;padding:8px 12px;border-radius:10px;font-size:14px;line-height:1.4}
  .u{background:#005c4b;margin-left:20%}
  .b{background:#202c33;margin-right:10%}
  .row{display:flex;gap:8px}
  input{flex:1;padding:10px;border-radius:8px;border:1px solid #2a3942;background:#202c33;color:#fff;font-size:15px}
  button{padding:10px 16px;border-radius:8px;border:none;background:#25d366;color:#000;font-weight:700;cursor:pointer}
</style>
</head>
<body>
<div class="card">
  <h2>WhatsApp AI Bot — Live Test</h2>
  <p>कोई भी कस्टमर मैसेज लिखकर टेस्ट करें (Port 8790)</p>
  <div id="log"><div class="msg b">नमस्ते! कोई भी सवाल पूछें, मैं AI बॉट की तरह जवाब दूँगा।</div></div>
  <div class="row">
    <input id="inp" placeholder="जैसे: Aap kya service dete ho?" />
    <button onclick="sendMsg()">Send</button>
  </div>
</div>
<script>
async function sendMsg(){
  const inp=document.getElementById('inp'), log=document.getElementById('log');
  const text=inp.value.trim(); if(!text) return;
  log.innerHTML += '<div class="msg u"></div>';
  log.lastChild.textContent = text;
  inp.value='';
  const r = await fetch('/test-reply',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:text})});
  const d = await r.json();
  log.innerHTML += '<div class="msg b"></div>';
  log.lastChild.textContent = d.reply || JSON.stringify(d);
  log.scrollTop = log.scrollHeight;
}
document.getElementById('inp').addEventListener('keydown',e=>{if(e.key==='Enter')sendMsg()});
</script>
</body>
</html>""".encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return

        if parsed.path == "/poster.png":
            if os.path.exists(POSTER_PATH):
                with open(POSTER_PATH, "rb") as f:
                    raw = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "image/png")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return
            self._send_json(404, {"error": "Poster not found"})
            return

        if parsed.path == "/logs":
            lines = []
            if os.path.exists(LOG_FILE):
                with open(LOG_FILE, "r", encoding="utf-8") as f:
                    lines = f.read().splitlines()[-15:]
            self._send_json(200, {"ok": True, "count": len(lines), "logs": lines})
            return

        if parsed.path == "/health":
            self._send_json(
                200,
                {
                    "ok": True,
                    "service": "umesh-whatsapp-ai-agent",
                    "whatsapp_configured": bool(WHATSAPP_TOKEN and PHONE_NUMBER_ID),
                    "gemini_configured": bool(GEMINI_API_KEY),
                },
            )
            return

        if parsed.path == "/webhook":
            qs = parse_qs(parsed.query)
            mode = qs.get("hub.mode", [""])[0]
            token = qs.get("hub.verify_token", [""])[0]
            challenge = qs.get("hub.challenge", [""])[0]
            if mode == "subscribe" and token == VERIFY_TOKEN:
                raw = challenge.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return
            self._send_json(403, {"error": "Verification failed"})
            return

        self._send_json(404, {"error": "Not found"})

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        try:
            body = self._read_json()
        except Exception as exc:
            self._send_json(400, {"error": f"Invalid JSON: {exc}"})
            return

        if parsed.path == "/test-reply":
            msg = str(body.get("message", "")).strip()
            sender = str(body.get("sender", "test_user"))
            if not msg:
                self._send_json(400, {"error": "Missing 'message'"})
                return
            reply = generate_ai_reply(msg, sender=sender)
            log_event({"type": "local_test", "sender": sender, "in": msg, "out": reply})
            self._send_json(200, {"ok": True, "reply": reply})
            return

        if parsed.path == "/webhook":
            log_event({"type": "webhook_hit", "keys": list(body.keys())})
            handled = []
            for entry in body.get("entry", []):
                for change in entry.get("changes", []):
                    value = change.get("value", {})
                    for msg in value.get("messages", []):
                        if msg.get("type") != "text":
                            continue
                        sender = msg.get("from", "")
                        text = msg.get("text", {}).get("body", "").strip()
                        if not sender or not text:
                            continue
                        reply = generate_ai_reply(text, sender=sender)
                        sent, info = send_whatsapp_message(sender, reply)
                        poster_sent = False
                        if os.path.exists(POSTER_PATH) and any(
                            w in text.lower() for w in ("hi", "hello", "hey", "namaste", "radhe", "poster", "menu", "service", "1", "2", "3", "4")
                        ):
                            poster_sent, _ = send_whatsapp_image(
                                sender,
                                f"{BASE_URL}/poster.png",
                                "Umesh AI Automation — +91 9296462396",
                            )
                        if any(w in text.lower() for w in CALL_KEYWORDS):
                            log_event({"type": "callback_request", "sender": sender, "in": text})
                            if ADMIN_WHATSAPP:
                                send_whatsapp_message(
                                    ADMIN_WHATSAPP,
                                    f"📞 *नई कॉल-बैक रिक्वेस्ट!*\nग्राहक: +{sender}\nमैसेज: {text}",
                                )
                        elif any(w in text.lower() for w in HOT_LEAD_KEYWORDS):
                            log_event({"type": "hot_lead", "sender": sender, "in": text})
                            if ADMIN_WHATSAPP:
                                send_whatsapp_message(
                                    ADMIN_WHATSAPP,
                                    f"🔥 *नया गरम ग्राहक (Sales Lead)!*\nनंबर: +{sender}\nमैसेज: {text}",
                                )
                        log_event(
                            {
                                "type": "whatsapp_msg",
                                "sender": sender,
                                "in": text,
                                "out": reply,
                                "sent": sent,
                                "poster_sent": poster_sent,
                                "info": info,
                            }
                        )
                        handled.append({"sender": sender, "sent": sent, "poster_sent": poster_sent})
            self._send_json(200, {"ok": True, "handled": handled})
            return

        self._send_json(404, {"error": "Not found"})

    def log_message(self, fmt: str, *args) -> None:
        print(f"[whatsapp-ai] {self.address_string()} - {fmt % args}")


def subscribe_waba() -> None:
    """Subscribe this Meta App to the WABA so incoming messages trigger /webhook."""
    if not WHATSAPP_TOKEN or not WABA_ID:
        return
    url = f"https://graph.facebook.com/v21.0/{WABA_ID}/subscribed_apps"
    req = urllib.request.Request(
        url,
        data=b"{}",
        headers={
            "Authorization": f"Bearer {WHATSAPP_TOKEN}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            log_event({"type": "waba_subscribe", "ok": True, "resp": resp.read().decode("utf-8")})
    except Exception as exc:
        log_event({"type": "waba_subscribe", "ok": False, "error": str(exc)})


if __name__ == "__main__":
    subscribe_waba()
    server = ThreadingHTTPServer(("0.0.0.0", PORT), WhatsAppHandler)
    print(f"WhatsApp AI Auto-Reply server running on http://0.0.0.0:{PORT}")
    server.serve_forever()
