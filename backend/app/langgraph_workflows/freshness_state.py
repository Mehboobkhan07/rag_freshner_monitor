from typing import Any, TypedDict


class FreshnessState(TypedDict, total=False):
    document_id: str
    document_text: str
    chunks: list[Any]
    source_status: dict[str, Any]
    index_audit: dict[str, Any]
    similar_chunks: list[Any]
    stale_chunks: list[Any]
    contradictions: list[Any]
    coverage_gaps: list[Any]
    retrieval_tests: list[Any]
    retrieval_health_score: float
    alerts: list[Any]
    final_report: dict[str, Any]

