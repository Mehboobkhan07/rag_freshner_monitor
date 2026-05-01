from uuid import uuid4

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database import Base
from app.utils.time import utc_now


class Document(Base):
    __tablename__ = "documents"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    title = Column(String(255), nullable=False, index=True)
    source_type = Column(String(50), nullable=True)
    source_url = Column(Text, nullable=True)
    file_path = Column(Text, nullable=True)
    file_hash = Column(Text, nullable=True)
    version = Column(Integer, default=1, nullable=False)
    status = Column(String(50), default="uploaded", nullable=False)
    freshness_score = Column(Float, default=0, nullable=False)
    last_indexed_at = Column(DateTime, nullable=True)
    last_checked_at = Column(DateTime, nullable=True)
    archived_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)
    updated_at = Column(
        DateTime, default=utc_now, onupdate=utc_now, nullable=False
    )

    versions = relationship(
        "DocumentVersion", back_populates="document", cascade="all, delete-orphan"
    )
    chunks = relationship("Chunk", back_populates="document", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="document", cascade="all, delete-orphan")
    contradictions = relationship(
        "Contradiction", back_populates="document", cascade="all, delete-orphan"
    )
    coverage_gaps = relationship(
        "CoverageGap", back_populates="document", cascade="all, delete-orphan"
    )
    reports = relationship(
        "ScanReport", back_populates="document", cascade="all, delete-orphan"
    )


class DocumentVersion(Base):
    __tablename__ = "document_versions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    document_id = Column(String(36), ForeignKey("documents.id"), nullable=False, index=True)
    version = Column(Integer, nullable=False)
    file_hash = Column(Text, nullable=False)
    extracted_text = Column(Text, nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    document = relationship("Document", back_populates="versions")
