import json
import re

from sqlalchemy.orm import Session

from app.models.contradiction import Contradiction
from app.models.document import Document
from app.models.evaluation import RetrievalTest
from app.services.coverage_gap_service import extract_topics
from app.services.vector_store import search


def _relevance_score(query: str, text: str) -> float:
    query_words = set(re.findall(r"[a-zA-Z0-9-]+", query.lower()))
    text_words = set(re.findall(r"[a-zA-Z0-9-]+", text.lower()))
    if not query_words:
        return 0
    return round((len(query_words & text_words) / len(query_words)) * 100, 2)


def _test_queries(document: Document) -> list[tuple[str, str]]:
    queries = [(f"What is the current {document.title}?", document.title)]
    latest_text = ""
    if document.versions:
        latest = max(document.versions, key=lambda item: item.version)
        latest_text = latest.extracted_text

    for topic in extract_topics(latest_text)[:4]:
        queries.append((f"What does the knowledge base say about {topic}?", topic))
    return queries


def evaluate_retrieval(
    db: Session,
    query: str,
    expected_topic: str | None = None,
    document_id: str | None = None,
) -> RetrievalTest:
    results = search(db, query, top_k=5, document_id=document_id)
    chunks = [result["chunk"] for result in results]
    relevance = max((_relevance_score(query, chunk.text) for chunk in chunks), default=0)
    freshness = (
        round(sum(chunk.freshness_score for chunk in chunks) / len(chunks), 2)
        if chunks
        else 0
    )
    groundedness = 100 if chunks and relevance >= 20 else (60 if chunks else 0)
    status = "passed" if relevance >= 20 and freshness >= 60 else "needs_review"

    retrieval_test = RetrievalTest(
        document_id=document_id,
        query=query,
        expected_topic=expected_topic,
        retrieved_chunk_ids=json.dumps([chunk.id for chunk in chunks]),
        relevance_score=relevance,
        freshness_score=freshness,
        groundedness_score=groundedness,
        status=status,
    )
    db.add(retrieval_test)
    db.commit()
    db.refresh(retrieval_test)
    return retrieval_test


def run_retrieval_tests(db: Session, document_id: str) -> list[RetrievalTest]:
    document = db.get(Document, document_id)
    if not document:
        raise ValueError("Document not found")
    return [
        evaluate_retrieval(db, query=query, expected_topic=topic, document_id=document_id)
        for query, topic in _test_queries(document)
    ]


def calculate_retrieval_health(
    db: Session,
    document_id: str,
    tests: list[RetrievalTest] | None = None,
) -> float:
    if tests is None:
        tests = run_retrieval_tests(db, document_id)
    if not tests:
        return 0

    contradiction_count = (
        db.query(Contradiction)
        .filter(Contradiction.document_id == document_id, Contradiction.status == "open")
        .count()
    )
    contradiction_penalty = min(30, contradiction_count * 10)
    scores = []
    for test in tests:
        score = (
            (0.40 * test.relevance_score)
            + (0.30 * test.freshness_score)
            + (0.20 * test.groundedness_score)
            - (0.10 * contradiction_penalty)
        )
        scores.append(max(0, min(100, score)))
    return round(sum(scores) / len(scores), 2)
