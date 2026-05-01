from sqlalchemy.orm import Session

from app.langgraph_workflows.freshness_state import FreshnessState
from app.models.chunk import Chunk
from app.models.document import Document


def index_audit_agent(state: FreshnessState, db: Session) -> FreshnessState:
    document = db.get(Document, state["document_id"])
    if not document:
        raise ValueError("Document not found")

    chunks = db.query(Chunk).filter(Chunk.document_id == document.id).all()
    stale_chunks = [chunk for chunk in chunks if chunk.version < document.version]
    for chunk in stale_chunks:
        chunk.is_stale = True
    db.commit()

    missing_sections: list[str] = []
    if not any(chunk.version == document.version for chunk in chunks):
        missing_sections.append("latest document chunks")

    return {
        **state,
        "chunks": chunks,
        "stale_chunks": stale_chunks,
        "index_audit": {
            "index_synced": not missing_sections,
            "stale_chunks": [chunk.id for chunk in stale_chunks],
            "missing_sections": missing_sections,
        },
    }

