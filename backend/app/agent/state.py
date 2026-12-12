from typing import Any, TypedDict
from app.schemas import TriageReport

class AgentState(TypedDict):
    thread_id: str
    incident_text: str
    blocked_reason: str | None
    step_count: int
    max_steps: int
    tool_logs: list[dict[str, Any]]
    report: dict[str, Any] | None
    approval_status: str | None  # pending | approved | rejected | not_required
    final_outcome: str | None