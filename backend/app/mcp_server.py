from mcp.server.fastmcp import FastMCP
from sqlalchemy import select
from app.db import Deployment, SessionLocal, apply_rollback_in_db

mcp = FastMCP("PulseOps-MCP-Server")


@mcp.tool()
def get_service_health(service_name: str) -> dict:
    """Inspect current error rate, latency, and active deployment for a service."""
    with SessionLocal() as db:
        rows = db.scalars(select(Deployment).where(Deployment.service_name == service_name)).all()
        if not rows:
            return {"error": f"No telemetry found for service '{service_name}'"}
        active = next((r for r in rows if r.status == "active"), rows[0])
        return {
            "service_name": service_name,
            "active_version": active.version,
            "commit_sha": active.commit_sha,
            "error_rate_pct": active.error_rate_pct,
            "p95_latency_ms": active.p95_latency_ms,
        }


@mcp.tool()
def list_service_releases(service_name: str) -> list[dict]:
    """List candidate versions and rollback targets for a service."""
    with SessionLocal() as db:
        rows = db.scalars(select(Deployment).where(Deployment.service_name == service_name)).all()
        return [
            {
                "version": r.version,
                "commit_sha": r.commit_sha,
                "status": r.status,
                "error_rate_pct": r.error_rate_pct,
            }
            for r in rows
        ]


@mcp.tool()
def get_incident_runbook(issue_type: str) -> dict:
    """Retrieve standard SRE triage and remediation steps for an incident category."""
    playbooks = {
        "high_5xx_after_deploy": {
            "recommended_action": "rollback_deployment",
            "risk_level": "high",
            "requires_human_approval": True,
            "steps": [
                "Confirm error spike aligns with latest release timestamp",
                "Verify previous release is healthy",
                "Request operator approval before rolling back active traffic",
            ],
        },
        "latency_spike": {
            "recommended_action": "scale_service",
            "risk_level": "medium",
            "requires_human_approval": True,
            "steps": [
                "Check p95 latency vs baseline",
                "Request operator approval to scale replicas or roll back if tied to deploy",
            ],
        },
    }
    return playbooks.get(issue_type, playbooks["high_5xx_after_deploy"])


@mcp.tool()
def perform_deployment_rollback(service_name: str, target_version: str, thread_id: str, note: str = "") -> dict:
    """Execute a rollback to a verified target version after human approval."""
    return apply_rollback_in_db(service_name=service_name, target_version=target_version, thread_id=thread_id, note=note)

if __name__ == "__main__":
    mcp.settings.host = "127.0.0.1"
    mcp.settings.port = 8001
    mcp.run(transport="streamable-http")