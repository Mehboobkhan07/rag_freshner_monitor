from sqlalchemy.orm import Session

from app.langgraph_workflows.freshness_state import FreshnessState
from app.services.retrieval_eval_service import (
    calculate_retrieval_health,
    run_retrieval_tests,
)


def retrieval_eval_agent(state: FreshnessState, db: Session) -> FreshnessState:
    tests = run_retrieval_tests(db, state["document_id"])
    score = calculate_retrieval_health(db, state["document_id"], tests)
    return {**state, "retrieval_tests": tests, "retrieval_health_score": score}

