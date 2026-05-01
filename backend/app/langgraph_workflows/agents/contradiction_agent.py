from sqlalchemy.orm import Session

from app.langgraph_workflows.freshness_state import FreshnessState
from app.services.contradiction_service import detect_document_contradictions


def contradiction_agent(state: FreshnessState, db: Session) -> FreshnessState:
    contradictions = detect_document_contradictions(db, state["document_id"])
    return {**state, "contradictions": contradictions}

