import json

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.models.alert import Alert
from app.models.chunk import Chunk
from app.models.contradiction import Contradiction
from app.models.coverage_gap import CoverageGap
from app.models.document import Document
from app.models.evaluation import RetrievalTest
from app.models.report import ScanReport
from app.utils.time import utc_now


ACTIVE_DOCUMENT_FILTER = Document.status != "archived"


def active_alerts_query(db: Session):
    return (
        db.query(Alert)
        .outerjoin(Document, Alert.document_id == Document.id)
        .filter(or_(Alert.document_id.is_(None), ACTIVE_DOCUMENT_FILTER))
    )


def active_reports_query(db: Session):
    return db.query(ScanReport).join(Document).filter(ACTIVE_DOCUMENT_FILTER)


def _risk_level(freshness_score: float, contradictions: int, gaps: int, stale_chunks: int) -> str:
    if contradictions > 0 or freshness_score < 40 or stale_chunks > 10:
        return "high"
    if gaps > 0 or freshness_score < 70 or stale_chunks > 0:
        return "medium"
    return "low"


def _recommended_actions(
    document: Document,
    stale_chunks: int,
    contradictions: int,
    gaps: int,
) -> list[str]:
    actions: list[str] = []
    if stale_chunks:
        actions.append(f"Review and deactivate {stale_chunks} stale chunks after approval.")
    if contradictions:
        actions.append("Resolve contradictions between old and latest document versions.")
    if gaps:
        actions.append("Add missing source material for detected coverage gaps.")
    if document.freshness_score < 70:
        actions.append(f"Re-index {document.title} and verify vector search quality.")
    if not actions:
        actions.append("No immediate action required; continue scheduled monitoring.")
    return actions


def _create_report_alert(db: Session, document: Document, risk: str, summary: str) -> None:
    if risk == "low":
        return
    db.add(
        Alert(
            document_id=document.id,
            alert_type="scan_report",
            severity=risk,
            title=f"{risk.title()} freshness risk: {document.title}",
            description=summary,
            suggested_action="Open the scan report and review recommended actions.",
        )
    )


def generate_report(
    db: Session,
    document_id: str,
    retrieval_health_score: float,
) -> ScanReport:
    document = db.get(Document, document_id)
    if not document:
        raise ValueError("Document not found")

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
    risk = _risk_level(document.freshness_score, contradictions, gaps, stale_chunks)
    summary = (
        f"{document.title} scan completed with freshness score {document.freshness_score:.1f}. "
        f"Found {stale_chunks} stale chunks, {contradictions} contradictions, "
        f"and {gaps} coverage gaps."
    )
    actions = _recommended_actions(document, stale_chunks, contradictions, gaps)
    report = ScanReport(
        document_id=document_id,
        risk_level=risk,
        freshness_score=document.freshness_score,
        retrieval_health_score=retrieval_health_score,
        total_stale_chunks=stale_chunks,
        total_contradictions=contradictions,
        total_coverage_gaps=gaps,
        summary=summary,
        recommended_actions=json.dumps(actions),
    )
    db.add(report)
    _create_report_alert(db, document, risk, summary)
    db.commit()
    db.refresh(report)
    return report


def get_dashboard_summary(db: Session) -> dict:
    total_documents = db.query(Document).filter(ACTIVE_DOCUMENT_FILTER).count()
    total_chunks = db.query(Chunk).join(Document).filter(ACTIVE_DOCUMENT_FILTER).count()
    stale_chunks = (
        db.query(Chunk)
        .join(Document)
        .filter(ACTIVE_DOCUMENT_FILTER, Chunk.is_stale.is_(True))
        .count()
    )
    contradictions = (
        db.query(Contradiction)
        .join(Document)
        .filter(ACTIVE_DOCUMENT_FILTER, Contradiction.status == "open")
        .count()
    )
    coverage_gaps = (
        db.query(CoverageGap)
        .join(Document)
        .filter(ACTIVE_DOCUMENT_FILTER, CoverageGap.status == "open")
        .count()
    )
    average_freshness = (
        db.query(func.avg(Document.freshness_score))
        .filter(ACTIVE_DOCUMENT_FILTER)
        .scalar()
        or 0
    )
    retrieval_health = (
        active_reports_query(db).with_entities(func.avg(ScanReport.retrieval_health_score)).scalar()
        or 0
    )
    latest_alerts = (
        active_alerts_query(db).order_by(Alert.created_at.desc()).limit(8).all()
    )
    latest_reports = (
        active_reports_query(db).order_by(ScanReport.created_at.desc()).limit(5).all()
    )
    return {
        "total_documents": total_documents,
        "total_chunks": total_chunks,
        "average_freshness_score": round(float(average_freshness), 2),
        "stale_chunks": stale_chunks,
        "contradictions": contradictions,
        "coverage_gaps": coverage_gaps,
        "retrieval_health_score": round(float(retrieval_health), 2),
        "latest_alerts": latest_alerts,
        "latest_reports": latest_reports,
    }


def freshness_trends(db: Session) -> list[dict]:
    reports = active_reports_query(db).order_by(ScanReport.created_at.asc()).all()
    return [
        {
            "date": report.created_at.date().isoformat(),
            "freshness_score": report.freshness_score,
            "risk_level": report.risk_level,
            "document_id": report.document_id,
        }
        for report in reports
    ]


def retrieval_health(db: Session) -> dict:
    tests = (
        db.query(RetrievalTest)
        .join(Document, RetrievalTest.document_id == Document.id)
        .filter(ACTIVE_DOCUMENT_FILTER)
        .order_by(RetrievalTest.created_at.desc())
        .limit(50)
        .all()
    )
    if not tests:
        return {"score": 0, "tests": []}
    score = sum(
        (0.40 * test.relevance_score)
        + (0.30 * test.freshness_score)
        + (0.20 * test.groundedness_score)
        for test in tests
    ) / len(tests)
    return {
        "score": round(score, 2),
        "tests": tests,
        "generated_at": utc_now().isoformat(),
    }
