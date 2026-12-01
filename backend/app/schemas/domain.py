from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

DataSourceMode = Literal["demo", "local", "csv"]
EpistemicStatus = Literal["observed", "inferred", "possible", "simulated", "user_confirmed"]
HealthStatus = Literal["healthy", "watch", "attention", "critical", "offline"]
IncidentSeverity = Literal["advisory", "warning", "critical"]
IncidentStatus = Literal["open", "investigating", "mitigated", "resolved", "dismissed"]


class TelemetryPointIn(BaseModel):
    machine_id: str = Field(..., min_length=1, max_length=64)
    timestamp: str | datetime
    cpu_pct: float | None = Field(default=None, ge=-10.0, le=200.0)
    memory_pct: float | None = Field(default=None, ge=-10.0, le=200.0)
    disk_pct: float | None = Field(default=None, ge=-10.0, le=200.0)
    disk_io_mbps: float | None = Field(default=0.0, ge=0.0, le=20000.0)
    network_kbps: float | None = Field(default=0.0, ge=0.0, le=10_000_000.0)
    uptime_hours: float | None = Field(default=0.0, ge=0.0, le=100_000.0)
    load_avg_1m: float | None = Field(default=None, ge=0.0, le=512.0)
    temperature_c: float | None = Field(default=None, ge=-20.0, le=140.0)
    process_count: int | None = Field(default=120, ge=1, le=50_000)
    service_health: dict[str, str] = Field(default_factory=dict)


class TelemetryRecordOut(BaseModel):
    id: int
    machine_id: str
    timestamp: datetime
    data_source: str
    cpu_pct: float
    memory_pct: float
    disk_pct: float
    disk_io_mbps: float
    network_kbps: float
    uptime_hours: float
    load_avg_1m: float
    temperature_c: float | None
    process_count: int
    service_health_json: dict[str, str]
    cpu_rolling_mean: float
    cpu_rolling_std: float
    memory_delta_15m: float
    disk_io_zscore: float
    combined_pressure_index: float
    quality_flags_json: list[str]
    epistemic_status: str

    model_config = {"from_attributes": True}


class LabOut(BaseModel):
    id: str
    name: str
    location: str
    description: str
    subnet_cidr: str
    data_source: str
    created_at: datetime

    model_config = {"from_attributes": True}


class MachineOut(BaseModel):
    id: str
    lab_id: str
    hostname: str
    role: str
    os_name: str
    cpu_model: str
    cpu_cores: int
    total_memory_gb: float
    total_disk_gb: float
    ip_address: str
    switch_port: str
    health_status: str
    monitoring_enabled: bool
    data_source: str
    last_seen_at: datetime
    latest_cpu_pct: float
    latest_memory_pct: float
    latest_disk_pct: float
    latest_anomaly_score: float
    estimated_risk_score: float
    configuration_json: dict[str, Any]

    model_config = {"from_attributes": True}


class MachineConfigUpdate(BaseModel):
    monitoring_enabled: bool | None = None
    watched_services: list[str] | None = None
    notes: str | None = Field(default=None, max_length=500)


class AnomalyOut(BaseModel):
    id: int
    machine_id: str
    detected_at: datetime
    data_source: str
    anomaly_score: float
    raw_decision_score: float
    threshold_used: float
    is_anomaly: bool
    severity: str
    confidence: float
    feature_contributions_json: list[dict[str, Any]]
    baseline_comparison_json: dict[str, Any]
    explanation_summary: str
    epistemic_status: str

    model_config = {"from_attributes": True}


class LogEventOut(BaseModel):
    id: int
    machine_id: str
    timestamp: datetime
    data_source: str
    raw_message: str
    normalized_template: str
    severity: str
    category: str
    cluster_id: str
    keywords_json: list[str]

    model_config = {"from_attributes": True}


class InvestigationHypothesis(BaseModel):
    id: str
    title: str
    category: str
    supporting_evidence: list[str]
    contradicting_evidence: list[str]
    confidence_score: float
    confidence_label: Literal["low", "moderate", "high"]
    missing_information: list[str]
    epistemic_status: Literal["possible", "user_confirmed"]


class InvestigationOut(BaseModel):
    id: int
    incident_id: str
    generated_at: datetime
    observed_symptoms_json: list[dict[str, Any]]
    relevant_evidence_json: list[dict[str, Any]]
    possible_explanations_json: list[dict[str, Any]]
    plain_language_summary: str
    uncertainty_notes: str
    missing_information_json: list[str]
    recommended_next_step: str
    reasoning_trace_json: dict[str, Any]

    model_config = {"from_attributes": True}


class IncidentOut(BaseModel):
    id: str
    lab_id: str
    primary_machine_id: str
    related_machine_ids_json: list[str]
    title: str
    summary: str
    severity: str
    status: str
    data_source: str
    opened_at: datetime
    updated_at: datetime
    resolved_at: datetime | None
    resolution_notes: str
    confirmed_cause: str | None
    epistemic_label: str

    model_config = {"from_attributes": True}


class IncidentDetailOut(IncidentOut):
    investigation: InvestigationOut | None = None
    anomalies: list[AnomalyOut] = Field(default_factory=list)
    logs: list[LogEventOut] = Field(default_factory=list)
    recommendations: list[RecommendationOut] = Field(default_factory=list)


class IncidentUpdate(BaseModel):
    status: IncidentStatus | None = None
    resolution_notes: str | None = Field(default=None, max_length=2000)
    confirmed_cause: str | None = Field(default=None, max_length=220)


class RecommendationOut(BaseModel):
    id: int
    incident_id: str | None
    machine_id: str
    title: str
    rationale: str
    action_type: str
    priority: str
    expected_impact: str
    status: str
    simulator_preset_json: dict[str, Any]
    created_at: datetime

    model_config = {"from_attributes": True}


class MachineDetailOut(BaseModel):
    machine: MachineOut
    telemetry: list[TelemetryRecordOut]
    anomalies: list[AnomalyOut]
    incidents: list[IncidentOut]
    logs: list[LogEventOut]
    recommendations: list[RecommendationOut]


class SimulatorRequest(BaseModel):
    machine_id: str = Field(..., min_length=1, max_length=64)
    additional_memory_gb: float = Field(default=0.0, ge=0.0, le=128.0)
    workload_reduction_pct: float = Field(default=0.0, ge=0.0, le=80.0)
    disk_cleanup_pct: float = Field(default=0.0, ge=0.0, le=75.0)
    scheduled_maintenance: bool = Field(default=False)


class SimulatorMetricComparison(BaseModel):
    metric: str
    observed_before: float
    simulated_after: float
    delta: float
    unit: str


class SimulatorResponse(BaseModel):
    machine_id: str
    hostname: str
    epistemic_status: Literal["simulated"] = "simulated"
    disclaimer: str
    comparisons: list[SimulatorMetricComparison]
    estimated_anomaly_score_before: float
    estimated_anomaly_score_after: float
    estimated_risk_before: float
    estimated_risk_after: float
    estimated_risk_reduction_pct: float
    documented_assumptions: list[str]
    confidence_note: str


class FeedbackCreate(BaseModel):
    incident_id: str = Field(..., min_length=1, max_length=64)
    recommendation_id: int | None = None
    explanation_useful: Literal["yes", "partially", "no"]
    action_attempted: Literal["yes", "no", "alternative"]
    issue_improved: Literal["improved", "unchanged", "worsened", "unknown"]
    cause_confirmed: Literal["user_confirmed", "refuted", "inconclusive"]
    confirmed_cause_label: str = Field(default="", max_length=200)
    maintenance_notes: str = Field(default="", max_length=2000)


class FeedbackOut(BaseModel):
    id: int
    incident_id: str
    recommendation_id: int | None
    explanation_useful: str
    action_attempted: str
    issue_improved: str
    cause_confirmed: str
    confirmed_cause_label: str
    maintenance_notes: str
    quality_status: str
    used_for_calibration: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class FeedbackGovernanceAction(BaseModel):
    quality_status: Literal["pending_review", "verified_curated", "low_quality_excluded"]
    promote_to_calibration: bool = False


class ReportGenerateRequest(BaseModel):
    title: str | None = Field(default=None, max_length=200)
    data_source: DataSourceMode | None = None


class ReportOut(BaseModel):
    id: str
    title: str
    data_source: str
    generated_at: datetime
    summary_json: dict[str, Any]

    model_config = {"from_attributes": True}


class UserSettingsOut(BaseModel):
    id: int
    lab_name: str
    active_data_mode: DataSourceMode
    local_monitoring_enabled: bool
    local_collection_interval_sec: int
    cpu_warning_threshold: float
    memory_warning_threshold: float
    disk_warning_threshold: float
    anomaly_sensitivity: float
    retention_days: int
    privacy_collect_network: bool
    privacy_collect_service_health: bool
    theme: Literal["light", "dark"]
    onboarding_completed: bool
    detail_level: Literal["plain", "technical"]
    updated_at: datetime

    model_config = {"from_attributes": True}


class UserSettingsUpdate(BaseModel):
    lab_name: str | None = Field(default=None, min_length=2, max_length=160)
    active_data_mode: DataSourceMode | None = None
    local_monitoring_enabled: bool | None = None
    local_collection_interval_sec: int | None = Field(default=None, ge=5, le=300)
    cpu_warning_threshold: float | None = Field(default=None, ge=50.0, le=99.0)
    memory_warning_threshold: float | None = Field(default=None, ge=50.0, le=99.0)
    disk_warning_threshold: float | None = Field(default=None, ge=50.0, le=99.0)
    anomaly_sensitivity: float | None = Field(default=None, ge=0.02, le=0.25)
    retention_days: int | None = Field(default=None, ge=1, le=365)
    privacy_collect_network: bool | None = None
    privacy_collect_service_health: bool | None = None
    theme: Literal["light", "dark"] | None = None
    onboarding_completed: bool | None = None
    detail_level: Literal["plain", "technical"] | None = None


class TopologyNode(BaseModel):
    id: str
    label: str
    node_type: Literal["lab", "switch", "machine", "resource", "incident"]
    status: str
    subtitle: str
    metrics: dict[str, Any] = Field(default_factory=dict)


class TopologyEdgeOut(BaseModel):
    id: int
    source_node_id: str
    target_node_id: str
    relationship_type: str
    epistemic_status: Literal["confirmed", "inferred"]
    confidence: float
    evidence_summary: str


class TopologyResponse(BaseModel):
    lab_id: str
    data_source: str
    nodes: list[TopologyNode]
    edges: list[TopologyEdgeOut]
    correlation_disclaimer: str


class DataQualityLogOut(BaseModel):
    id: int
    data_source: str
    batch_label: str
    records_received: int
    records_valid: int
    missing_values_imputed: int
    duplicates_removed: int
    outliers_clipped: int
    invalid_rows_rejected: int
    notes: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ModelVersionOut(BaseModel):
    id: int
    model_name: str
    algorithm: str
    data_source_trained: str
    is_synthetic_eval: bool
    features_json: list[str]
    training_samples: int
    test_samples: int
    contamination: float
    decision_threshold: float
    metrics_json: dict[str, Any]
    limitations: str
    is_active: bool
    trained_at: datetime

    model_config = {"from_attributes": True}


class DashboardSummaryOut(BaseModel):
    active_data_mode: DataSourceMode
    lab_name: str
    overall_health_index: float
    overall_health_label: str
    machines_monitored: int
    machines_requiring_attention: int
    active_incidents_count: int
    anomalies_detected_24h: int
    recent_telemetry_series: list[dict[str, Any]]
    risk_trend_series: list[dict[str, Any]]
    recent_investigations: list[dict[str, Any]]
    recommended_next_actions: list[RecommendationOut]
    machines_snapshot: list[MachineOut]
    data_quality_summary: DataQualityLogOut | None = None
