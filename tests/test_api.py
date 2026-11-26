from fastapi.testclient import TestClient

from app.guardrails import validate_llm_output
from app.logproc import extract_signals
from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["runbooks"] >= 8


def test_triage_oom_grounded_in_runbook():
    logs = "ERROR worker killed: out of memory\nOOMKilled exit code 137\nOOMKilled exit code 137"
    r = client.post("/triage", json={"service": "payments", "logs": logs}).json()
    assert r["sources"][0]["runbook"] == "memory-oom"
    assert r["steps"] and r["mode"] == "extractive"


def test_gibberish_is_refused():
    r = client.post("/triage", json={"logs": "lorem ipsum banana xyzzy quux"}).json()
    assert r["mode"] == "insufficient_data" and r["sources"] == []


def test_webhook_groups_by_service():
    payload = {"alerts": [
        {"labels": {"alertname": "DiskFull", "service": "ingest"}, "annotations": {"description": "No space left on device /var"}},
        {"labels": {"alertname": "DiskFull", "service": "ingest"}, "annotations": {"description": "disk usage 100%"}},
        {"labels": {"alertname": "Cert", "service": "api"}, "annotations": {"description": "certificate has expired"}},
    ]}
    r = client.post("/webhook/alert", json=payload).json()
    assert len(r) == 2


def test_dedupes_repeated_lines():
    s = extract_signals("ERROR timeout 1\nERROR timeout 2\nERROR timeout 3\ninfo ok")
    assert s.top_lines[0][1] == 3


def test_guardrail_rejects_uncited_runbook():
    bad = {"summary": "x", "severity": "high", "probable_cause": "y", "steps": ["a"], "cited_runbooks": ["made-up"]}
    try:
        validate_llm_output(bad, ["memory-oom"])
        assert False
    except ValueError:
        pass
