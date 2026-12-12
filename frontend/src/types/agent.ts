export interface TriageReport {
  incident_summary: string;
  root_cause_hypothesis: string;
  confidence: number;
  evidence: string[];
  proposed_action: "rollback_deployment" | "scale_service" | "monitor_only";
  target_service: string;
  target_version?: string | null;
  risk_level: "low" | "medium" | "high";
  requires_human_approval: boolean;
}

export interface ToolLogEntry {
  step: number;
  tool: string;
  args: Record<string, unknown>;
  result: Record<string, unknown>;
}

export interface HitlInterruptPayload {
  thread_id: string;
  proposed_action: string;
  target_service: string;
  target_version?: string | null;
  risk_level: string;
  reason: string;
}