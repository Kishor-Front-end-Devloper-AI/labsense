"""Initial LabSense schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-01 08:50:00
"""
from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "labs",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("location", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("subnet_cidr", sa.String(length=64), nullable=False, server_default="10.24.0.0/24"),
        sa.Column("data_source", sa.String(length=32), nullable=False, server_default="demo"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_labs_data_source", "labs", ["data_source"])

    op.create_table(
        "machines",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("lab_id", sa.String(length=64), sa.ForeignKey("labs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("hostname", sa.String(length=128), nullable=False),
        sa.Column("role", sa.String(length=64), nullable=False, server_default="student_workstation"),
        sa.Column("os_name", sa.String(length=128), nullable=False, server_default="Ubuntu 24.04 LTS"),
        sa.Column("cpu_model", sa.String(length=128), nullable=False, server_default="x86_64 Workstation CPU"),
        sa.Column("cpu_cores", sa.Integer(), nullable=False, server_default="8"),
        sa.Column("total_memory_gb", sa.Float(), nullable=False, server_default="16.0"),
        sa.Column("total_disk_gb", sa.Float(), nullable=False, server_default="512.0"),
        sa.Column("ip_address", sa.String(length=64), nullable=False, server_default="10.24.0.10"),
        sa.Column("switch_port", sa.String(length=64), nullable=False, server_default="SW-A1-01"),
        sa.Column("health_status", sa.String(length=32), nullable=False, server_default="healthy"),
        sa.Column("monitoring_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("data_source", sa.String(length=32), nullable=False, server_default="demo"),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("latest_cpu_pct", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("latest_memory_pct", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("latest_disk_pct", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("latest_anomaly_score", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("estimated_risk_score", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("configuration_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_machines_lab_id", "machines", ["lab_id"])
    op.create_index("ix_machines_health_status", "machines", ["health_status"])
    op.create_index("ix_machines_data_source", "machines", ["data_source"])

    op.create_table(
        "telemetry_records",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("machine_id", sa.String(length=64), sa.ForeignKey("machines.id", ondelete="CASCADE"), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("data_source", sa.String(length=32), nullable=False, server_default="demo"),
        sa.Column("cpu_pct", sa.Float(), nullable=False),
        sa.Column("memory_pct", sa.Float(), nullable=False),
        sa.Column("disk_pct", sa.Float(), nullable=False),
        sa.Column("disk_io_mbps", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("network_kbps", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("uptime_hours", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("load_avg_1m", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("temperature_c", sa.Float(), nullable=True),
        sa.Column("process_count", sa.Integer(), nullable=False, server_default="120"),
        sa.Column("service_health_json", sa.JSON(), nullable=False),
        sa.Column("cpu_rolling_mean", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("cpu_rolling_std", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("memory_delta_15m", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("disk_io_zscore", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("combined_pressure_index", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("quality_flags_json", sa.JSON(), nullable=False),
        sa.Column("epistemic_status", sa.String(length=32), nullable=False, server_default="observed"),
    )
    op.create_index("ix_telemetry_records_machine_id", "telemetry_records", ["machine_id"])
    op.create_index("ix_telemetry_records_timestamp", "telemetry_records", ["timestamp"])
    op.create_index("ix_telemetry_records_data_source", "telemetry_records", ["data_source"])
    op.create_index("ix_telemetry_machine_ts", "telemetry_records", ["machine_id", "timestamp"])

    op.create_table(
        "log_events",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("machine_id", sa.String(length=64), sa.ForeignKey("machines.id", ondelete="CASCADE"), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("data_source", sa.String(length=32), nullable=False, server_default="demo"),
        sa.Column("raw_message", sa.Text(), nullable=False),
        sa.Column("normalized_template", sa.String(length=256), nullable=False),
        sa.Column("severity", sa.String(length=32), nullable=False, server_default="info"),
        sa.Column("category", sa.String(length=64), nullable=False, server_default="system_normal"),
        sa.Column("cluster_id", sa.String(length=64), nullable=False, server_default="cluster-general"),
        sa.Column("keywords_json", sa.JSON(), nullable=False),
    )
    op.create_index("ix_log_events_machine_id", "log_events", ["machine_id"])
    op.create_index("ix_log_events_timestamp", "log_events", ["timestamp"])
    op.create_index("ix_log_events_severity", "log_events", ["severity"])
    op.create_index("ix_log_events_category", "log_events", ["category"])

    op.create_table(
        "model_versions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("model_name", sa.String(length=128), nullable=False),
        sa.Column("algorithm", sa.String(length=128), nullable=False),
        sa.Column("data_source_trained", sa.String(length=32), nullable=False, server_default="demo"),
        sa.Column("is_synthetic_eval", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("features_json", sa.JSON(), nullable=False),
        sa.Column("training_samples", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("test_samples", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("contamination", sa.Float(), nullable=False, server_default="0.08"),
        sa.Column("decision_threshold", sa.Float(), nullable=False, server_default="0.58"),
        sa.Column("metrics_json", sa.JSON(), nullable=False),
        sa.Column("limitations", sa.Text(), nullable=False, server_default=""),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("trained_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_model_versions_is_active", "model_versions", ["is_active"])

    op.create_table(
        "anomalies",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("machine_id", sa.String(length=64), sa.ForeignKey("machines.id", ondelete="CASCADE"), nullable=False),
        sa.Column("telemetry_record_id", sa.Integer(), sa.ForeignKey("telemetry_records.id", ondelete="SET NULL"), nullable=True),
        sa.Column("model_version_id", sa.Integer(), sa.ForeignKey("model_versions.id", ondelete="SET NULL"), nullable=True),
        sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("data_source", sa.String(length=32), nullable=False, server_default="demo"),
        sa.Column("anomaly_score", sa.Float(), nullable=False),
        sa.Column("raw_decision_score", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("threshold_used", sa.Float(), nullable=False, server_default="0.58"),
        sa.Column("is_anomaly", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("severity", sa.String(length=32), nullable=False, server_default="normal"),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="0.5"),
        sa.Column("feature_contributions_json", sa.JSON(), nullable=False),
        sa.Column("baseline_comparison_json", sa.JSON(), nullable=False),
        sa.Column("explanation_summary", sa.Text(), nullable=False, server_default=""),
        sa.Column("epistemic_status", sa.String(length=32), nullable=False, server_default="inferred"),
    )
    op.create_index("ix_anomalies_machine_id", "anomalies", ["machine_id"])
    op.create_index("ix_anomalies_detected_at", "anomalies", ["detected_at"])
    op.create_index("ix_anomalies_is_anomaly", "anomalies", ["is_anomaly"])

    op.create_table(
        "incidents",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("lab_id", sa.String(length=64), sa.ForeignKey("labs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("primary_machine_id", sa.String(length=64), sa.ForeignKey("machines.id", ondelete="CASCADE"), nullable=False),
        sa.Column("related_machine_ids_json", sa.JSON(), nullable=False),
        sa.Column("title", sa.String(length=220), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("severity", sa.String(length=32), nullable=False, server_default="warning"),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="open"),
        sa.Column("data_source", sa.String(length=32), nullable=False, server_default="demo"),
        sa.Column("opened_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resolution_notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("confirmed_cause", sa.String(length=220), nullable=True),
        sa.Column("epistemic_label", sa.String(length=32), nullable=False, server_default="inferred"),
    )
    op.create_index("ix_incidents_lab_id", "incidents", ["lab_id"])
    op.create_index("ix_incidents_primary_machine_id", "incidents", ["primary_machine_id"])
    op.create_index("ix_incidents_severity", "incidents", ["severity"])
    op.create_index("ix_incidents_status", "incidents", ["status"])

    op.create_table(
        "investigations",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("incident_id", sa.String(length=64), sa.ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("observed_symptoms_json", sa.JSON(), nullable=False),
        sa.Column("relevant_evidence_json", sa.JSON(), nullable=False),
        sa.Column("possible_explanations_json", sa.JSON(), nullable=False),
        sa.Column("plain_language_summary", sa.Text(), nullable=False, server_default=""),
        sa.Column("uncertainty_notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("missing_information_json", sa.JSON(), nullable=False),
        sa.Column("recommended_next_step", sa.Text(), nullable=False, server_default=""),
        sa.Column("reasoning_trace_json", sa.JSON(), nullable=False),
    )

    op.create_table(
        "recommendations",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("incident_id", sa.String(length=64), sa.ForeignKey("incidents.id", ondelete="CASCADE"), nullable=True),
        sa.Column("machine_id", sa.String(length=64), sa.ForeignKey("machines.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(length=180), nullable=False),
        sa.Column("rationale", sa.Text(), nullable=False),
        sa.Column("action_type", sa.String(length=64), nullable=False, server_default="schedule_maintenance"),
        sa.Column("priority", sa.String(length=32), nullable=False, server_default="medium"),
        sa.Column("expected_impact", sa.Text(), nullable=False, server_default=""),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="pending"),
        sa.Column("simulator_preset_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_recommendations_incident_id", "recommendations", ["incident_id"])
    op.create_index("ix_recommendations_machine_id", "recommendations", ["machine_id"])
    op.create_index("ix_recommendations_status", "recommendations", ["status"])

    op.create_table(
        "feedback_records",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("incident_id", sa.String(length=64), sa.ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("recommendation_id", sa.Integer(), sa.ForeignKey("recommendations.id", ondelete="SET NULL"), nullable=True),
        sa.Column("explanation_useful", sa.String(length=32), nullable=False, server_default="yes"),
        sa.Column("action_attempted", sa.String(length=32), nullable=False, server_default="yes"),
        sa.Column("issue_improved", sa.String(length=32), nullable=False, server_default="improved"),
        sa.Column("cause_confirmed", sa.String(length=32), nullable=False, server_default="inconclusive"),
        sa.Column("confirmed_cause_label", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("maintenance_notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("quality_status", sa.String(length=32), nullable=False, server_default="pending_review"),
        sa.Column("used_for_calibration", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_feedback_records_incident_id", "feedback_records", ["incident_id"])
    op.create_index("ix_feedback_records_quality_status", "feedback_records", ["quality_status"])

    op.create_table(
        "reports",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("data_source", sa.String(length=32), nullable=False, server_default="demo"),
        sa.Column("generated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("summary_json", sa.JSON(), nullable=False),
    )

    op.create_table(
        "user_settings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("lab_name", sa.String(length=160), nullable=False, server_default="CS Teaching Lab 201"),
        sa.Column("active_data_mode", sa.String(length=32), nullable=False, server_default="demo"),
        sa.Column("local_monitoring_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("local_collection_interval_sec", sa.Integer(), nullable=False, server_default="15"),
        sa.Column("cpu_warning_threshold", sa.Float(), nullable=False, server_default="85.0"),
        sa.Column("memory_warning_threshold", sa.Float(), nullable=False, server_default="85.0"),
        sa.Column("disk_warning_threshold", sa.Float(), nullable=False, server_default="88.0"),
        sa.Column("anomaly_sensitivity", sa.Float(), nullable=False, server_default="0.08"),
        sa.Column("retention_days", sa.Integer(), nullable=False, server_default="30"),
        sa.Column("privacy_collect_network", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("privacy_collect_service_health", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("theme", sa.String(length=16), nullable=False, server_default="light"),
        sa.Column("onboarding_completed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("detail_level", sa.String(length=24), nullable=False, server_default="plain"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "topology_links",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("lab_id", sa.String(length=64), sa.ForeignKey("labs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("source_node_id", sa.String(length=64), nullable=False),
        sa.Column("target_node_id", sa.String(length=64), nullable=False),
        sa.Column("source_type", sa.String(length=32), nullable=False, server_default="machine"),
        sa.Column("target_type", sa.String(length=32), nullable=False, server_default="machine"),
        sa.Column("relationship_type", sa.String(length=64), nullable=False, server_default="subnet_switch"),
        sa.Column("epistemic_status", sa.String(length=32), nullable=False, server_default="confirmed"),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="1.0"),
        sa.Column("evidence_summary", sa.Text(), nullable=False, server_default=""),
    )
    op.create_index("ix_topology_links_lab_id", "topology_links", ["lab_id"])

    op.create_table(
        "data_quality_logs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("data_source", sa.String(length=32), nullable=False, server_default="demo"),
        sa.Column("batch_label", sa.String(length=128), nullable=False),
        sa.Column("records_received", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("records_valid", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("missing_values_imputed", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("duplicates_removed", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("outliers_clipped", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("invalid_rows_rejected", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_data_quality_logs_data_source", "data_quality_logs", ["data_source"])


def downgrade() -> None:
    for table in [
        "data_quality_logs",
        "topology_links",
        "user_settings",
        "reports",
        "feedback_records",
        "recommendations",
        "investigations",
        "incidents",
        "anomalies",
        "model_versions",
        "log_events",
        "telemetry_records",
        "machines",
        "labs",
    ]:
        op.drop_table(table)
