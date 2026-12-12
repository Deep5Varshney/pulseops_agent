"use client";

import { HitlInterruptPayload } from "../types/agent";

interface Props {
  request: HitlInterruptPayload | null;
  onDecision: (approved: boolean) => void;
}

export function ApprovalModal({ request, onDecision }: Props) {
  if (!request) return null;

  return (
    <div className="rounded-xl border-2 border-amber-500 bg-amber-50 p-4 space-y-3">
      <div className="font-semibold text-sm text-amber-950">
        Human-in-the-Loop Approval Required ({request.risk_level.toUpperCase()} RISK)
      </div>
      <p className="text-xs text-amber-900">
        Action: <strong>{request.proposed_action}</strong> on <strong>{request.target_service}</strong>
        {request.target_version ? ` to ${request.target_version}` : ""}.
      </p>
      <p className="text-xs text-amber-900">Reason: {request.reason}</p>
      <div className="flex gap-2">
        <button
          type="button"
          onClick={() => onDecision(true)}
          className="px-3 py-1.5 rounded bg-emerald-700 text-white text-xs font-medium"
        >
          Approve & Execute
        </button>
        <button
          type="button"
          onClick={() => onDecision(false)}
          className="px-3 py-1.5 rounded bg-gray-700 text-white text-xs font-medium"
        >
          Reject Action
        </button>
      </div>
    </div>
  );
}