"use client";

import { ToolLogEntry } from "../types/agent";

interface Props {
  statusMessage: string;
  steps: { node: string; stepCount?: number }[];
  toolLogs: ToolLogEntry[];
}

export function ExecutionTimeline({ statusMessage, steps, toolLogs }: Props) {
  return (
    <div className="rounded-xl border p-4 space-y-3 bg-white shadow-sm">
      <div className="flex items-center justify-between">
        <h2 className="font-semibold text-sm">Agent Transparency & Tool Calls</h2>
        <span className="text-xs px-2 py-1 rounded bg-gray-100">{statusMessage}</span>
      </div>

      <div className="space-y-1 text-xs text-gray-700">
        {steps.map((s, idx) => (
          <div key={idx} className="font-mono">
            • Node: <strong>{s.node}</strong> {typeof s.stepCount === "number" ? `(step ${s.stepCount})` : ""}
          </div>
        ))}
      </div>

      {toolLogs.length > 0 && (
        <div className="space-y-2 pt-2 border-t">
          {toolLogs.map((t, idx) => (
            <div key={idx} className="rounded bg-gray-50 p-2 text-xs">
              <div className="font-mono font-semibold">
                Step {t.step} → MCP Tool: {t.tool}
              </div>
              <pre className="mt-1 overflow-x-auto text-[11px]">{JSON.stringify(t.result, null, 2)}</pre>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}