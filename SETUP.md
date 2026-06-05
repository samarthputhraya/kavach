# Kavach — Setup (read me first)

Kavach listens to a phone call, detects scam manipulation tactics in real time,
**warns the victim out loud in their language**, and **sends a real WhatsApp
alert to a family guardian's phone**.

You can run the whole thing for FREE. Kavach also runs with NO keys at all
(rule-based brain + demo transcript + browser voice + mock alert), so it always
demos even offline.

---

## 1. Run it (2 minutes)

**Windows (PowerShell):**
```powershell
cd kavach
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```
**macOS / Linux:** same, but `source .venv/bin/activate`.

Browser opens at http://localhost:8501.

---

## 2. The demo flow

1. In the sidebar, set the **Guardian WhatsApp number** (with country code, e.g.
   `+9198XXXXXXXX`) and who is being protected.
2. Pick **User's language** (Hindi / English / Auto-detect).
3. Choose a **Call audio** source:
   - **Record from mic** — tap record and play a scam/normal clip near the mic, or speak it.
   - **Upload audio file** — an mp3/wav of a call.
   - **Demo transcript** — no audio/keys needed (safest fallback on stage).
4. Press **Analyze call**. Kavach transcribes → the risk gauge climbs → tactic
   chips light up with evidence → on DANGER it **speaks the warning** and **sends
   the WhatsApp alert**.

Tip: generate ready-to-play Hindi demo audio with
`python demo/make_demo_audio.py` (needs the Sarvam key).

---

## 3. 🔴 Free keys (you do this — never the agent)

Copy `.env.example` to `.env` and paste your own keys. All free tiers.

| Provider | Powers | Free key |
|---|---|---|
| **Sarvam AI** | Indic speech-to-text + real Hindi voice | https://dashboard.sarvam.ai |
| **Groq** | Llama-3.3-70B brain + Whisper STT | https://console.groq.com/keys |
| **Google AI Studio** | Gemini 2.5 Flash (brain fallback) | https://aistudio.google.com/apikey |
| **Twilio** | WhatsApp guardian alert (sandbox) | https://console.twilio.com |

```bash
cp .env.example .env     # Windows: copy .env.example .env
```

### Twilio WhatsApp sandbox (the real alert) — free, no card to start
1. Sign up at https://console.twilio.com and copy your **Account SID** + **Auth Token**.
2. Open **Messaging → Try it out → Send a WhatsApp message** to activate the sandbox.
3. From the **guardian's phone**, send the join code shown there (e.g.
   `join <two-words>`) over WhatsApp to **+1 415 523 8886**. (One-time.)
4. Put the SID + token in `.env`. The sandbox can only message numbers that joined
   it — perfect for a demo to your own / the guardian's phone.

> ⚠️ Free tiers only. A real SMS to any Indian number is not free (carrier +
> TRAI/DLT rules), which is why we use the free WhatsApp sandbox. Never enter card
> details or pay for this. If a provider asks for payment to continue, stop — the
> rule-based + mock-alert mode already runs the whole demo for free.

---

## 4. Without keys vs with keys

| | No keys | + Groq/Gemini | + Sarvam | + Twilio |
|---|---|---|---|---|
| Classify a transcript | ✅ rule-based | ✅ LLM | — | — |
| Transcribe real call audio | — | ✅ Whisper | ✅ Saaras (Indic) | — |
| Spoken Hindi warning | ✅ browser voice | ✅ browser voice | ✅ natural Sarvam voice | — |
| Guardian alert | ✅ on-screen mock | ✅ | ✅ | ✅ real WhatsApp |

---

## 5. Evaluation (credibility number)

```bash
python eval/run_eval.py            # rule-based, free, reproducible
python eval/run_eval.py --engine auto   # uses Groq/Gemini if keys are set
```
Target: recall ≥ 0.90 on the scam class. Current rule-based: recall 0.91,
precision 0.98, F1 0.94.

---

## 6. Guardrails

1. The agent never types/stores your keys — you put them in `.env`.
2. The agent never creates accounts, accepts ToS, or pays — you do.
3. Free tiers only. Nothing here costs money.
4. No public deploy / repo push without your OK.
5. Honest framing: inference-only prototype on a small, partly-synthetic eval set.
6. Always keep the offline fallback (rule-based brain + demo transcript + mock alert).
