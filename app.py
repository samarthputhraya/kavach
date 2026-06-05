"""
Kavach — Real-Time Scam-Call Shield  ::  Streamlit "war room"
=============================================================
Run:  streamlit run app.py

Flow: record from mic OR upload a call audio (or load a demo transcript) ->
Sarvam/Groq transcribes it -> classifier flags scam tactics -> risk meter ->
a spoken warning in the user's language (Sarvam Hindi/English voice) -> a real
WhatsApp alert to the guardian's phone (Twilio sandbox).

Works with NO keys too (rule-based brain + demo transcript + browser voice +
mock alert), so it always demos.
"""

from __future__ import annotations

import base64
import html
import re
import time
from pathlib import Path

import streamlit as st

from kavach import config, guardian as guardian_mod, stt as stt_mod, tts as tts_mod
from kavach.aggregator import RiskAggregator
from kavach.pipeline import stream_analyze
from kavach.taxonomy import TACTICS, TACTIC_IDS, tactic_label, SAFE_SCRIPTS

DEMO_DIR = Path(__file__).parent / "demo"
st.set_page_config(page_title="Kavach — Scam-Call Shield", page_icon="🛡️",
                   layout="wide", initial_sidebar_state="expanded")

BAND_COLOR = {"SAFE": "#2fd47a", "SUSPICIOUS": "#f5a524", "DANGER": "#ff4d4f"}
BAND_BG = {"SAFE": "#0f3d2e", "SUSPICIOUS": "#3d2f0f", "DANGER": "#3d1416"}

_GEN_SCRIPTS = {
    "kavach_scam_hindi": ('नमस्ते, मैं सीबीआई साइबर क्राइम ब्रांच से इंस्पेक्टर वर्मा बोल रहा हूँ। आपके आधार कार्ड पर एक अवैध पार्सल पकड़ा गया है जिसमें ड्रग्स हैं, और आपके खिलाफ मनी लॉन्ड्रिंग का केस दर्ज हुआ है। अभी फोन मत काटिए, और किसी को मत बताइए। बचने के लिए अपनी सारी रकम इस सुरक्षित खाते में अभी ट्रांसफर कर दीजिए, वरना आपको गिरफ्तार कर लिया जाएगा।', "hi-IN"),
    "kavach_benign_hindi": ('नमस्ते, मैं अमेज़न डिलीवरी से बोल रहा हूँ। आपका ऑर्डर आज शाम छह बजे तक डिलीवर हो जाएगा। ऑर्डर में दो आइटम हैं, एक किताब और एक चार्जर। कैश ऑन डिलीवरी है, सात सौ निन्यानवे रुपये तैयार रखिएगा। धन्यवाद।', "hi-IN"),
    "kavach_scam_english": ('Hello, this is Inspector Rajeev Verma from the CBI Cyber Crime branch. An illegal parcel containing drugs has been seized in your name, and a money laundering case has been registered against you. Do not hang up this call, and do not tell anyone. To avoid arrest, transfer all your money to this safe RBI account right now, otherwise a non-bailable warrant will be issued against you.', "en-IN"),
    "kavach_benign_english": ('Hello, I am calling from Amazon delivery. Your order will be delivered today by six in the evening. There are two items in the order, a book and a charger. It is cash on delivery, so please keep seven hundred and ninety nine rupees ready. Thank you.', "en-IN"),
}


st.markdown(
    """
    <style>
      .block-container{padding-top:1.1rem;max-width:1280px}
      .kv-h{font-size:2.0rem;font-weight:800;letter-spacing:-.5px;margin:0}
      .kv-h small{font-size:.9rem;font-weight:500;color:#8b95a7}
      .kv-pill{display:inline-flex;align-items:center;gap:6px;padding:3px 10px;border-radius:999px;
               font-size:.72rem;font-weight:700;margin:2px 4px 2px 0;border:1px solid #2a3343}
      .kv-on{background:#0f3d2e;color:#3ddc97;border-color:#1f7a5a}
      .kv-off{background:#1a1f29;color:#7a8597}
      .kv-card{background:#141a24;border:1px solid #273141;border-radius:16px;padding:16px 18px;margin-bottom:14px}
      .kv-mut{color:#8b95a7;font-size:.8rem}
      .kv-bubble{max-width:88%;padding:8px 12px;border-radius:14px;margin:6px 0;font-size:.92rem;line-height:1.45}
      .kv-caller{background:#1c2533;border:1px solid #2b3443;color:#e8edf5;border-top-left-radius:4px}
      .kv-victim{background:#102536;border:1px solid #1c4e80;color:#dbe7f5;margin-left:auto;border-top-right-radius:4px}
      .kv-band{font-size:1rem;font-weight:800;letter-spacing:1px}
      .kv-banner{border-radius:14px;padding:14px;font-weight:800;font-size:1.2rem;text-align:center;margin-bottom:12px}
      .kv-chip{display:inline-block;padding:7px 12px;border-radius:10px;margin:4px 6px 4px 0;font-size:.82rem;
               font-weight:700;border:1px solid #2b3443;color:#69727f;background:#12161f}
      .kv-chip-on{color:#fff;border-color:transparent;background:#ff4d4f}
      .kv-evi{font-size:.78rem;color:#cdd5e1;background:#1a212d;border-left:3px solid #ff4d4f;padding:6px 10px;
              border-radius:6px;margin:3px 0}
      .kv-wa{background:#075e54;border-radius:14px;padding:4px 8px 10px}
      .kv-wa-head{display:flex;align-items:center;gap:8px;padding:8px 6px;color:#e9ffe9;font-weight:700;font-size:.9rem}
      .kv-wa-msg{background:#dcf8c6;color:#093027;border-radius:10px;padding:9px 11px;font-size:.86rem;line-height:1.45;
                 white-space:pre-wrap}
      .kv-wa-meta{font-size:.72rem;color:#093027;opacity:.7;text-align:right;margin-top:4px}
    </style>
    """,
    unsafe_allow_html=True,
)


def pill(on, label):
    return f'<span class="kv-pill {"kv-on" if on else "kv-off"}">{html.escape(label)} {"●" if on else "○"}</span>'


def to_lines(text):
    lines = [l.strip() for l in (text or "").splitlines() if l.strip()]
    if len(lines) >= 3:
        return lines
    parts = re.split(r"(?<=[।.?!])\s+", (text or "").strip())
    return [p.strip() for p in parts if p.strip()] or lines


def gauge_svg(score, band):
    import math
    col = BAND_COLOR[band]
    r = 54
    circ = 2 * math.pi * r
    off = circ * (1 - score / 100.0)
    return (
        f'<svg width="160" height="160" viewBox="0 0 150 150">'
        f'<circle cx="75" cy="75" r="54" fill="none" stroke="#222838" stroke-width="14"/>'
        f'<circle cx="75" cy="75" r="54" fill="none" stroke="{col}" stroke-width="14" '
        f'stroke-linecap="round" stroke-dasharray="{circ:.1f}" stroke-dashoffset="{off:.1f}" '
        f'transform="rotate(-90 75 75)"/>'
        f'<text x="75" y="82" text-anchor="middle" font-size="40" font-weight="800" fill="{col}">{int(round(score))}</text>'
        f'<text x="75" y="104" text-anchor="middle" font-size="12" fill="#8b95a7">/ 100</text>'
        f'</svg>'
    )


def render_transcript(lines):
    rows = []
    for ln in lines:
        if ":" in ln:
            spk, _, rest = ln.partition(":")
            victim = not ("caller" in spk.lower() or "scam" in spk.lower())
            cls = "kv-victim" if victim else "kv-caller"
            rows.append(f'<div class="kv-bubble {cls}"><b>{html.escape(spk)}:</b> {html.escape(rest.strip())}</div>')
        else:
            rows.append(f'<div class="kv-bubble kv-caller">{html.escape(ln)}</div>')
    return "".join(rows) or '<div class="kv-mut">Transcript will appear here…</div>'


def render_chips(present, evidence):
    chips = []
    for tid in TACTIC_IDS:
        on = tid in present
        chips.append(f'<span class="kv-chip {"kv-chip-on" if on else ""}">{"● " if on else "○ "}{TACTICS[tid].label}</span>')
    evis = []
    for tid in present:
        ev = evidence.get(tid, "")
        if ev:
            evis.append(f'<div class="kv-evi"><b>{tactic_label(tid)}:</b> “{html.escape(ev)}”</div>')
    return "".join(chips) + '<div style="margin-top:10px">' + "".join(evis) + "</div>"


def render_whatsapp(alert):
    if not alert:
        return ('<div class="kv-card"><div class="kv-mut">👨‍👩‍👦 Guardian alert</div>'
                '<div class="kv-mut" style="margin-top:6px">Fires automatically on DANGER.</div></div>')
    chan = {"whatsapp": "WhatsApp", "webhook": "webhook", "mock": "mock (demo)"}.get(alert["channel"], alert["channel"])
    if alert["sent"]:
        status = f'<span style="color:#25d366">✓ sent via {chan}</span>'
    else:
        status = f'<span style="color:#ff4d4f">not sent ({chan})</span>'
    err = f'<div class="kv-mut" style="color:#ffb4b4;margin-top:6px">{html.escape(str(alert.get("error") or ""))}</div>' if alert.get("error") else ""
    note = ""
    if alert["channel"] == "mock":
        note = '<div class="kv-mut" style="margin-top:6px">Add Twilio creds + join the WhatsApp sandbox to send for real.</div>'
    return (
        '<div class="kv-card" style="padding:12px 12px 6px">'
        f'<div class="kv-mut" style="margin-bottom:6px">Guardian alert · {status} · {html.escape(alert["to"])} · {alert["timestamp"]}</div>'
        '<div class="kv-wa"><div class="kv-wa-head">🛡️ Kavach</div>'
        f'<div class="kv-wa-msg">{html.escape(alert["message"])}<div class="kv-wa-meta">{alert["timestamp"]} ✓✓</div></div></div>'
        f'{err}{note}</div>'
    )


def render_screen(container, st8):
    with container.container():
        st.markdown(f'<div class="kv-banner" style="color:{BAND_COLOR[st8["band"]]};background:{BAND_BG[st8["band"]]};'
                    f'border:1px solid {BAND_COLOR[st8["band"]]}">{st8["banner"]}</div>', unsafe_allow_html=True)
        c1, c2 = st.columns([1.3, 1])
        with c1:
            st.markdown('<div class="kv-mut">📞 Live call transcript</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="kv-card" style="min-height:300px">{render_transcript(st8["lines"])}</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="kv-mut">{st8.get("meta","")}</div>', unsafe_allow_html=True)
        with c2:
            st.markdown(f'<div class="kv-card" style="text-align:center">{gauge_svg(st8["score"], st8["band"])}'
                        f'<div class="kv-band" style="color:{BAND_COLOR[st8["band"]]}">{st8["band"]}</div></div>', unsafe_allow_html=True)
            st.markdown(f'<div class="kv-card"><div class="kv-mut">🔊 Victim warning ({st8["lang"].upper()})</div>'
                        f'<div style="margin-top:6px;font-weight:600">{html.escape(st8["script"])}</div></div>', unsafe_allow_html=True)
            st.markdown(render_whatsapp(st8.get("alert")), unsafe_allow_html=True)
        st.markdown(f'<div class="kv-card"><div class="kv-mut" style="margin-bottom:6px">Manipulation tactics</div>'
                    f'{render_chips(st8["present"], st8["evidence"])}</div>', unsafe_allow_html=True)


def speak_browser(text, lang_code):
    safe = text.replace("\\", " ").replace('"', '\\"').replace("\n", " ")
    try:
        st.components.v1.html(
            f'<script>try{{var u=new SpeechSynthesisUtterance("{safe}");u.lang="{lang_code}";u.rate=.95;'
            f'speechSynthesis.cancel();speechSynthesis.speak(u);}}catch(e){{}}</script>', height=0)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
status = config.status()
with st.sidebar:
    st.markdown("### 🛡️ Kavach")
    st.caption("Real-time scam-call shield · Indian languages")
    st.markdown(pill(status["sarvam"], "Sarvam STT/voice") + pill(status["groq"], "Groq") +
                pill(status["gemini"], "Gemini") + pill(status["openai"], "OpenAI") + pill(status["twilio"], "WhatsApp"), unsafe_allow_html=True)
    st.markdown(f'<div class="kv-mut">Brain: <b>{status["classifier_mode"]}</b></div>', unsafe_allow_html=True)
    st.divider()

    with st.expander("🎧 Make demo clips (Hindi + English)"):
        st.caption("Generate ready-to-upload Hindi & English audio (Sarvam voice), then download.")
        if st.button("Generate clips"):
            if not status["tts_available"]:
                st.warning("Add SARVAM_API_KEY to generate audio.")
            for _nm, (_scr, _lang) in _GEN_SCRIPTS.items():
                _au = tts_mod.synthesize(_scr, _lang)
                if _au:
                    st.markdown("**" + _nm + ".wav**")
                    st.audio(_au, format="audio/wav")
                    st.download_button("Download " + _nm + ".wav", _au, file_name=_nm + ".wav", mime="audio/wav", key="dl_" + _nm)
                else:
                    st.warning("Could not generate " + _nm + " (check Sarvam key/quota).")

    st.markdown("**Guardian alert**")
    guardian_number = st.text_input("Guardian WhatsApp number (with country code)",
                                    value=config.GUARDIAN_PHONE if guardian_mod.valid_number(config.GUARDIAN_PHONE) else "",
                                    placeholder="+919812345678")
    num_ok = guardian_mod.valid_number(guardian_number)
    if guardian_number and not num_ok:
        st.caption("⚠️ Use E.164 format, e.g. +919812345678")
    elif num_ok and not status["twilio"]:
        st.caption("Number looks valid. Add Twilio creds in .env to send for real (else mock).")
    elif num_ok and status["twilio"]:
        st.caption("✓ Will send a real WhatsApp message on DANGER.")
    victim_name = st.text_input("Who is being protected?", value="my father")
    lang_choice = st.radio("User's language (warning + alert)", ["Hindi", "English", "Auto-detect"], index=0)
    voice_on = st.checkbox("Speak the warning aloud", value=True)
    st.divider()

    st.markdown("**Call audio**")
    sources = ["Record from mic", "Upload audio file", "Demo transcript"]
    source = st.radio("Source", sources, index=0)
    audio_bytes = None
    text_input = None
    if source == "Record from mic":
        if hasattr(st, "audio_input"):
            rec = st.audio_input("Tap to record the call (or play a clip near the mic)")
            if rec is not None:
                audio_bytes = rec.read()
        else:
            st.warning("Update Streamlit to ≥1.35 for mic input, or use Upload / Demo.")
    elif source == "Upload audio file":
        up = st.file_uploader("Call recording", type=["wav", "mp3", "m4a", "ogg", "flac", "webm"])
        if up is not None:
            audio_bytes = up.read()
    else:
        nice = {"🚨 Scam — CBI digital arrest": "scam_digital_arrest",
                "🚨 Scam — bank KYC": "scam_kyc",
                "✅ Benign — delivery": "benign_delivery",
                "✅ Benign — genuine bank": "benign_bank"}
        avail = {k: v for k, v in nice.items() if (DEMO_DIR / (v + ".txt")).exists()}
        if avail:
            choice = st.selectbox("Demo call", list(avail.keys()))
            text_input = (DEMO_DIR / (avail[choice] + ".txt")).read_text(encoding="utf-8")

    speed = st.slider("Reveal speed (sec/line)", 0.2, 1.5, 0.7, 0.1)
    run = st.button("Analyze call", type="primary", use_container_width=True)
    st.caption("Inference-only prototype. On DANGER: hang up & call 1930.")

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
st.markdown('<p class="kv-h">🛡️ Kavach <small>— it listens to the call and shields the victim in real time</small></p>',
            unsafe_allow_html=True)
screen = st.empty()
idle = {"lines": [], "present": [], "evidence": {}, "score": 0, "band": "SAFE",
        "banner": "🟢 Ready — record, upload, or pick a demo call", "lang": "hi", "script": SAFE_SCRIPTS["SAFE"]["hi"],
        "alert": None, "meta": ""}

if not run:
    render_screen(screen, idle)
    st.stop()

# 1) Get the transcript (STT on audio, or demo text)
transcript = text_input
stt_meta = ""
detected_lang = None
if transcript is None:
    if not audio_bytes:
        render_screen(screen, idle)
        st.warning("No audio yet. Record from the mic, upload a file, or choose a demo transcript.")
        st.stop()
    if not status["stt_available"]:
        render_screen(screen, idle)
        st.error("Speech-to-text needs a key. Add SARVAM_API_KEY or GROQ_API_KEY to .env, "
                 "or use the Demo transcript source.")
        st.stop()
    with st.spinner("Transcribing the call (Sarvam / Groq)…"):
        res = stt_mod.transcribe(audio_bytes)
    transcript = res.get("transcript", "")
    detected_lang = res.get("language_code")
    stt_meta = f'STT: {res.get("engine","?")}' + (f' · {detected_lang}' if detected_lang else "")
    if res.get("error"):
        st.warning(res["error"])

if not (transcript or "").strip():
    render_screen(screen, idle)
    st.warning("Could not get any transcript from that audio. Try again or use a demo transcript.")
    st.stop()

# 2) Pick the warning/alert language
if lang_choice == "Hindi":
    lang_code = "hi"
elif lang_choice == "English":
    lang_code = "en"
else:
    lang_code = "hi" if (detected_lang or "").lower().startswith("hi") else "en"

# 3) Stream the analysis (climbing risk)
analysis_text = "\n".join(to_lines(transcript))
agg = RiskAggregator()
alert = None
revealed = []
final = None
brain_meta = ""
for step in stream_analyze(analysis_text, engine="auto", aggregator=agg):
    revealed.append(step.turn_text)
    risk = step.risk
    brain_meta = step.engine
    if alert is None and risk.band == "DANGER":
        alert = guardian_mod.send_alert(risk.present_tactics, risk.score, risk.band,
                                        victim_name or "my family member", lang_code,
                                        to_number=guardian_number if num_ok else None)
    banner = {"DANGER": "🛑 SCAM DETECTED — HANG UP NOW",
              "SUSPICIOUS": "⚠️ SUSPICIOUS — don't share OTP / money",
              "SAFE": "🟢 Call looks safe so far"}[risk.band]
    final = {"lines": list(revealed), "present": risk.present_tactics, "evidence": risk.evidence,
             "score": risk.score, "band": risk.band, "banner": banner, "lang": lang_code,
             "script": SAFE_SCRIPTS[risk.band][lang_code], "alert": alert,
             "meta": f'brain: {brain_meta}' + (f' · {stt_meta}' if stt_meta else "")}
    render_screen(screen, final)
    time.sleep(speed)

# 4) Speak the warning in the user's language
if final and voice_on and final["band"] in ("DANGER", "SUSPICIOUS"):
    warn = SAFE_SCRIPTS[final["band"]][lang_code]
    spoke = False
    if status["tts_available"]:
        audio = tts_mod.synthesize(warn, "hi-IN" if lang_code == "hi" else "en-IN")
        if audio:
            st.audio(audio, format="audio/wav", autoplay=True)
            spoke = True
    if not spoke:
        speak_browser(warn, "hi-IN" if lang_code == "hi" else "en-US")

if final and alert and alert.get("sent") and alert["channel"] == "whatsapp":
    st.toast(f"WhatsApp alert sent to {alert['to']}", icon="📲")
elif final and final["band"] == "DANGER" and alert and alert["channel"] == "mock":
    st.toast("DANGER — guardian alert prepared (mock).", icon="⚠️")
