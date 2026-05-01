from datetime import datetime

from pydantic import BaseModel, ConfigDict


class AlertRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    document_id: str | None = None
    alert_type: str
    severity: str
    title: str
    description: str
    suggested_action: str | None = None
    status: str
    created_at: datetime
    resolved_at: datetime | None = None


class ContradictionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    document_id: str
    chunk_a_id: str
    chunk_b_id: str
    topic: str
    severity: str
    explanation: str
    status: str
    created_at: datetime


class CoverageGapRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    document_id: str
    topic: str
    reason: str
    priority: str
    status: str
    created_at: datetime


class ScanReportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    document_id: str
    risk_level: str
    freshness_score: float
    retrieval_health_score: float
    total_stale_chunks: int
    total_contradictions: int
    total_coverage_gaps: int
    summary: str
    recommended_actions: str
    created_at: datetime

