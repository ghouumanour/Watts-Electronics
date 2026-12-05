export interface UserProfile {
  email: string;
  full_name: string;
  role: string;
}

export interface HealthResponse {
  status: string;
  app_name: string;
  app_mode: string;
  database_connected: boolean;
  ml_model_ready: boolean;
  llm_mode: string;
  synthetic_demo_only: boolean;
}

export interface KpiSummary {
  total_inspections: number;
  distinct_products: number;
  conforming_count: number;
  defective_count: number;
  failure_rate_pct: number;
  ml_predicted_defective_count: number;
  ml_positive_rate_pct: number;
  avg_failure_probability: number;
  avg_temperature_c: number;
  avg_vibration_mms: number;
  avg_solder_quality: number;
  active_alerts_count: number;
}

export interface TrendPoint {
  date: string;
  total: number;
  defective: number;
  failure_rate_pct: number;
  ml_predicted_defective: number;
  avg_risk_pct: number;
}

export interface AnomaliesBreakdown {
  by_anomaly_type: { anomaly_type: string; count: number }[];
  by_severity: { severity: string; count: number }[];
  by_category: { category: string; total: number; defective: number; failure_rate_pct: number }[];
}

export interface InspectionItem {
  inspection_id: number;
  product_id: number;
  sku: string;
  product_name: string;
  category: string;
  line_code: string;
  inspected_at: string;
  temperature_c: number;
  vibration_mms: number;
  voltage_v: number;
  current_a: number;
  humidity_pct: number;
  cycle_time_sec: number;
  solder_quality_score: number;
  ambient_noise_db: number;
  operating_hours: number;
  maintenance_age_days: number;
  status: 'CONFORME' | 'DEFAILLANT';
  is_defective: boolean;
  anomaly_type: string;
  severity: string;
  failure_probability: number | null;
  predicted_defective: boolean | null;
  risk_level: string | null;
}

export interface PaginatedInspections {
  page: number;
  page_size: number;
  total: number;
  items: InspectionItem[];
}

export interface FilterState {
  category: string;
  line_code: string;
  status: string;
  min_risk: number | null;
  days: number | null;
  predicted_only: boolean;
  search: string;
}

export interface CopilotAction {
  action: string;
  params: Record<string, unknown>;
}

export interface ChatSource {
  title: string;
  source_path: string;
  score?: number;
  excerpt?: string;
}

export interface ChatResponse {
  session_uuid: string;
  intent: string;
  confidence: number;
  answer: string;
  data: Record<string, unknown> | null;
  generated_sql: string | null;
  sources: ChatSource[];
  copilot_actions: CopilotAction[];
  llm_mode: string;
}

export interface SmartAlertItem {
  id: number;
  alert_code: string;
  alert_type: string;
  severity: string;
  category: string | null;
  line_code: string | null;
  title: string;
  description: string;
  justification: string;
  metric_value: number;
  threshold_value: number;
  is_acknowledged: boolean;
  detected_at: string;
}

export interface ShapContribution {
  feature: string;
  feature_value: string | number;
  shap_value: number;
  abs_shap: number;
  direction: 'increases_risk' | 'decreases_risk';
}

export interface LocalXaiResult {
  prediction: {
    failure_probability: number;
    predicted_defective: boolean;
    risk_level: string;
    threshold_used: number;
    model_version: string;
  };
  base_value_log_odds: number;
  shap_sum_log_odds: number;
  contributions: ShapContribution[];
  natural_language_explanation: string;
  causality_disclaimer: string;
  context?: {
    inspection_id?: number;
    sku?: string;
    product_name?: string;
  };
}

export interface WhatIfResult {
  context: {
    inspection_id?: number;
    sku?: string;
    product_name?: string;
  };
  baseline_features: Record<string, number | string>;
  simulated_features: Record<string, number | string>;
  applied_changes: { variable: string; old_value: number; new_value: number; change_pct: number | null }[];
  before: { failure_probability: number; predicted_defective: boolean; risk_level: string };
  after: { failure_probability: number; predicted_defective: boolean; risk_level: string };
  delta_probability: number;
  delta_percentage_points: number;
  interpretation: string;
  database_modified: boolean;
}

export interface AIEvaluationResult {
  run_name: string;
  llm_mode: string;
  total_questions: number;
  intent_accuracy: number;
  answer_accuracy: number;
  sql_execution_accuracy: number;
  rag_retrieval_quality: number;
  out_of_scope_accuracy: number;
  unjustified_response_rate: number;
  avg_response_time_ms: number;
  executed_at: string;
  details: {
    question: string;
    expected_intent: string;
    predicted_intent: string;
    expected_source: string;
    actual_source: string;
    correct: boolean;
    response_time_ms: number;
    answer_preview: string;
  }[];
}
