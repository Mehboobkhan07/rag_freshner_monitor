from uuid import uuid4

from sqlalchemy import Column, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import relationship

from app.database import Base
from app.utils.time import utc_now


class CoverageGap(Base):
    __tablename__ = "coverage_gaps"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    document_id = Column(String(36), ForeignKey("documents.id"), nullable=False, index=True)
    topic = Column(String(255), nullable=False)
    reason = Column(Text, nullable=False)
    priority = Column(String(20), nullable=False)
    status = Column(String(20), default="open", nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    document = relationship("Document", back_populates="coverage_gaps")
