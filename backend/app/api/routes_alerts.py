from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.alert import Alert
from app.schemas.report_schema import AlertRead
from app.services.report_service import active_alerts_query
from app.utils.time import utc_now


router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("", response_model=list[AlertRead])
def alerts(db: Session = Depends(get_db)):
    return active_alerts_query(db).order_by(Alert.created_at.desc()).all()


@router.get("/{alert_id}", response_model=AlertRead)
def alert_detail(alert_id: str, db: Session = Depends(get_db)):
    alert = db.get(Alert, alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    return alert


@router.patch("/{alert_id}/resolve", response_model=AlertRead)
def resolve_alert(alert_id: str, db: Session = Depends(get_db)):
    alert = db.get(Alert, alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.status = "resolved"
    alert.resolved_at = utc_now()
    db.commit()
    db.refresh(alert)
    return alert
