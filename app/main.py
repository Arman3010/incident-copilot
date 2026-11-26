import statistics
from collections import defaultdict
from functools import lru_cache
from typing import List

from fastapi import FastAPI

from . import config
from .retriever import Retriever
from .schemas import TriageRequest, TriageResponse, WebhookPayload
from .triage import triage

app = FastAPI(title="AI Incident Triage Copilot")
STATS = {"requests": 0, "modes": defaultdict(int), "latencies": []}


@lru_cache(maxsize=1)
def get_retriever() -> Retriever:
    return Retriever(config.RUNBOOK_DIR, config.RETRIEVER_BACKEND)


def _record(resp: TriageResponse):
    STATS["requests"] += 1
    STATS["modes"][resp.mode] += 1
    STATS["latencies"].append(resp.latency_ms)


@app.get("/health")
def health():
    return {"status": "ok", "runbooks": len(get_retriever().books), "llm_backend": config.LLM_BACKEND}


@app.post("/triage", response_model=TriageResponse)
def post_triage(req: TriageRequest):
    resp = triage(req.service, req.logs, get_retriever())
    _record(resp)
    return resp


@app.post("/webhook/alert", response_model=List[TriageResponse])
def webhook(payload: WebhookPayload):
    """Accepts Alertmanager-style alerts, groups them per service, triages each group."""
    groups = defaultdict(list)
    for a in payload.alerts:
        svc = a.labels.get("service", "unknown")
        groups[svc].append(f"{a.labels.get('alertname', '')} {a.annotations.get('description', '')}")
    out = []
    for svc, texts in groups.items():
        resp = triage(svc, "\n".join(texts), get_retriever())
        _record(resp)
        out.append(resp)
    return out


@app.get("/metrics")
def metrics():
    lat = sorted(STATS["latencies"])
    return {
        "requests": STATS["requests"],
        "modes": dict(STATS["modes"]),
        "latency_ms_p50": statistics.median(lat) if lat else None,
        "latency_ms_p95": lat[int(0.95 * (len(lat) - 1))] if lat else None,
    }
