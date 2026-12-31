export interface UserSummary {
  user_id: string;
  username: string;
  email: string;
  role: "ANALYST" | "MANAGER" | "ADMIN" | "AUDITOR";
  is_active: boolean;
}

export interface ShipmentSummary {
  shipment_id: string;
  customer_id: string;
  customer_name: string;
  service_tier: string;
  origin_city: string;
  origin_country: string;
  destination_city: string;
  destination_country: string;
  transport_mode: string;
  status: string;
  priority: string;
  carrier: string;
  tracking_reference: string;
  promised_delivery_at: string;
  current_eta: string;
  actual_delivery_at: string | null;
}

export interface ShipmentEvent {
  event_id: string;
  event_type: string;
  event_time: string;
  location_city: string;
  location_country: string;
  description: string;
  source: string;
}

export interface RiskFactor {
  rule: string;
  points: number;
  triggered: boolean;
  evidence: string;
}

export interface RiskAssessment {
  shipment_id: string;
  raw_risk_score: number;
  display_score: number;
  risk_category: "LOW" | "MEDIUM" | "HIGH";
  is_heuristic: boolean;
  disclaimer: string;
  triggered_factors: RiskFactor[];
  evidence_summary: string;
  recommended_actions: string[];
}

export interface Citation {
  document_id: string;
  title: string;
  category?: string;
  version?: string;
  source_type?: string;
  section?: string;
  score?: number;
  excerpt: string;
  is_synthetic: boolean;
}

export interface ToolTrace {
  tool_name: string;
  agent: string;
  status: string;
  duration_ms: number;
  summary: string;
}

export interface AgentResponse {
  conversation_id: string;
  request_id: string;
  message: string;
  selected_agents: string[];
  execution_mode: string;
  citations: Citation[];
  tool_traces: ToolTrace[];
  structured_data: Record<string, any>;
  suggested_followups: string[];
  latency_ms: number;
  is_synthetic: boolean;
}
