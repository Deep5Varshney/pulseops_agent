import asyncio
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
from app import mcp_server
from app.config import settings
from app.schemas import ToolCallInput


async def _call_via_mcp_client(tool_name: str, arguments: dict) -> dict:
    async with streamablehttp_client(settings.mcp_server_url) as (read_stream, write_stream, _):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            result = await session.call_tool(tool_name, arguments=arguments)
            if result.structuredContent is not None:
                return result.structuredContent
            texts = [c.text for c in result.content if getattr(c, "text", None)]
            return {"raw_text": "\n".join(texts)}


def _call_local_mcp_tool(tool_name: str, validated: ToolCallInput) -> dict:
    if tool_name == "get_service_health":
        return mcp_server.get_service_health(service_name=validated.service_name)
    if tool_name == "list_service_releases":
        return {"releases": mcp_server.list_service_releases(service_name=validated.service_name)}
    if tool_name == "get_incident_runbook":
        return mcp_server.get_incident_runbook(issue_type=validated.issue_type)
    raise ValueError(f"Unsupported tool: {tool_name}")


def run_mcp_tool(tool_name: str, raw_args: dict, thread_id: str) -> dict:
    validated = ToolCallInput(**raw_args)
    payload = (
        {"issue_type": validated.issue_type}
        if tool_name == "get_incident_runbook"
        else {"service_name": validated.service_name}
    )

    try:
        coro = _call_via_mcp_client(tool_name, payload)
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None

        if loop and loop.is_running():
            import concurrent.futures

            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                data = pool.submit(asyncio.run, coro).result(timeout=10)
        else:
            data = asyncio.run(coro)
        return {"transport": "mcp_streamable_http", "data": data}
    except Exception as mcp_err:
        local_data = _call_local_mcp_tool(tool_name, validated)
        return {
            "transport": "direct_fallback",
            "mcp_fallback_reason": str(mcp_err),
            "data": local_data,
        }