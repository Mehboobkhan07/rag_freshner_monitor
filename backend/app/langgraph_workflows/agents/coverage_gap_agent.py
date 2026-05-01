from sqlalchemy.orm import Session

from app.langgraph_workflows.freshness_state import FreshnessState
from app.services.coverage_gap_service import detect_coverage_gaps


def coverage_gap_agent(state: FreshnessState, db: Session) -> FreshnessState:
    gaps = detect_coverage_gaps(db, state["document_id"])
    return {**state, "coverage_gaps": gaps}

