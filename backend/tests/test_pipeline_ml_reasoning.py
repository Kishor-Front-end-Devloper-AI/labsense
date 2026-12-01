from __future__ import annotations

from datetime import UTC, datetime, timedelta

from app.ml.anomaly_detector import ExplainableAnomalyDetector, estimate_proxy_risk_score
from app.ml.nlp_logs import normalize_log_message, parse_log_entries
from app.pipeline.processor import TelemetryPipeline
from app.reasoning.investigator import EvidenceInvestigationEngine


def test_telemetry_pipeline_validation_dedup_impute_and_clip() -> None:
    pipeline = TelemetryPipeline()
    t0 = datetime(2026, 12, 1, 8, 0, tzinfo=UTC)
    raw = [
        {
            "machine_id": "m-test-1",
            "timestamp": t0,
            "cpu_pct": 25.0,
            "memory_pct": 40.0,
            "disk_pct": 50.0,
            "disk_io_mbps": 10.0,
        },
        # Exact duplicate timestamp
        {
            "machine_id": "m-test-1",
            "timestamp": t0,
            "cpu_pct": 26.0,
            "memory_pct": 41.0,
            "disk_pct": 50.0,
            "disk_io_mbps": 11.0,
        },
        # Missing CPU & Out-of-range memory > 100
        {
            "machine_id": "m-test-1",
            "timestamp": t0 + timedelta(minutes=15),
            "cpu_pct": None,
            "memory_pct": 115.0,
            "disk_pct": 52.0,
            "disk_io_mbps": 20.0,
        },
        # Invalid row (empty machine_id)
        {
            "machine_id": "",
            "timestamp": t0,
            "cpu_pct": 10.0,
            "memory_pct": 10.0,
            "disk_pct": 10.0,
        },
    ]

    result = pipeline.process_batch(raw, data_source="csv", batch_label="unit-test")
    assert result.records_received == 4
    assert result.invalid_rows_rejected == 1
    assert result.duplicates_removed == 1
    assert result.missing_values_imputed >= 1
    assert result.outliers_clipped >= 1
    assert result.records_valid == 2
    assert result.cleaned_points[1].memory_pct == 100.0
    assert "outlier_clipped" in result.cleaned_points[1].quality_flags
    assert "imputed_cpu" in result.cleaned_points[1].quality_flags


def test_explainable_isolation_forest_time_split_and_contributions() -> None:
    pipeline = TelemetryPipeline()
    t0 = datetime(2026, 12, 1, 0, 0, tzinfo=UTC)
    raw = []
    for i in range(28):
        is_spike = i >= 25
        raw.append(
            {
                "machine_id": "m-ml-1",
                "timestamp": t0 + timedelta(minutes=20 * i),
                "cpu_pct": 94.0 if is_spike else 22.0 + (i % 5),
                "memory_pct": 93.0 if is_spike else 44.0 + (i % 4),
                "disk_pct": 52.0,
                "disk_io_mbps": 180.0 if is_spike else 12.0,
                "network_kbps": 900.0 if is_spike else 350.0,
                "load_avg_1m": 7.5 if is_spike else 1.0,
            }
        )

    cleaned = pipeline.process_batch(raw, data_source="csv").cleaned_points
    detector = ExplainableAnomalyDetector()
    artifacts = detector.train_and_evaluate(cleaned, contamination=0.1)

    assert artifacts.training_samples >= 12
    assert artifacts.test_samples >= 4
    assert "confusion_matrix" in artifacts.metrics

    scored_spike = detector.score_record(cleaned[-1], artifacts)
    scored_normal = detector.score_record(cleaned[3], artifacts)
    assert scored_spike.anomaly_score > scored_normal.anomaly_score
    assert scored_spike.is_anomaly is True
    assert len(scored_spike.feature_contributions) > 0
    assert "Isolation Forest" in scored_spike.explanation_summary


def test_nlp_log_parsing_and_clustering() -> None:
    tmpl = normalize_log_message("kernel: Out of memory on 10.24.201.14 pid=4122 rss=94%")
    assert "<IP>" in tmpl
    assert "<PID>" in tmpl
    assert "<NUM>" in tmpl

    parsed, summary = parse_log_entries(
        [
            {"raw_message": "kernel: Memory cgroup out of memory risk pid=1001 rss=92%"},
            {"raw_message": "kernel: Memory cgroup out of memory risk pid=1088 rss=94%"},
            {"raw_message": "thermal_zone0: CPU package temperature 89.2C throttle active"},
        ]
    )
    assert len(parsed) == 3
    assert parsed[0].cluster_id == parsed[1].cluster_id
    assert parsed[0].category == "memory_pressure"
    assert parsed[2].category == "thermal_throttle"
    assert summary["elevated_logs"] == 3


def test_investigation_engine_preserves_epistemic_boundaries() -> None:
    class MockMachine:
        id = "ws-test"
        hostname = "ws-test.edu"

    class MockRecord:
        def __init__(self, ts, cpu, mem, disk, io):
            self.timestamp = ts
            self.cpu_pct = cpu
            self.memory_pct = mem
            self.disk_pct = disk
            self.disk_io_mbps = io
            self.load_avg_1m = 3.2
            self.temperature_c = None
            self.service_health_json = {}

    class MockAnom:
        is_anomaly = True
        anomaly_score = 0.88
        confidence = 0.85
        explanation_summary = "Memory spiked above baseline."
        baseline_comparison_json = {"cpu_pct": {"label": "CPU utilization (%)", "direction": "normal"}}

    now = datetime.now(UTC)
    recs = [MockRecord(now - timedelta(minutes=30), 30.0, 50.0, 48.0, 12.0), MockRecord(now, 36.0, 91.0, 49.0, 96.0)]
    bundle = EvidenceInvestigationEngine().investigate(
        machine=MockMachine(),
        telemetry_records=recs,
        anomalies=[MockAnom()],
        logs=[],
        topology_links=[],
        confirmed_cause=None,
    )
    assert len(bundle.observed_symptoms) >= 2
    assert all(h["epistemic_status"] == "possible" for h in bundle.possible_explanations)
    assert "not a confirmed root cause" in bundle.plain_language_summary.lower()
    assert len(bundle.missing_information) >= 1
    assert estimate_proxy_risk_score(recs, [MockAnom()], 1) > 40.0
