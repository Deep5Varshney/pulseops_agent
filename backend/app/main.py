import json
import uuid
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from langgraph.types import Command
from app.agent.graph import agent_graph
from app.config import settings
from app.db import init_db_and_seed
from app.schemas import IncidentRequest, ResumeRequest

app = FastAPI(title="PulseOps Agent API", version="1.0.0")

origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    init_db_and_seed()


@app.get("/health")
def health_check() -> dict:
    return {"status": "ok", "service": "pulseops-agent"}


def _format_sse(event: str, payload: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(payload)}\n\n"


@app.post("/api/agent/stream")
async def stream_agent(req: IncidentRequest):
    thread_id = req.thread_id or str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}
    initial_state = {
        "thread_id": thread_id,
        "incident_text": req.incident_text,
        "blocked_reason": None,
        "step_count": 0,
        "max_steps": settings.max_agent_steps,
        "tool_logs": [],
        "report": None,
        "approval_status": None,
        "final_outcome": None,
    }

    async def event_generator():
        yield _format_sse("start", {"thread_id": thread_id})
        try:
            async for chunk in agent_graph.astream(initial_state, config=config, stream_mode="updates"):
                if "__interrupt__" in chunk:
                    interrupt_obj = chunk["__interrupt__"][0]
                    yield _format_sse(
                        "hitl_required",
                        {"thread_id": thread_id, "interrupt": interrupt_obj.value},
                    )
                    return

                for node_name, node_update in chunk.items():
                    yield _format_sse("step", {"thread_id": thread_id, "node": node_name, "update": node_update})

            snapshot = agent_graph.get_state(config)
            yield _format_sse("done", {"thread_id": thread_id, "state": snapshot.values})
        except Exception as exc:
            yield _format_sse("error", {"thread_id": thread_id, "message": str(exc)})

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@app.post("/api/agent/resume")
async def resume_agent(req: ResumeRequest):
    config = {"configurable": {"thread_id": req.thread_id}}

    async def resume_generator():
        try:
            resume_payload = {"approved": req.approved, "operator_note": req.operator_note}
            async for chunk in agent_graph.astream(Command(resume=resume_payload), config=config, stream_mode="updates"):
                for node_name, node_update in chunk.items():
                    yield _format_sse("step", {"thread_id": req.thread_id, "node": node_name, "update": node_update})

            snapshot = agent_graph.get_state(config)
            yield _format_sse("done", {"thread_id": req.thread_id, "state": snapshot.values})
        except Exception as exc:
            yield _format_sse("error", {"thread_id": req.thread_id, "message": str(exc)})

    return StreamingResponse(resume_generator(), media_type="text/event-stream")