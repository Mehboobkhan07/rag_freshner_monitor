from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.chunking_service import chunk_text
from app.services.document_parser import parse_pdf


ROOT_DIR = Path(__file__).resolve().parents[3]
SAMPLE_DIR = ROOT_DIR / "sample_documents"
REV4_PATH = SAMPLE_DIR / "rev4.pdf"
REV5_PATH = SAMPLE_DIR / "rev5.pdf"

pytestmark = pytest.mark.skipif(
    not REV4_PATH.exists() or not REV5_PATH.exists(),
    reason="Large Rev4/Rev5 PDF samples are not present",
)


def _page_count(path: Path) -> int:
    import fitz

    with fitz.open(path) as document:
        return document.page_count


def test_large_nist_pdfs_extract_pages_and_chunks() -> None:
    for path in [REV4_PATH, REV5_PATH]:
        text = parse_pdf(path)
        chunks = chunk_text(text)

        assert text.count("[Page ") == _page_count(path)
        assert len(text) > 500_000
        assert "Security and Privacy Controls" in text
        assert len(chunks) > 100
        assert all(1 <= chunk.token_count <= 650 for chunk in chunks)
        assert any((chunk.page_number or 0) > 100 for chunk in chunks)
        assert any(chunk.section_title for chunk in chunks)


def test_large_nist_rev4_to_rev5_version_scan() -> None:
    title = f"NIST SP 800-53 {uuid4()}"

    with TestClient(app) as client:
        with REV4_PATH.open("rb") as file_obj:
            upload_rev4 = client.post(
                "/api/documents/upload",
                data={"title": title},
                files={"file": ("rev4.pdf", file_obj, "application/pdf")},
            )
        assert upload_rev4.status_code == 200
        rev4_data = upload_rev4.json()
        document_id = rev4_data["document"]["id"]
        rev4_chunks = rev4_data["chunks_indexed"]
        assert rev4_chunks > 100

        with REV5_PATH.open("rb") as file_obj:
            upload_rev5 = client.post(
                "/api/documents/upload",
                data={"title": title},
                files={"file": ("rev5.pdf", file_obj, "application/pdf")},
            )
        assert upload_rev5.status_code == 200
        rev5_data = upload_rev5.json()
        assert rev5_data["created_new_version"] is True
        assert rev5_data["document"]["version"] == 2
        assert rev5_data["chunks_indexed"] > 100

        scan = client.post(f"/api/freshness/scan/{document_id}")
        assert scan.status_code == 200
        scan_data = scan.json()
        assert scan_data["stale_chunks"] >= rev4_chunks
        assert scan_data["freshness_score"] > 0
        assert scan_data["report_id"]

