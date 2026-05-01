# RAG Freshness Monitor - Interview Explanation and LinkedIn Post

## 1. Short Interview Pitch

I built a RAG Freshness Monitor, which is a quality monitoring platform for RAG knowledge bases.

Normal RAG systems retrieve answers from indexed documents, but they can become unsafe when the original documents change and the vector database still contains old chunks. My project detects stale chunks, contradictions between old and new versions, coverage gaps, and retrieval health problems. It also provides a dashboard, alerts, scan reports, and a freshness-aware chat interface.

The system uses FastAPI for the backend, React for the frontend, SQLAlchemy for metadata storage, a vector-style retrieval layer, LangGraph for a multi-agent scan workflow, and Groq for LLM-based analysis.

---

## 2. Problem I Solved

In production RAG systems, documents are not static. Policies, prices, legal rules, product docs, and APIs change over time.

If old chunks remain in the vector database, the chatbot may answer with outdated or contradictory information.

Example:

```text
Old policy: Customers can request a refund within 30 days.
New policy: Customers can request a refund within 14 days.
```

A normal RAG chatbot may still retrieve the old 30-day chunk. My system detects that this old chunk is stale, flags the contradiction, creates an alert, and makes the updated 14-day source visible in chat.

---

## 3. What The Project Does

The project allows a user to:

1. Upload documents such as PDF, DOCX, TXT, Markdown, or URL content.
2. Extract text from the source.
3. Generate a file hash to detect source changes.
4. Create a document version record.
5. Split the text into chunks.
6. Generate embeddings or fallback hash vectors.
7. Store document metadata, chunks, versions, alerts, reports, and evaluation records.
8. Run a LangGraph freshness scan.
9. Detect stale chunks from old versions.
10. Detect contradictions between related chunks.
11. Detect coverage gaps.
12. Run retrieval health tests.
13. Generate a scan report.
14. Show results in a React dashboard.
15. Answer user questions with source freshness warnings.

---

## 4. Architecture

```text
React Frontend
      |
      v
FastAPI Backend
      |
      |-- Document Parser
      |-- Chunking Service
      |-- Embedding Service
      |-- Vector Search Service
      |-- Freshness Service
      |-- Contradiction Service
      |-- Coverage Gap Service
      |-- Retrieval Evaluation Service
      |-- Report Service
      |-- LangGraph Workflow
      |
      v
SQL Database
```

The frontend gives the user pages for dashboard, documents, alerts, reports, and chat.

The backend exposes REST APIs for document upload, freshness scans, dashboard metrics, alerts, reports, and chat.

---

## 5. Backend Flow Step By Step

### Step 1: Upload

The user uploads a document from the React frontend.

Endpoint:

```http
POST /api/documents/upload
```

The backend accepts either a file or a URL.

### Step 2: Parse

The parser extracts text:

- PDF: PyMuPDF
- DOCX: python-docx
- TXT/Markdown: normal text reader
- URL: requests and BeautifulSoup

### Step 3: Hash

The backend creates a SHA-256 hash from the extracted text.

The hash is used to check whether the uploaded content is new or already indexed.

### Step 4: Version

If the title is new, the system creates a new document.

If the same title already exists but the hash changed, the system treats the upload as a new version.

Important demo rule:

```text
Upload old and new versions with the same title.
```

Example:

```text
Refund Policy
Refund Policy
```

### Step 5: Mark Old Chunks Stale

When a new version is uploaded, old chunks from previous versions are marked stale.

This prevents the system from treating old knowledge as equally trustworthy.

### Step 6: Chunk

The chunking service splits the document into chunks of around 650 tokens with overlap.

The system stores chunk metadata such as:

- document ID
- version
- chunk index
- section title
- page number if available
- text
- token count
- freshness score
- stale status

### Step 7: Embed And Index

The embedding service uses Sentence Transformers if available.

If that model is not installed, the system uses a local hash-based embedding fallback so the app can still run without heavy ML dependencies.

The vector service supports ChromaDB if installed, and also has SQL fallback search using stored embedding JSON and lexical scoring.

### Step 8: Scan With LangGraph

The freshness workflow runs multiple agents:

1. Source Monitor Agent
2. Index Audit Agent
3. Freshness Scoring Agent
4. Contradiction Agent
5. Coverage Gap Agent
6. Retrieval Evaluation Agent
7. Report Agent

### Step 9: Report

The report service creates a scan report with:

- risk level
- freshness score
- retrieval health score
- stale chunk count
- contradiction count
- coverage gap count
- summary
- recommended actions

---

## 6. LangGraph Agents Explained

### Source Monitor Agent

Checks whether the original source changed by comparing hashes or looking for old versions.

### Index Audit Agent

Checks whether chunks belong to the latest document version and marks old chunks stale.

### Freshness Scoring Agent

Calculates freshness scores using recency, version match, index sync, source trust, and contradiction penalty.

### Contradiction Agent

Compares related chunks and detects conflicts.

Example:

```text
Premium users get 100 API calls per day.
Premium users get 250 API calls per day.
```

### Coverage Gap Agent

Finds topics mentioned in new content that are not strongly covered by fresh indexed chunks.

### Retrieval Evaluation Agent

Runs test queries and scores relevance, freshness, and groundedness.

### Report Agent

Creates the final scan report and alerts.

---

## 7. Database Used

The project uses SQLAlchemy as the database layer.

Current local default:

```text
SQLite
```

Configured in:

```text
backend/.env
DATABASE_URL=sqlite:///./data/rag_freshness.db
```

SQLite is good for local demo and development.

Recommended production database:

```text
PostgreSQL
```

Production example:

```env
DATABASE_URL=postgresql://user:password@host:5432/rag_freshness
```

Vector storage:

- Current reliable mode: SQL fallback search with embeddings stored in `chunks.embedding_json`.
- Optional local vector DB: ChromaDB.
- Future production upgrade: PostgreSQL with pgvector.

---

## 8. Important Tables

The backend models include:

- `users`
- `documents`
- `document_versions`
- `chunks`
- `alerts`
- `contradictions`
- `coverage_gaps`
- `retrieval_tests`
- `scan_reports`

The most important table is `chunks`, because stale detection and retrieval happen at the chunk level.

---

## 9. Can It Handle A 400-Page PDF?

Short answer:

```text
Yes, it can parse text-based 400-page PDFs in principle, but production reliability depends on hardware, timeout limits, and PDF quality.
```

Current capability:

- Uses PyMuPDF, which is fast for text-based PDFs.
- Splits long documents into chunks.
- Stores chunks and metadata in the database.
- Can scan stale chunks and contradictions.

Current limitations:

- Upload and parsing are synchronous, so very large PDFs can take time.
- Render free/low-tier instances may time out or run slowly on large PDFs.
- Scanned image PDFs need OCR, which is not currently implemented.
- The contradiction scan can become expensive if a document creates many chunks.
- It detects stale versions and contradictions, but it is not a full legal redline/diff engine yet.

Recommended production improvements for 400+ page PDFs:

1. Add background jobs with Celery, RQ, or FastAPI BackgroundTasks.
2. Store uploaded files in S3, Cloudinary, or another object store.
3. Add OCR for scanned PDFs using Tesseract or a cloud OCR API.
4. Add page-level progress tracking.
5. Compare only semantically related chunks instead of all chunk pairs.
6. Add document section extraction for better legal/rule comparison.
7. Add a dedicated "change summary" feature using old-version and new-version chunk matching.

Interview answer:

```text
The current MVP can handle long text-based PDFs because it uses PyMuPDF and chunk-based indexing. For production-scale 400-page legal PDFs, I would move parsing and scanning to background workers, use object storage, add OCR for scanned documents, and optimize contradiction detection with semantic candidate filtering. The architecture already supports this because processing is separated into parser, chunking, embedding, freshness, contradiction, and report services.
```

---

## 10. How To Demo The Project

Use the provided sample files.

### Demo 1: Refund Policy

1. Upload `sample_documents/refund_policy_v1.txt`.
2. Use title `Refund Policy`.
3. Ask chat: `What is the refund period?`
4. Expected answer: `30 days`.
5. Upload `sample_documents/refund_policy_v2.txt`.
6. Use the same title `Refund Policy`.
7. Run scan.
8. Expected result:
   - stale chunk detected
   - contradiction detected
   - alert generated
   - report generated
9. Ask chat again.
10. Expected answer: `14 days`.

### Demo 2: Pricing Policy

1. Upload `pricing_v1.txt`.
2. Use title `Pricing Policy`.
3. Upload `pricing_v2.txt`.
4. Use same title `Pricing Policy`.
5. Run scan.
6. Expected contradiction:

```text
100 API calls vs 250 API calls
```

---

## 11. What I Would Improve Next

If asked what is pending, answer honestly:

1. Add background workers for large PDFs.
2. Add OCR for scanned PDFs.
3. Add Alembic migrations.
4. Add PostgreSQL plus pgvector for production.
5. Add Docker and CI/CD.
6. Add more tests for auth, alerts, reports, and URL ingestion.
7. Add a visual diff page for old vs new document versions.
8. Add scheduled scans for live knowledge bases.

---

## 12. LinkedIn Post

I built a RAG Freshness Monitor for live knowledge bases.

Most RAG projects focus only on answering questions from documents. But in real production systems, documents keep changing:

- policies get updated
- pricing changes
- legal rules are revised
- product docs become outdated
- old chunks remain inside the vector database

That creates a serious problem:

The AI can answer from stale or contradictory knowledge.

So I built a full-stack system that monitors a RAG pipeline for freshness and reliability.

What it does:

- uploads and indexes documents
- tracks document versions
- detects stale chunks
- detects contradictions between old and new knowledge
- finds coverage gaps
- evaluates retrieval health
- generates alerts and scan reports
- provides a freshness-aware chat interface

Example:

Old policy:
`Refunds are allowed within 30 days.`

New policy:
`Refunds are allowed within 14 days.`

The system detects that the old 30-day chunk is stale, flags the contradiction, generates an alert, and helps the chatbot answer from the latest source.

Tech stack:

- FastAPI
- React
- LangGraph
- SQLAlchemy
- SQLite locally, PostgreSQL-ready for production
- ChromaDB/vector-search-ready architecture
- Groq LLM integration

This project taught me that production RAG is not only about retrieval. It is also about trust, freshness, source quality, and continuous monitoring.

I am positioning this as a RAG quality monitoring platform, not just another chatbot.

#RAG #LLM #GenerativeAI #FastAPI #ReactJS #LangGraph #VectorDatabase #AIEngineering #MachineLearning #OpenSource

