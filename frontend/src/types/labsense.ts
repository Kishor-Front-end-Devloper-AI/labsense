export type DataSourceMode = "demo" | "local" | "csv";
export type EpistemicStatus = "observed" | "inferred" | "possible" | "simulated" | "user_confirmed";
export type HealthStatus = "healthy" | "watch" | "attention" | "critical" | "offline";
export type IncidentSeverity = "advisory" | "warning" | "critical";
export type IncidentStatus = "open" | "investigating" | "mitigated" | "resolved" | "dismissed";

export interface Machine {
  id: string;
  lab_id: string;
  hostname: string;
  role: string;
  os_name: string;
  cpu_model: string;
  cpu_cores: number;
  total_memory_gb: number;
  total_disk_gb: number;
  ip_address: string;
  switch_port: string;
  health_status: HealthStatus;
  monitoring_enabled: boolean;
  data_source: DataSourceMode;
  last_seen_at: string;
  latest_cpu_pct: number;
  latest_memory_pct: number;
  latest_disk_pct: number;
  latest_anomaly_score: number;
  estimated_risk_score: number;
  configuration_json: Record<string, unknown>;
}

export interface TelemetryRecord {
  id: number;
  machine_id: string;
  timestamp: string;
  data_source: DataSourceMode;
  cpu_pct: number;
  memory_pct: number;
  disk_pct: number;
  disk_io_mbps: number;
  network_kbps: number;
  uptime_hours: number;
  load_avg_1m: number;
  temperature_c: number | null;
  process_count: number;
  service_health_json: Record<string, string>;
  cpu_rolling_mean: number;
  cpu_rolling_std: number;
  memory_delta_15m: number;
  disk_io_zscore: number;
  combined_pressure_index: number;
  quality_flags_json: string[];
  epistemic_status: EpistemicStatus;
}

export interface FeatureContribution {
  feature: string;
  label: string;
  observed: number;
  baseline_median: number;
  robust_z: number;
  impact_score: number;
  contribution_pct: number;
  direction: "elevated" | "suppressed" | "normal";
}

export interface AnomalyDetection {
  id: number;
  machine_id: string;
  detected_at: string;
  data_source: DataSourceMode;
  anomaly_score: number;
  raw_decision_score: number;
  threshold_used: number;
  is_anomaly: boolean;
  severity: string;
  confidence: number;
  feature_contributions_json: FeatureContribution[];
  baseline_comparison_json: Record<
    string,
    {
      label: string;
      observed: number;
      baseline_median: number;
      baseline_iqr: number;
      robust_z: number;
      direction: string;
    }
  >;
  explanation_summary: string;
  epistemic_status: EpistemicStatus;
}

export interface LogEvent {
  id: number;
  machine_id: string;
  timestamp: string;
  data_source: DataSourceMode;
  raw_message: string;
  normalized_template: string;
  severity: "info" | "warning" | "error" | "critical";
  category: string;
  cluster_id: string;
  keywords_json: string[];
}

export interface PossibleExplanation {
  id: string;
  title: string;
  category: string;
  supporting_evidence: string[];
  contradicting_evidence: string[];
  confidence_score: number;
  confidence_label: "low" | "moderate" | "high";
  missing_information: string[];
  epistemic_status: "possible" | "user_confirmed";
}

export interface Investigation {
  id: number;
  incident_id: string;
  generated_at: string;
  observed_symptoms_json: Array<{
    id: string;
    statement: string;
    timestamp: string;
    epistemic_status: EpistemicStatus;
  }>;
  relevant_evidence_json: Array<{
    source: string;
    detail: string;
    epistemic_status: EpistemicStatus;
    confidence: number;
  }>;
  possible_explanations_json: PossibleExplanation[];
  plain_language_summary: string;
  uncertainty_notes: string;
  missing_information_json: string[];
  recommended_next_step: string;
  reasoning_trace_json: Record<string, unknown>;
}

export interface Recommendation {
  id: number;
  incident_id: string | null;
  machine_id: string;
  title: string;
  rationale: string;
  action_type: string;
  priority: "high" | "medium" | "low";
  expected_impact: string;
  status: string;
  simulator_preset_json: {
    machine_id?: string;
    additional_memory_gb?: number;
    workload_reduction_pct?: number;
    disk_cleanup_pct?: number;
    scheduled_maintenance?: boolean;
  };
  created_at: string;
}

export interface Incident {
  id: string;
  lab_id: string;
  primary_machine_id: string;
  related_machine_ids_json: string[];
  title: string;
  summary: string;
  severity: IncidentSeverity;
  status: IncidentStatus;
  data_source: DataSourceMode;
  opened_at: string;
  updated_at: string;
  resolved_at: string | null;
  resolution_notes: string;
  confirmed_cause: string | null;
  epistemic_label: EpistemicStatus;
}

export interface IncidentDetail extends Incident {
  investigation: Investigation | null;
  anomalies: AnomalyDetection[];
  logs: LogEvent[];
  recommendations: Recommendation[];
}

export interface MachineDetail {
  machine: Machine;
  telemetry: TelemetryRecord[];
  anomalies: AnomalyDetection[];
  incidents: Incident[];
  logs: LogEvent[];
  recommendations: Recommendation[];
}

export interface DataQualityLog {
  id: number;
  data_source: DataSourceMode;
  batch_label: string;
  records_received: number;
  records_valid: number;
  missing_values_imputed: number;
  duplicates_removed: number;
  outliers_clipped: number;
  invalid_rows_rejected: number;
  notes: string;
  created_at: string;
}

export interface DashboardSummary {
  active_data_mode: DataSourceMode;
  lab_name: string;
  overall_health_index: number;
  overall_health_label: string;
  machines_monitored: number;
  machines_requiring_attention: number;
  active_incidents_count: number;
  anomalies_detected_24h: number;
  recent_telemetry_series: Array<{
    time: string;
    avg_cpu: number;
    avg_memory: number;
    avg_disk: number;
    max_pressure: number;
  }>;
  risk_trend_series: Array<{
    machine: string;
    estimated_risk: number;
    anomaly_score: number;
    status: string;
  }>;
  recent_investigations: Array<{
    incident_id: string;
    title: string;
    machine_id: string;
    severity: IncidentSeverity;
    status: IncidentStatus;
    epistemic_label: EpistemicStatus;
    leading_hypothesis: string;
    confidence: number;
  }>;
  recommended_next_actions: Recommendation[];
  machines_snapshot: Machine[];
  data_quality_summary: DataQualityLog | null;
}

export interface ModelVersion {
  id: number;
  model_name: string;
  algorithm: string;
  data_source_trained: DataSourceMode;
  is_synthetic_eval: boolean;
  features_json: string[];
  training_samples: number;
  test_samples: number;
  contamination: number;
  decision_threshold: number;
  metrics_json: {
    precision: number;
    recall: number;
    f1_score: number;
    false_positive_rate: number;
    confusion_matrix: { tn: number; fp: number; fn: number; tp: number };
    time_split_summary: string;
    performance_over_time: Array<{
      window_label: string;
      samples: number;
      f1_score: number;
      precision: number;
      recall: number;
    }>;
  };
  limitations: string;
  is_active: boolean;
  trained_at: string;
}

export interface InsightsResponse {
  data_source: DataSourceMode;
  total_anomalies_scored: number;
  flagged_anomalies_count: number;
  repeated_issues: Array<{
    machine_id: string;
    flagged_windows: number;
    status: string;
    estimated_risk: number;
  }>;
  machine_risk_distribution: Array<{
    machine_id: string;
    hostname: string;
    estimated_risk_score: number;
    latest_anomaly_score: number;
    cpu_pct: number;
    memory_pct: number;
    disk_pct: number;
  }>;
  anomaly_timeline: Array<{
    time: string;
    machine_id: string;
    anomaly_score: number;
    threshold: number;
    is_anomaly: boolean;
  }>;
  model_version: ModelVersion | null;
  log_nlp_summary: {
    total_logs: number;
    elevated_logs?: number;
    clusters: Array<{
      cluster_id: string;
      count: number;
      category: string;
      dominant_severity: string;
      representative_template: string;
      keywords: string[];
    }>;
    plain_language_summary: string;
  };
  data_quality_logs: DataQualityLog[];
  data_quality_warnings: string[];
}

export interface TopologyResponse {
  lab_id: string;
  data_source: DataSourceMode;
  nodes: Array<{
    id: string;
    label: string;
    node_type: "lab" | "switch" | "machine" | "resource" | "incident";
    status: string;
    subtitle: string;
    metrics: Record<string, number>;
  }>;
  edges: Array<{
    id: number;
    source_node_id: string;
    target_node_id: string;
    relationship_type: string;
    epistemic_status: "confirmed" | "inferred";
    confidence: number;
    evidence_summary: string;
  }>;
  correlation_disclaimer: string;
}

export interface SimulatorResponse {
  machine_id: string;
  hostname: string;
  epistemic_status: "simulated";
  disclaimer: string;
  comparisons: Array<{
    metric: string;
    observed_before: number;
    simulated_after: number;
    delta: number;
    unit: string;
  }>;
  estimated_anomaly_score_before: number;
  estimated_anomaly_score_after: number;
  estimated_risk_before: number;
  estimated_risk_after: number;
  estimated_risk_reduction_pct: number;
  documented_assumptions: string[];
  confidence_note: string;
}

export interface ReportRecord {
  id: string;
  title: string;
  data_source: DataSourceMode;
  generated_at: string;
  summary_json: {
    lab_name: string;
    data_source: DataSourceMode;
    generated_at: string;
    epistemic_note: string;
    lab_health_summary: {
      overall_health_index: number;
      machines_total: number;
      machines_healthy: number;
      machines_needing_attention: number;
      active_incidents: number;
      flagged_anomalies: number;
    };
    machine_statuses: Array<{
      id: string;
      hostname: string;
      role: string;
      health_status: string;
      cpu_pct: number;
      memory_pct: number;
      disk_pct: number;
      anomaly_score: number;
      estimated_risk_score: number;
      last_seen_at: string;
    }>;
    incident_history: Array<{
      id: string;
      title: string;
      primary_machine_id: string;
      severity: string;
      status: string;
      epistemic_label: string;
      confirmed_cause: string | null;
      opened_at: string;
    }>;
    model_performance: {
      model_name: string;
      algorithm: string;
      is_synthetic_eval: boolean;
      decision_threshold: number;
      metrics: ModelVersion["metrics_json"];
      limitations: string;
    } | null;
    recommendations: Array<{
      machine_id: string;
      title: string;
      priority: string;
      status: string;
      expected_impact: string;
    }>;
    data_quality: {
      batch_label: string;
      records_valid: number;
      missing_values_imputed: number;
      duplicates_removed: number;
      outliers_clipped: number;
      notes: string;
    } | null;
  };
}

export interface FeedbackRecord {
  id: number;
  incident_id: string;
  recommendation_id: number | null;
  explanation_useful: "yes" | "partially" | "no";
  action_attempted: "yes" | "no" | "alternative";
  issue_improved: "improved" | "unchanged" | "worsened" | "unknown";
  cause_confirmed: "user_confirmed" | "refuted" | "inconclusive";
  confirmed_cause_label: string;
  maintenance_notes: string;
  quality_status: "pending_review" | "verified_curated" | "low_quality_excluded";
  used_for_calibration: boolean;
  created_at: string;
}

export interface UserSettings {
  id: number;
  lab_name: string;
  active_data_mode: DataSourceMode;
  local_monitoring_enabled: boolean;
  local_collection_interval_sec: number;
  cpu_warning_threshold: number;
  memory_warning_threshold: number;
  disk_warning_threshold: number;
  anomaly_sensitivity: number;
  retention_days: number;
  privacy_collect_network: boolean;
  privacy_collect_service_health: boolean;
  theme: "light" | "dark";
  onboarding_completed: boolean;
  detail_level: "plain" | "technical";
  updated_at: string;
}
