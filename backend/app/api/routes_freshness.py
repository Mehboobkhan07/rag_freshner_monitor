from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.langgraph_workflows.freshness_graph import run_freshness_workflow
from app.models.chunk import Chunk
from app.models.contradiction import Contradiction
from app.models.coverage_gap import CoverageGap
from app.models.document import Document
from app.schemas.freshness_schema import FreshnessScanResponse, FreshnessStatusResponse


router = APIRouter(prefix="/freshness", tags=["freshness"])


def _response_from_state(state: dict) -> FreshnessScanResponse:
    report = state.get("final_report", {})
    return FreshnessScanResponse(
        document_id=state["document_id"],
        report_id=report.get("id"),
        freshness_score=report.get("freshness_score", state.get("freshness_score", 0)),
        stale_chunks=report.get("total_stale_chunks", len(state.get("stale_chunks", []))),
        contradictions=report.get("total_contradictions", len(state.get("contradictions", []))),
        coverage_gaps=report.get("total_coverage_gaps", len(state.get("coverage_gaps", []))),
        retrieval_health_score=report.get("retrieval_health_score", state.get("retrieval_health_score", 0)),
        risk_level=report.get("risk_level", "unknown"),
        summary=report.get("summary", ""),
        recommended_actions=report.get("recommended_actions", []),
    )


@router.post("/scan/{document_id}", response_model=FreshnessScanResponse)
def scan_document(document_id: str, db: Session = Depends(get_db)):
    if not db.get(Document, document_id):
        raise HTTPException(status_code=404, detail="Document not found")
    state = run_freshness_workflow(document_id, db)
    return _response_from_state(state)


@router.post("/scan-all", response_model=list[FreshnessScanResponse])
def scan_all(db: Session = Depends(get_db)):
    documents = db.query(Document).all()
    return [_response_from_state(run_freshness_workflow(document.id, db)) for document in documents]


@router.get("/status/{document_id}", response_model=FreshnessStatusResponse)
def freshness_status(document_id: str, db: Session = Depends(get_db)):
    document = db.get(Document, document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    stale_chunks = (
        db.query(Chunk)
        .filter(Chunk.document_id == document_id, Chunk.is_stale.is_(True))
        .count()
    )
    contradictions = (
        db.query(Contradiction)
        .filter(Contradiction.document_id == document_id, Contradiction.status == "open")
        .count()
    )
    gaps = (
        db.query(CoverageGap)
        .filter(CoverageGap.document_id == document_id, CoverageGap.status == "open")
        .count()
    )
    return FreshnessStatusResponse(
        document_id=document_id,
        freshness_score=document.freshness_score,
        stale_chunks=stale_chunks,
        contradictions=contradictions,
        coverage_gaps=gaps,
        last_checked_at=document.last_checked_at.isoformat() if document.last_checked_at else None,
    )
