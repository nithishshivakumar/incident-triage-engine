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

## Quickstart

### 1. Clone the Repository & Start PostgreSQL (`pgvector`)
```bash
git clone
cd incident-triage-engine
docker compose up -d
