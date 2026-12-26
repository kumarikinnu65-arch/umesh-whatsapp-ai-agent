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
UPI_QR_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "upi_qr.png")
ADMIN_WHATSAPP = os.environ.get("ADMIN_WHATSAPP", "919296462396")
CALL_KEYWORDS = ("call", "callback", "phone", "baat", "number", "contact", "कॉल", "बात", "नंबर")
PAYMENT_KEYWORDS = (
    "upi", "qr", "pay", "payment", "scanner", "scan", "account", "gpay", "phonepe", "paytm",
    "पेमेंट", "क्यूआर", "कहाँ भेजें", "कहां भेजें", "कहां करना", "कहाँ करना", "स्कैनर", "पैसा कहाँ", "पैसा कहां",
    "order", "book", "buy", "ऑर्डर", "बुक",
)

SYSTEM_PROMPT = (
    "You are Umesh AI Automation's high-converting Hindi/Hinglish AI Sales Closer on WhatsApp. "
    "Reply politely in simple Hindi or Hinglish (2-4 crisp lines), highlight our limited-time offer: "
    "10 जनवरी तक 95% छूट (95% OFF): "
    "YouTube & Reels Auto-Pilot (₹1,499), Full Instagram & YouTube Channel Handling (₹1,999), 24/7 WhatsApp AI Bot (₹999), Viral 3D Thumbnails (₹499), Custom AI Agents (₹1,999). "
    "Do NOT share the personal phone number on first greeting or general inquiry; "
    "share +91 9296462396 ONLY when the customer explicitly asks to buy/order/call."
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
    if any(w in q for w in ("order", "buy", "book", "chahiye", "lagwana", "banwana", "interested", "upi", "pay", "payment", "qr", "scanner", "gpay", "phonepe", "paytm", "पेमेंट", "क्यूआर", "स्कैनर")):
        return (
            "बहुत बढ़िया! 🎉 आपका ऑर्डर बुक करने के लिए:\n"
            f"💳 *पेमेंट (50% Advance) नीचे भेजे गए UPI QR कोड पर स्कैन करके करें* (या यहाँ देखें: {BASE_URL}/upi_qr.png )\n"
            "📞 सीधे कॉल या स्क्रीनशॉट भेजने के लिए WhatsApp करें: *+91 9296462396*\n\n"
            "कृपया बताएं आपको कौन सी सर्विस चाहिए:\n"
            "• YouTube & Reels Auto-Pilot (₹1,499)\n"
            "• Full Instagram & YouTube Handling (₹1,999)\n"
            "• 24/7 WhatsApp AI Chatbot (₹999)\n"
            "• Reel Editing & 3D Thumbnails (₹499 से)\n"
            "• Custom Business AI Agents (₹1,999)\n\n"
            "💡 *नोट:* पेमेंट का स्क्रीनशॉट भेजते ही काम तुरंत शुरू हो जाएगा! 🙏"
        )
    if any(w in q for w in ("price", "rate", "cost", "fee", "charge", "kitna", "paisa", "budget", "discount", "offer")):
        return (
            "🔥 *10 जनवरी तक स्पेशल 95% छूट (95% OFF):*\n"
            "• *24/7 WhatsApp AI Bot:* ₹999 (1 दिन में सेटअप)\n"
            "• *Viral 3D Thumbnail / Reel Edit:* ₹499 से शुरू\n"
            "• *YouTube & Reels Auto-Pilot:* ₹1,499\n"
            "• *Full Instagram & YouTube Handling:* ₹1,999\n"
            "• *Custom Business AI Agent:* ₹1,999\n\n"
            "ऑर्डर बुक करने के लिए *Order* लिखें, या सीधे बात करने के लिए *Call* लिखें।"
        )
    if any(w in q for w in ("youtube", "reel", "insta", "video", "handle", "handling", "manage", "1")):
        return (
            "हम आपका पूरा *Instagram और YouTube चैनल खुद संभालते हैं (Full Handling)* — रोज़ 3D/AI वीडियो बनाना, एडिटिंग, थंबनेल और सही टाइम पर अपलोड सब ऑटोमैटिक!\n"
            "लेने के लिए *Order* लिखें या बात करने के लिए *Call* लिखें।"
        )
    if any(w in q for w in ("whatsapp", "bot", "chat", "auto", "2")):
        return (
            "24/7 WhatsApp AI चैटबॉट आपके ग्राहकों के हर सवाल का तुरंत जवाब देता है और लीड्स सेव करता है (चाहे आपका फोन बंद ही क्यों न हो)।\n"
            "लगवाने के लिए *Order* लिखें या बात करने के लिए *Call* लिखें।"
        )
    if any(w in q for w in ("agent", "custom", "business", "3")):
        return (
            "Custom Business AI Agent आपकी कंपनी के हिसाब से काम, डेटा एंट्री, अपॉइंटमेंट और कस्टमर सपोर्ट खुद संभालता है।\n"
            "ऑर्डर करने के लिए *Order* लिखें या *Call* लिखें।"
        )
    if any(w in q for w in ("edit", "thumb", "4")):
        return (
            "Reel Editing & 3D Thumbnails में हम हाई-CTR थंबनेल और वायरल रील्स/वीडियो एडिटिंग करते हैं।\n"
            "ऑर्डर करने के लिए *Order* लिखें या *Call* लिखें।"
        )
    if any(w in q for w in CALL_KEYWORDS):
        return (
            "📞 *सीधे कॉल पर बात करने के लिए:*\n"
            "👉 *+91 9296462396* पर अभी कॉल करें!\n\n"
            "कृपया बताएं आपको कौन सी सर्विस चाहिए (*1, 2, 3, 4*)?\n"
            "💡 *नोट:* काम शुरू करने के लिए *50% पहले पेमेंट* (Advance) रहेगा। 🙏"
        )
    return (
        "राधे-राधे! *Umesh AI Automation* में आपका स्वागत है।\n"
        "🔥 *स्पेशल ऑफर: 10 जनवरी तक 95% तक छूट!*\n\n"
        "हम ये सर्विसेज़ देते हैं:\n"
        "1️⃣ Full Instagram & YouTube Channel Handling / Auto-Pilot (₹1,499–₹1,999)\n"
        "2️⃣ 24/7 WhatsApp AI Chatbot (₹999)\n"
        "3️⃣ Reel Editing & 3D Thumbnails (₹499 से)\n"
        "4️⃣ Custom Business AI Agents (₹1,999)\n\n"
        "जानकारी के लिए *1, 2, 3, 4* लिखें।\n"
        "अगर आप इंटरेस्टेड हैं तो *Call* लिखें! (10 जनवरी तक ऑफर लागू)"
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


def generate_client_pitch(client_name: str, deal_info: str, notes: str = "") -> list[str]:
    """Generate 3 crisp sales pitch bullets using Gemini API or smart fallback."""
    if GEMINI_API_KEY:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
        )
        prompt = (
            f"Write exactly 3 short crisp Hindi/Hinglish sales pitch bullet points (max 10 words each) "
            f"for client '{client_name}' (Deal: {deal_info}, Notes: {notes}). "
            f"Highlight Umesh AI Automation 95% OFF till 10 Jan (WhatsApp Bot Rs.999, Reels Auto-Pilot Rs.1499). "
            f"Return only 3 lines, no numbering or markdown."
        )
        payload = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.5, "maxOutputTokens": 180},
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
            txt = "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"]).strip()
            lines = [ln.lstrip("-•*0123456789. ").strip() for ln in txt.splitlines() if ln.strip()]
            if lines:
                return lines[:3]
        except Exception as exc:
            log_event({"type": "briefing_gemini_error", "error": str(exc)})
    return [
        f"{client_name}: 10 जनवरी तक 95% OFF पर AI सेटअप",
        f"24/7 WhatsApp Bot (₹999) + Reels Auto-Pilot (₹1,499)",
        "1 दिन में लाइव डेमो और 50% एडवांस बुकिंग",
    ]


def _load_briefing_tasks() -> list[dict]:
    tasks: list[dict] = []
    if os.path.exists(LOG_FILE):
        with open(LOG_FILE, "r", encoding="utf-8") as f:
            for raw in f.read().splitlines()[-40:]:
                try:
                    ev = json.loads(raw)
                except Exception:
                    continue
                if ev.get("type") in ("callback_request", "hot_lead", "web_call_lead"):
                    name = ev.get("name") or f"+{ev.get('sender', 'Client')}"
                    note = ev.get("in") or ev.get("phone") or "AI Automation enquiry"
                    tasks.append({"name": str(name)[:32], "time": "Today", "deal": "AI Automation", "notes": str(note)[:80]})
    if not tasks:
        tasks = [
            {"name": "Mehta Exports", "time": "11:00 AM", "deal": "WhatsApp AI Bot • ₹999", "notes": "95% OFF inquiry, demo requested"},
            {"name": "Sharma Dental", "time": "01:30 PM", "deal": "Reels Auto-Pilot • ₹1,499", "notes": "Monthly clinic reels & leads"},
            {"name": "BrightPath Realty", "time": "03:00 PM", "deal": "Full AI Handling • ₹1,999", "notes": "New project launch automation"},
            {"name": "Kapoor Law", "time": "05:30 PM", "deal": "Custom AI Agent • ₹1,999", "notes": "Client follow-up & call brief"},
        ]
    return tasks[-6:]


def _render_briefing_html() -> str:
    tasks_json = json.dumps(_load_briefing_tasks(), ensure_ascii=False)
    today_str = datetime.now(timezone.utc).strftime("%a %d %b").upper()
    return f"""<!doctype html>
<html lang="hi">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Jarvis Morning Briefing & Task Runner</title>
<style>
  body{{margin:0;font-family:system-ui,-apple-system,sans-serif;background:#f4f6fb;color:#0f172a;padding:16px}}
  .wrap{{max-width:720px;margin:0 auto}}
  .call-card{{background:#0f172a;color:#fff;border-radius:24px;padding:20px;text-align:center;box-shadow:0 14px 36px rgba(15,23,42,.2);margin-bottom:16px}}
  .pill{{display:inline-block;background:#ea580c;color:#fff;font-size:12px;font-weight:700;padding:4px 12px;border-radius:999px;margin-bottom:8px}}
  .wave{{display:flex;justify-content:center;align-items:center;gap:4px;height:34px;margin:10px 0}}
  .bar{{width:5px;height:10px;background:#22c55e;border-radius:4px;transition:height .15s}}
  .speaking .bar{{animation:pulse .7s infinite alternate}}
  .bar:nth-child(2){{animation-delay:.1s}}.bar:nth-child(3){{animation-delay:.2s}}.bar:nth-child(4){{animation-delay:.3s}}.bar:nth-child(5){{animation-delay:.15s}}
  @keyframes pulse{{from{{height:8px}}to{{height:32px}}}}
  .btns{{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;margin-top:12px}}
  button,a.btn{{border:0;border-radius:12px;padding:10px 16px;font-weight:700;cursor:pointer;text-decoration:none;font-size:14px}}
  .b-green{{background:#22c55e;color:#052e16}}.b-blue{{background:#2563eb;color:#fff}}.b-wa{{background:#16a34a;color:#fff}}
  .runner{{background:#fff;border-radius:20px;padding:18px;box-shadow:0 6px 20px rgba(15,23,42,.06);margin-bottom:16px}}
  .hdr{{display:flex;justify-content:space-between;align-items:center;background:#111827;color:#fff;padding:12px 16px;border-radius:14px;margin-bottom:12px}}
  .task{{display:flex;justify-content:space-between;align-items:center;padding:12px;border:1px solid #e2e8f0;border-radius:14px;margin-bottom:8px}}
  .badge{{background:#dcfce7;color:#166534;font-size:12px;font-weight:700;padding:4px 10px;border-radius:999px}}
  .grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px}}
  .pitch{{background:#fff;border:1px solid #e2e8f0;border-radius:16px;padding:14px;box-shadow:0 4px 12px rgba(15,23,42,.04)}}
  .pitch h4{{margin:0 0 8px;font-size:15px;color:#1e293b}}
  .pitch ul{{margin:0;padding-left:18px;font-size:13px;color:#475569;line-height:1.5}}
  .add-row{{display:flex;gap:8px;flex-wrap:wrap;margin-top:12px}}
  .add-row input{{flex:1;min-width:120px;padding:9px 12px;border:1px solid #cbd5e1;border-radius:10px;font-size:13px}}
</style>
</head>
<body>
<div class="wrap">
  <div class="call-card" id="callCard">
    <div class="pill">FREE AI TASK RUNNER • {today_str}</div>
    <h2 style="margin:4px 0">Jarvis Morning Briefing</h2>
    <div id="statusText" style="font-size:13px;color:#94a3b8">Ready — बिना किसी कॉल चार्ज के पूरा दिन का ब्रीफ सुनें</div>
    <div class="wave"><div class="bar"></div><div class="bar"></div><div class="bar"></div><div class="bar"></div><div class="bar"></div></div>
    <div class="btns">
      <button class="b-blue" onclick="runPitches()">⚡ AI Pitches बनाएँ</button>
      <button class="b-green" onclick="speakBriefing()">🔊 सुनें (AI Briefing Call)</button>
      <a class="btn b-wa" id="waShare" href="#" target="_blank">📲 WhatsApp पर भेजें</a>
    </div>
  </div>
  <div class="runner">
    <div class="hdr"><span><b>Task Runner</b> • Today's Clients</span><span id="cntBadge">0 meetings</span></div>
    <div id="taskList"></div>
    <div class="add-row">
      <input id="cName" placeholder="Client Name (जैसे: Verma Jewellers)"/>
      <input id="cDeal" placeholder="Deal / Service (जैसे: WhatsApp Bot ₹999)"/>
      <button class="b-blue" onclick="addTask()">+ Add</button>
    </div>
  </div>
  <div class="grid" id="pitchGrid"></div>
</div>
<script>
let tasks = {tasks_json};
let pitches = [];
function renderTasks(){{
  document.getElementById('cntBadge').textContent = tasks.length + ' meetings';
  document.getElementById('taskList').innerHTML = tasks.map((t,i)=>`
    <div class="task">
      <div><b>${{t.name}}</b><div style="font-size:12px;color:#64748b">${{t.time}} • ${{t.deal}}</div></div>
      <span class="badge">${{pitches[i] ? 'Pitch ready ✓' : 'Queued'}}</span>
    </div>`).join('');
}}
function renderPitches(){{
  document.getElementById('pitchGrid').innerHTML = pitches.map(p=>`
    <div class="pitch">
      <h4>📄 Pitch • ${{p.name}}</h4>
      <ul>${{p.bullets.map(b=>`<li>${{b}}</li>`).join('')}}</ul>
    </div>`).join('');
  const waText = encodeURIComponent("☀️ *Jarvis Morning Briefing*\\n\\n" + pitches.map((p,i)=>`${{i+1}}. *${{p.name}}*: ${{p.bullets.join(' | ')}}`).join("\\n"));
  document.getElementById('waShare').href = "https://wa.me/919296462396?text=" + waText;
}}
async function runPitches(){{
  document.getElementById('statusText').textContent = 'AI Pitch Writer चल रहा है...';
  const res = await fetch('/api/briefing',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{tasks}})}});
  const data = await res.json();
  pitches = data.pitches || [];
  renderTasks(); renderPitches();
  document.getElementById('statusText').textContent = pitches.length + ' Pitches Ready ✓';
}}
function speakBriefing(){{
  if(!('speechSynthesis' in window)) return;
  window.speechSynthesis.cancel();
  const lines = pitches.length ? pitches.map((p,i)=>`नंबर ${{i+1}}, ${{p.name}}: ${{p.bullets.join('. ')}}`).join('. ') : tasks.map(t=>`${{t.name}}, ${{t.deal}}`).join('. ');
  const u = new SpeechSynthesisUtterance("सुप्रभात उमेश! आज आपके " + tasks.length + " क्लाइंट्स तैयार हैं। " + lines);
  u.lang = 'hi-IN'; u.rate = 1.0;
  const card = document.getElementById('callCard');
  u.onstart = ()=>{{ card.classList.add('speaking'); document.getElementById('statusText').textContent = 'Connected • AI Briefing सुना रही हूँ...'; }};
  u.onend = ()=>{{ card.classList.remove('speaking'); document.getElementById('statusText').textContent = 'Briefing Complete ✓'; }};
  window.speechSynthesis.speak(u);
}}
function addTask(){{
  const n = document.getElementById('cName').value.trim();
  const d = document.getElementById('cDeal').value.trim() || 'AI Automation';
  if(!n) return;
  tasks.push({{name:n, time:'Today', deal:d, notes:'Added from Task Runner'}});
  document.getElementById('cName').value=''; document.getElementById('cDeal').value='';
  runPitches();
}}
renderTasks(); runPitches();
</script>
</body>
</html>"""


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


def _normalize_indian_phone(raw: str) -> str:
    """Normalize public business phone string into 12-digit 91XXXXXXXXXX if valid Indian mobile."""
    import re
    first = re.split(r"[,;/|]", raw or "")[0]
    digits = re.sub(r"\D", "", first)
    if len(digits) == 10 and digits[0] in "6789":
        return "91" + digits
    if len(digits) == 11 and digits.startswith("0") and digits[1] in "6789":
        return "91" + digits[1:]
    if len(digits) == 12 and digits.startswith("91") and digits[2] in "6789":
        return digits
    return ""


def find_local_business_leads(city: str, category: str = "clinic") -> list[dict]:
    """Query public OpenStreetMap Nominatim + Overpass mirrors for local businesses with phone numbers."""
    from urllib.parse import quote

    clean_city = (city or "Patna").strip()[:60]
    headers = {"User-Agent": "UmeshAIAutomationLeadFinder/1.0"}
    elements: list[dict] = []

    nom_url = f"https://nominatim.openstreetmap.org/search?q={quote(clean_city + ', India')}&format=json&limit=1"
    nom_req = urllib.request.Request(nom_url, headers=headers)
    with urllib.request.urlopen(nom_req, timeout=15) as resp:
        places = json.loads(resp.read().decode("utf-8"))

    if places:
        lat, lon = float(places[0]["lat"]), float(places[0]["lon"])
        cat_filters = {
            "coaching": '["amenity"~"school|college|university|training|tuition"]',
            "clinic": '["amenity"~"clinic|hospital|doctors|dentist|pharmacy"]',
            "food": '["amenity"~"restaurant|cafe|fast_food|bakery"]',
            "salon": '["shop"~"beauty|hairdresser|cosmetics|boutique|jewelry"]',
            "gym": '["leisure"~"fitness_centre|sports_centre"]',
            "all": '["name"]',
        }
        flt = cat_filters.get(category, cat_filters["all"])
        overpass_q = (
            f"[out:json][timeout:15];("
            f'node{flt}["phone"](around:10000,{lat},{lon});'
            f'node{flt}["contact:phone"](around:10000,{lat},{lon});'
            f'way{flt}["phone"](around:10000,{lat},{lon});'
            f");out center 40;"
        )
        for endpoint in (
            "https://overpass.kumi.systems/api/interpreter",
            "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
            "https://overpass-api.de/api/interpreter",
        ):
            try:
                ov_req = urllib.request.Request(
                    endpoint,
                    data=("data=" + quote(overpass_q)).encode("utf-8"),
                    headers={**headers, "Content-Type": "application/x-www-form-urlencoded"},
                    method="POST",
                )
                with urllib.request.urlopen(ov_req, timeout=15) as resp:
                    elements = json.loads(resp.read().decode("utf-8")).get("elements", [])
                if elements:
                    break
            except Exception:
                continue

    if not elements:
        cat_words = {
            "coaching": "coaching",
            "clinic": "hospital",
            "food": "restaurant",
            "salon": "salon",
            "gym": "gym",
            "all": "shop",
        }
        kw = cat_words.get(category, "business")
        fb_url = f"https://nominatim.openstreetmap.org/search?q={quote(kw + ' ' + clean_city + ' India')}&format=json&extratags=1&limit=40"
        fb_req = urllib.request.Request(fb_url, headers=headers)
        with urllib.request.urlopen(fb_req, timeout=15) as resp:
            for item in json.loads(resp.read().decode("utf-8")):
                ext = item.get("extratags") or {}
                if item.get("name"):
                    elements.append({"tags": {"name": item["name"], **ext, "amenity": item.get("type", kw)}})

    leads: list[dict] = []
    seen_phones: set[str] = set()
    for el in elements:
        tags = el.get("tags", {})
        name = str(tags.get("name", "")).strip()
        phone_raw = str(tags.get("phone") or tags.get("contact:phone") or tags.get("mobile") or "").strip()
        wa_num = _normalize_indian_phone(phone_raw)
        if not name or not wa_num or wa_num in seen_phones:
            continue
        seen_phones.add(wa_num)
        kind = tags.get("amenity") or tags.get("shop") or tags.get("leisure") or "business"
        addr = ", ".join(x for x in (tags.get("addr:street", ""), tags.get("addr:suburb", ""), clean_city) if x)
        leads.append({"name": name, "phone": wa_num, "raw_phone": phone_raw, "kind": kind, "address": addr})
        if len(leads) >= 25:
            break
    return leads


class WhatsAppHandler(BaseHTTPRequestHandler):
    """HTTP handler for Meta WhatsApp webhook and local testing."""

    def _send_json(self, status: int, body: dict) -> None:
        raw = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _send_html(self, status: int, html: str) -> None:
        raw = html.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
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
  <p>कोई भी कस्टमर मैसेज लिखकर टेस्ट करें (Port 8790) · <a href="/clients" style="color:#25d366;font-weight:700">🔍 नए क्लाइंट खोजें (/clients)</a> · <a href="/call" style="color:#fbbf24;font-weight:700">📞 लाइव AI कॉल (/call)</a></p>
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

        if parsed.path in ("/poster.png", "/upi_qr.png"):
            target_path = POSTER_PATH if parsed.path == "/poster.png" else UPI_QR_PATH
            if os.path.exists(target_path):
                with open(target_path, "rb") as f:
                    raw = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "image/png")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
                return
            self._send_json(404, {"error": "Image not found"})
            return

        if parsed.path == "/call":
            html = """<!doctype html>
<html lang="hi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1">
<title>Umesh AI Studio · Live Hindi Voice Call</title>
<style>
  body{margin:0;background:radial-gradient(circle at top,#11263c,#070e17);color:#f1f5f9;font-family:system-ui,-apple-system,sans-serif;padding:14px}
  .phone{max-width:460px;margin:0 auto;background:#0f172a;border:1px solid #1e3a5f;border-radius:24px;padding:18px 14px;box-shadow:0 16px 48px rgba(0,0,0,.5)}
  .hdr{text-align:center}
  .badge{display:inline-block;background:#052e16;color:#4ade80;border:1px solid #166534;border-radius:999px;font-size:11.5px;padding:3px 10px;font-weight:700}
  .name{font-size:21px;font-weight:800;margin:8px 0 2px}
  .sub{font-size:12.5px;color:#94a3b8}
  .orb-wrap{display:flex;justify-content:center;margin:16px 0 10px}
  .orb{width:92px;height:92px;border-radius:50%;background:radial-gradient(circle,#22d3ee,#0284c7);display:flex;align-items:center;justify-content:center;font-size:36px;box-shadow:0 0 28px rgba(34,211,238,.45);transition:.25s}
  .orb.live{background:radial-gradient(circle,#4ade80,#16a34a);box-shadow:0 0 36px rgba(74,222,128,.75);transform:scale(1.06)}
  .timer{text-align:center;font-size:13px;color:#fbbf24;font-weight:700;min-height:18px}
  .ctrls{display:flex;gap:8px;justify-content:center;margin:12px 0}
  button,.btn{border:0;border-radius:999px;padding:11px 18px;font-size:14px;font-weight:800;cursor:pointer;text-decoration:none;display:inline-flex;align-items:center;gap:6px}
  .start{background:#22c55e;color:#052e16}
  .end{background:#ef4444;color:#fff;display:none}
  .wa{background:#1e293b;color:#4ade80;border:1px solid #22c55e;font-size:12.5px;padding:9px 14px}
  .chips{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}
  .chip{background:#1e293b;color:#e2e8f0;border:1px solid #334155;border-radius:999px;padding:6px 10px;font-size:12px;cursor:pointer}
  .chat{background:#09101f;border:1px solid #1e293b;border-radius:14px;padding:10px;height:180px;overflow-y:auto;display:flex;flex-direction:column;gap:8px;font-size:13px;margin-top:8px}
  .m{padding:8px 11px;border-radius:11px;line-height:1.45;max-width:88%}
  .m.ai{background:#172554;align-self:flex-start}
  .m.usr{background:#065f46;align-self:flex-end}
  .row{display:flex;gap:6px;margin-top:8px}
  input{flex:1;background:#09101f;border:1px solid #334155;color:#fff;border-radius:10px;padding:9px 10px;font-size:13px}
  .box{margin-top:12px;padding-top:10px;border-top:1px solid #1e293b}
</style>
</head>
<body>
<div class="phone">
  <div class="hdr">
    <span class="badge">🟢 24/7 फ्री हिंदी वॉइस एजेंट · ₹0 कॉल</span>
    <div class="name">Umesh AI Studio</div>
    <div class="sub">10 जनवरी तक 95% OFF • WhatsApp Bot, 3D Reels & YT/IG हैंडलिंग</div>
  </div>
  <div class="orb-wrap"><div id="orb" class="orb">🤖</div></div>
  <div id="timer" class="timer">बात करने के लिए हरा बटन दबाएँ 👇</div>
  <div class="ctrls">
    <button id="btnStart" class="start" onclick="startCall()">📞 AI से बात करें</button>
    <button id="btnEnd" class="end" onclick="endCall()">📵 कॉल काटें</button>
    <a class="btn wa" href="https://wa.me/917296011677?text=Hi" target="_blank">💬 WhatsApp</a>
  </div>
  <div class="chips">
    <button class="chip" onclick="askVoice('रेट और 10 जनवरी ऑफर बताओ')">💰 रेट व 95% ऑफर</button>
    <button class="chip" onclick="askVoice('Instagram और YouTube हैंडलिंग कैसे होती है?')">🎬 IG/YT हैंडलिंग</button>
    <button class="chip" onclick="askVoice('WhatsApp Bot ₹999 कैसे काम करता है?')">🤖 WhatsApp Bot</button>
    <button class="chip" onclick="askVoice('मुझे ऑर्डर बुक करना है')">✅ ऑर्डर बुक</button>
  </div>
  <div id="chat" class="chat">
    <div class="m ai">नमस्ते! मैं Umesh AI Studio का लाइव हिंदी वॉइस एजेंट हूँ। 📞 दबाकर बोलें या नीचे लिखें!</div>
  </div>
  <div class="row">
    <input id="txt" placeholder="बोलें या यहाँ सवाल लिखें...">
    <button style="background:#22d3ee;color:#082f49;border-radius:10px;padding:9px 14px" onclick="sendTyped()">पूछें</button>
  </div>
  <div class="box">
    <div class="sub" style="margin-bottom:6px">📞 <b>सीधे कॉलबैक / ऑर्डर बुक करवाएँ (तुरंत अलर्ट जाएगा):</b></div>
    <div class="row" style="margin-top:6px">
      <input id="cname" placeholder="आपका नाम">
      <input id="cphone" placeholder="मोबाइल नंबर">
      <button style="background:#fbbf24;color:#1c1917;border-radius:10px;padding:9px 12px" onclick="bookCallback()">बुक करें</button>
    </div>
    <div id="cbMsg" class="sub" style="color:#4ade80;margin-top:5px"></div>
    <div style="margin-top:10px;text-align:center;background:#09101f;border:1px solid #1e293b;border-radius:12px;padding:10px">
      <div class="sub" style="color:#fbbf24;font-weight:700;margin-bottom:6px">💳 पेमेंट करने के लिए UPI QR कोड स्कैन करें (50% Advance)</div>
      <img src="/upi_qr.png" alt="Umesh UPI QR" style="width:170px;height:170px;border-radius:10px;background:#fff;padding:6px">
    </div>
  </div>
</div>
<script>
let active = false, sec = 0, tmr = null, rec = null;
const orb = document.getElementById('orb'), timer = document.getElementById('timer'), chat = document.getElementById('chat');

function addLine(txt, cls){
  const d = document.createElement('div'); d.className = 'm ' + cls; d.textContent = txt;
  chat.appendChild(d); chat.scrollTop = chat.scrollHeight;
}
function fmt(s){ return String(Math.floor(s/60)).padStart(2,'0') + ':' + String(s%60).padStart(2,'0'); }

function speakHindi(text, onDone){
  if(!('speechSynthesis' in window)){ if(onDone) onDone(); return; }
  window.speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text);
  u.lang = 'hi-IN'; u.rate = 1.02; u.pitch = 1.05;
  const voices = window.speechSynthesis.getVoices();
  const hi = voices.find(v => (v.lang || '').toLowerCase().startsWith('hi'));
  if(hi) u.voice = hi;
  u.onend = () => { if(onDone) onDone(); };
  u.onerror = () => { if(onDone) onDone(); };
  window.speechSynthesis.speak(u);
}

function listenOnce(){
  if(!active) return;
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if(!SR){ timer.textContent = '🟢 लाइव चैट मोड (माइक उपलब्ध नहीं, नीचे टाइप या टैप करें)'; return; }
  try{ if(rec) rec.abort(); }catch(e){}
  rec = new SR();
  rec.lang = 'hi-IN'; rec.interimResults = false; rec.maxAlternatives = 1;
  timer.textContent = '🟢 ' + fmt(sec) + ' · सुन रहा हूँ... बोलिए';
  rec.onresult = (e) => {
    const heard = e.results[0][0].transcript;
    askVoice(heard);
  };
  rec.onerror = () => { if(active) timer.textContent = '🟢 ' + fmt(sec) + ' · बोलें या बटन दबाएँ'; };
  rec.onend = () => {};
  try{ rec.start(); }catch(e){}
}

async function askVoice(msg){
  addLine(msg, 'usr');
  timer.textContent = '⏳ जवाब तैयार हो रहा है...';
  try{
    const r = await fetch('/voice-reply', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({message:msg})});
    const d = await r.json();
    const ans = d.spoken || d.reply || 'कृपया दोबारा बोलें।';
    addLine(d.reply || ans, 'ai');
    speakHindi(ans, () => { if(active) setTimeout(listenOnce, 300); });
    if(!('speechSynthesis' in window) && active) setTimeout(listenOnce, 600);
  }catch(e){ addLine('कनेक्शन त्रुटि, दोबारा कोशिश करें।', 'ai'); }
}

function startCall(){
  active = true; sec = 0;
  orb.classList.add('live');
  document.getElementById('btnStart').style.display = 'none';
  document.getElementById('btnEnd').style.display = 'inline-flex';
  clearInterval(tmr);
  tmr = setInterval(() => { sec++; if(active && timer.textContent.includes(':')){} }, 1000);
  const greet = 'नमस्ते! Umesh AI Studio में आपका स्वागत है। दस जनवरी तक पचानवे परसेंट छूट चल रही है। बताइए आपको WhatsApp बॉट, 3D रील्स या चैनल हैंडलिंग में क्या बनवाना है?';
  addLine(greet, 'ai');
  timer.textContent = '🟢 00:00 · बोल रहा हूँ...';
  speakHindi(greet, () => { if(active) listenOnce(); });
}

function endCall(){
  active = false; clearInterval(tmr);
  orb.classList.remove('live');
  document.getElementById('btnStart').style.display = 'inline-flex';
  document.getElementById('btnEnd').style.display = 'none';
  timer.textContent = 'कॉल समाप्त हुई (' + fmt(sec) + ')';
  if('speechSynthesis' in window) window.speechSynthesis.cancel();
  try{ if(rec) rec.abort(); }catch(e){}
}

function sendTyped(){
  const inp = document.getElementById('txt'); const v = inp.value.trim(); if(!v) return;
  inp.value = ''; askVoice(v);
}
document.getElementById('txt').addEventListener('keydown', e => { if(e.key==='Enter') sendTyped(); });

async function bookCallback(){
  const name = document.getElementById('cname').value.trim(), phone = document.getElementById('cphone').value.trim();
  const out = document.getElementById('cbMsg');
  if(!phone){ out.textContent = 'कृपया अपना मोबाइल नंबर डालें।'; return; }
  const r = await fetch('/api/call-lead', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({name, phone})});
  const d = await r.json();
  out.textContent = d.ok ? '✅ धन्यवाद! आपकी रिक्वेस्ट उमेश जी को भेज दी गई है, जल्द कॉल आएगा!' : ('त्रुटि: ' + (d.error||''));
}
</script>
</body>
</html>""".encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return

        if parsed.path == "/clients":
            html = """<!doctype html>
<html lang="hi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Umesh AI · 1-टैप क्लाइंट फाइंडर</title>
<style>
  body{font-family:system-ui,sans-serif;background:#0b141a;color:#e9edef;margin:0;padding:14px}
  .wrap{max-width:560px;margin:0 auto;display:flex;flex-direction:column;gap:10px}
  .card{background:#111b21;border-radius:14px;padding:14px;border:1px solid #222e35}
  h2{margin:0 0 6px;color:#25d366;font-size:18px}
  p{margin:0 0 10px;color:#8696a0;font-size:13px;line-height:1.45}
  .row{display:flex;gap:8px;flex-wrap:wrap}
  input,select{flex:1;min-width:120px;padding:10px;border-radius:9px;border:1px solid #2a3942;background:#202c33;color:#fff;font-size:14px}
  button,.btn{padding:10px 14px;border-radius:9px;border:none;background:#25d366;color:#000;font-weight:700;cursor:pointer;text-decoration:none;display:inline-block;font-size:13.5px}
  .lead{background:#0b141a;border:1px solid #222e35;border-radius:10px;padding:10px 12px;margin-top:8px}
  .lead b{font-size:14.5px;color:#fff}
  .meta{font-size:12px;color:#8696a0;margin:4px 0 8px}
</style>
</head>
<body>
<div class="wrap">
  <div class="card">
    <h2>🔍 Umesh AI · क्लाइंट फाइंडर (Zero-Token)</h2>
    <p>शहर और बिज़नेस चुनें — पब्लिक डेटा से रियल दुकानों/क्लिनिक/कोचिंग के नंबर निकलेंगे और 1-टैप में WhatsApp ऑफर भेज सकेंगे।</p>
    <div class="row">
      <input id="city" value="Patna" placeholder="शहर (जैसे: Patna, Delhi, Lucknow)">
      <select id="cat">
        <option value="clinic">क्लिनिक / अस्पताल</option>
        <option value="coaching">कोचिंग / स्कूल</option>
        <option value="salon">सैलून / बुटीक / ज्वेलरी</option>
        <option value="food">रेस्टोरेंट / कैफे</option>
        <option value="gym">जिम / फिटनेस</option>
        <option value="all">सभी बिज़नेस</option>
      </select>
      <button onclick="findLeads()">क्लाइंट खोजें</button>
    </div>
    <div id="status" class="meta">खोजने के लिए बटन दबाएँ।</div>
    <div id="list"></div>
  </div>
</div>
<script>
async function findLeads(){
  const city=document.getElementById('city').value.trim()||'Patna';
  const cat=document.getElementById('cat').value;
  const st=document.getElementById('status'), list=document.getElementById('list');
  st.textContent='पब्लिक बिज़नेस डेटा से क्लाइंट खोजे जा रहे हैं...';
  list.innerHTML='';
  try{
    const r=await fetch('/api/find-leads?city='+encodeURIComponent(city)+'&cat='+encodeURIComponent(cat));
    const d=await r.json();
    if(!d.ok){ st.textContent='त्रुटि: '+(d.error||'असफल'); return; }
    st.textContent=d.leads.length+' रियल क्लाइंट मिले ('+city+'): नीचे Tap करके WhatsApp भेजें 👇';
    for(const l of d.leads){
      const msg='नमस्ते '+l.name+' जी! 🙏 मैं Umesh AI Automation से हूँ। हम आपके बिज़नेस का पूरा Instagram व YouTube चैनल हैंडलिंग (रोज़ 3D Reels, वीडियो व थंबनेल अपलोड) और 24/7 WhatsApp AI Bot (₹999 से शुरू) करते हैं। 10 जनवरी तक 95% छूट है — WhatsApp डेमो: https://wa.me/917296011677 या लाइव हिंदी AI कॉल पर बात करें: https://umesh-whatsapp-ai-agent.onrender.com/call (कॉल: +91 9296462396)';
      const el=document.createElement('div');
      el.className='lead';
      el.innerHTML='<b></b><div class="meta"></div><a class="btn" target="_blank">📲 1-टैप WhatsApp ऑफर भेजें</a>';
      el.querySelector('b').textContent=l.name;
      el.querySelector('.meta').textContent='📞 +'+l.phone+' · '+l.kind+' · '+l.address;
      el.querySelector('a').href='https://wa.me/'+l.phone+'?text='+encodeURIComponent(msg);
      list.appendChild(el);
    }
    if(!d.leads.length){ st.textContent='इस कैटेगरी में अभी नंबर नहीं मिले — "सभी बिज़नेस" या दूसरा शहर चुनें।'; }
  }catch(e){ st.textContent='नेटवर्क त्रुटि: '+e; }
}
</script>
</body>
</html>""".encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return

        if parsed.path == "/briefing":
            self._send_html(200, _render_briefing_html())
            return

        if parsed.path == "/api/find-leads":
            qs = parse_qs(parsed.query)
            city = qs.get("city", ["Patna"])[0]
            cat = qs.get("cat", ["clinic"])[0]
            try:
                leads = find_local_business_leads(city, cat)
                self._send_json(200, {"ok": True, "city": city, "category": cat, "leads": leads})
            except Exception as exc:
                self._send_json(500, {"ok": False, "error": str(exc)})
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

        if parsed.path == "/voice-reply":
            import re
            msg = str(body.get("message", "")).strip()
            if not msg:
                self._send_json(400, {"error": "Missing 'message'"})
                return
            reply = generate_ai_reply(msg, sender="web_voice_call")
            spoken = re.sub(r"[0-9]\ufe0f?\u20e3", " ", reply)
            spoken = re.sub(r"[*_👉📞🔥💬🤖🚀📲🎬🙏💡🎉✅•]+", " ", spoken)
            spoken = re.sub(r"(?<!\d)10\s*जनवरी", "दस जनवरी", spoken)
            spoken = re.sub(r"\s+", " ", spoken).strip()
            log_event({"type": "web_voice_call", "in": msg, "out": reply})
            self._send_json(200, {"ok": True, "reply": reply, "spoken": spoken})
            return

        if parsed.path == "/api/send-followup":
            if str(body.get("token", "")).strip() != VERIFY_TOKEN:
                self._send_json(403, {"ok": False, "error": "Unauthorized"})
                return
            to_num = _normalize_indian_phone(str(body.get("to", "")).strip())
            msg_text = str(body.get("message", "")).strip()
            if not to_num or not msg_text:
                self._send_json(400, {"ok": False, "error": "Missing 'to' or 'message'"})
                return
            sent, info = send_whatsapp_message(to_num, msg_text)
            log_event({"type": "manual_followup", "to": to_num, "msg": msg_text, "sent": sent, "info": info})
            self._send_json(200 if sent else 502, {"ok": sent, "to": to_num, "info": info})
            return

        if parsed.path == "/api/briefing":
            tasks = body.get("tasks") or _load_briefing_tasks()
            pitches = []
            for t in tasks[:8]:
                cname = str(t.get("name", "Client")).strip()
                cdeal = str(t.get("deal", "AI Automation")).strip()
                cnotes = str(t.get("notes", "")).strip()
                pitches.append({"name": cname, "bullets": generate_client_pitch(cname, cdeal, cnotes)})
            self._send_json(200, {"ok": True, "pitches": pitches})
            return

        if parsed.path == "/api/call-lead":
            cname = str(body.get("name", "ग्राहक")).strip() or "ग्राहक"
            cphone = str(body.get("phone", "")).strip()
            if not cphone:
                self._send_json(400, {"ok": False, "error": "मोबाइल नंबर ज़रूरी है"})
                return
            log_event({"type": "call_page_lead", "name": cname, "phone": cphone})
            if ADMIN_WHATSAPP:
                send_whatsapp_message(
                    ADMIN_WHATSAPP,
                    f"📞 *लाइव /call पेज से नई कॉलबैक रिक्वेस्ट!*\nनाम: {cname}\nनंबर: {cphone}",
                )
            self._send_json(200, {"ok": True})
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
                        if any(w in text.lower() for w in PAYMENT_KEYWORDS) and os.path.exists(UPI_QR_PATH):
                            poster_sent, _ = send_whatsapp_image(
                                sender,
                                f"{BASE_URL}/upi_qr.png",
                                caption="💳 50% Advance पेमेंट करने के लिए यह UPI QR कोड स्कैन करें। पेमेंट के बाद स्क्रीनशॉट +91 9296462396 पर भेजें 🙏",
                            )
                        if any(w in text.lower() for w in CALL_KEYWORDS):
                            log_event({"type": "callback_request", "sender": sender, "in": text})
                            if ADMIN_WHATSAPP:
                                send_whatsapp_message(
                                    ADMIN_WHATSAPP,
                                    f"🔔 *[सिर्फ आपके लिए अलर्ट — ग्राहक को नहीं दिखेगा]*\n📞 *नई कॉल-बैक रिक्वेस्ट!*\nग्राहक नंबर: +{sender}\nमैसेज: {text}",
                                )
                        elif any(w in text.lower() for w in HOT_LEAD_KEYWORDS):
                            log_event({"type": "hot_lead", "sender": sender, "in": text})
                            if ADMIN_WHATSAPP:
                                send_whatsapp_message(
                                    ADMIN_WHATSAPP,
                                    f"🔔 *[सिर्फ आपके लिए अलर्ट — ग्राहक को नहीं दिखेगा]*\n🔥 *नया गरम ग्राहक (Hot Lead)!*\nग्राहक नंबर: +{sender}\nमैसेज: {text}",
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
