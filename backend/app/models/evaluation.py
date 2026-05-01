from uuid import uuid4

from sqlalchemy import Column, DateTime, Float, ForeignKey, String, Text

from app.database import Base
from app.utils.time import utc_now


class RetrievalTest(Base):
    __tablename__ = "retrieval_tests"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    document_id = Column(String(36), ForeignKey("documents.id"), nullable=True, index=True)
    query = Column(Text, nullable=False)
    expected_topic = Column(String(255), nullable=True)
    retrieved_chunk_ids = Column(Text, nullable=True)
    relevance_score = Column(Float, default=0, nullable=False)
    freshness_score = Column(Float, default=0, nullable=False)
    groundedness_score = Column(Float, default=0, nullable=False)
    status = Column(String(50), nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)
