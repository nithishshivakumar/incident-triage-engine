from dataclasses import dataclass
from typing import List
import psycopg
from pgvector.psycopg import register_vector

from app.core.config import settings
from app.schemas.incident import IncidentAlert
from app.services.embedder import embed_text


@dataclass
class RetrievedChunk:
    id: int
    runbook_title: str
    service_name: str
    section_heading: str
    content: str
    similarity: float


def retrieve_relevant_chunks(alert: IncidentAlert, top_k: int = 3) -> List[RetrievedChunk]:
    """Finds the top-k most relevant runbook chunks for an alert using hybrid search."""
    query_text = f"{alert.service}: {alert.title}\n{alert.description}"
    query_embedding = embed_text(query_text, task_type="RETRIEVAL_QUERY")

    with psycopg.connect(settings.database_url) as conn:
        register_vector(conn)
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    id,
                    runbook_title,
                    service_name,
                    section_heading,
                    content,
                    1 - (embedding <=> %s::vector) AS similarity
                FROM runbook_chunks
                WHERE service_name = %s
                ORDER BY embedding <=> %s::vector
                LIMIT %s
                """,
                (query_embedding, alert.service, query_embedding, top_k),
            )
            rows = cur.fetchall()

    return [
        RetrievedChunk(
            id=row[0],
            runbook_title=row[1],
            service_name=row[2],
            section_heading=row[3],
            content=row[4],
            similarity=round(float(row[5]), 4),
        )
        for row in rows
    ]