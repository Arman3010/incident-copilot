from typing import List, Optional
from pydantic import BaseModel, Field


class TriageRequest(BaseModel):
    service: Optional[str] = None
    logs: str = Field(min_length=1, max_length=200_000)


class Source(BaseModel):
    runbook: str
    title: str
    score: float


class TriageResponse(BaseModel):
    incident_id: str
    service: Optional[str]
    mode: str  # "llm" | "extractive" | "insufficient_data"
    severity: str
    summary: str
    probable_cause: str
    steps: List[str]
    sources: List[Source]
    latency_ms: float


class Alert(BaseModel):
    labels: dict = {}
    annotations: dict = {}


class WebhookPayload(BaseModel):
    alerts: List[Alert]
