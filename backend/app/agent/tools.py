from app import mcp_server
from app.schemas import ToolCallInput
def run_mcp_tool(tool_name: str, raw_args: dict, thread_id: str) -> dict:
    validated = ToolCallInput(**raw_args)
    if tool_name == "get_service_health":
        return mcp_server.get_service_health(service_name=validated.service_name)
    if tool_name == "list_service_releases":
        return {"releases": mcp_server.list_service_releases(service_name=validated.service_name)}
    if tool_name == "get_incident_runbook":
        return mcp_server.get_incident_runbook(issue_type=validated.issue_type)
    raise ValueError(f"Unsupported tool: {tool_name}")