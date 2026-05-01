import re
from itertools import combinations
from typing import Any

from sqlalchemy.orm import Session

from app.models.alert import Alert
from app.models.chunk import Chunk
from app.models.contradiction import Contradiction
from app.models.document import Document
from app.prompts.contradiction_prompt import CONTRADICTION_PROMPT
from app.services.llm_service import invoke_json
from app.utils.text_cleaner import normalize_topic


MAX_CANDIDATE_PAIRS = 180
MAX_LLM_PAIRS = 25


def _numbers(text: str) -> set[str]:
    return set(re.findall(r"\b\d+(?:\.\d+)?\b", text))


def _keywords(text: str) -> set[str]:
    stopwords = {
        "the",
        "a",
        "an",
        "and",
        "or",
        "to",
        "of",
        "for",
        "in",
        "on",
        "within",
        "can",
        "get",
        "users",
        "customers",
    }
    return {
        word
        for word in re.findall(r"[a-zA-Z][a-zA-Z-]{2,}", text.lower())
        if word not in stopwords
    }


def _topic_from_pair(chunk_a: Chunk, chunk_b: Chunk) -> str:
    common = list((_keywords(chunk_a.text) & _keywords(chunk_b.text)))[:5]
    if chunk_a.section_title:
        return chunk_a.section_title
    if common:
        return " ".join(common).title()
    return normalize_topic(chunk_a.text[:80]).title() or "Knowledge Conflict"


def _heuristic_contradiction(chunk_a: Chunk, chunk_b: Chunk) -> dict[str, Any] | None:
    if chunk_a.id == chunk_b.id:
        return None
    if chunk_a.version == chunk_b.version and chunk_a.document_id == chunk_b.document_id:
        return None

    numbers_a = _numbers(chunk_a.text)
    numbers_b = _numbers(chunk_b.text)
    keyword_overlap = _keywords(chunk_a.text) & _keywords(chunk_b.text)
    if numbers_a and numbers_b and numbers_a != numbers_b and len(keyword_overlap) >= 2:
        topic = _topic_from_pair(chunk_a, chunk_b)
        return {
            "relationship": "contradiction",
            "severity": "high",
            "topic": topic,
            "explanation": (
                f"Similar chunks discuss {topic.lower()} but contain different numeric values: "
                f"{', '.join(sorted(numbers_a))} vs {', '.join(sorted(numbers_b))}."
            ),
            "recommended_action": "Review both chunks and keep only the latest policy in active retrieval.",
        }
    return None


def _pair_priority(chunk_a: Chunk, chunk_b: Chunk) -> float:
    keywords_a = _keywords(chunk_a.text)
    keywords_b = _keywords(chunk_b.text)
    overlap = keywords_a & keywords_b
    number_bonus = 3 if _numbers(chunk_a.text) and _numbers(chunk_b.text) else 0
    version_bonus = 2 if chunk_a.version != chunk_b.version else 0
    stale_bonus = 1 if chunk_a.is_stale != chunk_b.is_stale else 0
    return float(len(overlap) + number_bonus + version_bonus + stale_bonus)


def _should_use_llm(chunk_a: Chunk, chunk_b: Chunk) -> bool:
    if chunk_a.id == chunk_b.id:
        return False
    if chunk_a.version == chunk_b.version and chunk_a.document_id == chunk_b.document_id:
        return False
    keyword_overlap = _keywords(chunk_a.text) & _keywords(chunk_b.text)
    if len(keyword_overlap) < 4:
        return False
    combined_length = len(chunk_a.text) + len(chunk_b.text)
    return 300 <= combined_length <= 6000


def detect_contradiction(
    chunk_a: Chunk,
    chunk_b: Chunk,
    use_llm: bool = True,
) -> dict[str, Any] | None:
    heuristic = _heuristic_contradiction(chunk_a, chunk_b)
    if heuristic:
        return heuristic

    if not use_llm or not _should_use_llm(chunk_a, chunk_b):
        return None

    prompt = CONTRADICTION_PROMPT.format(chunk_a=chunk_a.text, chunk_b=chunk_b.text)
    result = invoke_json(prompt)
    if result and result.get("relationship") == "contradiction":
        return result
    return None


def find_candidate_pairs(db: Session, document_id: str) -> list[tuple[Chunk, Chunk]]:
    chunks = db.query(Chunk).filter(Chunk.document_id == document_id).all()
    if len(chunks) <= 60:
        return list(combinations(chunks, 2))

    keyword_cache = {chunk.id: _keywords(chunk.text) for chunk in chunks}
    number_cache = {chunk.id: _numbers(chunk.text) for chunk in chunks}
    latest_version = max(chunk.version for chunk in chunks)
    latest_chunks = [chunk for chunk in chunks if chunk.version == latest_version]
    older_chunks = [chunk for chunk in chunks if chunk.version < latest_version]

    if older_chunks and latest_chunks:
        pair_pool = ((old_chunk, latest_chunk) for old_chunk in older_chunks for latest_chunk in latest_chunks)
    else:
        pair_pool = combinations(chunks, 2)

    scored_pairs: list[tuple[float, tuple[Chunk, Chunk]]] = []
    for chunk_a, chunk_b in pair_pool:
        if chunk_a.id == chunk_b.id:
            continue

        overlap = keyword_cache[chunk_a.id] & keyword_cache[chunk_b.id]
        if len(overlap) < 2:
            continue

        different_numbers = (
            bool(number_cache[chunk_a.id])
            and bool(number_cache[chunk_b.id])
            and number_cache[chunk_a.id] != number_cache[chunk_b.id]
        )
        same_section = (
            chunk_a.section_title
            and chunk_b.section_title
            and chunk_a.section_title.lower() == chunk_b.section_title.lower()
        )
        different_version = chunk_a.version != chunk_b.version
        score = (
            len(overlap)
            + (4 if different_numbers else 0)
            + (3 if same_section else 0)
            + (2 if different_version else 0)
        )
        scored_pairs.append((float(score), (chunk_a, chunk_b)))

    scored_pairs.sort(key=lambda item: item[0], reverse=True)
    return [pair for _score, pair in scored_pairs[:MAX_CANDIDATE_PAIRS]]


def save_contradictions(
    db: Session,
    document_id: str,
    results: list[dict[str, Any]],
) -> list[Contradiction]:
    db.query(Contradiction).filter(Contradiction.document_id == document_id).delete()
    saved: list[Contradiction] = []
    seen_pairs: set[tuple[str, str]] = set()
    for result in results:
        pair = tuple(sorted([result["chunk_a_id"], result["chunk_b_id"]]))
        if pair in seen_pairs:
            continue
        seen_pairs.add(pair)
        contradiction = Contradiction(
            document_id=document_id,
            chunk_a_id=result["chunk_a_id"],
            chunk_b_id=result["chunk_b_id"],
            topic=result.get("topic") or "Knowledge Conflict",
            severity=result.get("severity") or "medium",
            explanation=result.get("explanation") or "Chunks appear to disagree.",
        )
        db.add(contradiction)
        saved.append(contradiction)

    db.flush()
    for contradiction in saved:
        if contradiction.severity in {"medium", "high"}:
            db.add(
                Alert(
                    document_id=document_id,
                    alert_type="contradiction",
                    severity=contradiction.severity,
                    title=f"Contradiction detected: {contradiction.topic}",
                    description=contradiction.explanation,
                    suggested_action="Review conflicting chunks and deactivate stale content after approval.",
                )
            )
    db.commit()
    return saved


def detect_document_contradictions(db: Session, document_id: str) -> list[Contradiction]:
    document = db.get(Document, document_id)
    if not document:
        raise ValueError("Document not found")

    candidate_pairs = sorted(
        find_candidate_pairs(db, document_id),
        key=lambda pair: _pair_priority(pair[0], pair[1]),
        reverse=True,
    )[:MAX_CANDIDATE_PAIRS]

    results: list[dict[str, Any]] = []
    llm_pairs_used = 0
    for chunk_a, chunk_b in candidate_pairs:
        use_llm = llm_pairs_used < MAX_LLM_PAIRS and _should_use_llm(chunk_a, chunk_b)
        if use_llm:
            llm_pairs_used += 1
        detection = detect_contradiction(chunk_a, chunk_b, use_llm=use_llm)
        if detection:
            detection["chunk_a_id"] = chunk_a.id
            detection["chunk_b_id"] = chunk_b.id
            results.append(detection)

    return save_contradictions(db, document_id, results)
