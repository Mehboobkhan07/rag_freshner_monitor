from datetime import datetime

from sqlalchemy.orm import Session

from app.models.chunk import Chunk
from app.models.contradiction import Contradiction
from app.models.document import Document
from app.utils.time import utc_now


def recency_score(updated_at: datetime | None) -> float:
    if not updated_at:
        return 20
    age_days = (utc_now() - updated_at).days
    if age_days <= 7:
        return 100
    if age_days <= 30:
        return 80
    if age_days <= 90:
        return 60
    if age_days <= 180:
        return 40
    return 20


def version_match_score(chunk: Chunk, document: Document) -> float:
    return 100 if chunk.version == document.version and not chunk.is_stale else 30


def index_sync_score(document: Document) -> float:
    if not document.last_indexed_at:
        return 20
    return 100 if document.last_indexed_at >= document.updated_at else 20


def source_trust_score(document: Document) -> float:
    source_type = (document.source_type or "").lower()
    if source_type in {"pdf", "docx", "md", "markdown", "url"}:
        return 100
    if source_type in {"txt", "text"}:
        return 70
    return 40


def conflict_penalty(db: Session, document_id: str) -> float:
    severities = [
        severity
        for (severity,) in db.query(Contradiction.severity)
        .filter(Contradiction.document_id == document_id, Contradiction.status == "open")
        .all()
    ]
    if "high" in severities:
        return 30
    if "medium" in severities:
        return 15
    if "low" in severities:
        return 5
    return 0


def calculate_chunk_freshness(db: Session, chunk: Chunk, document: Document) -> float:
    score = (
        (0.30 * recency_score(document.updated_at))
        + (0.30 * version_match_score(chunk, document))
        + (0.20 * index_sync_score(document))
        + (0.10 * source_trust_score(document))
        - (0.10 * conflict_penalty(db, document.id))
    )
    if chunk.is_stale:
        score = min(score, 39)
    return round(max(0, min(100, score)), 2)


def detect_stale_chunks(db: Session, document_id: str) -> list[Chunk]:
    document = db.get(Document, document_id)
    if not document:
        return []
    stale_chunks = (
        db.query(Chunk)
        .filter(Chunk.document_id == document_id, Chunk.version < document.version)
        .all()
    )
    for chunk in stale_chunks:
        chunk.is_stale = True
    return stale_chunks


def calculate_document_freshness(db: Session, document_id: str) -> float:
    document = db.get(Document, document_id)
    if not document:
        raise ValueError("Document not found")

    detect_stale_chunks(db, document_id)
    chunks = db.query(Chunk).filter(Chunk.document_id == document_id).all()
    for chunk in chunks:
        chunk.freshness_score = calculate_chunk_freshness(db, chunk, document)

    latest_chunks = [chunk for chunk in chunks if chunk.version == document.version]
    if latest_chunks:
        document.freshness_score = round(
            sum(chunk.freshness_score for chunk in latest_chunks) / len(latest_chunks), 2
        )
    else:
        document.freshness_score = 0
    document.last_checked_at = utc_now()
    db.commit()
    db.refresh(document)
    return document.freshness_score
