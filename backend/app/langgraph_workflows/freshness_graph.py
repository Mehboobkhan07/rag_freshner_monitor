from sqlalchemy.orm import Session

from app.langgraph_workflows.agents.contradiction_agent import contradiction_agent
from app.langgraph_workflows.agents.coverage_gap_agent import coverage_gap_agent
from app.langgraph_workflows.agents.freshness_scoring_agent import freshness_scoring_agent
from app.langgraph_workflows.agents.index_audit_agent import index_audit_agent
from app.langgraph_workflows.agents.report_agent import report_agent
from app.langgraph_workflows.agents.retrieval_eval_agent import retrieval_eval_agent
from app.langgraph_workflows.agents.source_monitor_agent import source_monitor_agent
from app.langgraph_workflows.freshness_state import FreshnessState


def _route_after_source_monitor(state: FreshnessState) -> str:
    return "index_audit" if state.get("source_status", {}).get("changed") else "retrieval_eval"


def _run_fallback(document_id: str, db: Session) -> FreshnessState:
    state: FreshnessState = {"document_id": document_id}
    state = source_monitor_agent(state, db)
    if _route_after_source_monitor(state) == "index_audit":
        state = index_audit_agent(state, db)
        state = freshness_scoring_agent(state, db)
        state = contradiction_agent(state, db)
        state = coverage_gap_agent(state, db)
    else:
        state = freshness_scoring_agent(state, db)
    state = retrieval_eval_agent(state, db)
    state = report_agent(state, db)
    return state


def run_freshness_workflow(document_id: str, db: Session) -> FreshnessState:
    try:
        from langgraph.graph import END, START, StateGraph
    except ImportError:
        return _run_fallback(document_id, db)

    graph = StateGraph(FreshnessState)
    graph.add_node("source_monitor", lambda state: source_monitor_agent(state, db))
    graph.add_node("index_audit", lambda state: index_audit_agent(state, db))
    graph.add_node("freshness_scoring", lambda state: freshness_scoring_agent(state, db))
    graph.add_node("contradiction", lambda state: contradiction_agent(state, db))
    graph.add_node("coverage_gap", lambda state: coverage_gap_agent(state, db))
    graph.add_node("retrieval_eval", lambda state: retrieval_eval_agent(state, db))
    graph.add_node("report", lambda state: report_agent(state, db))

    graph.add_edge(START, "source_monitor")
    graph.add_conditional_edges(
        "source_monitor",
        _route_after_source_monitor,
        {"index_audit": "index_audit", "retrieval_eval": "retrieval_eval"},
    )
    graph.add_edge("index_audit", "freshness_scoring")
    graph.add_edge("freshness_scoring", "contradiction")
    graph.add_edge("contradiction", "coverage_gap")
    graph.add_edge("coverage_gap", "retrieval_eval")
    graph.add_edge("retrieval_eval", "report")
    graph.add_edge("report", END)

    return graph.compile().invoke({"document_id": document_id})

