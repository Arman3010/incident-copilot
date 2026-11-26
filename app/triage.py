import logging
import re
import time
import uuid
from typing import Optional

from . import config
from .guardrails import InsufficientData, validate_llm_output
from .logproc import extract_signals
from .retriever import Retriever
from .schemas import Source, TriageResponse

log = logging.getLogger("triage")

SYSTEM = (
    "You are an SRE incident assistant. Use ONLY the runbooks provided; never invent steps. "
    "If the runbooks do not explain the incident, set insufficient_data to true. "
    'Reply with JSON: {"summary": str, "severity": "low|medium|high|critical", '
    '"probable_cause": str, "steps": [str], "cited_runbooks": [runbook ids], "insufficient_data": bool}'
)


def _bullets(text: str):
    return [re.sub(r"^(\d+\.|-)\s*", "", l.strip()) for l in text.splitlines() if re.match(r"^\s*(\d+\.|-)\s+", l)]


def _extractive(service, signals, hits):
    top = hits[0].runbook
    causes = _bullets(top.sections.get("Likely causes", ""))
    steps = _bullets(top.sections.get("Remediation", "")) or ["Escalate to the on-call engineer."]
    sample = signals.top_lines[0][0] if signals.top_lines else ""
    return {
        "summary": f"{service or 'Service'}: logs match '{top.title}' ({signals.error_count} error lines). Top signal: {sample[:120]}",
        "severity": top.severity,
        "probable_cause": causes[0] if causes else "See runbook.",
        "steps": steps[:8],
    }


def _llm(service, signals, hits):
    from . import llm

    context = "\n\n".join(f"[{h.runbook.id}] {h.runbook.title}\n{h.runbook.full_text()}" for h in hits)
    lines = "\n".join(f"({n}x) {l}" for l, n in signals.top_lines)
    user = f"Service: {service or 'unknown'}\n\nLog signals:\n{lines}\n\nRunbooks:\n{context}"
    return validate_llm_output(llm.generate_json(SYSTEM, user), [h.runbook.id for h in hits])


def triage(service: Optional[str], logs: str, retriever: Retriever) -> TriageResponse:
    t0 = time.perf_counter()
    signals = extract_signals(logs)
    hits = retriever.search(signals.query, k=3)

    def build(mode, data, used):
        return TriageResponse(
            incident_id=uuid.uuid4().hex[:8],
            service=service,
            mode=mode,
            severity=data["severity"],
            summary=data["summary"],
            probable_cause=data["probable_cause"],
            steps=data["steps"],
            sources=[Source(runbook=h.runbook.id, title=h.runbook.title, score=round(h.score, 3)) for h in used],
            latency_ms=round((time.perf_counter() - t0) * 1000, 1),
        )

    insufficient = {
        "severity": "unknown",
        "summary": "No runbook matches these logs with enough confidence.",
        "probable_cause": "Unknown",
        "steps": ["Escalate to the on-call engineer and attach the raw logs."],
    }
    if not hits or hits[0].score < config.MIN_SCORE:
        return build("insufficient_data", insufficient, [])

    if config.LLM_BACKEND == "ollama":
        try:
            return build("llm", _llm(service, signals, hits), hits)
        except InsufficientData:
            return build("insufficient_data", insufficient, [])
        except Exception as e:  # Ollama down, bad JSON, ungrounded answer -> safe fallback
            log.warning("LLM path failed (%s); using extractive fallback", e)
    return build("extractive", _extractive(service, signals, hits), hits[:1])
