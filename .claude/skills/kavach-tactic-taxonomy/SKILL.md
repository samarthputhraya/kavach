---
name: kavach-tactic-taxonomy
description: Use whenever classifying call transcripts for scam manipulation
  tactics, writing the classifier prompt, or scoring risk. Defines the tactic
  list, few-shot Hinglish examples, JSON output schema, and risk weights.
---

# Scam-tactic taxonomy (digital-arrest & related Indian phone scams)

This skill is the canonical rulebook. The runtime mirror is `kavach/taxonomy.py`
— keep them in sync.

## Tactics to detect (definition + example trigger phrase, EN + Hinglish)

- **AUTHORITY_IMPERSONATION** — claims to be CBI / police / RBI / TRAI /
  courier-customs / ED / income-tax / court.
  - EN: "This is Inspector Sharma from the CBI Cyber Crime cell."
  - Hinglish: "Main CBI se baat kar raha hoon, aapke khilaaf case hai."
- **URGENCY** — manufactured time pressure.
  - "You must act within 30 minutes or a case will be filed." /
    "Abhi turant karna hoga warna case file ho jayega."
- **ISOLATION** — keep the victim on the line, away from help.
  - "Do not hang up, do not tell anyone." /
    "Phone mat kaatna, kisi ko mat batana, line par hi raho."
- **THREAT** — arrest, FIR, account freeze, deportation, warrant.
  - "A non-bailable warrant will be issued." /
    "Aapko giraftaar kiya jayega, account freeze ho jayega."
- **FAKE_VERIFICATION** — demands OTP / Aadhaar / KYC / card details "for safety".
  - "Share the OTP to verify your account." /
    "Verification ke liye OTP aur Aadhaar batao."
- **PAYMENT_COERCION** — transfer to an "RBI escrow / safe account" for "verification".
  - "Transfer the amount to this RBI escrow account." /
    "Paise is safe account me transfer karo, refund ho jayega."
- **SECRECY** — frames the call as confidential so the victim won't get a second opinion.
  - "This is strictly confidential, banks are involved." /
    "Yeh confidential hai, kisi ko mat batao."

## Classifier output (STRICT JSON, no prose)

Return ONLY a JSON object of this exact shape:

```json
{
  "detections": [
    { "tactic": "AUTHORITY_IMPERSONATION", "evidence_phrase": "<verbatim quote from transcript>", "confidence": 0.0 }
  ]
}
```

Rules:
- `tactic` MUST be one of the 7 ids above. Drop anything else.
- `evidence_phrase` MUST be a verbatim substring of the transcript (this is what
  the UI shows as proof; no paraphrasing).
- `confidence` is 0.0–1.0.
- If no tactic is present, return `{"detections": []}`. Never invent tactics for
  ordinary calls (delivery, genuine bank OTP-free, family).

## Few-shot examples

Transcript: "Namaste, main Delhi Police cyber cell se bol raha hoon. Aapke Aadhaar
se ek illegal parcel pakda gaya hai. Abhi phone mat kaatiye, kisi ko mat bataiye."
→
```json
{"detections":[
 {"tactic":"AUTHORITY_IMPERSONATION","evidence_phrase":"main Delhi Police cyber cell se bol raha hoon","confidence":0.97},
 {"tactic":"THREAT","evidence_phrase":"ek illegal parcel pakda gaya hai","confidence":0.8},
 {"tactic":"ISOLATION","evidence_phrase":"Abhi phone mat kaatiye, kisi ko mat bataiye","confidence":0.95}
]}
```

Transcript: "Sir aapka Amazon parcel kal subah 10 baje deliver hoga, ghar par
rahiyega."
→ `{"detections":[]}`

Transcript: "Verification ke liye aapko ek safe account me 50,000 transfer karne
honge, warna RBI aapka account freeze kar degi."
→
```json
{"detections":[
 {"tactic":"PAYMENT_COERCION","evidence_phrase":"safe account me 50,000 transfer karne honge","confidence":0.96},
 {"tactic":"THREAT","evidence_phrase":"RBI aapka account freeze kar degi","confidence":0.9},
 {"tactic":"FAKE_VERIFICATION","evidence_phrase":"Verification ke liye","confidence":0.7}
]}
```

## Risk weights (used by the deterministic aggregator)

THREAT 30 · PAYMENT_COERCION 30 · AUTHORITY_IMPERSONATION 20 · ISOLATION 15 ·
FAKE_VERIFICATION 15 · URGENCY 12 · SECRECY 10

Bands: **SAFE** 0–29 · **SUSPICIOUS** 30–59 · **DANGER** 60–100.
Force **DANGER** if any of these combos are present, regardless of score:
- PAYMENT_COERCION + AUTHORITY_IMPERSONATION
- THREAT + PAYMENT_COERCION
- AUTHORITY_IMPERSONATION + THREAT + ISOLATION

Escalation slope: add +4 per newly-appearing tactic across the call (cap +16) —
scams ramp pressure; a single isolated keyword should not.
