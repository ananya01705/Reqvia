export type ProviderId = "mock" | "whisper" | "ai4bharat" | "bhashini";

export interface HealthResponse {
  status: "ok" | "degraded";
  service: string;
  environment: string;
  version: string;
  active_speech_provider: string;
  supabase_configured: boolean;
  phase: string;
}

export interface SpeechProviderInfo {
  id: ProviderId;
  name: string;
  status: "ready_mock" | "unconfigured_planned";
  languages_priority: string[];
  cost_model: string;
  notes: string;
}

export interface ExtractedProduct {
  canonical_name: string;
  brand: string | null;
  pack_size: string | null;
  quantity: number;
  category: string;
  extraction_confidence: number;
}

export interface SimulateTranscriptResponse {
  provider_used: string;
  provider_status: "ok" | "fallback_manual";
  detected_language: string;
  original_transcript: string;
  stt_confidence: number;
  needs_review: boolean;
  extracted_product: ExtractedProduct;
  warning_message: string | null;
}

export interface DemandGroupItem {
  id: string;
  product_name: string;
  category: string;
  request_count: number;
  top_language: string;
  urgency: "high" | "medium" | "low";
  sample_phrases: string[];
  local_status?: "open" | "ordered" | "stocked";
}

export interface DemandSummaryResponse {
  source: "sample_foundation_data";
  store_name: string;
  total_unmet_requests: number;
  groups: DemandGroupItem[];
}

export interface SchemaTableSpec {
  name: string;
  purpose: string;
  primaryKey: string;
  foreignKeys: string[];
  indexes: string[];
  rlsPolicy: string;
  columns: { name: string; type: string; note: string }[];
}
