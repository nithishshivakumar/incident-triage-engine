import logging
import time
from typing import List
from google import genai
from google.genai import types
from google.genai.errors import ClientError, ServerError

from app.core.config import settings
from app.schemas.incident import IncidentAlert, TriageOutput
from app.services.retriever import RetrievedChunk

logger = logging.getLogger(__name__)
client = genai.Client(api_key=settings.gemini_api_key)


def generate_triage(alert: IncidentAlert, chunks: List[RetrievedChunk]) -> TriageOutput:
    """Uses Gemini Structured Outputs with retry + model fallback to diagnose an alert."""
    if not chunks:
        return TriageOutput(
            alert_id=alert.alert_id,
            likely_root_cause="No matching runbooks found for this service.",
            confidence_score=0.0,
            matched_runbooks=[],
            recommended_steps=[],
            escalate_to_human=True,
        )

    context_blocks = "\n\n---\n\n".join(
        f"Runbook: {c.runbook_title} | Section: {c.section_heading} (Similarity: {c.similarity})\n{c.content}"
        for c in chunks
    )

    prompt = f"""You are an expert Site Reliability Engineer (SRE) performing automated incident triage.
Analyze the incoming production alert using ONLY the retrieved runbook sections below.
Do not invent CLI commands or steps that are not supported by the runbooks. If the runbooks do not clearly cover the alert, set escalate_to_human to true and keep confidence_score low.

### Incoming Alert
- Alert ID: {alert.alert_id}
- Service: {alert.service}
- Severity: {alert.severity.value}
- Title: {alert.title}
- Description: {alert.description}
- Metadata: {alert.metadata}

### Retrieved Runbook Context
{context_blocks}
"""

    last_error: Exception | None = None

    for model_name in settings.triage_models:
        # Try each model up to 2 times (initial + 1 brief backoff retry for 503 spikes)
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=TriageOutput,
                        temperature=0.1,
                    ),
                )
                if response.parsed is None:
                    raise ValueError(f"{model_name} returned unparseable output: {response.text}")
                return response.parsed

            except ServerError as exc:
                # 503/500 transient overload: wait 1.5s once, then move to backup model
                logger.warning(
                    "Model %s returned server error (%s) on attempt %d.",
                    model_name,
                    exc.code,
                    attempt + 1,
                )
                last_error = exc
                if attempt == 0:
                    time.sleep(1.5)
                    continue
                break

            except ClientError as exc:
                # 404 (deprecated/not enabled) or 429 (rate limit): skip straight to next model
                if exc.code in (404, 429):
                    logger.warning(
                        "Model %s unavailable (HTTP %s), switching to fallback...",
                        model_name,
                        exc.code,
                    )
                    last_error = exc
                    break
                raise  # Fail fast on 400 (bad request) or 401/403 (invalid API key)

    raise RuntimeError(f"All fallback triage models failed. Last error: {last_error}")