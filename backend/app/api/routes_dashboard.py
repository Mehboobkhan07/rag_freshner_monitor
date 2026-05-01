from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.report_schema import AlertRead, ScanReportRead
from app.services.report_service import (
    freshness_trends,
    get_dashboard_summary,
    retrieval_health,
)


router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary")
def summary(db: Session = Depends(get_db)):
    data = get_dashboard_summary(db)
    data["latest_alerts"] = [
        AlertRead.model_validate(alert).model_dump(mode="json")
        for alert in data["latest_alerts"]
    ]
    data["latest_reports"] = [
        ScanReportRead.model_validate(report).model_dump(mode="json")
        for report in data["latest_reports"]
    ]
    return data


@router.get("/freshness-trends")
def trends(db: Session = Depends(get_db)):
    return freshness_trends(db)


@router.get("/retrieval-health")
def health(db: Session = Depends(get_db)):
    data = retrieval_health(db)
    data["tests"] = [
        {
            "id": test.id,
            "document_id": test.document_id,
            "query": test.query,
            "expected_topic": test.expected_topic,
            "relevance_score": test.relevance_score,
            "freshness_score": test.freshness_score,
            "groundedness_score": test.groundedness_score,
            "status": test.status,
            "created_at": test.created_at.isoformat(),
        }
        for test in data["tests"]
    ]
    return data
