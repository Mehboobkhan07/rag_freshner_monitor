from pathlib import Path

from sqlalchemy.orm import Session

from app.langgraph_workflows.freshness_state import FreshnessState
from app.models.chunk import Chunk
from app.models.document import Document
from app.services.document_parser import parse_file, parse_url
from app.utils.file_hash import hash_text


def source_monitor_agent(state: FreshnessState, db: Session) -> FreshnessState:
    document = db.get(Document, state["document_id"])
    if not document:
        raise ValueError("Document not found")

    latest_text = ""
    new_hash = document.file_hash
    change_type = "unchanged"

    try:
        if document.source_url:
            latest_text = parse_url(document.source_url)
        elif document.file_path and Path(document.file_path).exists():
            latest_text = parse_file(document.file_path)
        if latest_text:
            new_hash = hash_text(latest_text)
            change_type = "modified" if new_hash != document.file_hash else "unchanged"
    except Exception:
        latest_text = ""
        change_type = "source_unavailable"

    has_old_versions = (
        db.query(Chunk)
        .filter(Chunk.document_id == document.id, Chunk.version < document.version)
        .count()
        > 0
    )
    changed = change_type == "modified" or has_old_versions
    return {
        **state,
        "document_text": latest_text,
        "source_status": {
            "changed": changed,
            "old_hash": document.file_hash,
            "new_hash": new_hash,
            "change_type": change_type,
            "has_old_versions": has_old_versions,
        },
    }

