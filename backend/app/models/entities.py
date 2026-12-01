from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(UTC)


class Lab(Base):
    __tablename__ = "labs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    location: Mapped[str] = mapped_column(String(160), default="")
    description: Mapped[str] = mapped_column(Text, default="")
    subnet_cidr: Mapped[str] = mapped_column(String(64), default="10.24.0.0/24")
    data_source: Mapped[str] = mapped_column(String(32), default="demo", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    machines: Mapped[list[Machine]] = relationship(back_populates="lab", cascade="all, delete-orphan")


class Machine(Base):
    __tablename__ = "machines"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    lab_id: Mapped[str] = mapped_column(ForeignKey("labs.id", ondelete="CASCADE"), index=True)
    hostname: Mapped[str] = mapped_column(String(128), nullable=False)
    role: Mapped[str] = mapped_column(String(64), default="student_workstation")
    os_name: Mapped[str] = mapped_column(String(128), default="Ubuntu 24.04 LTS")
    cpu_model: Mapped[str] = mapped_column(String(128), default="x86_64 Workstation CPU")
    cpu_cores: Mapped[int] = mapped_column(Integer, default=8)
    total_memory_gb: Mapped[float] = mapped_column(Float, default=16.0)
    total_disk_gb: Mapped[float] = mapped_column(Float, default=512.0)
    ip_address: Mapped[str] = mapped_column(String(64), default="10.24.0.10")
    switch_port: Mapped[str] = mapped_column(String(64), default="SW-A1-01")
    health_status: Mapped[str] = mapped_column(String(32), default="healthy", index=True)
    monitoring_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    data_source: Mapped[str] = mapped_column(String(32), default="demo", index=True)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    latest_cpu_pct: Mapped[float] = mapped_column(Float, default=0.0)
    latest_memory_pct: Mapped[float] = mapped_column(Float, default=0.0)
    latest_disk_pct: Mapped[float] = mapped_column(Float, default=0.0)
    latest_anomaly_score: Mapped[float] = mapped_column(Float, default=0.0)
    estimated_risk_score: Mapped[float] = mapped_column(Float, default=0.0)
    configuration_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    lab: Mapped[Lab] = relationship(back_populates="machines")
    telemetry_records: Mapped[list[TelemetryRecord]] = relationship(
        back_populates="machine", cascade="all, delete-orphan"
    )


class TelemetryRecord(Base):
    __tablename__ = "telemetry_records"
    __table_args__ = (
        Index("ix_telemetry_machine_ts", "machine_id", "timestamp"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    machine_id: Mapped[str] = mapped_column(ForeignKey("machines.id", ondelete="CASCADE"), index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    data_source: Mapped[str] = mapped_column(String(32), default="demo", index=True)
    cpu_pct: Mapped[float] = mapped_column(Float, nullable=False)
    memory_pct: Mapped[float] = mapped_column(Float, nullable=False)
    disk_pct: Mapped[float] = mapped_column(Float, nullable=False)
    disk_io_mbps: Mapped[float] = mapped_column(Float, default=0.0)
    network_kbps: Mapped[float] = mapped_column(Float, default=0.0)
    uptime_hours: Mapped[float] = mapped_column(Float, default=0.0)
    load_avg_1m: Mapped[float] = mapped_column(Float, default=0.0)
    temperature_c: Mapped[float | None] = mapped_column(Float, nullable=True)
    process_count: Mapped[int] = mapped_column(Integer, default=120)
    service_health_json: Mapped[dict[str, str]] = mapped_column(JSON, default=dict)

    # Engineered time-series features
    cpu_rolling_mean: Mapped[float] = mapped_column(Float, default=0.0)
    cpu_rolling_std: Mapped[float] = mapped_column(Float, default=0.0)
    memory_delta_15m: Mapped[float] = mapped_column(Float, default=0.0)
    disk_io_zscore: Mapped[float] = mapped_column(Float, default=0.0)
    combined_pressure_index: Mapped[float] = mapped_column(Float, default=0.0)
    quality_flags_json: Mapped[list[str]] = mapped_column(JSON, default=list)
    epistemic_status: Mapped[str] = mapped_column(String(32), default="observed")

    machine: Mapped[Machine] = relationship(back_populates="telemetry_records")


class LogEvent(Base):
    __tablename__ = "log_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    machine_id: Mapped[str] = mapped_column(ForeignKey("machines.id", ondelete="CASCADE"), index=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    data_source: Mapped[str] = mapped_column(String(32), default="demo", index=True)
    raw_message: Mapped[str] = mapped_column(Text, nullable=False)
    normalized_template: Mapped[str] = mapped_column(String(256), nullable=False)
    severity: Mapped[str] = mapped_column(String(32), default="info", index=True)
    category: Mapped[str] = mapped_column(String(64), default="system_normal", index=True)
    cluster_id: Mapped[str] = mapped_column(String(64), default="cluster-general")
    keywords_json: Mapped[list[str]] = mapped_column(JSON, default=list)


class ModelVersion(Base):
    __tablename__ = "model_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    model_name: Mapped[str] = mapped_column(String(128), nullable=False)
    algorithm: Mapped[str] = mapped_column(String(128), nullable=False)
    data_source_trained: Mapped[str] = mapped_column(String(32), default="demo")
    is_synthetic_eval: Mapped[bool] = mapped_column(Boolean, default=True)
    features_json: Mapped[list[str]] = mapped_column(JSON, default=list)
    training_samples: Mapped[int] = mapped_column(Integer, default=0)
    test_samples: Mapped[int] = mapped_column(Integer, default=0)
    contamination: Mapped[float] = mapped_column(Float, default=0.08)
    decision_threshold: Mapped[float] = mapped_column(Float, default=0.58)
    metrics_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    limitations: Mapped[str] = mapped_column(Text, default="")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    trained_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AnomalyDetection(Base):
    __tablename__ = "anomalies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    machine_id: Mapped[str] = mapped_column(ForeignKey("machines.id", ondelete="CASCADE"), index=True)
    telemetry_record_id: Mapped[int | None] = mapped_column(
        ForeignKey("telemetry_records.id", ondelete="SET NULL"), nullable=True
    )
    model_version_id: Mapped[int | None] = mapped_column(
        ForeignKey("model_versions.id", ondelete="SET NULL"), nullable=True
    )
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    data_source: Mapped[str] = mapped_column(String(32), default="demo", index=True)
    anomaly_score: Mapped[float] = mapped_column(Float, nullable=False)
    raw_decision_score: Mapped[float] = mapped_column(Float, default=0.0)
    threshold_used: Mapped[float] = mapped_column(Float, default=0.58)
    is_anomaly: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    severity: Mapped[str] = mapped_column(String(32), default="normal")
    confidence: Mapped[float] = mapped_column(Float, default=0.5)
    feature_contributions_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    baseline_comparison_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    explanation_summary: Mapped[str] = mapped_column(Text, default="")
    epistemic_status: Mapped[str] = mapped_column(String(32), default="inferred")


class Incident(Base):
    __tablename__ = "incidents"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    lab_id: Mapped[str] = mapped_column(ForeignKey("labs.id", ondelete="CASCADE"), index=True)
    primary_machine_id: Mapped[str] = mapped_column(
        ForeignKey("machines.id", ondelete="CASCADE"), index=True
    )
    related_machine_ids_json: Mapped[list[str]] = mapped_column(JSON, default=list)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(String(32), default="warning", index=True)
    status: Mapped[str] = mapped_column(String(32), default="open", index=True)
    data_source: Mapped[str] = mapped_column(String(32), default="demo", index=True)
    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    resolution_notes: Mapped[str] = mapped_column(Text, default="")
    confirmed_cause: Mapped[str | None] = mapped_column(String(220), nullable=True)
    epistemic_label: Mapped[str] = mapped_column(String(32), default="inferred")

    investigation: Mapped[Investigation | None] = relationship(
        back_populates="incident", uselist=False, cascade="all, delete-orphan"
    )


class Investigation(Base):
    __tablename__ = "investigations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    incident_id: Mapped[str] = mapped_column(
        ForeignKey("incidents.id", ondelete="CASCADE"), unique=True, index=True
    )
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    observed_symptoms_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    relevant_evidence_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    possible_explanations_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    plain_language_summary: Mapped[str] = mapped_column(Text, default="")
    uncertainty_notes: Mapped[str] = mapped_column(Text, default="")
    missing_information_json: Mapped[list[str]] = mapped_column(JSON, default=list)
    recommended_next_step: Mapped[str] = mapped_column(Text, default="")
    reasoning_trace_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)

    incident: Mapped[Incident] = relationship(back_populates="investigation")


class Recommendation(Base):
    __tablename__ = "recommendations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    incident_id: Mapped[str | None] = mapped_column(
        ForeignKey("incidents.id", ondelete="CASCADE"), nullable=True, index=True
    )
    machine_id: Mapped[str] = mapped_column(ForeignKey("machines.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    action_type: Mapped[str] = mapped_column(String(64), default="schedule_maintenance")
    priority: Mapped[str] = mapped_column(String(32), default="medium")
    expected_impact: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="pending", index=True)
    simulator_preset_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class FeedbackRecord(Base):
    __tablename__ = "feedback_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    incident_id: Mapped[str] = mapped_column(ForeignKey("incidents.id", ondelete="CASCADE"), index=True)
    recommendation_id: Mapped[int | None] = mapped_column(
        ForeignKey("recommendations.id", ondelete="SET NULL"), nullable=True
    )
    explanation_useful: Mapped[str] = mapped_column(String(32), default="yes")
    action_attempted: Mapped[str] = mapped_column(String(32), default="yes")
    issue_improved: Mapped[str] = mapped_column(String(32), default="improved")
    cause_confirmed: Mapped[str] = mapped_column(String(32), default="inconclusive")
    confirmed_cause_label: Mapped[str] = mapped_column(String(200), default="")
    maintenance_notes: Mapped[str] = mapped_column(Text, default="")
    quality_status: Mapped[str] = mapped_column(String(32), default="pending_review", index=True)
    used_for_calibration: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ReportRecord(Base):
    __tablename__ = "reports"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    data_source: Mapped[str] = mapped_column(String(32), default="demo")
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    summary_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)


class UserSettings(Base):
    __tablename__ = "user_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    lab_name: Mapped[str] = mapped_column(String(160), default="CS Teaching Lab 201")
    active_data_mode: Mapped[str] = mapped_column(String(32), default="demo")
    local_monitoring_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    local_collection_interval_sec: Mapped[int] = mapped_column(Integer, default=15)
    cpu_warning_threshold: Mapped[float] = mapped_column(Float, default=85.0)
    memory_warning_threshold: Mapped[float] = mapped_column(Float, default=85.0)
    disk_warning_threshold: Mapped[float] = mapped_column(Float, default=88.0)
    anomaly_sensitivity: Mapped[float] = mapped_column(Float, default=0.08)
    retention_days: Mapped[int] = mapped_column(Integer, default=30)
    privacy_collect_network: Mapped[bool] = mapped_column(Boolean, default=True)
    privacy_collect_service_health: Mapped[bool] = mapped_column(Boolean, default=False)
    theme: Mapped[str] = mapped_column(String(16), default="light")
    onboarding_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    detail_level: Mapped[str] = mapped_column(String(24), default="plain")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class TopologyLink(Base):
    __tablename__ = "topology_links"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    lab_id: Mapped[str] = mapped_column(ForeignKey("labs.id", ondelete="CASCADE"), index=True)
    source_node_id: Mapped[str] = mapped_column(String(64), nullable=False)
    target_node_id: Mapped[str] = mapped_column(String(64), nullable=False)
    source_type: Mapped[str] = mapped_column(String(32), default="machine")
    target_type: Mapped[str] = mapped_column(String(32), default="machine")
    relationship_type: Mapped[str] = mapped_column(String(64), default="subnet_switch")
    epistemic_status: Mapped[str] = mapped_column(String(32), default="confirmed")
    confidence: Mapped[float] = mapped_column(Float, default=1.0)
    evidence_summary: Mapped[str] = mapped_column(Text, default="")


class DataQualityLog(Base):
    __tablename__ = "data_quality_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    data_source: Mapped[str] = mapped_column(String(32), default="demo", index=True)
    batch_label: Mapped[str] = mapped_column(String(128), nullable=False)
    records_received: Mapped[int] = mapped_column(Integer, default=0)
    records_valid: Mapped[int] = mapped_column(Integer, default=0)
    missing_values_imputed: Mapped[int] = mapped_column(Integer, default=0)
    duplicates_removed: Mapped[int] = mapped_column(Integer, default=0)
    outliers_clipped: Mapped[int] = mapped_column(Integer, default=0)
    invalid_rows_rejected: Mapped[int] = mapped_column(Integer, default=0)
    notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
