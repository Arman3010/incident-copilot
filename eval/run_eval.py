"""Evaluate retrieval accuracy and latency on labelled incidents.
Usage: LLM_BACKEND=none python eval/run_eval.py
"""
import json
import os
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import config  # noqa: E402
from app.logproc import extract_signals  # noqa: E402
from app.retriever import Retriever  # noqa: E402
from app.triage import triage  # noqa: E402

data = json.load(open("data/incidents.json"))
retriever = Retriever(config.RUNBOOK_DIR, config.RETRIEVER_BACKEND)

top1 = top3 = 0
lat = []
for inc in data:
    t0 = time.perf_counter()
    hits = retriever.search(extract_signals(inc["logs"]).query, k=3)
    ids = [h.runbook.id for h in hits]
    top1 += ids[0] == inc["expected"]
    top3 += inc["expected"] in ids
    if ids[0] != inc["expected"]:
        print(f"MISS {inc['service']}: expected {inc['expected']}, got {ids}")
    resp = triage(inc["service"], inc["logs"], retriever)
    lat.append(resp.latency_ms)

n = len(data)
lat.sort()
print(f"\nIncidents: {n}  backend={config.RETRIEVER_BACKEND}/{config.LLM_BACKEND}")
print(f"Top-1 accuracy: {top1 / n:.0%}   Top-3 accuracy: {top3 / n:.0%}")
print(f"Latency p50: {statistics.median(lat):.1f} ms   p95: {lat[int(0.95 * (n - 1))]:.1f} ms")
if top1 / n < 0.8:
    sys.exit("Top-1 accuracy below 80% threshold")
