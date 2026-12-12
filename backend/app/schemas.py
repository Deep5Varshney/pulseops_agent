from typing import Literal
from pydantic import BaseModel, Field


class IncidentRequest(BaseModel):
    incident_text: str = Field(min_length=5, max_length=2000)
    thread_id: str | None = None


class ToolCallInput(BaseModel):
    service_name: str = Field(min_length=1, max_length=80)
    target_version: str | None = Field(default=None, max_length=40)
    issue_type: str = Field(default="high_5xx_after_deploy", max_length=60)


class TriageReport(BaseModel):
    incident_summary: str
    root_cause_hypothesis: str
    confidence: float = Field(ge=0.0, le=1.0)
    evidence: list[str]
    proposed_action: Literal["rollback_deployment", "scale_service", "monitor_only"]
    target_service: str
    target_version: str | None = None
    risk_level: Literal["low", "medium", "high"]
    requires_human_approval: bool


class ResumeRequest(BaseModel):
    thread_id: str = Field(min_length=1)
    approved: bool
    operator_note: str = ""