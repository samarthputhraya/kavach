# 🛡️ Kavach — Real-Time Scam-Call Shield for Indian Languages

> Listens to a phone call in **Hindi / Hinglish / English**, detects scam-manipulation
> tactics in real time, **warns the victim out loud** in their language, and **sends a
> WhatsApp alert to a family guardian**.

**▶️ Live demo:** https://samchi39-kavach.hf.space
_Inference-only prototype. On a flagged call: hang up and dial **1930** (India's cyber-crime helpline)._

---

## Why

"Digital arrest" and impersonation scams cost India **₹1,935 crore in 2024 alone**, and
**senior citizens are the #1 target**. These scams don't hack devices — they hack *people*:
a fake "CBI officer" claims a case is filed against you, tells you not to hang up or tell
anyone, and pressures you to move your savings to a "safe account." Kavach catches that
manipulation **as it happens**.

## What it does

- 🎙️ **Transcribes** the call (Sarvam Saaras; Groq Whisper fallback)
- 🧠 **Detects 7 manipulation tactics** with an LLM (Llama-3.3-70B via Groq; OpenAI/Gemini fallback; an **offline rule-based net** so it always works)
- 📈 Turns them into a **transparent 0–100 risk score** — SAFE / SUSPICIOUS / DANGER
- 🔊 **Speaks a warning** to the victim in their language (Sarvam Bulbul; browser voice fallback)
- 👨‍👩‍👦 **WhatsApps a family guardian** the moment it hits DANGER (Twilio sandbox)
- ✅ Runs **fully offline too** (rule-based brain + demo transcripts + browser voice + mock alert)

## The 7 tactics

| Tactic | What it is | Weight |
|---|---|---|
| Authority Impersonation | Pretends to be police / CBI / RBI / customs | 20 |
| Urgency | Manufactured time pressure | 12 |
| Isolation | "Don't hang up, don't tell anyone" | 15 |
| Threat | Arrest, FIR, account freeze, jail | 30 |
| Fake Verification | Demands OTP / Aadhaar / KYC / remote access | 15 |
| Payment Coercion | "Transfer to this safe / RBI account" | 30 |
| Secrecy | "This is confidential" | 10 |

Score ≥ 60 (or a known hard combo like Threat + Payment) → **DANGER**.

## How it works

```
Call audio ─► Speech-to-text ─► Tactic detection (LLM / rules) ─► Risk engine (0–100) ─► Voice warning + WhatsApp alert
              Sarvam · Whisper    Llama-3.3-70B · rule-based       deterministic, auditable    Sarvam · Twilio
```

## Tech

Python · Streamlit · Sarvam AI (STT + TTS) · Groq (Llama-3.3-70B + Whisper) · OpenAI / Gemini
(fallback brains) · Twilio WhatsApp · Docker on Hugging Face Spaces. **All free tiers.**

## Results

**Recall 0.91 · Precision 0.98 · F1 0.94** on 80 labelled Hindi/English call transcripts
(recall-first, because a missed scam is the costly error).
_Small, partly-synthetic set — indicative, not a clinical trial._

## Run it locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

Or double-click `run_kavach.bat` (Windows) / `bash run_kavach.sh` (Mac/Linux) — it sets up
everything automatically. Add your own free keys to `.env` (copy `.env.example`); it also
runs with **no keys** in rule-based demo mode.

## Project structure

```
kavach/            core package (taxonomy, classifier, aggregator, stt, tts, guardian, pipeline, config)
app.py             Streamlit "war-room" UI
eval/              80-call labelled dataset + evaluation harness
deploy/            single-file build + Dockerfile for Hugging Face
demo/              offline demo transcripts + audio generator
```

## Safety & design

No money ever moves; free tiers only; keys live in `.env` (never committed); the transcript
is treated as **data, not instructions** (prompt-injection defense); and the final decision
is **rule-based and auditable**, not a black box.

## Status & limitations

Inference-only prototype — **no model is trained**; it orchestrates pre-trained models.
Small/partly-synthetic eval set; depends on third-party APIs and internet; tested on curated
examples, not live phone lines.

## License

MIT — see `LICENSE` (add one before sharing widely).
