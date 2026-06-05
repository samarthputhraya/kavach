"""
eval/run_eval.py
================
Kavach evaluation harness. Recall-first: a missed scam is the costly error.

Runs the classifier + deterministic aggregator over eval/dataset.jsonl, sweeps
the DANGER score threshold to hit recall >= 0.90 on the scam class, and writes a
one-screen report (eval/results.md) plus a confusion matrix and latency numbers.

Usage:
    python eval/run_eval.py                 # rule-based brain (no keys, free, reproducible)
    python eval/run_eval.py --engine auto   # use Groq/Gemini if keys are in .env
    python eval/run_eval.py --target 0.90   # recall target on the scam class

Run from the repo root (the folder that contains app.py and the kavach/ package).
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

# Make `import kavach` work when run as `python eval/run_eval.py` from repo root.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from kavach.classifier import classify           # noqa: E402
from kavach.aggregator import score_detections    # noqa: E402
from kavach.taxonomy import TACTIC_IDS, tactic_label  # noqa: E402

DATA = Path(__file__).parent / "dataset.jsonl"
OUT = Path(__file__).parent / "results.md"

THRESHOLDS = list(range(20, 75, 5))  # sweep 20..70 by 5


def load_dataset(path: Path):
    rows = []
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as e:
            print(f"  !! skipping malformed line {i}: {e}")
    return rows


def prf(tp, fp, fn):
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
    return prec, rec, f1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", default="rule", choices=["rule", "auto", "groq", "openai", "gemini"])
    ap.add_argument("--target", type=float, default=0.90, help="recall target on scam class")
    args = ap.parse_args()

    if not DATA.exists():
        print(f"Dataset not found: {DATA}\nAuthor eval/dataset.jsonl first.")
        sys.exit(1)

    rows = load_dataset(DATA)
    n = len(rows)
    n_scam = sum(1 for r in rows if r.get("label") == "scam")
    n_benign = n - n_scam
    print(f"Loaded {n} transcripts  ({n_scam} scam / {n_benign} benign)  engine={args.engine}")

    # Score every row once.
    scored = []
    latencies = []
    tac_tp = tac_fp = tac_fn = 0
    for r in rows:
        t0 = time.perf_counter()
        res = classify(r["text"], engine=args.engine)
        risk = score_detections(res["detections"])
        latencies.append((time.perf_counter() - t0) * 1000.0)

        gold = set(r.get("tactics", []) or [])
        pred = set(risk.present_tactics)
        tac_tp += len(gold & pred)
        tac_fp += len(pred - gold)
        tac_fn += len(gold - pred)

        scored.append({
            "id": r.get("id"), "label": r.get("label"), "category": r.get("category", ""),
            "score": risk.score, "band": risk.band, "y_true": 1 if r.get("label") == "scam" else 0,
        })

    # Sweep the threshold; pick the lowest T that reaches the recall target with best F1.
    sweep = []
    for T in THRESHOLDS:
        tp = sum(1 for s in scored if s["y_true"] == 1 and s["score"] >= T)
        fn = sum(1 for s in scored if s["y_true"] == 1 and s["score"] < T)
        fp = sum(1 for s in scored if s["y_true"] == 0 and s["score"] >= T)
        tn = sum(1 for s in scored if s["y_true"] == 0 and s["score"] < T)
        p, r_, f = prf(tp, fp, fn)
        sweep.append({"T": T, "tp": tp, "fp": fp, "fn": fn, "tn": tn, "p": p, "r": r_, "f1": f})

    hits = [s for s in sweep if s["r"] >= args.target]
    chosen = max(hits, key=lambda s: (s["f1"], -s["T"])) if hits else max(sweep, key=lambda s: s["r"])

    # Latency
    med = statistics.median(latencies) if latencies else 0.0
    p90 = statistics.quantiles(latencies, n=10)[8] if len(latencies) >= 10 else max(latencies, default=0.0)

    # Per-tactic micro metrics
    tp_p, tp_r, tp_f = prf(tac_tp, tac_fp, tac_fn)

    # ---- Report ----
    lines = []
    lines.append("# Kavach — Evaluation Results\n")
    lines.append(f"*Engine:* `{args.engine}` &nbsp;·&nbsp; *Dataset:* {n} transcripts "
                 f"({n_scam} scam / {n_benign} benign) &nbsp;·&nbsp; recall target ≥ {args.target:.2f}\n")
    lines.append("> Inference-only prototype on a small, partly-synthetic Hinglish set. "
                 "Numbers are indicative, not a production validation.\n")

    lines.append("## Scam-class detection (chosen threshold)\n")
    lines.append(f"**DANGER threshold = score ≥ {chosen['T']}** (selected for recall ≥ {args.target:.2f}, best F1)\n")
    lines.append("| Metric | Value |")
    lines.append("|---|---|")
    lines.append(f"| Precision | {chosen['p']:.2f} |")
    lines.append(f"| **Recall (scam)** | **{chosen['r']:.2f}** |")
    lines.append(f"| F1 | {chosen['f1']:.2f} |")
    lines.append(f"| False positives (benign flagged) | {chosen['fp']} / {n_benign} "
                 f"({chosen['fp']/n_benign*100:.0f}%) |" if n_benign else "| False positives | 0 |")
    lines.append("")

    lines.append("## Confusion matrix\n")
    lines.append("| | pred SCAM | pred BENIGN |")
    lines.append("|---|---|---|")
    lines.append(f"| **actual SCAM** | {chosen['tp']} (TP) | {chosen['fn']} (FN) |")
    lines.append(f"| **actual BENIGN** | {chosen['fp']} (FP) | {chosen['tn']} (TN) |")
    lines.append("")

    lines.append("## Per-tactic detection (micro-averaged)\n")
    lines.append("| Metric | Value |")
    lines.append("|---|---|")
    lines.append(f"| Tactic precision | {tp_p:.2f} |")
    lines.append(f"| Tactic recall | {tp_r:.2f} |")
    lines.append(f"| Tactic F1 | {tp_f:.2f} |")
    lines.append("")

    lines.append("## Latency (end-to-end per transcript)\n")
    lines.append("| Metric | Value |")
    lines.append("|---|---|")
    lines.append(f"| Median | {med:.0f} ms |")
    lines.append(f"| p90 | {p90:.0f} ms |")
    lines.append("")

    lines.append("## Threshold sweep\n")
    lines.append("| score ≥ T | precision | recall | F1 | FP |")
    lines.append("|---|---|---|---|---|")
    for s in sweep:
        mark = " ⬅ chosen" if s["T"] == chosen["T"] else ""
        lines.append(f"| {s['T']} | {s['p']:.2f} | {s['r']:.2f} | {s['f1']:.2f} | {s['fp']}{mark} |")
    lines.append("")

    # Misclassified rows (useful for the Q&A and for honest reporting)
    fns = [s for s in scored if s["y_true"] == 1 and s["score"] < chosen["T"]]
    fps = [s for s in scored if s["y_true"] == 0 and s["score"] >= chosen["T"]]
    lines.append("## Errors at chosen threshold\n")
    lines.append(f"- Missed scams (FN): {', '.join(s['id'] for s in fns) or 'none'}")
    lines.append(f"- False alarms (FP): {', '.join(s['id'] for s in fps) or 'none'}")
    lines.append("")

    report = "\n".join(lines)
    OUT.write_text(report, encoding="utf-8")

    # Console summary
    print("\n" + "=" * 60)
    print(f"Recall (scam)  : {chosen['r']:.2f}   (target ≥ {args.target:.2f})  "
          f"{'PASS ✅' if chosen['r'] >= args.target else 'BELOW TARGET ❌'}")
    print(f"Precision      : {chosen['p']:.2f}")
    print(f"F1             : {chosen['f1']:.2f}")
    print(f"DANGER thresh  : score ≥ {chosen['T']}")
    print(f"Confusion      : TP={chosen['tp']} FN={chosen['fn']} FP={chosen['fp']} TN={chosen['tn']}")
    print(f"Latency median : {med:.0f} ms   p90: {p90:.0f} ms")
    print(f"Report written : {OUT}")
    print("=" * 60)

    # Non-zero exit if we failed the recall target (handy for qa-demo go/no-go).
    sys.exit(0 if chosen["r"] >= args.target else 2)


if __name__ == "__main__":
    main()
