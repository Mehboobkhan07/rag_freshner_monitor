from uuid import uuid4

from sqlalchemy import Column, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import relationship

from app.database import Base
from app.utils.time import utc_now


class Contradiction(Base):
    __tablename__ = "contradictions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    document_id = Column(String(36), ForeignKey("documents.id"), nullable=False, index=True)
    chunk_a_id = Column(String(36), ForeignKey("chunks.id"), nullable=False)
    chunk_b_id = Column(String(36), ForeignKey("chunks.id"), nullable=False)
    topic = Column(String(255), nullable=False)
    severity = Column(String(20), nullable=False)
    explanation = Column(Text, nullable=False)
    status = Column(String(20), default="open", nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    document = relationship("Document", back_populates="contradictions")
    chunk_a = relationship(
        "Chunk",
        foreign_keys=[chunk_a_id],
        back_populates="contradictions_as_a",
    )
    chunk_b = relationship(
        "Chunk",
        foreign_keys=[chunk_b_id],
        back_populates="contradictions_as_b",
    )
