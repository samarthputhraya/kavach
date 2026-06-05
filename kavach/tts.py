"""
kavach.tts
==========
Text-to-speech for the spoken victim warning.

  Sarvam  bulbul:v2 / v3  -> base64 WAV (Indic, calm female voice by default).

Returns WAV bytes, or None if no Sarvam key (the app then falls back to the
browser's built-in speech synthesis so a warning is STILL spoken offline).
"""

from __future__ import annotations

import base64
from typing import Optional

import requests

from . import config


def synthesize(text: str, target_language_code: str = "hi-IN",
               speaker: Optional[str] = None) -> Optional[bytes]:
    """Return WAV audio bytes for `text`, or None if TTS is unavailable."""
    if not text or not config.has_sarvam():
        return None
    payload = {
        "text": text[:1400],  # stay under bulbul:v2's 1500-char limit
        "target_language_code": target_language_code,
        "speaker": speaker or config.SARVAM_TTS_SPEAKER,
        "model": config.SARVAM_TTS_MODEL,
    }
    try:
        resp = requests.post(
            "https://api.sarvam.ai/text-to-speech",
            headers={
                "api-subscription-key": config.SARVAM_API_KEY,
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=config.HTTP_TIMEOUT,
        )
        resp.raise_for_status()
        audios = resp.json().get("audios") or []
        if not audios:
            return None
        return base64.b64decode(audios[0])
    except Exception:
        # TTS is non-critical: never let a voice failure break the demo.
        return None
