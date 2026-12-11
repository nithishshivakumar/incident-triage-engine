from fastapi import APIRouter, HTTPException
import psycopg
from pgvector.psycopg import register_vector

from app.core.config import settings
from app.schemas.incident import IncidentAlert, TriageOutput
from app.schemas.runbook import RunbookIngestRequest, RunbookIngestResponse
from app.services.chunker import chunk_markdown_runbook
from app.services.embedder import embed_text
from app.services.retriever import retrieve_relevant_chunks
from app.services.triager import generate_triage

router = APIRouter(prefix="/api/v1", tags=["triage-engine"])


@router.post("/runbooks/ingest", response_model=RunbookIngestResponse)
def ingest_runbook(payload: RunbookIngestRequest):
    chunks = chunk_markdown_runbook(payload.markdown_content)
    if not chunks:
        raise HTTPException(status_code=400, detail="No valid content found to chunk.")

    with psycopg.connect(settings.database_url) as conn:
        register_vector(conn)
        with conn.cursor() as cur:
            for chunk in chunks:
                text_to_embed = f"{payload.title} - {chunk.section_heading}\n{chunk.content}"
                embedding = embed_text(text_to_embed, task_type="RETRIEVAL_DOCUMENT")
                cur.execute(
                    """
                    INSERT INTO runbook_chunks (
                        runbook_title, service_name, section_heading, content, embedding
                    )
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (
                        payload.title,
                        payload.service_name,
                        chunk.section_heading,
                        chunk.content,
                        embedding,
                    ),
                )
        conn.commit()

    return RunbookIngestResponse(title=payload.title, chunks_created=len(chunks))


@router.post("/triage", response_model=TriageOutput)
def triage_incident(alert: IncidentAlert):
    chunks = retrieve_relevant_chunks(alert, top_k=3)
    return generate_triage(alert, chunks)