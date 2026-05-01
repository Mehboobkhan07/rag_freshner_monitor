import json
import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

from fastapi import UploadFile
from sqlalchemy.orm import Session, selectinload

from app.config import settings
from app.models.alert import Alert
from app.models.chunk import Chunk
from app.models.contradiction import Contradiction
from app.models.coverage_gap import CoverageGap
from app.models.document import Document, DocumentVersion
from app.models.report import ScanReport
from app.services.chunking_service import chunk_text
from app.services.document_parser import parse_file, parse_url
from app.services.embedding_service import embed_chunks
from app.services.vector_store import add_chunks, delete_document_vectors
from app.utils.file_hash import hash_text
from app.utils.time import utc_now


@dataclass
class IngestionResult:
    document: Document
    created_new_document: bool
    created_new_version: bool
    chunks_indexed: int
    message: str


def derive_title_from_filename(filename: str) -> str:
    stem = Path(filename).stem
    stem = re.sub(
        r"([_-]?(?:v|ver|version|rev|revision)[_-]?\d+(?:\.\d+)?)$",
        "",
        stem,
        flags=re.IGNORECASE,
    )
    stem = re.sub(r"[_-]+", " ", stem)
    stem = re.sub(r"\s+", " ", stem).strip()
    return stem.title() or "Untitled Document"


def canonical_document_title(title: str) -> str:
    value = Path(title).stem.lower()
    value = re.sub(r"[_-]+", " ", value)
    value = re.sub(r"\s+", " ", value).strip()
    value = re.sub(
        r"\b(?:rev|revision|ver|version|v)\s*\.?\s*\d+(?:\.\d+)?\b",
        " ",
        value,
        flags=re.IGNORECASE,
    )

    # Handles simple labels such as "NIST-4" and "Policy 2025" without
    # stripping meaningful standard numbers such as "SP 800-53".
    if re.fullmatch(r"[a-z][a-z\s]{2,}\s+\d{1,4}", value):
        value = re.sub(r"\s+\d{1,4}$", "", value)

    value = re.sub(r"\s+", " ", value).strip()
    return value or title.lower().strip()


def derive_title_from_url(url: str) -> str:
    parsed = urlparse(url)
    path_title = Path(parsed.path).stem
    if path_title:
        return derive_title_from_filename(path_title)
    return parsed.netloc or url


def save_upload_file(upload_file: UploadFile) -> Path:
    timestamp = utc_now().strftime("%Y%m%d%H%M%S%f")
    safe_name = re.sub(r"[^a-zA-Z0-9_.-]", "_", upload_file.filename or "upload.txt")
    target = Path(settings.upload_dir) / f"{timestamp}_{safe_name}"
    with target.open("wb") as file:
        shutil.copyfileobj(upload_file.file, file)
    return target


def _load_document(db: Session, document_id: str) -> Document | None:
    return (
        db.query(Document)
        .options(
            selectinload(Document.versions),
            selectinload(Document.chunks),
            selectinload(Document.alerts),
            selectinload(Document.contradictions),
            selectinload(Document.coverage_gaps),
            selectinload(Document.reports),
        )
        .filter(Document.id == document_id)
        .first()
    )


def _find_document_by_title_family(db: Session, title: str) -> Document | None:
    exact = db.query(Document).filter(Document.title == title).first()
    if exact:
        return exact

    canonical_title = canonical_document_title(title)
    for document in db.query(Document).all():
        if canonical_document_title(document.title) == canonical_title:
            return document
    return None


def ingest_file(
    db: Session,
    file_path: Path,
    original_filename: str,
    title: str | None = None,
) -> IngestionResult:
    extracted_text = parse_file(file_path)
    source_type = file_path.suffix.lower().lstrip(".") or "text"
    final_title = title.strip() if title else derive_title_from_filename(original_filename)
    return ingest_text(
        db=db,
        title=final_title,
        text=extracted_text,
        source_type=source_type,
        file_path=str(file_path),
        source_url=None,
    )


def ingest_url(db: Session, url: str, title: str | None = None) -> IngestionResult:
    extracted_text = parse_url(url)
    final_title = title.strip() if title else derive_title_from_url(url)
    return ingest_text(
        db=db,
        title=final_title,
        text=extracted_text,
        source_type="url",
        file_path=None,
        source_url=url,
    )


def ingest_text(
    db: Session,
    title: str,
    text: str,
    source_type: str,
    file_path: str | None,
    source_url: str | None,
) -> IngestionResult:
    if not text.strip():
        raise ValueError("No extractable text found in source")

    file_hash = hash_text(text)
    now = utc_now()
    document = _find_document_by_title_family(db, title)
    created_new_document = document is None
    created_new_version = False

    if document is None:
        document = Document(
            title=title,
            source_type=source_type,
            source_url=source_url,
            file_path=file_path,
            file_hash=file_hash,
            version=1,
            status="indexing",
            created_at=now,
            updated_at=now,
        )
        db.add(document)
        db.flush()
        created_new_version = True
    elif document.file_hash != file_hash:
        document.version += 1
        document.file_hash = file_hash
        document.source_type = source_type
        document.source_url = source_url
        document.file_path = file_path
        document.updated_at = now
        document.status = "indexing"
        document.archived_at = None
        created_new_version = True
        for old_chunk in document.chunks:
            old_chunk.is_stale = True
            old_chunk.freshness_score = min(old_chunk.freshness_score or 35, 35)
    else:
        document.status = "indexed"
        document.archived_at = None
        document.last_indexed_at = document.last_indexed_at or now
        db.commit()
        db.refresh(document)
        return IngestionResult(
            document=document,
            created_new_document=False,
            created_new_version=False,
            chunks_indexed=0,
            message="Document already indexed with the same content hash.",
        )

    version = DocumentVersion(
        document_id=document.id,
        version=document.version,
        file_hash=file_hash,
        extracted_text=text,
    )
    db.add(version)

    payloads = chunk_text(text)
    embeddings = embed_chunks([payload.text for payload in payloads])
    chunk_records: list[Chunk] = []
    for payload, embedding in zip(payloads, embeddings, strict=False):
        chunk = Chunk(
            document_id=document.id,
            version=document.version,
            chunk_index=payload.chunk_index,
            section_title=payload.section_title,
            page_number=payload.page_number,
            text=payload.text,
            token_count=payload.token_count,
            embedding_json=json.dumps(embedding),
            freshness_score=92,
            is_stale=False,
        )
        db.add(chunk)
        chunk_records.append(chunk)

    document.status = "indexed"
    document.freshness_score = 92
    document.last_indexed_at = now
    document.last_checked_at = now
    db.flush()

    for chunk in chunk_records:
        chunk.embedding_id = chunk.id

    db.commit()
    for chunk in chunk_records:
        db.refresh(chunk)
    db.refresh(document)
    add_chunks(chunk_records)

    return IngestionResult(
        document=document,
        created_new_document=created_new_document,
        created_new_version=created_new_version,
        chunks_indexed=len(chunk_records),
        message=(
            "Created and indexed a new document."
            if created_new_document
            else f"Indexed version {document.version} and marked older chunks stale."
        ),
    )


def reindex_document(db: Session, document_id: str) -> IngestionResult:
    document = db.get(Document, document_id)
    if not document:
        raise ValueError("Document not found")
    if document.source_url:
        return ingest_url(db, document.source_url, document.title)
    if document.file_path and Path(document.file_path).exists():
        return ingest_file(db, Path(document.file_path), Path(document.file_path).name, document.title)
    raise ValueError("Document source file or URL is no longer available")


def delete_document(db: Session, document_id: str) -> bool:
    document = db.get(Document, document_id)
    if not document:
        return False
    now = utc_now()
    delete_document_vectors(document_id)
    document.status = "archived"
    document.archived_at = now
    document.updated_at = now
    for chunk in document.chunks:
        chunk.is_stale = True
        chunk.freshness_score = min(chunk.freshness_score or 20, 20)
    db.commit()
    return True


def get_document_detail(db: Session, document_id: str) -> Document | None:
    return _load_document(db, document_id)


def list_documents(db: Session) -> list[Document]:
    return (
        db.query(Document)
        .filter(Document.status != "archived")
        .order_by(Document.updated_at.desc())
        .all()
    )


def get_document_issue_counts(db: Session, document_id: str) -> dict[str, int]:
    return {
        "alerts": db.query(Alert).filter(Alert.document_id == document_id).count(),
        "contradictions": db.query(Contradiction)
        .filter(Contradiction.document_id == document_id, Contradiction.status == "open")
        .count(),
        "coverage_gaps": db.query(CoverageGap)
        .filter(CoverageGap.document_id == document_id, CoverageGap.status == "open")
        .count(),
        "reports": db.query(ScanReport).filter(ScanReport.document_id == document_id).count(),
    }
