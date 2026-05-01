import re
from collections import Counter

from sqlalchemy.orm import Session

from app.models.alert import Alert
from app.models.chunk import Chunk
from app.models.coverage_gap import CoverageGap
from app.models.document import Document, DocumentVersion
from app.services.vector_store import search


DOMAIN_TOPICS = {
    "single sign-on": ["single sign-on", "sso"],
    "refund policy": ["refund"],
    "pricing": ["pricing", "premium users", "api calls"],
    "security settings": ["security settings"],
}

STOP_ACRONYMS = {
    "A",
    "AN",
    "AND",
    "ARE",
    "AS",
    "AT",
    "BE",
    "BY",
    "CHAPTER",
    "CONTROL",
    "CONTROLS",
    "FOR",
    "FROM",
    "IN",
    "IS",
    "IT",
    "OF",
    "ON",
    "OR",
    "PAGE",
    "THE",
    "THIS",
    "TO",
    "WITH",
}


def extract_topics(text: str, max_topics: int = 40) -> list[str]:
    lowered = text.lower()
    topic_scores: Counter[str] = Counter()
    for topic, keywords in DOMAIN_TOPICS.items():
        if any(keyword in lowered for keyword in keywords):
            topic_scores[topic] += 100

    acronym_counts = Counter(re.findall(r"\b[A-Z]{2,10}\b", text))
    for acronym, count in acronym_counts.most_common(30):
        if count >= 2 and acronym not in STOP_ACRONYMS:
            topic_scores[acronym] += min(count, 25)

    capitalized_phrases = re.findall(
        r"\b[A-Z][a-z]{2,}(?:\s+[A-Z][a-z]{2,}){1,3}\b",
        text,
    )
    phrase_counts = Counter(phrase.lower() for phrase in capitalized_phrases)
    ignored_phrases = {
        "national institute",
        "united states",
        "department commerce",
        "special publication",
    }
    for phrase, count in phrase_counts.most_common(40):
        if count >= 2 and phrase not in ignored_phrases:
            topic_scores[phrase] += min(count, 20)

    return [
        topic
        for topic, _score in sorted(
            topic_scores.items(),
            key=lambda item: (-item[1], item[0].lower()),
        )[:max_topics]
    ]


def _latest_text(db: Session, document_id: str) -> str:
    version = (
        db.query(DocumentVersion)
        .filter(DocumentVersion.document_id == document_id)
        .order_by(DocumentVersion.version.desc())
        .first()
    )
    return version.extracted_text if version else ""


def find_missing_topics(db: Session, document_id: str) -> list[dict[str, str]]:
    document = db.get(Document, document_id)
    if not document:
        raise ValueError("Document not found")

    text = _latest_text(db, document_id)
    topics = extract_topics(text)
    gaps: list[dict[str, str]] = []

    for topic in topics:
        results = search(db, topic, top_k=5, include_stale=False)
        current_matches = [
            result
            for result in results
            if result["chunk"].document_id == document_id
            and result["chunk"].version == document.version
            and result["score"] > 0.15
        ]
        supporting_docs = {
            result["chunk"].document_id
            for result in results
            if result["chunk"].document_id != document_id and result["score"] > 0.15
        }

        if not current_matches:
            gaps.append(
                {
                    "topic": topic.title(),
                    "reason": f"The latest source mentions {topic}, but no fresh indexed chunk strongly covers it.",
                    "priority": "high",
                }
            )
        elif "release" in document.title.lower() and not supporting_docs:
            gaps.append(
                {
                    "topic": topic.title(),
                    "reason": (
                        f"{topic.title()} appears only in release-note style content. "
                        "Add or update durable support/product documentation so retrieval can answer operational questions."
                    ),
                    "priority": "medium",
                }
            )

    return gaps


def save_coverage_gaps(db: Session, document_id: str, gaps: list[dict[str, str]]) -> list[CoverageGap]:
    db.query(CoverageGap).filter(CoverageGap.document_id == document_id).delete()
    saved: list[CoverageGap] = []
    for gap in gaps:
        coverage_gap = CoverageGap(
            document_id=document_id,
            topic=gap["topic"],
            reason=gap["reason"],
            priority=gap["priority"],
        )
        db.add(coverage_gap)
        saved.append(coverage_gap)
    db.flush()

    for gap in saved:
        db.add(
            Alert(
                document_id=document_id,
                alert_type="coverage_gap",
                severity="high" if gap.priority == "high" else "medium",
                title=f"Coverage gap: {gap.topic}",
                description=gap.reason,
                suggested_action="Add a source document that directly covers this topic and re-run the scan.",
            )
        )
    db.commit()
    return saved


def detect_coverage_gaps(db: Session, document_id: str) -> list[CoverageGap]:
    return save_coverage_gaps(db, document_id, find_missing_topics(db, document_id))


def indexed_topics(db: Session) -> list[str]:
    chunks = db.query(Chunk).filter(Chunk.is_stale.is_(False)).all()
    topics: set[str] = set()
    for chunk in chunks:
        topics.update(extract_topics(chunk.text))
    return sorted(topics)
