from uuid import uuid4

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database import Base
from app.utils.time import utc_now


class Chunk(Base):
    __tablename__ = "chunks"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    document_id = Column(String(36), ForeignKey("documents.id"), nullable=False, index=True)
    version = Column(Integer, nullable=False)
    chunk_index = Column(Integer, nullable=False)
    section_title = Column(Text, nullable=True)
    page_number = Column(Integer, nullable=True)
    text = Column(Text, nullable=False)
    token_count = Column(Integer, nullable=False)
    embedding_id = Column(Text, nullable=True)
    embedding_json = Column(Text, nullable=True)
    freshness_score = Column(Float, default=0, nullable=False)
    is_stale = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    document = relationship("Document", back_populates="chunks")
    contradictions_as_a = relationship(
        "Contradiction",
        foreign_keys="Contradiction.chunk_a_id",
        back_populates="chunk_a",
        cascade="all, delete-orphan",
    )
    contradictions_as_b = relationship(
        "Contradiction",
        foreign_keys="Contradiction.chunk_b_id",
        back_populates="chunk_b",
        cascade="all, delete-orphan",
    )
