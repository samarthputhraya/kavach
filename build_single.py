import re, pathlib
base = pathlib.Path('.')

def strip(src):
    s = src.lstrip('\n')
    # remove a leading module docstring (so Streamlit "magic" doesn't render it)
    m = re.match(r'[ \t]*(?:"""[\s\S]*?"""|\'\'\'[\s\S]*?\'\'\')[ \t]*\n', s)
    if m:
        s = s[m.end():]
    lines = s.splitlines()
    out=[]; skip_paren=False; skip_main=False
    for ln in lines:
        if skip_main:
            if ln.strip()=='' or ln[:1] in (' ','\t'):
                continue
            skip_main=False
        if skip_paren:
            if ')' in ln: skip_paren=False
            continue
        t=ln.lstrip()
        if t.startswith('from __future__'): continue
        if t.startswith('from .') or t.startswith('from kavach') or t.startswith('import kavach'):
            if '(' in ln and ')' not in ln: skip_paren=True
            continue
        if re.match(r'if __name__\s*==\s*[\x27"]__main__[\x27"]', ln):
            skip_main=True; continue
        out.append(ln)
    return '\n'.join(out)

header = '''import os, re, io, json, time, math, base64, html, functools
import datetime as _dt
import types as _types
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Iterable, Union
import requests
import streamlit as st
try:
    from dotenv import load_dotenv; load_dotenv()
except Exception:
    pass
'''

tax  = strip(open(base/'kavach/taxonomy.py',encoding='utf-8').read())
agg  = strip(open(base/'kavach/aggregator.py',encoding='utf-8').read())
cfg  = strip(open(base/'kavach/config.py',encoding='utf-8').read())
cfg_shim = '''
config = _types.SimpleNamespace(
    SARVAM_API_KEY=SARVAM_API_KEY, GROQ_API_KEY=GROQ_API_KEY, GEMINI_API_KEY=GEMINI_API_KEY,
    OPENAI_API_KEY=OPENAI_API_KEY, GROQ_MODEL=GROQ_MODEL, GEMINI_MODEL=GEMINI_MODEL,
    OPENAI_MODEL=OPENAI_MODEL, SARVAM_STT_MODEL=SARVAM_STT_MODEL, SARVAM_TTS_MODEL=SARVAM_TTS_MODEL,
    SARVAM_TTS_SPEAKER=SARVAM_TTS_SPEAKER, GROQ_WHISPER_MODEL=GROQ_WHISPER_MODEL,
    TWILIO_ACCOUNT_SID=TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN=TWILIO_AUTH_TOKEN,
    TWILIO_WHATSAPP_FROM=TWILIO_WHATSAPP_FROM, GUARDIAN_WEBHOOK_URL=GUARDIAN_WEBHOOK_URL,
    GUARDIAN_PHONE=GUARDIAN_PHONE, HTTP_TIMEOUT=HTTP_TIMEOUT,
    has_groq=has_groq, has_gemini=has_gemini, has_openai=has_openai, has_sarvam=has_sarvam,
    has_twilio=has_twilio, status=status, masked=masked)
'''
clf  = strip(open(base/'kavach/classifier.py',encoding='utf-8').read())
stt  = strip(open(base/'kavach/stt.py',encoding='utf-8').read())
tts  = strip(open(base/'kavach/tts.py',encoding='utf-8').read())
guard= strip(open(base/'kavach/guardian.py',encoding='utf-8').read())
pipe = strip(open(base/'kavach/pipeline.py',encoding='utf-8').read())
shims = '''
stt_mod = _types.SimpleNamespace(transcribe=transcribe, sarvam_transcribe=sarvam_transcribe, groq_transcribe=groq_transcribe)
tts_mod = _types.SimpleNamespace(synthesize=synthesize)
guardian_mod = _types.SimpleNamespace(valid_number=valid_number, build_message=build_message, send_whatsapp=send_whatsapp, send_alert=send_alert)
'''

demos={}
for stem,label in [("scam_digital_arrest","\U0001F6A8 Scam - CBI digital arrest"),
                   ("scam_kyc","\U0001F6A8 Scam - bank KYC"),
                   ("benign_delivery","✅ Benign - delivery"),
                   ("benign_bank","✅ Benign - genuine bank")]:
    demos[label]=open(base/('demo/'+stem+'.txt'),encoding='utf-8').read()
demo_block = "\n_DEMOS = " + repr(demos) + "\n"

app = strip(open(base/'app.py',encoding='utf-8').read())
app = re.sub(r'DEMO_DIR = .*\n', '', app)
app = re.sub(r'        nice = \{.*?text_input = \(DEMO_DIR / \(avail\[choice\] \+ "\.txt"\)\)\.read_text\(encoding="utf-8"\)',
             '        if _DEMOS:\n            choice = st.selectbox("Demo call", list(_DEMOS.keys()))\n            text_input = _DEMOS[choice]',
             app, flags=re.S)

merged = (header + tax + "\n" + agg + "\n" + cfg + cfg_shim + "\n" + clf
          + "\n" + stt + "\n" + tts + "\n" + guard + "\n" + pipe + shims + demo_block + "\n" + app)
open(base/'deploy/streamlit_app.py','w',encoding='utf-8').write(merged)
print("wrote lines:", merged.count(chr(10)))
