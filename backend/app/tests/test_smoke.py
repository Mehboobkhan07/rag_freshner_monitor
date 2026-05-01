from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


ROOT_DIR = Path(__file__).resolve().parents[3]
SAMPLE_DIR = ROOT_DIR / "sample_documents"


def test_root_health() -> None:
    with TestClient(app) as client:
        response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "running"


def test_refund_policy_freshness_flow() -> None:
    title = f"Refund Policy {uuid4()}"

    with TestClient(app) as client:
        with (SAMPLE_DIR / "refund_policy_v1.txt").open("rb") as file_obj:
            upload_v1 = client.post(
                "/api/documents/upload",
                data={"title": title},
                files={"file": ("refund_policy_v1.txt", file_obj, "text/plain")},
            )
        assert upload_v1.status_code == 200
        document_id = upload_v1.json()["document"]["id"]

        with (SAMPLE_DIR / "refund_policy_v2.txt").open("rb") as file_obj:
            upload_v2 = client.post(
                "/api/documents/upload",
                data={"title": title},
                files={"file": ("refund_policy_v2.txt", file_obj, "text/plain")},
            )
        assert upload_v2.status_code == 200
        assert upload_v2.json()["created_new_version"] is True

        scan = client.post(f"/api/freshness/scan/{document_id}")
        assert scan.status_code == 200
        scan_data = scan.json()
        assert scan_data["stale_chunks"] >= 1
        assert scan_data["contradictions"] >= 1

        chat = client.post(
            "/api/chat/query",
            json={"query": "What is the refund period?", "top_k": 5},
        )
        assert chat.status_code == 200
        assert "14 days" in chat.json()["answer"]


def test_archived_document_keeps_history_for_next_version() -> None:
    title = f"Archive Policy {uuid4()}"

    with TestClient(app) as client:
        with (SAMPLE_DIR / "refund_policy_v1.txt").open("rb") as file_obj:
            upload_v1 = client.post(
                "/api/documents/upload",
                data={"title": title},
                files={"file": ("refund_policy_v1.txt", file_obj, "text/plain")},
            )
        assert upload_v1.status_code == 200
        document_id = upload_v1.json()["document"]["id"]

        archive = client.delete(f"/api/documents/{document_id}")
        assert archive.status_code == 200
        assert archive.json()["message"] == "Document archived"

        listed_after_archive = client.get("/api/documents")
        assert listed_after_archive.status_code == 200
        assert document_id not in {document["id"] for document in listed_after_archive.json()}

        with (SAMPLE_DIR / "refund_policy_v2.txt").open("rb") as file_obj:
            upload_v2 = client.post(
                "/api/documents/upload",
                data={"title": title},
                files={"file": ("refund_policy_v2.txt", file_obj, "text/plain")},
            )
        assert upload_v2.status_code == 200
        upload_v2_data = upload_v2.json()
        assert upload_v2_data["document"]["id"] == document_id
        assert upload_v2_data["document"]["version"] == 2
        assert upload_v2_data["document"]["status"] == "indexed"
        assert upload_v2_data["document"]["archived_at"] is None

        scan = client.post(f"/api/freshness/scan/{document_id}")
        assert scan.status_code == 200
        assert scan.json()["stale_chunks"] >= 1


def test_archived_document_is_hidden_from_active_dashboard() -> None:
    title = f"Archived Dashboard Policy {uuid4()}"

    with TestClient(app) as client:
        with (SAMPLE_DIR / "refund_policy_v1.txt").open("rb") as file_obj:
            upload = client.post(
                "/api/documents/upload",
                data={"title": title},
                files={"file": ("refund_policy_v1.txt", file_obj, "text/plain")},
            )
        assert upload.status_code == 200
        document_id = upload.json()["document"]["id"]

        from app.database import SessionLocal
        from app.models import (
            Alert,
            Chunk,
            Contradiction,
            CoverageGap,
            RetrievalTest,
            ScanReport,
        )

        db = SessionLocal()
        try:
            chunk = db.query(Chunk).filter(Chunk.document_id == document_id).first()
            assert chunk is not None
            db.add(
                Alert(
                    document_id=document_id,
                    alert_type="test",
                    severity="high",
                    title="Archived alert",
                    description="Should not appear after archive.",
                )
            )
            db.add(
                Contradiction(
                    document_id=document_id,
                    chunk_a_id=chunk.id,
                    chunk_b_id=chunk.id,
                    topic="Archived contradiction",
                    severity="high",
                    explanation="Should not count after archive.",
                )
            )
            db.add(
                CoverageGap(
                    document_id=document_id,
                    topic="Archived gap",
                    reason="Should not count after archive.",
                    priority="high",
                )
            )
            db.add(
                RetrievalTest(
                    document_id=document_id,
                    query="Archived retrieval test",
                    expected_topic="Archived",
                    retrieved_chunk_ids="[]",
                    relevance_score=80,
                    freshness_score=80,
                    groundedness_score=80,
                    status="passed",
                )
            )
            db.add(
                ScanReport(
                    document_id=document_id,
                    risk_level="high",
                    freshness_score=25,
                    retrieval_health_score=80,
                    total_stale_chunks=1,
                    total_contradictions=1,
                    total_coverage_gaps=1,
                    summary="Archived report",
                    recommended_actions="[]",
                )
            )
            db.commit()
        finally:
            db.close()

        archive = client.delete(f"/api/documents/{document_id}")
        assert archive.status_code == 200

        summary = client.get("/api/dashboard/summary")
        assert summary.status_code == 200
        summary_data = summary.json()
        assert summary_data["total_documents"] == 0
        assert summary_data["total_chunks"] == 0
        assert summary_data["stale_chunks"] == 0
        assert summary_data["contradictions"] == 0
        assert summary_data["coverage_gaps"] == 0
        assert summary_data["retrieval_health_score"] == 0
        assert summary_data["latest_alerts"] == []
        assert summary_data["latest_reports"] == []

        assert client.get("/api/alerts").json() == []
        assert client.get("/api/reports").json() == []
        assert client.get("/api/dashboard/freshness-trends").json() == []

        health = client.get("/api/dashboard/retrieval-health")
        assert health.status_code == 200
        assert health.json()["score"] == 0
        assert health.json()["tests"] == []
