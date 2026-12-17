# PulseOps — Incident Triage & Rollback Execution Agent

PulseOps is a full-stack agentic incident response application built for the Nebula9 Full Stack GenAI Intern build assignment. Given a production alert or incident report, it validates inputs against prompt-injection patterns, investigates service health, release history, and runbooks over **Model Context Protocol (MCP)** within a bounded step budget, produces a **Pydantic**-validated triage report, streams execution progress to a **Next.js + TypeScript** UI, and pauses via **LangGraph `interrupt()`** for **Human-in-the-Loop (HITL)** approval before mutating deployment state in **PostgreSQL**.

## Links
- **Live Deployment:** `https://pulseops-agent.vercel.app/`
- **Demo Video:** `https://www.loom.com/share/28b9cdc6f45a4b4fa96f57d642dad4aa, https://drive.google.com/file/d/1MqEcKutjpQG92cFL0H5kYTkvfvVlzLLK/view?usp=sharing`

---

## Architecture & Implementation Details

### Backend (`FastAPI` + `LangGraph` + `FastMCP` + `PostgreSQL`)
- **Orchestration (`app/agent/graph.py`):** A LangGraph `StateGraph` with three main stages (`guardrail` -> `plan_and_triage` -> `hitl_approval`) and a hard `max_agent_steps` cap (default `6`) to prevent infinite loops.
- **MCP Server & Client (`app/mcp_server.py`, `app/agent/tools.py`):** Exposes operational tools (`get_service_health`, `list_service_releases`, `get_incident_runbook`, `perform_deployment_rollback`) using `FastMCP` and invokes them via an MCP `ClientSession` over Streamable HTTP (with a local fallback if the standalone MCP server is unreachable).
- **Structured Outputs (`app/schemas.py`):** Uses Pydantic models (`IncidentRequest`, `ToolCallInput`, `TriageReport`, `ResumeRequest`) to validate inputs, tool arguments, and structured triage outputs.
- **Guardrails (`app/guardrails.py`):** Screens incoming alerts for prompt-injection/instruction-override patterns, wraps untrusted incident text in `<incident_data>` tags, and handles errors without crashing active streams.
- **Persistence & Observability (`app/db.py`, `app/observability.py`):** Uses SQLAlchemy + PostgreSQL (Neon) for `deployments` and `approval_audit_logs` tables, paired with LangSmith tracing (`LANGSMITH_TRACING`, `LANGSMITH_PROJECT`) and span timing logs.

### Frontend (`Next.js` App Router + `TypeScript` + `Tailwind CSS`)
- **Streaming & Controls (`src/hooks/useAgentStream.ts`, `src/components/IncidentComposer.tsx`):** Consumes Server-Sent Events (SSE) from `/api/agent/stream` and `/api/agent/resume`, supports **Stop Generation** via `AbortController`, and provides **Retry** and error banners.
- **Agent Transparency (`src/components/ExecutionTimeline.tsx`, `src/components/TriageCard.tsx`):** Displays real-time graph node transitions, MCP tool names/results, and structured triage findings.
- **Human-in-the-Loop (`src/components/ApprovalModal.tsx`):** Surfaces proposed high/medium-risk actions (such as rolling back a release) and lets an operator explicitly **Approve & Execute** or **Reject Action** before resuming the graph.

---

## Local Setup Instructions

### 1. Backend
```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt psycopg2-binary python-dotenv
```
Create `backend/.env` from `.env.example` and populate:
- `GROQ_API_KEY`
- `MODEL_NAME` (e.g., `openai/gpt-oss-120b`)
- `DATABASE_URL` (Neon PostgreSQL connection string)
- `LANGSMITH_TRACING`, `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT`
- `MAX_AGENT_STEPS=6`
- `CORS_ORIGINS=http://localhost:3000`

Start the MCP server (optional standalone process) and FastAPI backend:
```bash
# Terminal A (MCP server):
python -m app.mcp_server

# Terminal B (FastAPI backend):
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend
```bash
cd frontend
cp .env.local.example .env.local
# Set NEXT_PUBLIC_API_URL=http://localhost:8000 inside frontend/.env.local
npm install
npm run dev
```
Open `http://localhost:3000`.

---

## Key Technical Decisions, Alternatives & Trade-Offs

1. **LangGraph `interrupt()` over Custom Polling/State Flags for HITL:**
   - *Decision:* Used LangGraph's built-in `interrupt()` and `Command(resume=...)` flow.
   - *Alternatives considered:* Custom database state machines or separate endpoint chains without graph pause/resume.
   - *Trade-off:* Gives clean pause/resume semantics, though `InMemorySaver` resets thread checkpoints if the backend restarts—whereas `PostgresSaver` is better for multi-instance production durability.
2. **Server-Sent Events (SSE) over WebSockets for Agent Streaming:**
   - *Decision:* Streamed `step`, `hitl_required`, `done`, and `error` events over `fetch` SSE (`StreamingResponse`).
   - *Alternatives considered:* WebSockets or request/response JSON polling.
   - *Trade-off:* Simpler HTTP deployment and firewall compatibility for unidirectional server-to-client progress, while HITL decisions use a dedicated `/api/agent/resume` POST request.
3. **Groq OpenAI-Compatible Endpoint (`GROQ_API_KEY`):**
   - *Decision:* Configured `ChatOpenAI` with `base_url="https://api.groq.com/openai/v1"` and `GROQ_API_KEY`.
   - *Trade-off:* Fast inference on free/developer tiers, subject to provider rate limits and structured-output schema adherence on specific models.

---

## Known Limitations
- **Simulated Telemetry & Rollback Target:** Service metrics, release history, and rollback execution update PostgreSQL records rather than calling live Kubernetes/AWS production clusters.
- **In-Memory Checkpointer:** `InMemorySaver` is used for LangGraph checkpoints by default, so in-flight interrupted threads are lost if the backend container restarts.
- **Free-Tier Cold Starts:** Hosting on free-tier instances (such as Render) can introduce cold-start delay on the first request after idle periods.

---

## How I Used AI Tools & Code Fixes Made
I used AI coding assistants to scaffold boilerplate components, schemas, and initial wiring, then reviewed, tested, and debugged the code myself. Concrete fixes I made to AI-generated code include:
- **PostCSS ESM Syntax Fix (`frontend/postcss.config.mjs`):** Fixed `ReferenceError: module is not defined in ES module scope` by replacing `module.exports` with `export default` in an `.mjs` config file.
- **Module Path & Filename Alignment:** Renamed mismatched files (`agents.ts` -> `agent.ts`, `userAgentStream.ts` -> `useAgentStream.ts`) and added missing `package.json` / `tsconfig.json` / `layout.tsx` files so Next.js and TypeScript compiled cleanly.
- **Environment & Provider Wiring (`backend/app/db.py`, `backend/app/config.py`, `backend/app/agent/graph.py`):** Loaded `backend/.env` explicitly in `db.py` so tables were created in Neon PostgreSQL instead of falling back to SQLite, installed `psycopg2-binary` for the `postgresql+psycopg2://` driver, and wired `GROQ_API_KEY` + Groq's `base_url` instead of relying solely on `OPENAI_API_KEY`.