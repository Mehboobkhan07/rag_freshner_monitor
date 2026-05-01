import re
from dataclasses import dataclass

from app.utils.text_cleaner import clean_text


@dataclass
class ChunkPayload:
    chunk_index: int
    section_title: str | None
    page_number: int | None
    text: str
    token_count: int


def count_tokens(text: str) -> int:
    return len(re.findall(r"\S+", text))


def _detect_heading(line: str) -> str | None:
    stripped = line.strip()
    if not stripped:
        return None
    if stripped.startswith("#"):
        return stripped.lstrip("#").strip()
    if re.match(r"^(appendix|chapter|section)\s+[a-z0-9ivxlcdm.-]+", stripped, re.IGNORECASE):
        return stripped[:120]
    if re.match(r"^[A-Z]{1,4}(?:-[0-9]{1,3})?\s+[-:]\s+\S+", stripped):
        return stripped[:120]
    if re.match(r"^\d+(?:\.\d+){1,4}\s+\S+", stripped):
        return stripped[:120]
    if (
        len(stripped) <= 120
        and len(stripped.split()) <= 14
        and stripped.upper() == stripped
        and re.search(r"[A-Z]", stripped)
    ):
        return stripped.title()
    if len(stripped) <= 80 and stripped.endswith(":"):
        return stripped.rstrip(":")
    if len(stripped.split()) <= 8 and stripped.istitle():
        return stripped
    return None


def _detect_page(line: str) -> int | None:
    match = re.match(r"\[Page\s+(\d+)\]", line.strip(), re.IGNORECASE)
    return int(match.group(1)) if match else None


def chunk_text(
    text: str,
    chunk_size: int = 650,
    overlap: int = 100,
) -> list[ChunkPayload]:
    cleaned = clean_text(text)
    if not cleaned:
        return []

    lines = cleaned.splitlines()
    current_section: str | None = None
    current_page: int | None = None
    tokens: list[tuple[str, str | None, int | None]] = []

    for line in lines:
        page = _detect_page(line)
        if page is not None:
            current_page = page
            continue

        heading = _detect_heading(line)
        if heading:
            current_section = heading

        for token in line.split():
            tokens.append((token, current_section, current_page))

    chunks: list[ChunkPayload] = []
    start = 0
    while start < len(tokens):
        end = min(start + chunk_size, len(tokens))
        chunk_tokens = tokens[start:end]
        section_title = next((item[1] for item in chunk_tokens if item[1]), current_section)
        page_number = next((item[2] for item in chunk_tokens if item[2]), current_page)
        text_value = " ".join(item[0] for item in chunk_tokens)
        chunks.append(
            ChunkPayload(
                chunk_index=len(chunks),
                section_title=section_title,
                page_number=page_number,
                text=text_value,
                token_count=len(chunk_tokens),
            )
        )
        if end >= len(tokens):
            break
        start = max(end - overlap, start + 1)

    return chunks
