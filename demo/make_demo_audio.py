"""
demo/make_demo_audio.py
=======================
Render the demo transcripts to real Hindi audio (.wav) with Sarvam Bulbul, so
you can PLAY a "scam call" and a "normal call" into Kavach's mic/upload during
the demo. Needs SARVAM_API_KEY in .env.

    python demo/make_demo_audio.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from kavach import tts, config  # noqa: E402

DEMO = Path(__file__).parent
FILES = ["scam_digital_arrest", "benign_delivery", "scam_kyc", "benign_bank"]


def strip_labels(text: str) -> str:
    out = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        out.append(line.split(":", 1)[1].strip() if ":" in line else line)
    return " ".join(out)


def main():
    if not config.has_sarvam():
        print("SARVAM_API_KEY not set — add it to .env to generate demo audio.")
        sys.exit(1)
    for name in FILES:
        src = DEMO / f"{name}.txt"
        if not src.exists():
            continue
        spoken = strip_labels(src.read_text(encoding="utf-8"))
        audio = tts.synthesize(spoken[:1400], "hi-IN")
        if audio:
            out = DEMO / f"{name}.wav"
            out.write_bytes(audio)
            print(f"wrote {out}  ({len(audio)} bytes)")
        else:
            print(f"failed to synthesize {name} (check Sarvam key / quota)")


if __name__ == "__main__":
    main()
