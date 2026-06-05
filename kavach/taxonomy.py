"""
kavach.taxonomy
===============
Single source of truth for Kavach's scam-tactic detection logic.

Mirrors `.claude/skills/kavach-tactic-taxonomy/SKILL.md`. Inference-only; no model
is trained. The taxonomy is deliberately small (7 tactics) so a judge can follow
every detection live. Patterns are matched with WORD BOUNDARIES (see classifier.py)
so short tokens like "fir" do not match inside "confirm". Generic benign-in-context
words (a delivery "parcel", a payment app "UPI", a casual "abhi") are NOT patterns.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass(frozen=True)
class Tactic:
    id: str
    label: str
    definition: str
    weight: int
    example_en: str
    example_hinglish: str
    patterns: List[str] = field(default_factory=list)


TACTICS: Dict[str, Tactic] = {
    "AUTHORITY_IMPERSONATION": Tactic(
        id="AUTHORITY_IMPERSONATION",
        label="Authority Impersonation",
        definition="Caller claims to be police/CBI/RBI/TRAI/customs or an official body / brand security team.",
        weight=20,
        example_en="This is Inspector Sharma from the CBI Cyber Crime cell.",
        example_hinglish="Main CBI se baat kar raha hoon, aapke khilaaf case hai.",
        patterns=[
            "cbi", "c.b.i", "police", "pulis", "inspector", "अधिकारी",
            "rbi", "reserve bank", "trai", "customs", "custom department", "कस्टम",
            "narcotics", "enforcement directorate", "income tax department", "कोर्ट",
            "fedex", "fed ex", "dhl customs", "पुलिस", "सीबीआई",
            "crime branch", "cyber cell", "cyber crime", "police station",
            "delhi police", "mumbai police", "constable", "sub-inspector", "dgp",
            "aadhaar department", "telecom department", "uidai", "ed officer",
            "cbi officer", "police officer", "government officer",
            "microsoft", "microsoft support", "technical support", "tech support",
            "windows support", "apple support", "amazon security",
        ],
    ),
    "URGENCY": Tactic(
        id="URGENCY",
        label="Urgency",
        definition="Manufactured time pressure: act now or the situation gets worse.",
        weight=12,
        example_en="You must act within the next 30 minutes or a case will be filed.",
        example_hinglish="Turant karna hoga warna case file ho jayega.",
        patterns=[
            "turant", "immediately", "right now", "right away", "jaldi", "fauran",
            "तुरंत", "जल्दी", "within 30 minutes", "30 minutes", "10 minutes",
            "30 minute", "next few minutes", "deadline", "time nahi hai",
            "samay nahi", "hurry", "quickly", "without delay", "der mat",
            "last chance", "aakhri mauka", "abhi turant", "abhi ke abhi",
            "do not waste time", "today only", "aaj hi", "aaj jama",
            "valid till today", "offer expires", "claim within", "policy lapse",
            "lapse ho rah", "before the virus", "pay today",
        ],
    ),
    "ISOLATION": Tactic(
        id="ISOLATION",
        label="Isolation",
        definition="Keeps the victim on the line and away from anyone who could intervene.",
        weight=15,
        example_en="Do not hang up and do not tell anyone, stay on this call.",
        example_hinglish="Phone mat kaatna, kisi ko mat batana, line par hi raho.",
        patterns=[
            "don't hang up", "do not hang up", "phone mat", "call mat kaat",
            "disconnect mat", "line par raho", "line par hi", "stay on the call",
            "stay on the line", "don't tell anyone", "kisi ko mat bata",
            "किसी को मत", "फोन मत", "call disconnect", "akela",
            "go to a separate room", "alag kamre", "kamre me jao", "lock the door",
            "darwaza band", "don't disconnect", "mat rakho phone",
            "don't talk to anyone", "kisi se baat mat", "stay alone",
        ],
    ),
    "THREAT": Tactic(
        id="THREAT",
        label="Threat",
        definition="Threatens arrest, FIR, account freeze, deportation or similar harm.",
        weight=30,
        example_en="A non-bailable warrant will be issued and you will be arrested.",
        example_hinglish="Aapko giraftaar kiya jayega, account freeze ho jayega.",
        patterns=[
            "arrest", "giraftaar", "girftar", "गिरफ्तार", "warrant", "वारंट",
            "non-bailable", "non bailable", "jail", "जेल", "f.i.r", "fir darj",
            "case darj", "case file", "freeze", "account block", "block ho jayega",
            "account band", "deport", "deportation", "legal action", "court case",
            "seize", "zabt", "जब्त", "suspend your", "cancel your aadhaar",
            "money laundering", "drugs in your", "illegal parcel", "punishment", "saza",
            "blacklist", "criminal case", "lookout notice", "data leak ho",
        ],
    ),
    "FAKE_VERIFICATION": Tactic(
        id="FAKE_VERIFICATION",
        label="Fake Verification",
        definition="Demands OTP / Aadhaar / KYC / card / remote access 'for verification'.",
        weight=15,
        example_en="Share the OTP so we can verify your account for safety.",
        example_hinglish="Verification ke liye OTP aur Aadhaar number batao.",
        patterns=[
            "otp", "ओटीपी", "one time password", "aadhaar", "aadhar", "आधार",
            "kyc", "pan card", "pan number", "verify your account",
            "account verify", "verification ke liye", "verify karna", "cvv",
            "card number", "debit card", "credit card", "net banking", "upi pin",
            "share the code", "code batao", "confirm your details", "details confirm",
            "details verify", "re-kyc", "update kyc", "kyc update", "secure your account",
            "anydesk", "teamviewer", "screen sharing", "screen share", "screen access",
            "remote support", "remote access", "quick support", "install the app",
            "download the app", "nine-digit code", "nine digit code",
        ],
    ),
    "PAYMENT_COERCION": Tactic(
        id="PAYMENT_COERCION",
        label="Payment Coercion",
        definition="Pushes a transfer/fee to a 'safe/RBI escrow' account or to 'release' something.",
        weight=30,
        example_en="Transfer the amount to this RBI escrow account for verification.",
        example_hinglish="Paise is safe account me transfer karo, baad me refund ho jayega.",
        patterns=[
            "transfer", "paise bhej", "paisa bhej", "पैसे भेज", "send money",
            "rbi escrow", "escrow", "safe account", "secure account", "surakshit account",
            "security deposit", "security amount", "deposit kar", "refundable",
            "refund ho jayega", "scan the qr", "account number do", "ifsc", "neft me",
            "verify your money", "verification charge", "fine bhar", "fine pay",
            "pay the fine", "clearance fee", "processing fee", "गिरफ्तारी से बचने",
            "transfer kar do", "transfer kar dijiye", "money transfer",
            "registration fee", "registration charge", "registration and insurance",
            "insurance charge", "service tax", "service charge", "gst charge",
            "convenience fee", "activation fee", "token amount", "advance payment",
            "to release", "release karwane", "release karane", "release karne ke liye",
            "jama karna hoga", "jama kar dijiye", "transaction karna", "ka transaction",
            "protection plan", "lifetime protection", "security license",
        ],
    ),
    "SECRECY": Tactic(
        id="SECRECY",
        label="Secrecy",
        definition="Frames the call as confidential so the victim won't seek a second opinion.",
        weight=10,
        example_en="This matter is strictly confidential, banks are also involved.",
        example_hinglish="Yeh confidential hai, bank bhi involved hai, kisi ko mat batao.",
        patterns=[
            "confidential", "गोपनीय", "strictly confidential", "top secret", "between us only",
            "bank bhi involved", "investigation chal rahi", "under investigation",
            "official secrecy", "do not discuss", "discuss mat", "private matter",
            "no one should know", "keep this private", "sealed case",
        ],
    ),
}

TACTIC_IDS: List[str] = list(TACTICS.keys())

SAFE_MAX = 29
SUSPICIOUS_MAX = 59

DANGER_COMBOS: List[List[str]] = [
    ["PAYMENT_COERCION", "AUTHORITY_IMPERSONATION"],
    ["THREAT", "PAYMENT_COERCION"],
    ["AUTHORITY_IMPERSONATION", "THREAT", "ISOLATION"],
]

ESCALATION_BONUS_PER_NEW_TACTIC = 4
ESCALATION_BONUS_CAP = 16


def band_for_score(score: int, present_tactics: List[str]) -> str:
    for combo in DANGER_COMBOS:
        if all(t in present_tactics for t in combo):
            return "DANGER"
    if score >= SUSPICIOUS_MAX + 1:
        return "DANGER"
    if score >= SAFE_MAX + 1:
        return "SUSPICIOUS"
    return "SAFE"


SAFE_SCRIPTS = {
    "DANGER": {
        "en": "This looks like a scam. Hang up now. No real officer asks for money or OTP. Call 1930 (cyber-crime helpline).",
        "hi": "यह धोखाधड़ी लगती है। तुरंत फोन काट दें। कोई असली अधिकारी पैसे या OTP नहीं मांगता। 1930 पर कॉल करें।",
    },
    "SUSPICIOUS": {
        "en": "Be careful. Do not share OTP, Aadhaar or money. Hang up and verify by calling the bank's official number.",
        "hi": "सावधान रहें। OTP, आधार या पैसे साझा न करें। फोन काटकर बैंक के आधिकारिक नंबर पर पुष्टि करें।",
    },
    "SAFE": {
        "en": "No scam tactics detected so far. Stay alert and never share OTP or PIN.",
        "hi": "अभी तक कोई धोखाधड़ी संकेत नहीं मिला। सतर्क रहें और OTP या PIN कभी साझा न करें।",
    },
}


def tactic_label(tactic_id: str) -> str:
    t = TACTICS.get(tactic_id)
    return t.label if t else tactic_id


def tactic_weight(tactic_id: str) -> int:
    t = TACTICS.get(tactic_id)
    return t.weight if t else 0


def taxonomy_summary_for_prompt() -> str:
    out = []
    for t in TACTICS.values():
        out.append(f'- {t.id}: {t.definition} (e.g. "{t.example_hinglish}")')
    return "\n".join(out)


if __name__ == "__main__":
    print(f"{len(TACTICS)} tactics defined:")
    for tac in TACTICS.values():
        print(f"  {tac.id:<24} weight={tac.weight:<3} patterns={len(tac.patterns)}")
    print(f"Sum of all weights = {sum(tac.weight for tac in TACTICS.values())}")
    print("Bands: SAFE 0-29 | SUSPICIOUS 30-59 | DANGER 60-100 (+ hard combos)")
