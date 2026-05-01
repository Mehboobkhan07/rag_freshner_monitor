from pydantic import BaseModel


class FreshnessScanResponse(BaseModel):
    document_id: str
    report_id: str | None = None
    freshness_score: float
    stale_chunks: int
    contradictions: int
    coverage_gaps: int
    retrieval_health_score: float
    risk_level: str
    summary: str
    recommended_actions: list[str]


class FreshnessStatusResponse(BaseModel):
    document_id: str
    freshness_score: float
    stale_chunks: int
    contradictions: int
    coverage_gaps: int
    last_checked_at: str | None = None

