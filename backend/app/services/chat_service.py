import json
import re

from sqlalchemy.orm import Session

from app.models.contradiction import Contradiction
from app.models.document import Document
from app.prompts.answer_prompt import ANSWER_PROMPT
from app.services.llm_service import invoke_text
from app.services.vector_store import search
from app.services.vector_store import STOPWORDS


def _format_sources(results: list[dict]) -> str:
    lines: list[str] = []
    for index, result in enumerate(results, start=1):
        chunk = result["chunk"]
        document = chunk.document
        lines.append(
            f"{index}. {document.title} v{chunk.version} "
            f"(freshness={chunk.freshness_score}, stale={chunk.is_stale})\n{chunk.text}"
        )
    return "\n\n".join(lines)


def _extractive_answer(query: str, results: list[dict]) -> str:
    if not results:
        return "I could not find enough indexed knowledge to answer that question."

    query_words = {
        word
        for word in re.findall(r"[a-zA-Z0-9-]+", query.lower())
        if word not in STOPWORDS and len(word) > 1
    }
    asks_for_time_window = bool(
        re.search(r"\b(period|deadline|window|how long|when|days?|refund)\b", query.lower())
    )
    best_sentence = ""
    best_score = -1
    for result in results:
        chunk = result["chunk"]
        sentences = re.split(r"(?<=[.!?])\s+", chunk.text)
        for sentence in sentences:
            sentence_words = {
                word
                for word in re.findall(r"[a-zA-Z0-9-]+", sentence.lower())
                if word not in STOPWORDS and len(word) > 1
            }
            score = len(query_words & sentence_words) + (chunk.freshness_score / 100)
            if not chunk.is_stale:
                score += 1
            if asks_for_time_window and re.search(
                r"\b\d+\s+(day|days|week|weeks|month|months|business\s+days)\b",
                sentence.lower(),
            ):
                score += 4
            if asks_for_time_window and "within" in sentence.lower():
                score += 2
            if score > best_score and sentence.strip():
                best_score = score
                best_sentence = sentence.strip()
    return best_sentence or results[0]["chunk"].text[:500]


def _warnings(db: Session, query: str, results: list[dict]) -> list[str]:
    warnings: list[str] = []
    stale_sources = [result["chunk"] for result in results if result["chunk"].is_stale]
    if stale_sources:
        titles = sorted({f"{chunk.document.title} v{chunk.version}" for chunk in stale_sources})
        warnings.append(f"Stale source(s) retrieved: {', '.join(titles)}.")

    document_ids = {result["chunk"].document_id for result in results}
    contradictions = (
        db.query(Contradiction)
        .filter(Contradiction.document_id.in_(document_ids), Contradiction.status == "open")
        .limit(3)
        .all()
        if document_ids
        else []
    )
    for contradiction in contradictions:
        warnings.append(
            f"Open contradiction on {contradiction.topic}: {contradiction.explanation}"
        )
    return warnings


def answer_query(db: Session, query: str, top_k: int = 5) -> dict:
    results = search(db, query, top_k=top_k, include_stale=True)
    prompt = ANSWER_PROMPT.format(question=query, sources=_format_sources(results))
    llm_answer = invoke_text(prompt)
    answer = llm_answer.strip() if llm_answer else _extractive_answer(query, results)
    warnings = _warnings(db, query, results)

    sources = []
    for result in results:
        chunk = result["chunk"]
        document: Document = chunk.document
        sources.append(
            {
                "document_id": document.id,
                "document": document.title,
                "version": chunk.version,
                "chunk_id": chunk.id,
                "chunk_text": chunk.text,
                "freshness_score": chunk.freshness_score,
                "is_stale": chunk.is_stale,
                "score": result["score"],
            }
        )

    return {"answer": answer, "sources": sources, "warnings": warnings}


def serialize_actions(actions_json: str) -> list[str]:
    try:
        return [str(item) for item in json.loads(actions_json)]
    except json.JSONDecodeError:
        return [actions_json]
