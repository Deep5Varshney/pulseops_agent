"use client";

import { TriageReport } from "../types/agent";

export function TriageCard({ report, finalOutcome }: { report: TriageReport | null; finalOutcome: string | null }) {
  if (!report && !finalOutcome) return null;

  return (
    <div className="rounded-xl border p-4 space-y-3 bg-white shadow-sm">
      <h2 className="font-semibold text-sm">Structured Triage & Action Status</h2>
      {report && (
        <div className="space-y-2 text-sm">
          <p><strong>Summary:</strong> {report.incident_summary}</p>
          <p><strong>Root Cause:</strong> {report.root_cause_hypothesis}</p>
          <p>
            <strong>Proposed Action:</strong> {report.proposed_action} ({report.target_service}
            {report.target_version ? ` → ${report.target_version}` : ""}) | <strong>Risk:</strong> {report.risk_level} |{" "}
            <strong>Confidence:</strong> {Math.round(report.confidence * 100)}%
          </p>
          <ul className="list-disc pl-5 text-xs space-y-1">
            {report.evidence.map((ev, i) => (
              <li key={i}>{ev}</li>
            ))}
          </ul>
        </div>
      )}
      {finalOutcome && (
        <div className="rounded-lg bg-emerald-50 border border-emerald-200 p-3 text-xs font-medium">
          {finalOutcome}
        </div>
      )}
    </div>
  );
}