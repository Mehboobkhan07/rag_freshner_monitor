from uuid import uuid4

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database import Base
from app.utils.time import utc_now


class ScanReport(Base):
    __tablename__ = "scan_reports"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    document_id = Column(String(36), ForeignKey("documents.id"), nullable=False, index=True)
    risk_level = Column(String(20), nullable=False)
    freshness_score = Column(Float, default=0, nullable=False)
    retrieval_health_score = Column(Float, default=0, nullable=False)
    total_stale_chunks = Column(Integer, default=0, nullable=False)
    total_contradictions = Column(Integer, default=0, nullable=False)
    total_coverage_gaps = Column(Integer, default=0, nullable=False)
    summary = Column(Text, nullable=False)
    recommended_actions = Column(Text, nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    document = relationship("Document", back_populates="reports")
