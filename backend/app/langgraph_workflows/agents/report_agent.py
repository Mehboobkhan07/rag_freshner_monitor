import json

from sqlalchemy.orm import Session

from app.langgraph_workflows.freshness_state import FreshnessState
from app.services.report_service import generate_report


def report_agent(state: FreshnessState, db: Session) -> FreshnessState:
    report = generate_report(
        db,
        state["document_id"],
        retrieval_health_score=state.get("retrieval_health_score", 0),
    )
    return {
        **state,
        "final_report": {
            "id": report.id,
            "risk_level": report.risk_level,
            "freshness_score": report.freshness_score,
            "retrieval_health_score": report.retrieval_health_score,
            "total_stale_chunks": report.total_stale_chunks,
            "total_contradictions": report.total_contradictions,
            "total_coverage_gaps": report.total_coverage_gaps,
            "summary": report.summary,
            "recommended_actions": json.loads(report.recommended_actions),
        },
    }

