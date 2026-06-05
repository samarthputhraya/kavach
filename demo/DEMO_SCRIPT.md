# Kavach — 3-minute demo & pitch script

## The one-breath demo

Play a Hindi/Hinglish "CBI digital-arrest" call → the screen transcribes live →
tactic chips light up (**Authority → Threat → Isolation → Urgency → fake "RBI
escrow" payment**) → the risk meter climbs green → red → a calm Hindi voice warns
the victim → a mock SMS hits the "son's" phone. Then play a normal delivery call →
it stays green. That proves it reads *intent*, not keywords.

## Setup before you present (2 min)

1. `streamlit run app.py` — leave it open at `localhost:8501`.
2. Sidebar: source = **Demo call**, mode = **▶ Live**, speed ≈ 0.8s, warning
   language = **Hindi**, "Speak the warning aloud" = on.
3. Works with **no keys**. If you added keys, the sidebar badges are green and the
   brain shows `llm` — mention that, but the demo is identical either way.

## Run of show (3 min)

**0:00 — Problem (20s).** "Elderly and non-English Indians can't spot a 'digital
arrest' or fake-KYC scam mid-call. Cyber fraud cost Indians tens of thousands of
crores last year. Truecaller flags the *number*; nobody reads the *conversation*
in an Indian language. Kavach does."

**0:20 — Scam demo (60s).** Select **"🚨 Scam — CBI digital arrest"**, press
**Analyze call**. Narrate as chips light up: "It hears a CBI officer — authority.
Now a threat of arrest. Now isolation: 'don't tell anyone'. The meter just hit
DANGER." The Hindi warning plays; point to the **guardian SMS** panel: "and the
son just got alerted."

**1:20 — Benign demo (40s).** Select **"✅ Benign — Amazon delivery"**, Analyze.
"Same engine, ordinary delivery call — it stays green. No false alarm. That's the
hard part, and why this isn't keyword spam."

**2:00 — Credibility (40s).** Open `eval/results.md` (or run
`python eval/run_eval.py`): "On 80 labelled calls, recall 0.91 on the scam class —
we optimise recall because a missed scam is the costly error — precision 0.98,
millisecond latency. Inference-only: nothing is trained, every piece runs on a
free tier."

**2:40 — Close (20s).** "Kavach turns a live scam call into a warning the victim
hears and a family member who can intervene. Hang up. Call 1930."

## Adversarial Q&A — quick answers

- **"Isn't this just keywords?"** The benign delivery call contains 'parcel',
  'payment', 'UPI' and stays green. The deterministic aggregator needs *combinations*
  and an escalation slope; the LLM brain reads context. Show the eval precision.
- **"What about latency / real-time?"** Groq is sub-second; rule-based is ~3 ms.
  The meter updates per utterance.
- **"Privacy?"** Inference-only, no training on user calls; keys are the user's;
  guardian alert is opt-in. On-device STT is the productisation path.
- **"Did you train a model?"** No — and that's deliberate. Inference over strong
  hosted models is the right call for 3 days and keeps it explainable.
- **"False positives?"** Reported honestly in `eval/results.md` (1/36 benign at
  the chosen operating point). The risk aggregator is auditable, not a black box.

## Definition of done (tick before presenting)

- [x] Scam transcript → live transcript → ≥3 tactic chips with evidence → DANGER →
      Hindi voice warning → mock guardian SMS.
- [x] Benign transcript → stays green.
- [x] Eval dashboard: P/R/F1 + confusion matrix + latency, recall ≥ 0.90.
- [x] Runs locally with no keys (offline fallback).
- [ ] (Optional) Deployed to Streamlit Cloud / HF Spaces — **human-approved**.
- [ ] (Day-3 human) 90-sec `backup_demo.mp4` recorded on the laptop.
- [ ] (Day-3 human) 10-slide deck + one-page handout.
- [x] `.env` git-ignored; no secrets in the repo; free tiers only.

## Backup plan (Wi-Fi / API failure)

The text-transcript demo path needs **no network and no keys** — it cannot be
broken by venue Wi-Fi. Keep this `demo/` folder and the rule-based brain as the
guaranteed fallback. Record the 90-sec video as a last resort.

## Real audio (optional)

`demo/*.txt` are the demo calls (transcripts). To demo *audio* transcription,
add a short Hindi `scam_hindi.mp3` and use the sidebar **Upload audio** option
(needs a Sarvam or Groq key). Not required — the transcript path is more robust
for a live stage.
