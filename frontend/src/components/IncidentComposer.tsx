// frontend/src/components/IncidentComposer.tsx
"use client";

import { useState } from "react";

interface Props {
  isRunning: boolean;
  onRun: (text: string) => void;
  onStop: () => void;
  onRetry: () => void;
  hasError: boolean;
}

const SAMPLE_INCIDENT =
  "Alert: checkout-api 5xx rate spiked to 9.4% and p95 latency hit 1480ms shortly after deploying v2.4.1.";

export function IncidentComposer({ isRunning, onRun, onStop, onRetry, hasError }: Props) {
  const [text, setText] = useState(SAMPLE_INCIDENT);

  return (
    <div className="rounded-xl border p-4 space-y-3 bg-white shadow-sm">
      <div className="flex items-center justify-between">
        <label className="font-semibold text-sm">Production Incident Alert</label>
        <button
          type="button"
          className="text-xs underline text-blue-600"
          onClick={() => setText(SAMPLE_INCIDENT)}
        >
          Load sample alert
        </button>
      </div>
      <textarea
        className="w-full rounded-lg border p-2.5 text-sm"
        rows={3}
        value={text}
        onChange={(e) => setText(e.target.value)}
        placeholder="Describe the incident or alert..."
      />
      <div className="flex gap-2">
        <button
          type="button"
          disabled={isRunning || text.trim().length < 5}
          onClick={() => onRun(text)}
          className="px-4 py-2 rounded-lg bg-black text-white text-sm disabled:opacity-40"
        >
          {isRunning ? "Investigating..." : "Run Triage Agent"}
        </button>
        {isRunning && (
          <button
            type="button"
            onClick={onStop}
            className="px-4 py-2 rounded-lg bg-red-600 text-white text-sm"
          >
            Stop Generation
          </button>
        )}
        {hasError && !isRunning && (
          <button
            type="button"
            onClick={onRetry}
            className="px-4 py-2 rounded-lg border text-sm"
          >
            Retry
          </button>
        )}
      </div>
    </div>
  );
}