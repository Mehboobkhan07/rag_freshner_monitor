from sqlalchemy.orm import Session

from app.langgraph_workflows.freshness_state import FreshnessState
from app.models.chunk import Chunk
from app.services.freshness_service import calculate_document_freshness


def freshness_scoring_agent(state: FreshnessState, db: Session) -> FreshnessState:
    score = calculate_document_freshness(db, state["document_id"])
    stale_chunks = (
        db.query(Chunk)
        .filter(Chunk.document_id == state["document_id"], Chunk.is_stale.is_(True))
        .all()
    )
    return {**state, "freshness_score": score, "stale_chunks": stale_chunks}

