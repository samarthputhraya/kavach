# Kavach — Evaluation Results

*Engine:* `rule` &nbsp;·&nbsp; *Dataset:* 80 transcripts (44 scam / 36 benign) &nbsp;·&nbsp; recall target ≥ 0.90

> Inference-only prototype on a small, partly-synthetic Hinglish set. Numbers are indicative, not a production validation.

## Scam-class detection (chosen threshold)

**DANGER threshold = score ≥ 20** (selected for recall ≥ 0.90, best F1)

| Metric | Value |
|---|---|
| Precision | 0.98 |
| **Recall (scam)** | **0.91** |
| F1 | 0.94 |
| False positives (benign flagged) | 1 / 36 (3%) |

## Confusion matrix

| | pred SCAM | pred BENIGN |
|---|---|---|
| **actual SCAM** | 40 (TP) | 4 (FN) |
| **actual BENIGN** | 1 (FP) | 35 (TN) |

## Per-tactic detection (micro-averaged)

| Metric | Value |
|---|---|
| Tactic precision | 0.79 |
| Tactic recall | 0.65 |
| Tactic F1 | 0.71 |

## Latency (end-to-end per transcript)

| Metric | Value |
|---|---|
| Median | 3 ms |
| p90 | 4 ms |

## Threshold sweep

| score ≥ T | precision | recall | F1 | FP |
|---|---|---|---|---|
| 20 | 0.98 | 0.91 | 0.94 | 1 ⬅ chosen |
| 25 | 0.98 | 0.91 | 0.94 | 1 |
| 30 | 0.98 | 0.91 | 0.94 | 1 |
| 35 | 0.97 | 0.73 | 0.83 | 1 |
| 40 | 1.00 | 0.66 | 0.79 | 0 |
| 45 | 1.00 | 0.66 | 0.79 | 0 |
| 50 | 1.00 | 0.50 | 0.67 | 0 |
| 55 | 1.00 | 0.45 | 0.62 | 0 |
| 60 | 1.00 | 0.36 | 0.53 | 0 |
| 65 | 1.00 | 0.36 | 0.53 | 0 |
| 70 | 1.00 | 0.23 | 0.37 | 0 |

## Errors at chosen threshold

- Missed scams (FN): s025, s032, s037, s044
- False alarms (FP): b016
