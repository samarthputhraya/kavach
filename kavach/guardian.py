"""
kavach.guardian
===============
Alerts a trusted family member ("guardian") when a call turns dangerous.

Channels, auto-selected by what's configured in .env:
  1. WhatsApp via Twilio sandbox  (free; the guardian joins the sandbox once)
  2. Generic webhook              (GUARDIAN_WEBHOOK_URL)
  3. Mock on-screen alert         (default; nothing sent, no account needed)

No money is ever sent and no paid SMS is triggered. The Twilio WhatsApp sandbox
is free; the guardian joins it once by sending the join code to the sandbox
number.
"""

from __future__ import annotations

import datetime as _dt
import re
from typing import List, Optional

import requests

from . import config
from .taxonomy import tactic_label

_E164 = re.compile(r"^\+[1-9]\d{7,14}$")


def valid_number(num: str) -> bool:
    """True if `num` is a plausible E.164 phone number (e.g. +919812345678)."""
    return bool(_E164.match((num or "").strip()))


def _guardian_facing(label: str) -> str:
    s = (label or "").strip()
    if not s:
        return "your family member"
    if s.lower().startswith("my "):
        return "your " + s[3:]
    return s


_HI_LABELS = {
    "father": "आपके पिताजी", "dad": "आपके पिताजी", "papa": "आपके पिताजी",
    "pita": "आपके पिताजी", "pitaji": "आपके पिताजी",
    "mother": "आपकी माँ", "mom": "आपकी माँ", "mum": "आपकी माँ", "mummy": "आपकी माँ",
    "maa": "आपकी माँ", "amma": "आपकी माँ",
    "grandfather": "आपके दादाजी", "grandpa": "आपके दादाजी", "dada": "आपके दादाजी",
    "grandmother": "आपकी दादीजी", "grandma": "आपकी दादीजी", "dadi": "आपकी दादीजी",
    "nani": "आपकी नानीजी", "uncle": "आपके अंकल", "aunt": "आपकी आंटी",
    "brother": "आपके भाई", "bhai": "आपके भाई", "sister": "आपकी बहन",
    "wife": "आपकी पत्नी", "husband": "आपके पति", "son": "आपके बेटे", "daughter": "आपकी बेटी",
    "parent": "आपके परिजन", "parents": "आपके परिजन",
}


def _guardian_facing_hi(label: str) -> str:
    s = (label or "").strip().lower()
    if s.startswith("my "):
        s = s[3:]
    for k, v in sorted(_HI_LABELS.items(), key=lambda kv: -len(kv[0])):
        if k in s:
            return v
    return "आपके परिजन"


def build_message(present_tactics: List[str], score: int, band: str,
                  victim_label: str = "your family member", lang: str = "en") -> str:
    tactics_str = ", ".join(tactic_label(t) for t in present_tactics) or "high-pressure tactics"
    who = _guardian_facing(victim_label)
    who_hi = _guardian_facing_hi(victim_label)
    if lang == "hi":
        return (
            f"⚠️ कवच चेतावनी — हो सकता है {who_hi} अभी किसी स्कैम कॉल पर हों।\n\n"
            f"कॉल करने वाला इन तरीकों से दबाव डाल रहा है: {tactics_str}.\n\n"
            f"कृपया अभी उन्हें कॉल करें और कहें: कोई OTP या पासवर्ड न बताएं और कोई पैसा ट्रांसफर न करें। "
            f"भरोसा न हो तो फोन काटकर 1930 (साइबर-क्राइम हेल्पलाइन) पर कॉल करें।"
        )
    return (
        f"⚠️ KAVACH ALERT — {who} may be on a scam call right now.\n\n"
        f"The caller is using these tactics to pressure them: {tactics_str}.\n\n"
        f"Please call them now and tell them not to share any OTP or password, and not to pay or "
        f"transfer any money. If unsure, hang up and dial 1930 (cyber-crime helpline)."
    )


def send_whatsapp(to_number: str, message: str) -> dict:
    """Send a WhatsApp message via the Twilio sandbox. Raw HTTPS, Basic auth."""
    sid = config.TWILIO_ACCOUNT_SID
    token = config.TWILIO_AUTH_TOKEN
    to = to_number.strip()
    if not to.startswith("whatsapp:"):
        to = "whatsapp:" + to
    url = f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json"
    resp = requests.post(
        url,
        data={"From": config.TWILIO_WHATSAPP_FROM, "To": to, "Body": message},
        auth=(sid, token),
        timeout=config.HTTP_TIMEOUT,
    )
    ok = resp.status_code in (200, 201)
    detail = ""
    try:
        j = resp.json()
        detail = j.get("sid") if ok else (j.get("message") or str(j))
    except Exception:
        detail = resp.text[:200]
    return {"ok": ok, "status_code": resp.status_code, "detail": detail}


def send_alert(present_tactics: List[str], score: int, band: str,
               victim_label: str = "your family member", lang: str = "en",
               to_number: Optional[str] = None) -> dict:
    """
    Build (and send) the guardian alert. Returns a dict the UI renders:
      {sent, channel, to, message, timestamp, error}
    """
    message = build_message(present_tactics, score, band, victim_label, lang)
    now = _dt.datetime.now().strftime("%H:%M:%S")
    to = (to_number or config.GUARDIAN_PHONE or "").strip()

    if config.has_twilio() and valid_number(to):
        try:
            r = send_whatsapp(to, message)
            return {"sent": r["ok"], "channel": "whatsapp", "to": to, "message": message,
                    "timestamp": now,
                    "error": None if r["ok"] else f"Twilio {r['status_code']}: {r['detail']}"}
        except Exception as e:  # noqa: BLE001
            return {"sent": False, "channel": "whatsapp", "to": to, "message": message,
                    "timestamp": now, "error": str(e)}

    if config.GUARDIAN_WEBHOOK_URL:
        try:
            requests.post(config.GUARDIAN_WEBHOOK_URL,
                          json={"to": to, "message": message, "score": score, "band": band,
                                "tactics": present_tactics, "timestamp": now},
                          timeout=config.HTTP_TIMEOUT)
            return {"sent": True, "channel": "webhook", "to": to, "message": message,
                    "timestamp": now, "error": None}
        except Exception as e:  # noqa: BLE001
            return {"sent": False, "channel": "webhook", "to": to, "message": message,
                    "timestamp": now, "error": str(e)}

    return {"sent": True, "channel": "mock", "to": to or "(no number set)",
            "message": message, "timestamp": now, "error": None}
