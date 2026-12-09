from datetime import datetime, timezone
from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field


class Severity(str, Enum):
    SEV1 = "sev1"
    SEV2 = "sev2"
    SEV3 = "sev3"
    SEV4 = "sev4"


class IncidentAlert(BaseModel):
    alert_id: str = Field(..., description="Unique ID from the alerting tool")
    service: str = Field(..., description="Affected microservice or component")
    title: str
    description: str
    severity: Severity
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: dict[str, str] = Field(default_factory=dict)


class RemediationStep(BaseModel):
    step_number: int
    action: str
    command: Optional[str] = Field(None, description="CLI or SQL command if applicable")


class TriageOutput(BaseModel):
    alert_id: str
    likely_root_cause: str
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    matched_runbooks: List[str]
    recommended_steps: List[RemediationStep]
    escalate_to_human: bool