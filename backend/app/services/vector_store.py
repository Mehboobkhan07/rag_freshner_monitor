import json
import math
import re
from functools import lru_cache
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models.chunk import Chunk
from app.models.document import Document
from app.services.embedding_service import embed_text
from app.utils.logger import get_logger


logger = get_logger(__name__)
_EMBEDDING_CACHE: dict[str, tuple[str | None, list[float]]] = {}
STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "can",
    "does",
    "current",
    "document",
    "for",
    "from",
    "how",
    "in",
    "is",
    "it",
    "of",
    "on",
    "or",
    "period",
    "latest",
    "knowledge",
    "base",
    "say",
    "says",
    "the",
    "to",
    "what",
    "when",
    "where",
    "which",
    "who",
    "why",
    "with",
}


def _cosine_similarity(left: list[float], right: list[float]) -> float:
    if not left or not right or len(left) != len(right):
        return 0.0
    numerator = sum(a * b for a, b in zip(left, right, strict=False))
    left_norm = math.sqrt(sum(a * a for a in left)) or 1.0
    right_norm = math.sqrt(sum(b * b for b in right)) or 1.0
    return numerator / (left_norm * right_norm)


def _lexical_score(query: str, text: str) -> float:
    query_words = {
        word
        for word in re.findall(r"[a-zA-Z0-9-]+", query.lower())
        if word not in STOPWORDS and len(word) > 1
    }
    text_words = {
        word
        for word in re.findall(r"[a-zA-Z0-9-]+", text.lower())
        if word not in STOPWORDS and len(word) > 1
    }
    if not query_words or not text_words:
        return 0.0
    return len(query_words & text_words) / len(query_words)


@lru_cache(maxsize=1)
def _get_chroma_collection():
    if settings.vector_db.lower() != "chroma":
        return None
    try:
        import chromadb
    except ImportError:
        logger.info("chromadb is not installed; using SQL fallback vector search")
        return None

    try:
        client = chromadb.PersistentClient(path=settings.chroma_persist_dir)
        return client.get_or_create_collection("rag_freshness_chunks")
    except Exception as exc:  # pragma: no cover - depends on local chroma setup
        logger.warning("Chroma unavailable, using SQL fallback search: %s", exc)
        return None


def _load_embedding(chunk: Chunk) -> list[float]:
    cached = _EMBEDDING_CACHE.get(chunk.id)
    if cached and cached[0] == chunk.embedding_json:
        return cached[1]

    if not chunk.embedding_json:
        embedding = embed_text(chunk.text)
        _EMBEDDING_CACHE[chunk.id] = (chunk.embedding_json, embedding)
        return embedding
    try:
        embedding = [float(value) for value in json.loads(chunk.embedding_json)]
    except json.JSONDecodeError:
        embedding = embed_text(chunk.text)
    _EMBEDDING_CACHE[chunk.id] = (chunk.embedding_json, embedding)
    return embedding


def add_chunks(chunks: list[Chunk]) -> None:
    collection = _get_chroma_collection()
    if collection is None or not chunks:
        return

    ids = [chunk.id for chunk in chunks]
    documents = [chunk.text for chunk in chunks]
    embeddings = [_load_embedding(chunk) for chunk in chunks]
    metadatas: list[dict[str, Any]] = [
        {
            "document_id": chunk.document_id,
            "version": chunk.version,
            "chunk_index": chunk.chunk_index,
            "is_stale": bool(chunk.is_stale),
        }
        for chunk in chunks
    ]
    try:
        collection.upsert(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
        )
    except Exception as exc:  # pragma: no cover - depends on local chroma setup
        logger.warning("Could not upsert chunks into Chroma: %s", exc)


def delete_document_vectors(document_id: str) -> None:
    _EMBEDDING_CACHE.clear()
    collection = _get_chroma_collection()
    if collection is None:
        return
    try:
        collection.delete(where={"document_id": document_id})
    except Exception as exc:  # pragma: no cover
        logger.warning("Could not delete document vectors: %s", exc)


def search(
    db: Session,
    query: str,
    top_k: int = 5,
    document_id: str | None = None,
    include_stale: bool = True,
    include_archived: bool = False,
) -> list[dict[str, Any]]:
    query_embedding = embed_text(query)
    statement = select(Chunk).join(Document)
    if not include_archived:
        statement = statement.where(Document.status != "archived")
    if document_id:
        statement = statement.where(Chunk.document_id == document_id)
    if not include_stale:
        statement = statement.where(Chunk.is_stale.is_(False))
    chunks = list(db.scalars(statement).all())

    results: list[dict[str, Any]] = []
    for chunk in chunks:
        vector_score = _cosine_similarity(query_embedding, _load_embedding(chunk))
        lexical = _lexical_score(query, chunk.text)
        freshness_boost = (chunk.freshness_score or 0) / 250.0
        stale_penalty = 0.25 if chunk.is_stale else 0.0
        if lexical == 0:
            score = (0.20 * vector_score) + freshness_boost - stale_penalty - 0.15
        else:
            score = (0.35 * vector_score) + (0.55 * lexical) + freshness_boost - stale_penalty
        results.append({"chunk": chunk, "score": round(float(score), 4)})

    return sorted(results, key=lambda item: item["score"], reverse=True)[:top_k]


def find_similar_chunks(
    db: Session,
    chunk_text: str,
    top_k: int = 10,
    document_id: str | None = None,
    exclude_chunk_id: str | None = None,
) -> list[dict[str, Any]]:
    results = search(
        db,
        chunk_text,
        top_k=top_k + 1,
        document_id=document_id,
        include_archived=True,
    )
    if exclude_chunk_id:
        results = [result for result in results if result["chunk"].id != exclude_chunk_id]
    return results[:top_k]
