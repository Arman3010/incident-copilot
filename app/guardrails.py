from typing import List

SEVERITIES = {"low", "medium", "high", "critical"}


class InsufficientData(Exception):
    pass


def validate_llm_output(out: dict, allowed_runbooks: List[str]) -> dict:
    """Reject any LLM answer that is not grounded in the retrieved runbooks."""
    if out.get("insufficient_data") is True:
        raise InsufficientData()
    for key in ("summary", "severity", "probable_cause", "steps", "cited_runbooks"):
        if key not in out:
            raise ValueError(f"missing key: {key}")
    if str(out["severity"]).lower() not in SEVERITIES:
        raise ValueError("bad severity")
    steps = out["steps"]
    if not isinstance(steps, list) or not steps or not all(isinstance(s, str) for s in steps):
        raise ValueError("bad steps")
    cited = out["cited_runbooks"]
    if not isinstance(cited, list) or not cited or any(c not in allowed_runbooks for c in cited):
        raise ValueError("answer cites a runbook that was not retrieved")
    out["severity"] = str(out["severity"]).lower()
    out["steps"] = steps[:8]
    return out
