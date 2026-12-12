import os
import time
from contextlib import contextmanager

@contextmanager
def trace_span(name: str, metadata: dict | None = None):
    start = time.perf_counter()
    langsmith_enabled = os.getenv("LANGSMITH_TRACING", "").lower() == "true" and bool(os.getenv("LANGSMITH_API_KEY"))
    try:
        yield
    finally:
        elapsed_ms = round((time.perf_counter() - start) * 1000, 2)
        if langsmith_enabled:
            # LangSmith automatically captures LangChain/LangGraph runs when env vars are set;
            # log structured timing metadata for local/console inspection as well.
            pass
        print(f"[OBS] span={name} duration_ms={elapsed_ms} meta={metadata or {}}")