"""
kavach.stt
==========
Speech-to-text for Indian languages.

  Primary : Sarvam  saaras:v3   (Indic, code-mixed, native script)
  Fallback: Groq    whisper-large-v3-turbo  (multilingual)

Returns: {"transcript": str, "language_code": str|None, "engine": str, "error": str|None}

If no audio key is configured, this raises a clear error — but the DEMO never
needs STT to work: app.py lets you replay a text transcript directly, which is
the recommended, Wi-Fi-proof path for the live pitch.
"""

from __future__ import annotations

import io
from typing import Optional, Union

import requests

from . import config

AudioInput = Union[str, bytes, io.IOBase]


def _as_file_tuple(audio: AudioInput, filename: str = "call.wav"):
    if isinstance(audio, str):
        return (audio.split("/")[-1], open(audio, "rb"))
    if isinstance(audio, (bytes, bytearray)):
        return (filename, io.BytesIO(audio))
    # already a file-like object
    name = getattr(audio, "name", filename)
    return (name, audio)


def sarvam_transcribe(audio: AudioInput, language_code: str = "unknown") -> dict:
    if not config.has_sarvam():
        raise RuntimeError("SARVAM_API_KEY not set")
    fname, fobj = _as_file_tuple(audio)
    try:
        resp = requests.post(
            "https://api.sarvam.ai/speech-to-text",
            headers={"api-subscription-key": config.SARVAM_API_KEY},
            files={"file": (fname, fobj)},
            data={"model": config.SARVAM_STT_MODEL, "language_code": language_code},
            timeout=config.HTTP_TIMEOUT,
        )
    finally:
        try:
            fobj.close()
        except Exception:
            pass
    resp.raise_for_status()
    data = resp.json()
    return {
        "transcript": data.get("transcript", ""),
        "language_code": data.get("language_code"),
        "engine": "sarvam:" + config.SARVAM_STT_MODEL,
        "error": None,
    }


def groq_transcribe(audio: AudioInput, language: Optional[str] = None) -> dict:
    if not config.has_groq():
        raise RuntimeError("GROQ_API_KEY not set")
    fname, fobj = _as_file_tuple(audio)
    data = {"model": config.GROQ_WHISPER_MODEL, "response_format": "json"}
    if language:
        data["language"] = language
    try:
        resp = requests.post(
            "https://api.groq.com/openai/v1/audio/transcriptions",
            headers={"Authorization": f"Bearer {config.GROQ_API_KEY}"},
            files={"file": (fname, fobj)},
            data=data,
            timeout=config.HTTP_TIMEOUT,
        )
    finally:
        try:
            fobj.close()
        except Exception:
            pass
    resp.raise_for_status()
    out = resp.json()
    return {
        "transcript": out.get("text", ""),
        "language_code": out.get("language"),
        "engine": "groq:" + config.GROQ_WHISPER_MODEL,
        "error": None,
    }


def transcribe(audio: AudioInput, language_code: str = "unknown") -> dict:
    """Sarvam first, Groq Whisper fallback. Returns a transcript dict."""
    last_err = None
    if config.has_sarvam():
        try:
            return sarvam_transcribe(audio, language_code=language_code)
        except Exception as e:  # noqa: BLE001
            last_err = f"sarvam: {e}"
    if config.has_groq():
        try:
            # If we already consumed a file path it's fine (re-open); bytes are re-read.
            lang = None if language_code in ("unknown", "", None) else language_code.split("-")[0]
            res = groq_transcribe(audio, language=lang)
            res["error"] = last_err
            return res
        except Exception as e:  # noqa: BLE001
            last_err = f"{last_err + ' | ' if last_err else ''}groq: {e}"
    return {"transcript": "", "language_code": None, "engine": "none", "error":
            last_err or "No STT key configured (set SARVAM_API_KEY or GROQ_API_KEY)."}
