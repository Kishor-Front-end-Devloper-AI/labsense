# ML & NLP Documentation — LabSense

## 1. Anomaly Detection (`ExplainableAnomalyDetector`)
- **Model:** `sklearn.preprocessing.StandardScaler` followed by `sklearn.ensemble.IsolationForest(n_estimators=150, contamination=settings.anomaly_sensitivity, random_state=42)`.
- **Input Features (10 dimensions):** `cpu_pct`, `memory_pct`, `disk_pct`, `disk_io_mbps`, `network_kbps`, `load_avg_1m`, `cpu_rolling_mean`, `cpu_rolling_std`, `memory_delta_15m`, `disk_io_zscore`.
- **Leakage Prevention & Time-Aware Splitting:** Telemetry records are sorted chronologically; the scaler and Isolation Forest fit exclusively on the earliest 65% slice and evaluate on the latest 35% hold-out slice. Machine baselines (`median`, `IQR`) are likewise computed on the training slice only.
- **Score Calibration:** Inverted `decision_function` values are normalized into `[0.0, 1.0]` with `decision_threshold` set by the `(1 - contamination)` training quantile (clamped to `[0.48, 0.85]`).
- **Counterfactual Feature Explainability:** For each scored telemetry vector, each feature is individually replaced with that machine's baseline median. The resulting delta in `decision_function` plus robust Z-score divergence quantifies that feature's exact contribution percentage (`feature_contributions_json`).
- **Minimum Sample Fallback:** When fewer than 12 historical intervals exist (e.g., initial local monitoring captures), LabSense transparently falls back to threshold checks (`confidence = 0.48`) rather than fitting an unstable Isolation Forest.

## 2. Estimated Proxy Risk Score
Because labelled hardware failure outcomes are absent in standard telemetry, LabSense computes an explicit **Proxy Risk Heuristic (`0–100`)**:
- 35% weighted from recent Isolation Forest anomaly scores
- 35% from CPU/Memory/Disk headroom compression
- 20% from positive recent memory/CPU slope
- 10% from elevated warning/error log density
It is strictly labeled **Estimated Proxy Risk** and never presented as hardware failure prediction accuracy.

## 3. Model Evaluation
Hold-out evaluation reports **Precision**, **Recall**, **F1 Score**, **False-Positive Rate**, **Confusion Matrix (`TN, FP, FN, TP`)**, and **Performance Over Time** across three chronological windows using weak operational pressure labels. When evaluated on Demo Mode, `is_synthetic_eval=True` is displayed prominently across the UI and reports.

## 4. NLP Log Analysis (`nlp_logs.py`)
- **Zero Paid LLM Dependency:** Runs locally using regex template redaction (`<IP>`, `<PID>`, `<HEX>`, `<PATH>`, `<NUM>`), keyword categorization (`memory_pressure`, `disk_io`, `thermal_throttle`, `network_timeout`, `service_restart`, `process_hang`, `auth_lockout`), and `TfidfVectorizer` + `cosine_similarity >= 0.72` clustering.
