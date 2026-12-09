CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS runbook_chunks (
    id SERIAL PRIMARY KEY,
    runbook_title TEXT NOT NULL,
    service_name TEXT NOT NULL,
    section_heading TEXT,
    content TEXT NOT NULL,
    embedding vector(1536),
    created_at TIMESTAMPTZ DEFAULT NOW()
);