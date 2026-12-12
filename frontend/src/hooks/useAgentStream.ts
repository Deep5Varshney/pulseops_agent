"use client";

import { useCallback, useRef, useState } from "react";
import { HitlInterruptPayload, ToolLogEntry, TriageReport } from "../types/agent";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export function useAgentStream() {
  const [threadId, setThreadId] = useState<string | null>(null);
  const [isRunning, setIsRunning] = useState(false);
  const [statusMessage, setStatusMessage] = useState<string>("Idle");
  const [error, setError] = useState<string | null>(null);
  const [steps, setSteps] = useState<{ node: string; stepCount?: number }[]>([]);
  const [toolLogs, setToolLogs] = useState<ToolLogEntry[]>([]);
  const [report, setReport] = useState<TriageReport | null>(null);
  const [hitlRequest, setHitlRequest] = useState<HitlInterruptPayload | null>(null);
  const [finalOutcome, setFinalOutcome] = useState<string | null>(null);

  const abortRef = useRef<AbortController | null>(null);
  const lastIncidentRef = useRef<string>("");

  const consumeSseStream = async (response: Response) => {
    if (!response.ok || !response.body) {
      throw new Error(`Request failed with status ${response.status}`);
    }
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const blocks = buffer.split("\n\n");
      buffer = blocks.pop() || "";

      for (const block of blocks) {
        const eventLine = block.split("\n").find((l) => l.startsWith("event: "));
        const dataLine = block.split("\n").find((l) => l.startsWith("data: "));
        if (!eventLine || !dataLine) continue;

        const eventName = eventLine.replace("event: ", "").trim();
        const data = JSON.parse(dataLine.replace("data: ", ""));

        if (eventName === "start") {
          setThreadId(data.thread_id);
          setStatusMessage("Agent started...");
        } else if (eventName === "step") {
          const upd = data.update || {};
          setSteps((prev) => [...prev, { node: data.node, stepCount: upd.step_count }]);
          setStatusMessage(`Executed node: ${data.node}`);
          if (Array.isArray(upd.tool_logs)) {
            setToolLogs(upd.tool_logs);
          }
          if (upd.report) {
            setReport(upd.report);
          }
          if (upd.final_outcome) {
            setFinalOutcome(upd.final_outcome);
          }
          if (upd.blocked_reason) {
            setError(upd.blocked_reason);
          }
        } else if (eventName === "hitl_required") {
          setHitlRequest(data.interrupt);
          setStatusMessage("Paused: Waiting for Human-in-the-Loop approval");
        } else if (eventName === "done") {
          if (data.state?.final_outcome) {
            setFinalOutcome(data.state.final_outcome);
          }
          setStatusMessage("Completed");
        } else if (eventName === "error") {
          setError(data.message || "Agent execution error");
          setStatusMessage("Failed");
        }
      }
    }
  };

  const startTriage = useCallback(async (incidentText: string) => {
    lastIncidentRef.current = incidentText;
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setError(null);
    setFinalOutcome(null);
    setHitlRequest(null);
    setReport(null);
    setToolLogs([]);
    setSteps([]);
    setIsRunning(true);

    try {
      const res = await fetch(`${API_URL}/api/agent/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ incident_text: incidentText }),
        signal: controller.signal,
      });
      await consumeSseStream(res);
    } catch (err: unknown) {
      if (err instanceof Error && err.name === "AbortError") {
        setStatusMessage("Stopped by user");
      } else {
        setError(err instanceof Error ? err.message : "Network error");
        setStatusMessage("Error");
      }
    } finally {
      setIsRunning(false);
    }
  }, []);

  const stopGeneration = useCallback(() => {
    abortRef.current?.abort();
    setIsRunning(false);
  }, []);

  const retryLast = useCallback(() => {
    if (lastIncidentRef.current) {
      void startTriage(lastIncidentRef.current);
    }
  }, [startTriage]);

  const submitHitlDecision = useCallback(
    async (approved: boolean, operatorNote = "") => {
      if (!threadId) return;
      setIsRunning(true);
      setError(null);
      setHitlRequest(null);
      setStatusMessage(approved ? "Executing approved action..." : "Recording rejection...");

      try {
        const res = await fetch(`${API_URL}/api/agent/resume`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ thread_id: threadId, approved, operator_note: operatorNote }),
        });
        await consumeSseStream(res);
      } catch (err: unknown) {
        setError(err instanceof Error ? err.message : "Failed to resume agent");
      } finally {
        setIsRunning(false);
      }
    },
    [threadId]
  );

  return {
    threadId,
    isRunning,
    statusMessage,
    error,
    steps,
    toolLogs,
    report,
    hitlRequest,
    finalOutcome,
    startTriage,
    stopGeneration,
    retryLast,
    submitHitlDecision,
  };
}