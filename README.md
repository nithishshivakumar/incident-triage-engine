# Incident & Runbook Triage Engine

An AI-powered incident triage service built with **FastAPI**, **PostgreSQL (`pgvector`)**, **Pydantic**, and **Gemini**. It ingests Markdown engineering runbooks, indexes them using structure-aware chunking and asymmetric embeddings, and diagnoses incoming production alerts with structured remediation steps.

## Architecture

```text
Markdown Runbook ──► Structure-Aware Chunker ──► Gemini Embeddings (1536d) ──► PostgreSQL + pgvector (HNSW)
                                                                                         │
Production Alert ──► Query Embedding ──► Hybrid Search (service_name + Cosine <=>) ──────┘
                                                    │
                                                    ▼
                                    Gemini Structured Outputs + Fallback Chain ──► TriageOutput JSON

```

## Quickstart

### 1. Clone the Repository & Start PostgreSQL (`pgvector`)
```bash
git clone
cd incident-triage-engine
docker compose up -d
```

2. Set Up the Python Environment & .env File
Windows (PowerShell):

```
python -m venv .venv
.\.venv\Scripts\Activate.ps1
# If PowerShell blocks activation, run: Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
pip install -r requirements.txt
Copy-Item .env.example .env
```

3. Seed Sample Runbooks & Start the API
Bash
```
python -m scripts.seed_runbooks
uvicorn app.main:app --reload
```

Open http://localhost:8000/docs in your browser to test POST /api/v1/runbooks/ingest and POST /api/v1/triage.

4. Run Automated Tests
Bash
```
pytest -v
```


