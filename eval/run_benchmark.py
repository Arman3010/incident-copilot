"""Evaluate retrieval and abstention on a separate, manually reviewable benchmark."""
import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import config  # noqa: E402
from app.logproc import extract_signals  # noqa: E402
from app.retriever import Retriever  # noqa: E402
from app.triage import triage  # noqa: E402

DATA = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "benchmark_incidents.json"
if not DATA.is_absolute():
    DATA = ROOT / DATA
incidents = json.loads(DATA.read_text(encoding="utf-8-sig"))
if not incidents:
    raise SystemExit("Benchmark contains no incidents")

setup_start = time.perf_counter()
retriever = Retriever(config.RUNBOOK_DIR, config.RETRIEVER_BACKEND)
setup_ms = (time.perf_counter() - setup_start) * 1000

matched = [i for i in incidents if i["expected"] != "none"]
unmatched = [i for i in incidents if i["expected"] == "none"]
top1 = top3 = correct_abstain = false_accept = operational_correct = 0
latencies = []
for inc in incidents:
    hits = retriever.search(extract_signals(inc["logs"]).query, k=3)
    ids = [h.runbook.id for h in hits]
    if inc["expected"] != "none":
        top1 += bool(ids) and ids[0] == inc["expected"]
        top3 += inc["expected"] in ids
    response = triage(inc["service"], inc["logs"], retriever)
    latencies.append(response.latency_ms)
    if inc["expected"] == "none":
        is_correct = response.mode == "insufficient_data"
        correct_abstain += is_correct
        false_accept += not is_correct
    else:
        is_correct = response.mode != "insufficient_data" and bool(response.sources) and response.sources[0].runbook == inc["expected"]
    operational_correct += is_correct
    if not is_correct:
        print(f"MISS {inc['service']}: expected={inc['expected']} mode={response.mode} retrieved={ids}")

latencies.sort()
def p95(values):
    return values[int(0.95 * (len(values) - 1))]

print(f"\nBenchmark: {DATA.name}  incidents={len(incidents)}  backend={config.RETRIEVER_BACKEND}/{config.LLM_BACKEND}")
print(f"Retriever setup/index time: {setup_ms:.1f} ms (excluded from per-incident latency)")
if matched:
    print(f"Matched cases: {len(matched)}  retrieval top-1: {top1 / len(matched):.1%}  top-3: {top3 / len(matched):.1%}")
if unmatched:
    print(f"No-runbook cases: {len(unmatched)}  correct abstentions: {correct_abstain}/{len(unmatched)}  false accepts: {false_accept}")
print(f"Overall triage decision accuracy: {operational_correct / len(incidents):.1%} ({operational_correct}/{len(incidents)})")
print(f"Latency p50: {statistics.median(latencies):.1f} ms  p95: {p95(latencies):.1f} ms")
