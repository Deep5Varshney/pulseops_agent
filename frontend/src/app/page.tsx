"use client";

import { ApprovalModal } from "../components/ApprovalModal";
import { ExecutionTimeline } from "../components/ExecutionTimeline";
import { IncidentComposer } from "../components/IncidentComposer";
import { TriageCard } from "../components/TriageCard";
import { useAgentStream } from "../hooks/useAgentStream";

export default function HomePage() {
  const agent = useAgentStream();

  return (
    <main className="max-w-4xl mx-auto p-6 space-y-4">
      <header className="space-y-1">
        <h1 className="text-2xl font-bold">PulseOps — Incident Triage & Rollback Agent</h1>
        <p className="text-sm text-gray-600">
          Multi-step MCP tool investigation, structured root-cause reporting, and Human-in-the-Loop execution.
        </p>
      </header>

      {agent.error && (
        <div className="rounded-lg bg-red-50 border border-red-300 p-3 text-sm text-red-800">
          {agent.error}
        </div>
      )}

      <ApprovalModal request={agent.hitlRequest} onDecision={(ok) => void agent.submitHitlDecision(ok)} />

      <IncidentComposer
        isRunning={agent.isRunning}
        onRun={(txt) => void agent.startTriage(txt)}
        onStop={agent.stopGeneration}
        onRetry={agent.retryLast}
        hasError={Boolean(agent.error)}
      />

      <ExecutionTimeline statusMessage={agent.statusMessage} steps={agent.steps} toolLogs={agent.toolLogs} />

      <TriageCard report={agent.report} finalOutcome={agent.finalOutcome} />
    </main>
  );
}