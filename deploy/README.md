---
title: Kavach Scam Call Shield
emoji: 🛡️
colorFrom: red
colorTo: purple
sdk: docker
app_port: 7860
pinned: false
short_description: Real-time scam-call shield for Indian languages
---

# 🛡️ Kavach — Real-Time Scam-Call Shield

Listens to a phone call in Hindi/Hinglish/English, detects scam manipulation
tactics in real time, warns the victim in their language, and sends a WhatsApp
alert to a family guardian. Inference-only prototype.

Add API keys as **Space secrets** (Settings → Variables and secrets):
`SARVAM_API_KEY`, `GROQ_API_KEY`, `OPENAI_API_KEY`, `TWILIO_ACCOUNT_SID`,
`TWILIO_AUTH_TOKEN`, `GUARDIAN_PHONE`. Runs with none set (rule-based + demo).
