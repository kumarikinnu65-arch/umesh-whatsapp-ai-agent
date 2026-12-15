Umesh WhatsApp AI Auto-Reply Agent - Setup Guide (Hindi)
========================================================

1. जरूरी बात (Honest Note):
   - कोई भी AI या Python स्क्रिप्ट सीधे आपके निजी WhatsApp ऐप (9296462396) में बिना Meta की अनुमति के लॉगिन या ऑटो-रिप्लाई नहीं कर सकती।
   - असली नंबर पर 24/7 ऑटो-रिप्लाई चलाने के लिए Meta Developer Portal (developers.facebook.com) से मुफ्त WhatsApp Business Cloud API टोकन लेना होता है।

2. लोकल टेस्टिंग कैसे करें (बिना टोकन के अभी टेस्ट करें):
   Termux में चलाएँ:
   python3 /data/user/0/ai.antigem/files/home/.gemini/antigravity-cli/scratch/whatsapp-ai-agent/server.py

   दूसरे टर्मिनल में टेस्ट करें:
   curl -s http://127.0.0.1:8790/health
   curl -s -X POST http://127.0.0.1:8790/test-reply \
     -H "Content-Type: application/json" \
     -d '{"message":"Aap kya service dete ho?"}'

3. असली WhatsApp Cloud API से कैसे जोड़ें:
   - developers.facebook.com पर जाएं -> Create App -> Business -> WhatsApp जोड़ें।
   - वहाँ से ये 2 चीज़ें मिलेंगी:
     a) WHATSAPP_TOKEN (Temporary या Permanent Access Token)
     b) WHATSAPP_PHONE_NUMBER_ID
   - टर्मिनल में सेट करें:
     export WHATSAPP_TOKEN="आपका_टोकन"
     export WHATSAPP_PHONE_NUMBER_ID="आपका_phone_number_id"
     export WHATSAPP_VERIFY_TOKEN="umesh_jarvis_verify_123"
     export GEMINI_API_KEY="आपकी_gemini_key"
     python3 server.py
   - सर्वर को पब्लिक URL देने के लिए (जैसे Render, Railway, या Cloudflare Tunnel) चलाकर Meta Webhook में `/webhook` URL और Verify Token डालें।
