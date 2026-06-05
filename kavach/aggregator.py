"""
kavach.aggregator
=================
Deterministic risk scoring. NO LLM here — this is the auditable layer a judge
can trace by hand: "these tactics were detected, here is the arithmetic, here is
the band." Keeping the final decision rule-based (not a model) is a deliberate
safety choice.

Two ways to use it:

1. `score_detections(detections)` — one-shot scoring of a whole transcript.
   Used by the evaluation harness.

2. `RiskAggregator()` — a streaming state machine for the live "war room".
   Feed it detections turn-by-turn; the score climbs as new tactics appear,
   which is exactly the green->red escalation the demo shows.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional

from .taxonomy import (
    TACTICS,
    ESCALATION_BONUS_PER_NEW_TACTIC,
    ESCALATION_BONUS_CAP,
    band_for_score,
    SAFE_SCRIPTS,
    tactic_label,
)


@dataclass
class RiskState:
    """The complete risk picture at a moment in the call."""

    score: int                          # 0..100
    band: str                           # SAFE | SUSPICIOUS | DANGER
    present_tactics: List[str]          # ordered tactic ids currently present
    evidence: Dict[str, str]            # tactic_id -> best verbatim evidence phrase
    triggered_combo: Optional[List[str]] = None  # which DANGER combo fired, if any
    base_score: int = 0                 # score from tactic weights, pre-escalation
    escalation_bonus: int = 0           # bonus from tactics appearing over time

    def safe_script(self, lang: str = "en") -> str:
        return SAFE_SCRIPTS.get(self.band, SAFE_SCRIPTS["SAFE"]).get(lang, "")

    def as_dict(self) -> dict:
        return {
            "score": self.score,
            "band": self.band,
            "present_tactics": self.present_tactics,
            "evidence": self.evidence,
            "triggered_combo": self.triggered_combo,
            "base_score": self.base_score,
            "escalation_bonus": self.escalation_bonus,
        }


def _normalise_detections(detections: Iterable[dict]) -> Dict[str, str]:
    """
    Collapse a list of detection dicts into {tactic_id: best_evidence_phrase}.
    Keeps the highest-confidence evidence phrase per tactic. Silently ignores
    any tactic id not in the taxonomy (defends against a noisy LLM).
    """
    best: Dict[str, tuple] = {}  # tactic -> (confidence, phrase)
    for d in detections or []:
        tactic = (d.get("tactic") or "").strip().upper()
        if tactic not in TACTICS:
            continue
        conf = float(d.get("confidence", 0.0) or 0.0)
        phrase = (d.get("evidence_phrase") or "").strip()
        if tactic not in best or conf > best[tactic][0]:
            best[tactic] = (conf, phrase)
    return {t: p for t, (c, p) in best.items()}


def _which_combo(present: List[str]) -> Optional[List[str]]:
    from .taxonomy import DANGER_COMBOS
    for combo in DANGER_COMBOS:
        if all(t in present for t in combo):
            return combo
    return None


def compute_risk(present_evidence: Dict[str, str],
                 first_seen_count: int = 0) -> RiskState:
    """
    Core scoring function shared by the one-shot and streaming paths.

    present_evidence : {tactic_id: evidence_phrase} for every tactic present.
    first_seen_count : number of DISTINCT tactics that have appeared so far in
                       the call (>= len(present_evidence) when used streaming).
                       Drives the escalation bonus. Pass len(present_evidence)
                       for one-shot scoring.
    """
    present = [t for t in TACTICS if t in present_evidence]  # taxonomy order

    base = sum(TACTICS[t].weight for t in present)
    base = min(base, 100)

    distinct = max(first_seen_count, len(present))
    escalation = min(max(distinct - 1, 0) * ESCALATION_BONUS_PER_NEW_TACTIC,
                     ESCALATION_BONUS_CAP) if distinct >= 2 else 0

    score = min(base + escalation, 100)
    band = band_for_score(score, present)
    combo = _which_combo(present)
    if combo and band != "DANGER":
        band = "DANGER"

    return RiskState(
        score=score,
        band=band,
        present_tactics=present,
        evidence=dict(present_evidence),
        triggered_combo=combo,
        base_score=base,
        escalation_bonus=escalation,
    )


def score_detections(detections: Iterable[dict]) -> RiskState:
    """One-shot: score all detections from a full transcript."""
    evidence = _normalise_detections(detections)
    return compute_risk(evidence, first_seen_count=len(evidence))


class RiskAggregator:
    """
    Streaming state machine for the live UI.

    Call `update(detections)` for each chunk of transcript. It accumulates the
    set of tactics seen so far and returns the current RiskState. Because the
    accumulated set only grows, the score is monotonic non-decreasing across the
    call — the risk meter climbs and never flickers downward mid-scam.
    """

    def __init__(self) -> None:
        self._evidence: Dict[str, str] = {}
        self._first_seen_order: List[str] = []

    def reset(self) -> None:
        self._evidence.clear()
        self._first_seen_order.clear()

    def update(self, detections: Iterable[dict]) -> RiskState:
        new = _normalise_detections(detections)
        for tactic, phrase in new.items():
            if tactic not in self._evidence:
                self._first_seen_order.append(tactic)
                self._evidence[tactic] = phrase
            elif phrase and not self._evidence[tactic]:
                self._evidence[tactic] = phrase
        return compute_risk(self._evidence,
                            first_seen_count=len(self._first_seen_order))

    @property
    def state(self) -> RiskState:
        return compute_risk(self._evidence,
                            first_seen_count=len(self._first_seen_order))


if __name__ == "__main__":
    # Hand-traceable demo of the arithmetic.
    demo = [
        {"tactic": "AUTHORITY_IMPERSONATION", "evidence_phrase": "main CBI se", "confidence": 0.97},
        {"tactic": "THREAT", "evidence_phrase": "arrest warrant", "confidence": 0.9},
        {"tactic": "ISOLATION", "evidence_phrase": "phone mat kaatna", "confidence": 0.95},
        {"tactic": "PAYMENT_COERCION", "evidence_phrase": "safe account me transfer", "confidence": 0.96},
    ]
    rs = score_detections(demo)
    print("Tactics :", [tactic_label(t) for t in rs.present_tactics])
    print("Base    :", rs.base_score, "+ escalation", rs.escalation_bonus)
    print("Score   :", rs.score, "->", rs.band)
    print("Combo   :", rs.triggered_combo)
    print("Warn(hi):", rs.safe_script("hi"))

    benign = [{"tactic": "FAKE_VERIFICATION", "evidence_phrase": "OTP", "confidence": 0.5}]
    print("\nSingle weak signal ->", score_detections(benign).band)
