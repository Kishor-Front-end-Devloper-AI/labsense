# Database Design — LabSense

## Entity Relationship Diagram

```mermaid
erDiagram
    LAB ||--o{ MACHINE : contains
    LAB ||--o{ INCIDENT : scopes
    LAB ||--o{ TOPOLOGY_LINK : maps
    MACHINE ||--o{ TELEMETRY_RECORD : emits
    MACHINE ||--o{ LOG_EVENT : logs
    MACHINE ||--o{ ANOMALY_DETECTION : scored_for
    MACHINE ||--o{ RECOMMENDATION : receives
    MODEL_VERSION ||--o{ ANOMALY_DETECTION : produces
    INCIDENT ||--|| INVESTIGATION : explains
    INCIDENT ||--o{ RECOMMENDATION : suggests
    INCIDENT ||--o{ FEEDBACK_RECORD : verified_by
```

## Tables Summary
- `labs`: Logical computer lab definitions segmented by `data_source` (`demo`, `local`, `csv`).
- `machines`: Host hardware specs, IP/switch port metadata, latest summary metrics, `monitoring_enabled`, and `estimated_risk_score`.
- `telemetry_records`: Cleaned time-series rows with engineered features (`cpu_rolling_mean`, `cpu_rolling_std`, `memory_delta_15m`, `disk_io_zscore`, `combined_pressure_index`) and `quality_flags_json`.
- `log_events`: Sanitized system messages normalized into structural templates, categories, and TF-IDF `cluster_id`.
- `model_versions`: Chronological training metadata, feature list, threshold, synthetic evaluation indicator, and hold-out metrics (`precision`, `recall`, `f1_score`, `false_positive_rate`, `confusion_matrix`).
- `anomalies`: Per-record Isolation Forest scores, counterfactual `feature_contributions_json`, and `baseline_comparison_json`.
- `incidents` & `investigations`: Incident lifecycle plus structured JSON ledgers for `observed_symptoms_json`, `relevant_evidence_json`, `possible_explanations_json`, `missing_information_json`, and `reasoning_trace_json`.
- `recommendations`: Prioritized actions carrying `simulator_preset_json` deep-links.
- `feedback_records`: Maintenance outcome logs with `quality_status` (`pending_review`, `verified_curated`, `low_quality_excluded`) and `used_for_calibration`.
- `topology_links`: Explicit `epistemic_status` (`confirmed` vs `inferred`) graph edges.
- `reports`, `user_settings`, `data_quality_logs`: Persisted report snapshots, singleton settings/opt-in controls, and data cleaning audit records.

## Migrations
Run Alembic migrations when targeting PostgreSQL or upgrading existing SQLite databases:
```powershell
cd backend
alembic upgrade head
```
