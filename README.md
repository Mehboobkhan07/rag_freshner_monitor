# RAG Freshness Monitor

A full-stack RAG quality monitor for detecting stale chunks, contradictions, coverage gaps, and retrieval health issues in live knowledge bases.

## Current Stack

- FastAPI backend
- React + Vite frontend
- SQLAlchemy metadata database
- ChromaDB or SQL fallback vector search
- LangGraph workflow with fallback execution
- Groq LLM integration with heuristic fallback

## Backend Setup

Create and activate the virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install backend dependencies:

```bash
pip install -r backend/requirements.txt
```

Optional production/local-quality extras:

```bash
pip install -r backend/requirements-optional.txt
```

Create the backend environment file:

```bash
cp backend/.env.example backend/.env
```

Add your Groq API key in `backend/.env`:

```env
GROQ_API_KEY=gsk_your_real_key_here
```

Run the backend:

```bash
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open API docs:

```text
http://localhost:8000/docs
```

## Frontend Setup

Create the frontend environment file:

```bash
cp frontend/.env.example frontend/.env
```

Install and run:

```bash
cd frontend
npm install
npm run dev
```

Open the app:

```text
http://localhost:5173
```

## Demo Flow

Use files in `sample_documents/`:

1. Upload `refund_policy_v1.txt`.
2. Ask chat: `What is the refund period?`
3. Upload `refund_policy_v2.txt` with the same title `Refund Policy`.
4. Run a freshness scan.
5. Check stale chunks, contradictions, alerts, reports, and chat warnings.

For the large PDF demo, upload `sample_documents/rev4.pdf` first and `sample_documents/rev5.pdf` second with the same title:

```text
NIST SP 800-53
```

Then run a freshness scan. The system should mark the Rev4 chunks as stale after Rev5 is uploaded.

## Tests

Fast smoke tests:

```bash
PYTHONPATH=backend pytest backend/app/tests/test_smoke.py -q
```

Large PDF parsing and Rev4-to-Rev5 pipeline test:

```bash
PYTHONPATH=backend pytest backend/app/tests/test_large_pdf_pipeline.py -q
```

Full backend test suite:

```bash
PYTHONPATH=backend pytest backend/app/tests -q
```

## Production Notes

- Use PostgreSQL for production metadata storage.
- Use a strong `JWT_SECRET`.
- Keep `.env` files out of Git.
- Add Alembic migrations before production deployment.
- Add CI checks for backend tests and frontend builds.

## Render Backend Deployment

Create a Render Web Service from this repository. The included `render.yaml` uses:

```text
Root Directory: backend
Build Command: pip install -r requirements.txt
Start Command: uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

Set these environment variables in Render:

```env
GROQ_API_KEY=your_real_groq_key
DATABASE_URL=sqlite:///./data/rag_freshness.db
FRONTEND_URL=https://your-netlify-site.netlify.app
CORS_ORIGINS=https://your-netlify-site.netlify.app,http://localhost:5173,http://127.0.0.1:5173
```

For a more durable deployment, use PostgreSQL instead of SQLite:

```env
DATABASE_URL=postgresql://user:password@host:5432/database
```

## Netlify Frontend Deployment

Create a Netlify site from this repository. Use:

```text
Base directory: frontend
Build command: npm run build
Publish directory: frontend/dist
```

Set this environment variable in Netlify:

```env
VITE_API_BASE_URL=https://your-render-service.onrender.com/api
```
