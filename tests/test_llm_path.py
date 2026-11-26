"""LLM path tested with a fake Ollama so CI needs no model."""
from app import config, llm
from app.main import get_retriever
from app.triage import triage

LOGS = "ERROR killed: out of memory\nOOMKilled exit code 137"


def test_llm_answer_used_when_grounded(monkeypatch):
    monkeypatch.setattr(config, "LLM_BACKEND", "ollama")
    monkeypatch.setattr(llm, "generate_json", lambda s, u: {
        "summary": "Pod OOM killed", "severity": "critical", "probable_cause": "leak",
        "steps": ["Raise memory limit"], "cited_runbooks": ["memory-oom"], "insufficient_data": False})
    r = triage("svc", LOGS, get_retriever())
    assert r.mode == "llm" and r.severity == "critical"


def test_hallucinated_citation_falls_back(monkeypatch):
    monkeypatch.setattr(config, "LLM_BACKEND", "ollama")
    monkeypatch.setattr(llm, "generate_json", lambda s, u: {
        "summary": "x", "severity": "high", "probable_cause": "y",
        "steps": ["z"], "cited_runbooks": ["invented"], "insufficient_data": False})
    assert triage("svc", LOGS, get_retriever()).mode == "extractive"


def test_ollama_down_falls_back(monkeypatch):
    monkeypatch.setattr(config, "LLM_BACKEND", "ollama")
    def boom(s, u): raise ConnectionError("ollama down")
    monkeypatch.setattr(llm, "generate_json", boom)
    assert triage("svc", LOGS, get_retriever()).mode == "extractive"


def test_model_can_refuse(monkeypatch):
    monkeypatch.setattr(config, "LLM_BACKEND", "ollama")
    monkeypatch.setattr(llm, "generate_json", lambda s, u: {"insufficient_data": True})
    assert triage("svc", LOGS, get_retriever()).mode == "insufficient_data"
