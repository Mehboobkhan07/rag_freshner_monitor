from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.report import ScanReport
from app.schemas.report_schema import ScanReportRead
from app.services.report_service import active_reports_query


router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("", response_model=list[ScanReportRead])
def reports(db: Session = Depends(get_db)):
    return active_reports_query(db).order_by(ScanReport.created_at.desc()).all()


@router.get("/document/{document_id}", response_model=list[ScanReportRead])
def document_reports(document_id: str, db: Session = Depends(get_db)):
    return (
        db.query(ScanReport)
        .filter(ScanReport.document_id == document_id)
        .order_by(ScanReport.created_at.desc())
        .all()
    )


@router.get("/{report_id}", response_model=ScanReportRead)
def report_detail(report_id: str, db: Session = Depends(get_db)):
    report = db.get(ScanReport, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return report
