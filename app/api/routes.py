from fastapi import APIRouter, HTTPException
import psycopg
from pgvector.psycopg import register_vector

from app.core.config import settings
from app.schemas.runbook import RunbookIngestRequest, RunbookIngestResponse
from app.services.chunker import chunk_markdown_runbook

router = APIRouter(prefix="/api/v1", tags=["runbooks"])


def get_dummy_embedding(text: str, dim: int = 1536) -> list[float]:
    """Placeholder vector until we wire up a real embedding model."""
    return [0.0] * dim


@router.post("/runbooks/ingest", response_model=RunbookIngestResponse)
def ingest_runbook(payload: RunbookIngestRequest):
    chunks = chunk_markdown_runbook(payload.markdown_content)
    if not chunks:
        raise HTTPException(status_code=400, detail="No valid content found to chunk.")

    with psycopg.connect(settings.database_url) as conn:
        register_vector(conn)
        with conn.cursor() as cur:
            for chunk in chunks:
                embedding = get_dummy_embedding(chunk.content)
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