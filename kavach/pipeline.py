"""
kavach.pipeline
===============
Glue that turns a transcript into a live risk read-out.

`analyze_full`   : one-shot — classify the whole transcript, score once.
                   Used by the eval harness and the "instant" UI mode.
`stream_analyze` : generator — reveal the call line by line, accumulating
                   detections so the risk meter climbs green -> red. Drives the
                   live "war room" demo and qa-demo.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Iterator, List, Optional

from .aggregator import RiskAggregator, RiskState, score_detections
from .classifier import classify


def split_turns(transcript: str) -> List[str]:
    """One 'turn' per non-empty line (lines often look like 'Caller: ...')."""
    return [ln.strip() for ln in (transcript or "").splitlines() if ln.strip()]


@dataclass
class StreamStep:
    turn_index: int
    turn_text: str
    cumulative_text: str
    new_detections: List[dict]
    risk: RiskState
    engine: str
    latency_ms: float


def analyze_full(transcript: str, engine: str = "auto") -> dict:
    """Classify the entire transcript at once and score it."""
    t0 = time.perf_counter()
    result = classify(transcript, engine=engine)
    risk = score_detections(result["detections"])
    return {
        "detections": result["detections"],
        "engine": result["engine"],
        "error": result.get("error"),
        "risk": risk,
        "latency_ms": (time.perf_counter() - t0) * 1000.0,
    }


def stream_analyze(transcript: str, engine: str = "auto",
                   aggregator: Optional[RiskAggregator] = None) -> Iterator[StreamStep]:
    """
    Yield a StreamStep per line, classifying each new line and accumulating risk.
    The UI sleeps between steps to make the escalation legible to a human judge.
    """
    agg = aggregator or RiskAggregator()
    turns = split_turns(transcript)
    cumulative = ""
    for i, turn in enumerate(turns):
        cumulative = (cumulative + "\n" + turn).strip()
        t0 = time.perf_counter()
        res = classify(turn, engine=engine)
        risk = agg.update(res["detections"])
        yield StreamStep(
            turn_index=i,
            turn_text=turn,
            cumulative_text=cumulative,
            new_detections=res["detections"],
            risk=risk,
            engine=res["engine"],
            latency_ms=(time.perf_counter() - t0) * 1000.0,
        )
