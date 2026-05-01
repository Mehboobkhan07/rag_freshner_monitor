from pathlib import Path
import re

import requests
from bs4 import BeautifulSoup

from app.utils.text_cleaner import clean_text


def _normalize_pdf_block(text: str) -> str:
    text = text.replace("\u00ad", "")
    text = re.sub(r"(?<=\w)-\n(?=\w)", "", text)
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n[ \t]+", "\n", text)
    return clean_text(text)


def _extract_pdf_page_text(page) -> str:
    blocks = page.get_text("blocks", sort=True)
    text_blocks: list[tuple[float, float, str]] = []
    for block in blocks:
        if len(block) < 5:
            continue
        x0, y0, _x1, _y1, text, *_rest = block
        normalized = _normalize_pdf_block(str(text))
        if normalized:
            text_blocks.append((float(y0), float(x0), normalized))

    text_blocks.sort(key=lambda item: (round(item[0], 1), item[1]))
    if text_blocks:
        return "\n\n".join(block[2] for block in text_blocks)

    return clean_text(page.get_text("text", sort=True))


def parse_pdf(file_path: str | Path) -> str:
    try:
        import fitz
    except ImportError as exc:
        raise RuntimeError("PyMuPDF is required to parse PDF files") from exc

    pages: list[str] = []
    with fitz.open(file_path) as document:
        for page_number, page in enumerate(document, start=1):
            text = _extract_pdf_page_text(page)
            if text:
                pages.append(f"\n\n[Page {page_number}]\n{text}")
    if not pages:
        raise RuntimeError(
            "No selectable text found in PDF. This may be a scanned document and needs OCR."
        )
    return clean_text("\n".join(pages))


def parse_docx(file_path: str | Path) -> str:
    try:
        from docx import Document
    except ImportError as exc:
        raise RuntimeError("python-docx is required to parse DOCX files") from exc

    document = Document(file_path)
    paragraphs = [paragraph.text for paragraph in document.paragraphs if paragraph.text]
    return clean_text("\n".join(paragraphs))


def parse_txt(file_path: str | Path) -> str:
    return clean_text(Path(file_path).read_text(encoding="utf-8", errors="ignore"))


def parse_markdown(file_path: str | Path) -> str:
    return parse_txt(file_path)


def parse_url(url: str) -> str:
    response = requests.get(url, timeout=20)
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    for tag in soup(["script", "style", "noscript", "svg"]):
        tag.decompose()
    title = soup.title.get_text(" ", strip=True) if soup.title else url
    body = soup.get_text("\n", strip=True)
    return clean_text(f"{title}\n\n{body}")


def parse_file(file_path: str | Path) -> str:
    path = Path(file_path)
    extension = path.suffix.lower()
    if extension == ".pdf":
        return parse_pdf(path)
    if extension == ".docx":
        return parse_docx(path)
    if extension in {".md", ".markdown"}:
        return parse_markdown(path)
    if extension in {".txt", ".text", ""}:
        return parse_txt(path)
    raise ValueError(f"Unsupported file type: {extension}")
