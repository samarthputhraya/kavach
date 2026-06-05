"""
kavach.config
=============
Loads runtime configuration from environment / .env.

Guardrail: only READS keys the human placed in .env. Never prints, logs, or
transmits them anywhere except the provider's own HTTPS API.
"""

from __future__ import annotations

import os
from functools import lru_cache

try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass


def _clean(value):
    if not value:
        return ""
    return value.strip().strip('"').strip("'")


SARVAM_API_KEY = _clean(os.getenv("SARVAM_API_KEY"))
GROQ_API_KEY = _clean(os.getenv("GROQ_API_KEY"))
GEMINI_API_KEY = _clean(os.getenv("GEMINI_API_KEY"))
OPENAI_API_KEY = _clean(os.getenv("OPENAI_API_KEY"))

GROQ_MODEL = _clean(os.getenv("GROQ_MODEL")) or "llama-3.3-70b-versatile"
GEMINI_MODEL = _clean(os.getenv("GEMINI_MODEL")) or "gemini-2.5-flash"
OPENAI_MODEL = _clean(os.getenv("OPENAI_MODEL")) or "gpt-4o-mini"
SARVAM_STT_MODEL = _clean(os.getenv("SARVAM_STT_MODEL")) or "saaras:v3"
SARVAM_TTS_MODEL = _clean(os.getenv("SARVAM_TTS_MODEL")) or "bulbul:v2"
SARVAM_TTS_SPEAKER = _clean(os.getenv("SARVAM_TTS_SPEAKER")) or "anushka"
GROQ_WHISPER_MODEL = "whisper-large-v3-turbo"

# Twilio WhatsApp sandbox (free) for the guardian alert.
TWILIO_ACCOUNT_SID = _clean(os.getenv("TWILIO_ACCOUNT_SID"))
TWILIO_AUTH_TOKEN = _clean(os.getenv("TWILIO_AUTH_TOKEN"))
TWILIO_WHATSAPP_FROM = _clean(os.getenv("TWILIO_WHATSAPP_FROM")) or "whatsapp:+14155238886"

GUARDIAN_WEBHOOK_URL = _clean(os.getenv("GUARDIAN_WEBHOOK_URL"))
GUARDIAN_PHONE = _clean(os.getenv("GUARDIAN_PHONE")) or ""

HTTP_TIMEOUT = float(_clean(os.getenv("KAVACH_HTTP_TIMEOUT")) or "20")


def has_groq():
    return bool(GROQ_API_KEY)


def has_gemini():
    return bool(GEMINI_API_KEY)


def has_openai():
    return bool(OPENAI_API_KEY)


def has_sarvam():
    return bool(SARVAM_API_KEY)


def has_twilio():
    return bool(TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN)


@lru_cache(maxsize=1)
def status():
    return {
        "sarvam": has_sarvam(),
        "groq": has_groq(),
        "gemini": has_gemini(),
        "openai": has_openai(),
        "twilio": has_twilio(),
        "classifier_mode": "llm" if (has_groq() or has_gemini() or has_openai()) else "rule-based",
        "stt_available": has_sarvam() or has_groq(),
        "tts_available": has_sarvam(),
        "whatsapp_ready": has_twilio(),
    }


def masked(key):
    if not key:
        return "(not set)"
    return f"set ••••{key[-4:]}" if len(key) >= 4 else "set"
