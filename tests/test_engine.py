from unittest.mock import patch
from fastapi.testclient import TestClient
from pydantic import ValidationError
import pytest

from app.main import app
from app.schemas.incident import IncidentAlert, RemediationStep, Severity, TriageOutput
from app.services.chunker import chunk_markdown_runbook
from app.services.retriever import RetrievedChunk

client = TestClient(app)


def test_chunker_splits_by_markdown_headings():
    md = "# Overview\nFirst section.\n\n## Diagnosis\nSecond section.\n\n## Mitigation\nThird section."
    chunks = chunk_markdown_runbook(md)

    assert len(chunks) == 3
    assert chunks[0].section_heading == "Overview"
    assert chunks[1].section_heading == "Diagnosis"
    assert chunks[2].content == "Third section."


def test_confidence_score_guardrail():
    with pytest.raises(ValidationError):
        TriageOutput(
            alert_id="ALT-1",
            likely_root_cause="Test",
            confidence_score=1.5,
            matched_runbooks=[],
            recommended_steps=[],
            escalate_to_human=False,
        )


@patch("app.api.routes.retrieve_relevant_chunks")
def test_triage_abstains_when_no_runbooks_match(mock_retrieve):
    mock_retrieve.return_value = []

    response = client.post(
        "/api/v1/triage",
        json={
            "alert_id": "ALT-404",
            "service": "unknown-service",
            "title": "CPU Spike",
            "description": "CPU at 99%",
            "severity": "sev1",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["confidence_score"] == 0.0
    assert data["escalate_to_human"] is True
    assert data["recommended_steps"] == []


@patch("app.api.routes.generate_triage")
@patch("app.api.routes.retrieve_relevant_chunks")
def test_triage_returns_validated_response(mock_retrieve, mock_generate):
    mock_retrieve.return_value = [
        RetrievedChunk(
            id=1,
            runbook_title="Redis High Memory Usage",
            service_name="checkout-service",
            section_heading="Mitigation",
            content="Flush temp keys.",
            similarity=0.84,
        )
    ]
    mock_generate.return_value = TriageOutput(
        alert_id="ALT-101",
        likely_root_cause="Stale Redis session keys filling cache memory.",
        confidence_score=0.88,
        matched_runbooks=["Redis High Memory Usage"],
        recommended_steps=[
            RemediationStep(
                step_number=1,
                action="Flush temporary session keys",
                command="redis-cli --scan --pattern 'sess:tmp:*' | xargs redis-cli del",
            )
        ],
        escalate_to_human=False,
    )

    response = client.post(
        "/api/v1/triage",
        json={
            "alert_id": "ALT-101",
            "service": "checkout-service",
            "title": "Redis OOM",
            "description": "Memory above 90%",
            "severity": "sev2",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["escalate_to_human"] is False
    assert data["matched_runbooks"] == ["Redis High Memory Usage"]
    assert len(data["recommended_steps"]) == 1