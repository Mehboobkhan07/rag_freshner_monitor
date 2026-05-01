# RAG Freshness Monitor - Full Project Architecture

## 1. Project Name

**RAG Freshness Monitor for Live Knowledge Bases**

---

## 2. Simple Explanation

A normal RAG system answers questions from documents.

But in real companies, documents change again and again. Old policies, old pricing, old product information, old API docs, and old FAQs may still remain inside the vector database.

This creates a serious problem:

> The AI may answer from outdated or contradictory knowledge.

This project solves that problem.

The system monitors a RAG knowledge base and checks whether the stored knowledge is:

- fresh or outdated
- already synced with the latest source documents
- contradictory with other documents
- missing important updated information
- good enough for retrieval
- safe to use for answering users

So this project is not just a chatbot. It is a **quality monitoring system for RAG pipelines**.

---

## 3. Real-World Example

Suppose a company has a refund policy.

Old document:

```text
Customers can request refund within 30 days.
```

New document:

```text
Customers can request refund within 14 days.
```

If the RAG system still retrieves the old chunk, the AI gives the wrong answer.

The RAG Freshness Monitor should detect:

- old chunk exists in vector DB
- new policy has changed
- contradiction exists between 30 days and 14 days
- old chunk should be marked stale
- re-indexing should be triggered
- dashboard should show an alert

---

## 4. Main Goal

Build a full-stack AI system using:

- **React.js frontend**
- **FastAPI backend**
- **LangGraph multi-agent workflow**
- **PostgreSQL database**
- **pgvector or ChromaDB vector database**
- **LLM for contradiction and gap analysis**
- **Document parser for PDFs, text files, markdown, and web pages**

The final system should allow users to upload documents, index them, monitor freshness, detect contradictions, evaluate retrieval quality, and view alerts on a dashboard.

---

## 5. Core Features

### 5.1 Document Upload and Ingestion

User can upload:

- PDF files
- TXT files
- Markdown files
- DOCX files
- Website URLs

The backend extracts text, stores document metadata, chunks the text, creates embeddings, and stores chunks in the vector database.

---

### 5.2 Document Version Tracking

For every document, store:

- document ID
- title
- source type
- file hash
- version number
- created date
- updated date
- indexed date
- last checked date
- status

This helps detect if the source document changed after indexing.

---

### 5.3 Freshness Scoring

Each document and chunk should receive a freshness score.

Freshness score should consider:

- how old the document is
- whether source was updated after indexing
- whether chunk belongs to latest version
- source reliability
- contradiction risk
- retrieval usage frequency

Example score:

```text
Freshness Score = Recency Score + Version Score + Index Sync Score + Source Trust Score - Conflict Penalty
```

---

### 5.4 Stale Chunk Detection

The system should detect stale chunks.

A chunk is stale if:

- source document has a newer version
- chunk belongs to an old version
- document was modified after indexing
- better updated chunk exists on the same topic

---

### 5.5 Contradiction Detection

The system should compare similar chunks and detect conflicts.

Example:

Chunk A:

```text
Premium plan gives 100 API calls per day.
```

Chunk B:

```text
Premium plan gives 250 API calls per day.
```

The system should flag this as contradiction.

---

### 5.6 Coverage Gap Detection

The system should detect missing knowledge.

Example:

A new release note says:

```text
We launched SSO login for enterprise users.
```

But no indexed chunk covers SSO login.

The system should create a coverage gap alert.

---

### 5.7 Retrieval Health Evaluation

The system should run test questions against the knowledge base.

For each test question, it should check:

- were relevant chunks retrieved?
- were retrieved chunks fresh?
- did retrieved chunks contradict each other?
- was answer properly grounded?
- was confidence high or low?

---

### 5.8 Dashboard and Alerts

The frontend should show:

- total documents
- total chunks
- stale chunks
- contradictions
- coverage gaps
- retrieval health score
- latest alerts
- document freshness chart
- detailed report page

---

## 6. User Roles

### Admin

Can:

- upload documents
- trigger indexing
- run freshness scan
- view dashboard
- review contradictions
- approve re-indexing
- delete documents

### Viewer

Can:

- view dashboard
- view reports
- ask questions from the knowledge base

---

## 7. System Architecture

```text
React Frontend
      |
      v
FastAPI Backend
      |
      |---- Document Ingestion Service
      |---- Chunking Service
      |---- Embedding Service
      |---- Vector Store Service
      |---- Freshness Monitor Service
      |---- LangGraph Agent Workflow
      |---- Retrieval Evaluation Service
      |---- Alert Service
      |
      v
PostgreSQL Database
      |
      v
Vector Database
```

---

## 8. Full Workflow

### Step 1: User Uploads Document

User uploads a file from the React dashboard.

Frontend sends file to:

```http
POST /api/documents/upload
```

Backend stores file and extracts text.

---

### Step 2: Backend Extracts Text

Use:

- PyMuPDF for PDF
- python-docx for DOCX
- normal file reader for TXT and MD
- BeautifulSoup for web page scraping

Extracted text is stored in the database.

---

### Step 3: Generate File Hash

The backend generates a hash of the document content.

Example:

```python
hash = sha256(document_text.encode()).hexdigest()
```

This hash helps detect changes later.

---

### Step 4: Create Document Record

Store document metadata in PostgreSQL.

Example:

```json
{
  "title": "Refund Policy",
  "source_type": "pdf",
  "version": 1,
  "file_hash": "abc123",
  "status": "uploaded"
}
```

---

### Step 5: Chunk the Document

Split document into meaningful chunks.

Recommended chunking strategy:

- chunk size: 500 to 800 tokens
- overlap: 80 to 120 tokens
- preserve headings
- store section title
- store page number if PDF

Each chunk should have metadata.

Example:

```json
{
  "doc_id": "doc_123",
  "chunk_id": "chunk_456",
  "section_title": "Refund Rules",
  "page_number": 4,
  "version": 1,
  "text": "Customers can request refund within 30 days."
}
```

---

### Step 6: Generate Embeddings

Use embedding model:

Option 1:

```text
sentence-transformers/all-MiniLM-L6-v2
```

Option 2:

```text
text-embedding-3-small
```

Store embeddings in pgvector or ChromaDB.

---

### Step 7: Run LangGraph Freshness Workflow

After indexing, trigger LangGraph workflow.

Agents:

1. Source Monitor Agent
2. Index Audit Agent
3. Freshness Scoring Agent
4. Contradiction Detection Agent
5. Coverage Gap Agent
6. Retrieval Evaluation Agent
7. Report Agent

---

## 9. LangGraph Multi-Agent Workflow

### 9.1 Graph State

Create a shared state object.

```python
class FreshnessState(TypedDict):
    document_id: str
    document_text: str
    chunks: list
    similar_chunks: list
    stale_chunks: list
    contradictions: list
    coverage_gaps: list
    retrieval_tests: list
    alerts: list
    final_report: dict
```

---

### 9.2 Agent 1: Source Monitor Agent

Purpose:

- check if document changed
- compare latest hash with stored hash
- detect new version
- check whether older chunks exist for the same document family
- decide whether the workflow should do a full index audit or only retrieval evaluation

Input:

```text
document_id
```

Current implementation file:

```text
backend/app/langgraph_workflows/agents/source_monitor_agent.py
```

What it does in code:

1. Loads the document from the database.
2. If source is a URL, fetches and parses the URL again.
3. If source is a saved file, parses the saved file again.
4. Creates a fresh hash from the latest source text.
5. Compares new hash with stored `document.file_hash`.
6. Checks if any older-version chunks exist.
7. Sets `source_status.changed = true` when source changed or old chunks exist.

Output:

```json
{
  "changed": true,
  "old_hash": "abc123",
  "new_hash": "xyz789",
  "change_type": "modified"
}
```

Decision:

```text
If changed = true -> go to Index Audit Agent
If changed = false -> go to Retrieval Evaluation Agent
```

---

### 9.3 Agent 2: Index Audit Agent

Purpose:

- check whether vector DB has latest document chunks
- identify old chunks
- identify missing chunks
- identify duplicate chunks
- mark old-version chunks as stale

Current implementation file:

```text
backend/app/langgraph_workflows/agents/index_audit_agent.py
```

What it does in code:

1. Loads all chunks for a document.
2. Compares each chunk version with the latest document version.
3. Marks chunks stale when `chunk.version < document.version`.
4. Reports if latest-version chunks are missing.
5. Returns an `index_audit` object into the LangGraph state.

Output:

```json
{
  "index_synced": false,
  "stale_chunks": ["chunk_1", "chunk_2"],
  "missing_sections": ["pricing update"]
}
```

---

### 9.4 Agent 3: Freshness Scoring Agent

Purpose:

- assign freshness score to each document and chunk
- update stale chunk scores
- update document-level freshness score

Current implementation file:

```text
backend/app/langgraph_workflows/agents/freshness_scoring_agent.py
```

Scoring signals:

- document recency
- whether chunk version matches latest document version
- whether document was indexed after update
- source type trust
- contradiction penalty
- stale chunk penalty

Scoring example:

```text
90-100 = very fresh
70-89 = acceptable
40-69 = risky
0-39 = stale
```

Output:

```json
{
  "document_freshness_score": 62,
  "chunk_scores": [
    {
      "chunk_id": "chunk_1",
      "score": 35,
      "reason": "Old version and source updated after indexing"
    }
  ]
}
```

---

### 9.5 Agent 4: Contradiction Detection Agent

Purpose:

- find semantically similar chunks
- check if they disagree
- save contradiction records
- create contradiction alerts

Process:

1. group chunks by topic
2. compare similar chunks
3. use heuristic numeric/conflict checks
4. use LLM when enabled and when candidate pair is suitable
5. classify:
   - entailment
   - neutral
   - contradiction

Current implementation files:

```text
backend/app/langgraph_workflows/agents/contradiction_agent.py
backend/app/services/contradiction_service.py
```

Important:

- The system does not call every difference a contradiction.
- A contradiction means two chunks directly disagree on the same topic.
- A new section, renamed section, or extra requirement may become a coverage gap or stale update instead of a contradiction.

Output:

```json
{
  "contradictions": [
    {
      "topic": "refund policy",
      "chunk_a": "Refund allowed within 30 days",
      "chunk_b": "Refund allowed within 14 days",
      "severity": "high",
      "reason": "Different refund duration found for same policy"
    }
  ]
}
```

---

### 9.6 Agent 5: Coverage Gap Agent

Purpose:

- identify missing topics in knowledge base
- identify topics mentioned in source text but weakly covered by fresh chunks
- create coverage gap alerts

Inputs:

- new document sections
- query logs
- low-confidence retrievals
- recent updates

Current implementation files:

```text
backend/app/langgraph_workflows/agents/coverage_gap_agent.py
backend/app/services/coverage_gap_service.py
```

What it does in code:

1. Extracts candidate topics from the latest document text.
2. Searches fresh chunks for those topics.
3. Creates a gap when a topic is mentioned but not strongly covered.
4. Limits topic extraction for large PDFs so noisy legal text does not create thousands of fake gaps.

Output:

```json
{
  "coverage_gaps": [
    {
      "topic": "SSO login",
      "reason": "New release note mentions SSO but no indexed chunk found",
      "priority": "high"
    }
  ]
}
```

---

### 9.7 Agent 6: Retrieval Evaluation Agent

Purpose:

- run test queries
- check retrieved chunks
- calculate retrieval health
- store retrieval evaluation records

Example test query:

```text
What is the current refund period?
```

Evaluation criteria:

- top-k relevance
- chunk freshness
- contradiction count
- source reliability
- answer groundedness

Current implementation files:

```text
backend/app/langgraph_workflows/agents/retrieval_eval_agent.py
backend/app/services/retrieval_eval_service.py
```

What it does in code:

1. Creates test queries from document title and extracted topics.
2. Runs retrieval against indexed chunks.
3. Calculates relevance score, freshness score, and groundedness score.
4. Applies contradiction penalty.
5. Stores results in `retrieval_tests`.

Output:

```json
{
  "retrieval_health_score": 74,
  "failed_queries": [
    {
      "query": "What is the current refund period?",
      "issue": "Top result came from stale chunk"
    }
  ]
}
```

---

### 9.8 Agent 7: Report Agent

Purpose:

- create final report
- create alerts
- recommend next action
- store scan report history

Current implementation files:

```text
backend/app/langgraph_workflows/agents/report_agent.py
backend/app/services/report_service.py
```

What it does in code:

1. Counts stale chunks, contradictions, and coverage gaps.
2. Calculates risk level.
3. Creates report summary.
4. Creates recommended actions.
5. Stores the report in `scan_reports`.
6. Creates alert when risk is medium or high.

Output:

```json
{
  "summary": "Refund policy contains outdated and contradictory chunks.",
  "risk_level": "high",
  "recommended_actions": [
    "Re-index refund_policy_v2.pdf",
    "Deactivate old chunks from version 1",
    "Review contradiction between 30 days and 14 days"
  ]
}
```

---

## 10. LangGraph Edges

```text
START
  |
  v
Source Monitor Agent
  |
  |-- changed = true --> Index Audit Agent
  |                         |
  |                         v
  |                    Freshness Scoring Agent
  |                         |
  |                         v
  |                    Contradiction Detection Agent
  |                         |
  |                         v
  |                    Coverage Gap Agent
  |                         |
  |                         v
  |                    Retrieval Evaluation Agent
  |                         |
  |                         v
  |                    Report Agent
  |                         |
  |                         v
  |                       END
  |
  |-- changed = false --> Retrieval Evaluation Agent
                            |
                            v
                         Report Agent
                            |
                            v
                           END
```

---

## 11. Backend Architecture

### Backend Framework

Use:

```text
FastAPI
```

### Backend Responsibilities

- user authentication
- document upload
- text extraction
- chunking
- embedding
- vector DB storage
- LangGraph workflow execution
- report generation
- dashboard API
- question answering API

### Backend Request Flow

Document upload flow:

```text
React upload form
      |
      v
POST /api/documents/upload
      |
      v
document_service.py
      |
      |-- document_parser.py extracts text
      |-- file_hash.py creates SHA-256 hash
      |-- document version is created or updated
      |-- old chunks are marked stale if content changed
      |-- chunking_service.py creates chunks
      |-- embedding_service.py creates embeddings
      |-- vector_store.py stores/searches vectors
      |
      v
SQL database stores metadata, versions, chunks, and scores
```

Freshness scan flow:

```text
POST /api/freshness/scan/{document_id}
      |
      v
freshness_graph.py
      |
      v
Source Monitor -> Index Audit -> Freshness Scoring -> Contradiction -> Coverage Gap -> Retrieval Eval -> Report
      |
      v
alerts, retrieval tests, and scan reports are stored
```

Chat flow:

```text
POST /api/chat/query
      |
      v
vector_store.py retrieves relevant chunks
      |
      v
chat_service.py creates answer
      |
      v
response includes answer, sources, freshness scores, and warnings
```

### Backend API Groups

- `routes_auth.py`: register, login, current user.
- `routes_documents.py`: upload, list, detail, issues, delete, re-index.
- `routes_freshness.py`: scan one document, scan all documents, freshness status.
- `routes_dashboard.py`: summary cards, freshness trends, retrieval health chart.
- `routes_alerts.py`: list alerts, view alert, resolve alert.
- `routes_reports.py`: list reports, report detail, reports by document.
- `routes_chat.py`: freshness-aware RAG chat.

---

## 12. Backend Folder Structure

```text
backend/
│
├── app/
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   ├── dependencies.py
│   │
│   ├── api/
│   │   ├── routes_auth.py
│   │   ├── routes_documents.py
│   │   ├── routes_dashboard.py
│   │   ├── routes_freshness.py
│   │   ├── routes_chat.py
│   │   └── routes_reports.py
│   │
│   ├── models/
│   │   ├── user.py
│   │   ├── document.py
│   │   ├── chunk.py
│   │   ├── alert.py
│   │   ├── report.py
│   │   └── evaluation.py
│   │
│   ├── schemas/
│   │   ├── auth_schema.py
│   │   ├── document_schema.py
│   │   ├── freshness_schema.py
│   │   ├── report_schema.py
│   │   └── chat_schema.py
│   │
│   ├── services/
│   │   ├── document_parser.py
│   │   ├── chunking_service.py
│   │   ├── embedding_service.py
│   │   ├── vector_store.py
│   │   ├── freshness_service.py
│   │   ├── contradiction_service.py
│   │   ├── coverage_gap_service.py
│   │   ├── retrieval_eval_service.py
│   │   ├── report_service.py
│   │   └── chat_service.py
│   │
│   ├── langgraph_workflows/
│   │   ├── freshness_state.py
│   │   ├── freshness_graph.py
│   │   ├── agents/
│   │   │   ├── source_monitor_agent.py
│   │   │   ├── index_audit_agent.py
│   │   │   ├── freshness_scoring_agent.py
│   │   │   ├── contradiction_agent.py
│   │   │   ├── coverage_gap_agent.py
│   │   │   ├── retrieval_eval_agent.py
│   │   │   └── report_agent.py
│   │
│   ├── prompts/
│   │   ├── contradiction_prompt.py
│   │   ├── coverage_gap_prompt.py
│   │   ├── report_prompt.py
│   │   └── answer_prompt.py
│   │
│   ├── utils/
│   │   ├── file_hash.py
│   │   ├── text_cleaner.py
│   │   ├── logger.py
│   │   └── response.py
│   │
│   └── tests/
│       ├── test_document_upload.py
│       ├── test_freshness_scan.py
│       └── test_retrieval.py
│
├── uploads/
├── requirements.txt
├── Dockerfile
└── README.md
```

---

## 13. Frontend Architecture

### Frontend Framework

Use:

```text
React.js
```

Recommended setup:

```text
Vite + React
```

### Frontend Responsibilities

- login/register pages
- document upload page
- dashboard page
- alerts page
- reports page
- document detail page
- chat/Q&A page
- scan trigger button
- report visualization

---

## 14. Frontend Folder Structure

```text
frontend/
│
├── src/
│   ├── main.jsx
│   ├── App.jsx
│   │
│   ├── api/
│   │   ├── axiosClient.js
│   │   ├── authApi.js
│   │   ├── documentApi.js
│   │   ├── dashboardApi.js
│   │   ├── freshnessApi.js
│   │   ├── reportApi.js
│   │   └── chatApi.js
│   │
│   ├── components/
│   │   ├── Navbar.jsx
│   │   ├── Sidebar.jsx
│   │   ├── StatCard.jsx
│   │   ├── UploadBox.jsx
│   │   ├── AlertCard.jsx
│   │   ├── ReportCard.jsx
│   │   ├── FreshnessBadge.jsx
│   │   ├── LoadingSpinner.jsx
│   │   └── ErrorMessage.jsx
│   │
│   ├── pages/
│   │   ├── Login.jsx
│   │   ├── Register.jsx
│   │   ├── Dashboard.jsx
│   │   ├── Documents.jsx
│   │   ├── DocumentDetail.jsx
│   │   ├── Alerts.jsx
│   │   ├── Reports.jsx
│   │   ├── ReportDetail.jsx
│   │   └── Chat.jsx
│   │
│   ├── hooks/
│   │   ├── useAuth.js
│   │   ├── useDocuments.js
│   │   └── useDashboard.js
│   │
│   ├── context/
│   │   └── AuthContext.jsx
│   │
│   ├── routes/
│   │   └── AppRoutes.jsx
│   │
│   ├── styles/
│   │   └── index.css
│   │
│   └── utils/
│       ├── formatDate.js
│       └── scoreColor.js
│
├── package.json
├── vite.config.js
└── README.md
```

---

## 15. Frontend Pages

### 15.1 Dashboard Page

Show:

- total documents
- total chunks
- average freshness score
- total stale chunks
- total contradictions
- total coverage gaps
- retrieval health score
- latest alerts

Cards:

```text
Documents: 24
Chunks: 1,842
Freshness Score: 78%
Stale Chunks: 42
Contradictions: 6
Coverage Gaps: 3
Retrieval Health: 81%
```

---

### 15.2 Documents Page

Show table:

| Title | Source | Version | Freshness | Status | Last Indexed | Action |
|---|---|---|---|---|---|---|
| Refund Policy | PDF | v2 | 62 | Risky | 2026-04-20 | Scan |

Actions:

- view document
- run scan
- re-index
- delete

---

### 15.3 Document Detail Page

Show:

- document metadata
- freshness score
- chunks
- stale chunks
- detected contradictions
- coverage gaps
- indexing history

---

### 15.4 Alerts Page

Show alerts:

- stale document alert
- contradiction alert
- coverage gap alert
- retrieval failure alert

Each alert should include:

- severity
- topic
- reason
- suggested action
- status: open/resolved

---

### 15.5 Reports Page

Show list of generated scan reports.

Each report contains:

- document name
- risk level
- scan date
- total issues
- recommended actions

---

### 15.6 Chat Page

User can ask questions from the knowledge base.

The answer should show:

- final answer
- retrieved sources
- source freshness score
- warning if stale source was used

Example:

```text
Answer: Customers can request refund within 14 days.

Sources:
1. Refund Policy v2 - Freshness: 94%

Warning:
Old refund policy v1 says 30 days, but it is marked stale.
```

---

## 16. Database Schema

Use PostgreSQL.

---

### 16.1 users table

```sql
CREATE TABLE users (
    id UUID PRIMARY KEY,
    name VARCHAR(100),
    email VARCHAR(150) UNIQUE NOT NULL,
    hashed_password TEXT NOT NULL,
    role VARCHAR(20) DEFAULT 'admin',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

---

### 16.2 documents table

```sql
CREATE TABLE documents (
    id UUID PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    source_type VARCHAR(50),
    source_url TEXT,
    file_path TEXT,
    file_hash TEXT,
    version INTEGER DEFAULT 1,
    status VARCHAR(50) DEFAULT 'uploaded',
    freshness_score FLOAT DEFAULT 0,
    last_indexed_at TIMESTAMP,
    last_checked_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

---

### 16.3 document_versions table

```sql
CREATE TABLE document_versions (
    id UUID PRIMARY KEY,
    document_id UUID REFERENCES documents(id),
    version INTEGER,
    file_hash TEXT,
    extracted_text TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

---

### 16.4 chunks table

```sql
CREATE TABLE chunks (
    id UUID PRIMARY KEY,
    document_id UUID REFERENCES documents(id),
    version INTEGER,
    chunk_index INTEGER,
    section_title TEXT,
    page_number INTEGER,
    text TEXT,
    token_count INTEGER,
    embedding_id TEXT,
    freshness_score FLOAT DEFAULT 0,
    is_stale BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

---

### 16.5 alerts table

```sql
CREATE TABLE alerts (
    id UUID PRIMARY KEY,
    document_id UUID REFERENCES documents(id),
    alert_type VARCHAR(50),
    severity VARCHAR(20),
    title VARCHAR(255),
    description TEXT,
    suggested_action TEXT,
    status VARCHAR(20) DEFAULT 'open',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    resolved_at TIMESTAMP
);
```

---

### 16.6 contradictions table

```sql
CREATE TABLE contradictions (
    id UUID PRIMARY KEY,
    document_id UUID REFERENCES documents(id),
    chunk_a_id UUID REFERENCES chunks(id),
    chunk_b_id UUID REFERENCES chunks(id),
    topic VARCHAR(255),
    severity VARCHAR(20),
    explanation TEXT,
    status VARCHAR(20) DEFAULT 'open',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

---

### 16.7 coverage_gaps table

```sql
CREATE TABLE coverage_gaps (
    id UUID PRIMARY KEY,
    document_id UUID REFERENCES documents(id),
    topic VARCHAR(255),
    reason TEXT,
    priority VARCHAR(20),
    status VARCHAR(20) DEFAULT 'open',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

---

### 16.8 retrieval_tests table

```sql
CREATE TABLE retrieval_tests (
    id UUID PRIMARY KEY,
    query TEXT,
    expected_topic VARCHAR(255),
    retrieved_chunk_ids TEXT,
    relevance_score FLOAT,
    freshness_score FLOAT,
    groundedness_score FLOAT,
    status VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

---

### 16.9 scan_reports table

```sql
CREATE TABLE scan_reports (
    id UUID PRIMARY KEY,
    document_id UUID REFERENCES documents(id),
    risk_level VARCHAR(20),
    freshness_score FLOAT,
    retrieval_health_score FLOAT,
    total_stale_chunks INTEGER,
    total_contradictions INTEGER,
    total_coverage_gaps INTEGER,
    summary TEXT,
    recommended_actions TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

---

## 17. API Endpoints

### 17.1 Auth APIs

```http
POST /api/auth/register
POST /api/auth/login
GET  /api/auth/me
```

---

### 17.2 Document APIs

```http
POST   /api/documents/upload
GET    /api/documents
GET    /api/documents/{document_id}
DELETE /api/documents/{document_id}
POST   /api/documents/{document_id}/reindex
```

---

### 17.3 Freshness APIs

```http
POST /api/freshness/scan/{document_id}
POST /api/freshness/scan-all
GET  /api/freshness/status/{document_id}
```

---

### 17.4 Dashboard APIs

```http
GET /api/dashboard/summary
GET /api/dashboard/freshness-trends
GET /api/dashboard/retrieval-health
```

---

### 17.5 Alerts APIs

```http
GET   /api/alerts
GET   /api/alerts/{alert_id}
PATCH /api/alerts/{alert_id}/resolve
```

---

### 17.6 Reports APIs

```http
GET /api/reports
GET /api/reports/{report_id}
GET /api/reports/document/{document_id}
```

---

### 17.7 Chat APIs

```http
POST /api/chat/query
```

Request:

```json
{
  "query": "What is the refund period?"
}
```

Response:

```json
{
  "answer": "Customers can request refund within 14 days.",
  "sources": [
    {
      "document": "Refund Policy v2",
      "chunk_id": "chunk_123",
      "freshness_score": 94
    }
  ],
  "warnings": [
    "Older refund policy v1 contains conflicting information and is marked stale."
  ]
}
```

---

## 18. Service Details

### 18.1 document_parser.py

Responsibilities:

- parse PDF
- parse DOCX
- parse TXT
- parse Markdown
- scrape URL content

Functions:

```python
parse_pdf(file_path)
parse_docx(file_path)
parse_txt(file_path)
parse_markdown(file_path)
parse_url(url)
```

---

### 18.2 chunking_service.py

Responsibilities:

- clean text
- split into chunks
- preserve section titles
- add metadata

Functions:

```python
chunk_text(text, document_id, version)
count_tokens(text)
```

---

### 18.3 embedding_service.py

Responsibilities:

- generate embeddings
- batch embeddings
- handle embedding model

Functions:

```python
embed_text(text)
embed_chunks(chunks)
```

---

### 18.4 vector_store.py

Responsibilities:

- insert embeddings
- search similar chunks
- delete old embeddings
- update chunk metadata

Functions:

```python
add_chunks(chunks)
search(query, top_k=5)
delete_document_vectors(document_id)
find_similar_chunks(chunk_text, top_k=10)
```

---

### 18.5 freshness_service.py

Responsibilities:

- calculate freshness score
- detect stale chunks
- compare document versions

Functions:

```python
calculate_document_freshness(document_id)
calculate_chunk_freshness(chunk)
detect_stale_chunks(document_id)
```

---

### 18.6 contradiction_service.py

Responsibilities:

- find similar chunks
- call LLM for contradiction classification
- store contradiction results

Functions:

```python
find_candidate_pairs(document_id)
detect_contradiction(chunk_a, chunk_b)
save_contradictions(results)
```

---

### 18.7 coverage_gap_service.py

Responsibilities:

- compare recent updates with indexed topics
- detect missing topics
- analyze low-confidence query logs

Functions:

```python
extract_topics(text)
find_missing_topics(document_id)
save_coverage_gaps(gaps)
```

---

### 18.8 retrieval_eval_service.py

Responsibilities:

- run test queries
- evaluate top-k retrieval
- calculate retrieval health

Functions:

```python
run_retrieval_tests(document_id)
evaluate_retrieval(query, expected_topic)
calculate_retrieval_health(document_id)
```

---

### 18.9 report_service.py

Responsibilities:

- create scan report
- create dashboard summary
- create recommended actions

Functions:

```python
generate_report(document_id)
get_dashboard_summary()
```

---

## 19. Prompt Templates

### 19.1 Contradiction Detection Prompt

```text
You are a knowledge base consistency auditor.

Compare the following two chunks.

Chunk A:
{chunk_a}

Chunk B:
{chunk_b}

Classify the relationship as:
- contradiction
- agreement
- neutral

Return JSON only:
{
  "relationship": "",
  "severity": "low | medium | high",
  "topic": "",
  "explanation": "",
  "recommended_action": ""
}
```

---

### 19.2 Coverage Gap Prompt

```text
You are a RAG coverage gap analyst.

Given the following document update and the current indexed topics, identify missing knowledge areas.

Document Update:
{document_update}

Indexed Topics:
{indexed_topics}

Return JSON only:
{
  "coverage_gaps": [
    {
      "topic": "",
      "reason": "",
      "priority": "low | medium | high"
    }
  ]
}
```

---

### 19.3 Report Prompt

```text
You are a RAG quality report generator.

Create a concise technical report based on:

Freshness Score:
{freshness_score}

Contradictions:
{contradictions}

Coverage Gaps:
{coverage_gaps}

Retrieval Evaluation:
{retrieval_results}

Return JSON only:
{
  "risk_level": "",
  "summary": "",
  "recommended_actions": []
}
```

---

## 20. Freshness Score Formula

Use this simple formula in MVP:

```text
Freshness Score = 
(0.30 * Recency Score) +
(0.30 * Version Match Score) +
(0.20 * Index Sync Score) +
(0.10 * Source Trust Score) -
(0.10 * Conflict Penalty)
```

### Recency Score

```text
Updated within 7 days = 100
Updated within 30 days = 80
Updated within 90 days = 60
Updated within 180 days = 40
Older than 180 days = 20
```

### Version Match Score

```text
Latest version = 100
Old version = 30
```

### Index Sync Score

```text
Document indexed after latest update = 100
Document updated after indexing = 20
```

### Source Trust Score

```text
Official document = 100
Internal note = 70
Unknown source = 40
```

### Conflict Penalty

```text
High contradiction = 30
Medium contradiction = 15
Low contradiction = 5
No contradiction = 0
```

---

## 21. Retrieval Health Score

Use this formula:

```text
Retrieval Health Score =
(0.40 * Relevance Score) +
(0.30 * Freshness Score) +
(0.20 * Groundedness Score) -
(0.10 * Contradiction Penalty)
```

---

## 22. MVP Build Plan

### Phase 1: Basic Backend Setup

Tasks:

1. Create FastAPI project.
2. Configure PostgreSQL connection.
3. Create database models.
4. Create auth APIs.
5. Add CORS for React frontend.
6. Create base response format.

Deliverable:

```text
Backend server running at http://localhost:8000
```

---

### Phase 2: Document Upload and Parsing

Tasks:

1. Create upload endpoint.
2. Save uploaded files in uploads folder.
3. Extract text from PDF, TXT, MD, and DOCX.
4. Generate file hash.
5. Store document metadata.
6. Store extracted text in document_versions table.

Deliverable:

```text
User can upload document and backend extracts text.
```

---

### Phase 3: Chunking and Embedding

Tasks:

1. Create chunking service.
2. Split text into chunks.
3. Generate embeddings.
4. Store chunk metadata in PostgreSQL.
5. Store vectors in pgvector or ChromaDB.

Deliverable:

```text
Uploaded documents are searchable through vector search.
```

---

### Phase 4: Basic RAG Chat

Tasks:

1. Create /api/chat/query endpoint.
2. Convert user query into embedding.
3. Retrieve top-k chunks.
4. Generate LLM answer.
5. Return answer with sources and freshness scores.

Deliverable:

```text
User can ask questions from uploaded documents.
```

---

### Phase 5: Freshness Monitor

Tasks:

1. Detect document age.
2. Detect if document changed after indexing.
3. Calculate freshness score.
4. Mark stale chunks.
5. Store freshness score in database.

Deliverable:

```text
System can detect stale documents and stale chunks.
```

---

### Phase 6: Contradiction Detection

Tasks:

1. Find semantically similar chunks.
2. Compare chunks using LLM.
3. Store contradiction results.
4. Create contradiction alerts.

Deliverable:

```text
System can detect conflicting information.
```

---

### Phase 7: Coverage Gap Detection

Tasks:

1. Extract topics from new documents.
2. Compare with indexed topics.
3. Detect missing topics.
4. Create coverage gap alerts.

Deliverable:

```text
System can detect missing knowledge areas.
```

---

### Phase 8: LangGraph Workflow

Tasks:

1. Create FreshnessState.
2. Create all agent nodes.
3. Add conditional edges.
4. Connect workflow to /api/freshness/scan/{document_id}.
5. Save final report.

Deliverable:

```text
One scan runs the complete multi-agent freshness workflow.
```

---

### Phase 9: React Frontend

Tasks:

1. Create Vite React app.
2. Add routing.
3. Create dashboard layout.
4. Create upload page.
5. Create documents table.
6. Create document detail page.
7. Create alerts page.
8. Create reports page.
9. Create chat page.
10. Connect all pages to FastAPI APIs.

Deliverable:

```text
Complete React dashboard connected to backend.
```

---

### Phase 10: Testing and Evaluation

Tasks:

1. Add sample documents with contradictions.
2. Add stale version and fresh version documents.
3. Run scan.
4. Verify alerts.
5. Test RAG answer with stale and fresh sources.
6. Add backend unit tests.

Deliverable:

```text
Project demo shows stale detection, contradiction detection, coverage gap detection, and RAG chat.
```

---

## 23. Sample Demo Dataset

Create these sample documents manually.

### refund_policy_v1.txt

```text
Refund Policy

Customers can request a refund within 30 days of purchase.
Refunds are processed within 7 business days.
```

### refund_policy_v2.txt

```text
Refund Policy

Customers can request a refund within 14 days of purchase.
Refunds are processed within 5 business days.
```

### pricing_v1.txt

```text
Premium users get 100 API calls per day.
Enterprise users get unlimited API calls.
```

### pricing_v2.txt

```text
Premium users get 250 API calls per day.
Enterprise users get unlimited API calls.
```

### release_note_sso.txt

```text
Release Note

We launched Single Sign-On login for enterprise customers.
Admins can enable SSO from the security settings page.
```

Expected results:

- refund policy contradiction detected
- pricing contradiction detected
- stale v1 chunks marked stale
- SSO coverage gap detected if not indexed

---

## 24. Environment Variables

Backend `.env`:

```env
APP_NAME=RAG Freshness Monitor
APP_ENV=development
BACKEND_PORT=8000

DATABASE_URL=postgresql://postgres:password@localhost:5432/rag_freshness

VECTOR_DB=chroma
CHROMA_PERSIST_DIR=./data/chroma_db

EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2

LLM_PROVIDER=groq
GROQ_API_KEY=your_key_here
GROQ_MODEL=llama-3.3-70b-versatile

JWT_SECRET=change_this_secret
JWT_ALGORITHM=HS256

FRONTEND_URL=http://localhost:5173
```

Frontend `.env`:

```env
VITE_API_BASE_URL=http://localhost:8000/api
```

Important:

Do not commit `.env` files to GitHub.

---

## 25. Required Backend Packages

```txt
fastapi
uvicorn
python-multipart
sqlalchemy
psycopg2-binary
alembic
pydantic
pydantic-settings
python-jose
passlib[bcrypt]
python-dotenv

langgraph
langchain
langchain-community
langchain-groq

sentence-transformers
chromadb

pymupdf
python-docx
beautifulsoup4
requests

numpy
pandas
scikit-learn
```

---

## 26. Required Frontend Packages

```bash
npm install axios react-router-dom
npm install lucide-react
npm install recharts
npm install react-hot-toast
```

Optional UI:

```bash
npm install @tanstack/react-query
```

---

## 27. Important Implementation Rules

### Rule 1: Do not build only a chatbot

The main project is a monitoring system.

Chat is only one feature.

---

### Rule 2: Every answer must show source freshness

When user asks a question, answer should include:

- source document
- chunk text
- freshness score
- stale warning if needed

---

### Rule 3: Never delete old chunks immediately

Mark old chunks as stale first.

Admin can decide whether to deactivate or delete them.

---

### Rule 4: Store every scan report

Every freshness scan should create a report.

This helps show audit trail.

---

### Rule 5: Use structured JSON from LLM

All LLM-based agents should return JSON only.

This makes backend reliable.

---

## 28. Resume Bullet Points

Use these after building the project.

### Bullet 1

Built a production-style RAG Freshness Monitor using FastAPI, React, LangGraph, and vector search to detect stale chunks, contradictory knowledge, and coverage gaps across live knowledge bases.

### Bullet 2

Designed a multi-agent LangGraph workflow with source monitoring, index auditing, freshness scoring, contradiction detection, retrieval evaluation, and automated report generation.

### Bullet 3

Implemented metadata-aware chunking, document version tracking, vector indexing, retrieval health scoring, and dashboard alerts to improve reliability of RAG-based answers.

### Bullet 4

Developed a React admin dashboard for document uploads, freshness scans, contradiction reports, stale chunk alerts, and source-grounded chat with freshness warnings.

---

## 29. Interview Explanation

Use this explanation:

```text
I built a RAG Freshness Monitor, which is a quality monitoring system for RAG pipelines. 
Normal RAG systems answer questions from documents, but they fail when documents become outdated or contradictory. 
My system tracks document versions, detects stale chunks, finds contradictions across similar chunks, identifies coverage gaps, and evaluates retrieval health. 
I used LangGraph to coordinate multiple agents such as source monitor, index auditor, freshness scorer, contradiction detector, coverage gap analyzer, and report generator. 
The backend is built with FastAPI, the frontend is built with React, and the system stores metadata in PostgreSQL and embeddings in a vector database.
```

---

## 30. Final Expected Demo Flow

During demo, show this flow:

1. Upload old refund policy.
2. Ask chatbot: “What is refund period?”
3. System answers: “30 days.”
4. Upload new refund policy.
5. Run freshness scan.
6. Dashboard shows:
   - old chunks are stale
   - contradiction found: 30 days vs 14 days
   - high-risk alert created
7. Ask same question again.
8. System answers:
   - “14 days”
   - source: refund_policy_v2
   - warning: old policy says 30 days but is stale
9. Show generated report.

This demo clearly proves that the system solves a real RAG production problem.

---

## 31. What Codex Should Build First

Build in this exact order:

1. FastAPI backend setup
2. PostgreSQL models
3. Document upload
4. Text extraction
5. Chunking
6. Embedding and vector search
7. Basic RAG chat
8. Freshness score
9. Stale chunk detection
10. Contradiction detection
11. LangGraph workflow
12. Scan report generation
13. React frontend
14. Dashboard integration
15. Final testing with sample documents

---

## 32. Current Repository Status

This architecture document is now complete as a full project blueprint.

Current implementation status in this repository:

| Area | Status | Notes |
|---|---:|---|
| Architecture document | 100% | Full concept, workflow, schema, APIs, services, prompts, demo flow, and build order are documented. |
| Backend MVP | 90% | FastAPI app, routes, models, services, LangGraph workflow, ingestion, freshness scan, chat, alerts, reports, dashboard APIs, and smoke tests are present. |
| Backend production hardening | 70% | Core lint/tests pass. Alembic migrations, deeper auth policy, rate limiting, and production observability are still future work. |
| Vector search | 75% | SQL fallback works now. ChromaDB and sentence-transformers are available through optional requirements for stronger local vector search. |
| LLM analysis | 75% | Groq integration is wired through `llm_service.py`; fallback heuristics work without an API key but are less accurate. |
| Frontend API layer | 90% | Axios client and API modules exist for auth, documents, freshness, dashboard, alerts, reports, and chat. |
| Frontend UI/pages | 85% | Dashboard, documents, detail, alerts, reports, chat, auth, routes, layout, and styling are implemented. Build verification still needs Node/npm installed. |
| Tests | 45% | Backend smoke tests cover health, upload v1/v2, scan, contradiction detection, stale detection, and fallback chat answer. |
| Deployment | 35% | `.gitignore`, env examples, README, venv, requirements, and sample docs are present. Docker, CI, and production PostgreSQL migrations are pending. |

Overall MVP completion estimate:

```text
Architecture/documentation: 100%
Backend MVP:            about 90%
Frontend MVP:           about 85%
Full polished project:  about 75-80%
```

The project is now a runnable full-stack MVP from the backend side. The only local verification blocker is that Node/npm is not installed in the current environment, so the React build has not been executed here.

---

## 33. Required Keys, Tools, and Setup

### Required for best AI quality

Groq API key:

```env
GROQ_API_KEY=your_groq_api_key_here
LLM_PROVIDER=groq
GROQ_MODEL=llama-3.3-70b-versatile
```

This is needed for high-quality contradiction detection, coverage gap analysis, report writing, and grounded answer generation.

Without `GROQ_API_KEY`, the app can still run using heuristic fallback logic, but the AI analysis will be simpler and less accurate.

### Required for local backend run

Backend environment:

```env
APP_NAME=RAG Freshness Monitor
APP_ENV=development
BACKEND_PORT=8000
DATABASE_URL=sqlite:///./data/rag_freshness.db
VECTOR_DB=chroma
CHROMA_PERSIST_DIR=./data/chroma_db
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
JWT_SECRET=change_this_secret_before_real_use
FRONTEND_URL=http://localhost:5173
```

SQLite is enough for local demo. PostgreSQL is recommended for a production-quality final project.

Production database option:

```env
DATABASE_URL=postgresql://postgres:password@localhost:5432/rag_freshness
```

### Required for local frontend run

Frontend environment:

```env
VITE_API_BASE_URL=http://localhost:8000/api
```

### Optional but recommended

- ChromaDB for persistent local vector search.
- PostgreSQL with pgvector for production-style vector storage.
- Sentence Transformers model download for better local embeddings.
- Internet access for website URL ingestion.
- Docker setup for clean demo deployment.
- Alembic migrations instead of only `Base.metadata.create_all`.
- Unit tests for ingestion, freshness scoring, contradiction detection, and chat.

### Immediate next build tasks

1. Install Node.js and npm.
2. Run frontend checks:
   - `cd frontend`
   - `npm install`
   - `npm run build`
   - `npm run dev`
3. Add Groq API key in `backend/.env`.
4. Install optional vector extras if needed:
   - `pip install -r backend/requirements-optional.txt`
5. Add Docker and CI before deployment.
6. Add Alembic migrations before production PostgreSQL use.
7. Expand tests for auth, alerts, reports, dashboard, and URL ingestion.

---

## 34. Document Version Naming Rule

Use the same document title for old and new versions.

The system detects versions by document title. If two uploads have the same title but different content hashes, the backend treats the second upload as a new version of the same document.

Your issue happened because you uploaded them like:

```text
NIST-4
NIST-5
```

So the app thought:

```text
Document 1 = NIST-4
Document 2 = NIST-5
```

That is why:

```text
Stale Chunks = 0
Contradictions = 0
```

Because the app compares versions inside the same document family, not two totally separate document names.

### Correct Naming

When uploading old and new versions, use the same title:

```text
NIST SP 800-53
NIST SP 800-53
```

Or for any other document:

```text
Company Leave Policy
Company Leave Policy
```

```text
Refund Policy
Refund Policy
```

```text
Data Privacy Rule
Data Privacy Rule
```

Do not put the version in the title field.

Version should be in the file name only:

```text
nist_rev4.pdf
nist_rev5.pdf
```

But the title should be the same:

```text
NIST SP 800-53
```

### Why This Rule Matters

If title is the same:

```text
Upload 1 title = NIST SP 800-53
Upload 2 title = NIST SP 800-53
```

Then backend behavior is:

```text
same document family
new file hash detected
document.version increases
old chunks are marked stale
freshness scan can compare old and new chunks
```

If title is different:

```text
Upload 1 title = NIST-4
Upload 2 title = NIST-5
```

Then backend behavior is:

```text
two separate document records
no old chunks for either document
no stale chunks
no version comparison
```

Important:

Not every difference is a contradiction. A contradiction means two chunks directly disagree. A new section, renamed section, or changed wording may be a coverage gap or stale update instead of a contradiction.

---

## 35. Frontend Behavior Explanation

### Dashboard

The dashboard gives a high-level health view of the RAG knowledge base.

- **Documents**: total uploaded document families.
- **Chunks**: total text chunks created from documents.
- **Stale Chunks**: old chunks from previous versions.
- **Contradictions**: conflicts found inside the same document family/version history.
- **Coverage Gaps**: topics mentioned but not strongly covered.
- **Retrieval Health**: how good retrieval quality is.
- **Freshness Trend**: report history over time.
- **Retrieval Tests**: relevance and freshness scores from test queries.
- **Latest Alerts**: newest warnings created by scans.
- **Latest Reports**: newest scan summaries.

### Documents Page

- **Upload**: uploads PDF, TXT, DOCX, Markdown, or URL content.
- **Title field**: very important. Same title means new version of the same document.
- **Scan**: runs freshness workflow for one document.
- **Scan All**: runs scan for every document.
- **Re-index**: parses and indexes the source again.
- **Delete**: removes the document, versions, chunks, alerts, contradictions, gaps, and reports for that document.

Use **Scan** after uploading a new version of one document.

Use **Scan All** only when you want to check every document in the system. For large PDFs, Scan All can take longer.

### Document Detail Page

This page shows one document family.

It shows:

- current document version
- all stored versions
- all chunks
- stale/fresh status for chunks
- freshness scores
- last indexed time
- last checked time
- issue counts

### Alerts Page

This page shows warnings created by scans.

Example alerts:

- stale knowledge
- contradiction
- coverage gap
- medium/high risk scan

### Resolve Button

When you click **Resolve**, it does not delete the problem.

It marks the alert as handled.

Before:

```text
status = open
```

After clicking Resolve:

```text
status = resolved
resolved_at = current time
```

It means:

```text
I reviewed this alert.
```

It does not remove stale chunks, edit documents, delete contradictions, or re-index anything.

### Reports Page

Reports page shows scan summaries.

It shows:

- freshness score
- stale chunk count
- contradiction count
- coverage gap count
- retrieval health score
- risk level
- recommended actions

### Chat Page

Chat page lets the user ask questions from the indexed knowledge base.

The chat system:

- retrieves relevant chunks
- prefers fresher chunks
- includes sources
- shows freshness scores
- shows warnings if stale or conflicting sources are involved

---

## 36. NIST Demo Flow

For the NIST Rev4 and Rev5 demo:

1. Delete old `NIST-4` and `NIST-5` documents from the UI if they already exist.
2. Upload `rev4.pdf`.
3. Use title:

```text
NIST SP 800-53
```

4. Ask a question if you want to see the old answer.
5. Upload `rev5.pdf`.
6. Use the same title again:

```text
NIST SP 800-53
```

7. Run **Scan** for that document.
8. Stale chunks should appear because Rev4 chunks are now old version chunks.

Expected result:

```text
one document family
two document versions
Rev4 chunks marked stale
Rev5 chunks fresh
alerts/reports created after scan
```

Do not use:

```text
NIST-4
NIST-5
```

as document titles if the goal is version comparison.

---

## 37. Common Questions And Answers

### Question 1: Extra monitoring layer kahan hai?

Answer:

Extra monitoring layer ka matlab hai normal RAG ke upar quality-check system.

Normal RAG flow:

```text
Document upload
-> chunks
-> embeddings
-> vector search
-> answer
```

This project flow:

```text
Document upload
-> chunks
-> embeddings
-> vector search
-> answer

PLUS

Freshness scan
-> source monitor
-> index audit
-> stale chunk detection
-> contradiction detection
-> coverage gap detection
-> retrieval health evaluation
-> alerts
-> reports
```

The **PLUS** part is the extra monitoring layer.

Code location:

```text
backend/app/langgraph_workflows/
```

Main workflow file:

```text
backend/app/langgraph_workflows/freshness_graph.py
```

Agent files:

```text
backend/app/langgraph_workflows/agents/source_monitor_agent.py
backend/app/langgraph_workflows/agents/index_audit_agent.py
backend/app/langgraph_workflows/agents/freshness_scoring_agent.py
backend/app/langgraph_workflows/agents/contradiction_agent.py
backend/app/langgraph_workflows/agents/coverage_gap_agent.py
backend/app/langgraph_workflows/agents/retrieval_eval_agent.py
backend/app/langgraph_workflows/agents/report_agent.py
```

Frontend me monitoring layer ka result yahan dikhta hai:

```text
Dashboard
Alerts
Reports
Document Detail
```

Backend APIs:

```http
POST /api/freshness/scan/{document_id}
POST /api/freshness/scan-all
GET  /api/dashboard/summary
GET  /api/alerts
GET  /api/reports
```

Simple explanation:

```text
Normal RAG sirf answer deta hai.
Mera system answer dene se pehle/baad me check karta hai:
kya source old hai?
kya chunk stale hai?
kya old aur new policy conflict kar rahi hain?
kya knowledge base me koi topic missing hai?
retrieval fresh source se ho raha hai ya stale source se?
```

One-line answer:

```text
Extra monitoring layer wo LangGraph-based freshness workflow hai jo normal RAG ke indexed knowledge ko continuously audit karta hai aur stale chunks, contradictions, gaps, alerts aur reports generate karta hai.
```

---

### Question 2: Ye optimized kaise kar raha hai?

Answer:

Normal RAG me document upload hota hai, chunks bante hain, vector DB me store hota hai, aur chatbot answer de deta hai.

Is project me extra monitoring and optimization layer hai:

- har document ka hash store hota hai
- same title se new version upload hota hai to hash compare hota hai
- content change ho to purane chunks stale mark hote hain
- retrieval me fresh chunks ko priority milti hai
- stale chunks ko penalty milti hai
- contradiction detection all-to-all comparison nahi karta
- large PDFs ke liye candidate pairs bounded rakhe gaye hain
- topic extraction capped hai taaki noisy legal PDFs slow na karen

Optimization ka matlab:

```text
less unnecessary comparison
fresh chunks preferred
stale chunks penalized
document versions tracked
alerts/reports generated
```

Short interview answer:

```text
This system optimizes RAG by adding freshness-aware retrieval and version monitoring. It stores document hashes, tracks versions, marks old chunks stale, penalizes stale chunks during retrieval, and only compares high-priority candidate chunks for contradiction detection instead of doing expensive all-to-all comparison.
```

---

### Question 3: Kya user directly database change karke RAG use kar sakta hai?

Answer:

Technically agar kisi ke paas database access hai to woh rows directly change kar sakta hai.

But production me user ko direct database access nahi diya jata.

Correct flow:

```text
User
-> Frontend
-> Backend API
-> Database
```

Backend APIs handle karte hain:

- upload
- parsing
- hashing
- version tracking
- chunking
- embeddings
- stale marking
- scan reports
- alerts

Agar koi directly DB me change karega, system inconsistent ho sakta hai because:

- file hash update nahi hoga
- embeddings generate nahi hongi
- chunks proper version se linked nahi honge
- stale status wrong ho sakta hai
- vector index sync nahi hoga
- reports and alerts update nahi honge

Short answer:

```text
Direct DB change possible only for admin/developer, but not recommended. Production users should interact through backend APIs so parsing, hashing, chunking, embeddings, stale marking, and reports stay consistent.
```

Simple Hinglish answer:

```text
Direct database change karna developer ke liye possible ho sakta hai, lekin production me user ko DB access nahi dete. User frontend/API se document upload karega, taki chunking, embeddings, versioning aur stale detection sahi tarah ho.
```

---

### Question 4: Agar old aur new document alag title se upload kiya to kya hoga?

Answer:

Agar titles alag hain:

```text
NIST-4
NIST-5
```

To system unhe two separate documents samjhega:

```text
Document 1 = NIST-4
Document 2 = NIST-5
```

Is case me:

```text
Stale Chunks = 0
Contradictions = 0
```

kyunki app versions ko same document family ke andar compare karta hai.

Correct title:

```text
NIST SP 800-53
NIST SP 800-53
```

Version file name me rakho:

```text
nist_rev4.pdf
nist_rev5.pdf
```

---

## 38. Final Note

This project should not be presented as a simple RAG chatbot.

Present it as:

> A production-grade RAG quality monitoring platform that keeps AI knowledge bases fresh, consistent, and trustworthy.

That positioning makes it stronger for AI Developer, RAG Engineer, LLM Engineer, and AI Platform Engineer roles.
