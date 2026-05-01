import os

import pytest


os.environ["GROQ_API_KEY"] = ""
os.environ.setdefault("DATABASE_URL", "sqlite:///./data/test_rag_freshness.db")


@pytest.fixture(autouse=True)
def clean_database():
    from app.database import SessionLocal, init_db
    from app.models import (
        Alert,
        Chunk,
        Contradiction,
        CoverageGap,
        Document,
        DocumentVersion,
        RetrievalTest,
        ScanReport,
        User,
    )

    init_db()
    models = [
        RetrievalTest,
        ScanReport,
        Alert,
        Contradiction,
        CoverageGap,
        Chunk,
        DocumentVersion,
        Document,
        User,
    ]
    db = SessionLocal()
    try:
        for model in models:
            db.query(model).delete(synchronize_session=False)
        db.commit()
    finally:
        db.close()

    yield

    db = SessionLocal()
    try:
        for model in models:
            db.query(model).delete(synchronize_session=False)
        db.commit()
    finally:
        db.close()
