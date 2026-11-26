"""Sweep backend-specific abstention thresholds on a validation JSON file.

Usage: python eval/sweep_thresholds.py data/validation_incidents.json
Each item needs service, logs, and expected (a runbook id or "none").
Use a separate validation set here; keep the final benchmark untouched.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import config  # noqa: E402
from app.logproc import extract_signals  # noqa: E402
from app.retriever import Retriever  # noqa: E402

if len(sys.argv) != 2:
    raise SystemExit("Usage: python eval/sweep_thresholds.py data/validation_incidents.json")
path = Path(sys.argv[1])
if not path.is_absolute():
    path = ROOT / path
incidents = json.loads(path.read_text(encoding="utf-8-sig"))
if not incidents:
    raise SystemExit("Validation set is empty")
if not any(item["expected"] == "none" for item in incidents) or not any(item["expected"] != "none" for item in incidents):
    raise SystemExit('Validation set must include both matching labels and expected="none" cases')

retriever = Retriever(config.RUNBOOK_DIR, config.RETRIEVER_BACKEND)
rows = []
for incident in incidents:
    hits = retriever.search(extract_signals(incident["logs"]).query, k=1)
    if not hits:
        rows.append((0.0, None, incident["expected"]))
    else:
        rows.append((hits[0].score, hits[0].runbook.id, incident["expected"]))

unique_scores = sorted({row[0] for row in rows})
thresholds = [unique_scores[0]]
thresholds.extend((left + right) / 2 for left, right in zip(unique_scores, unique_scores[1:]))
margin = max(1e-6, abs(unique_scores[-1]) * 1e-6)
thresholds.append(unique_scores[-1] + margin)
matched_n = sum(expected != "none" for _, _, expected in rows)
no_match_n = len(rows) - matched_n
print(f"Validation: {path.name}  backend={config.RETRIEVER_BACKEND}  matched={matched_n}  no-match={no_match_n}")
print("threshold       matched_correct  matched_answered  no_match_abstained  total_correct  balanced_accuracy")
best = None
for threshold in thresholds:
    matched_correct = sum(1 for score, got, expected in rows if expected != "none" and score >= threshold and got == expected)
    matched_answered = sum(1 for score, _, expected in rows if expected != "none" and score >= threshold)
    no_match_abstained = sum(1 for score, _, expected in rows if expected == "none" and score < threshold)
    total_correct = matched_correct + no_match_abstained
    balanced = 0.5 * (matched_correct / matched_n + no_match_abstained / no_match_n)
    print(f"{threshold:12.8f}  {matched_correct:>3}/{matched_n:<3}           {matched_answered:>3}/{matched_n:<3}          {no_match_abstained:>3}/{no_match_n:<3}            {total_correct:>3}/{len(rows):<3}         {balanced:.1%}")
    candidate = (balanced, matched_correct / matched_n, threshold)
    if best is None or candidate > best:
        best = candidate
print(f"Suggested validation threshold: {best[2]:.8f} (set MIN_SCORE_{config.RETRIEVER_BACKEND.upper()} to this value, then evaluate once on the untouched benchmark)")
