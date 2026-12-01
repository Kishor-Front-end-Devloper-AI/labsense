from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass
from typing import Any

import numpy as np

try:
    from sklearn.ensemble import IsolationForest
    from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import StandardScaler

    _HAS_SKLEARN_ML = True
except (ImportError, OSError):
    _HAS_SKLEARN_ML = False

    def _c_factor(n: int) -> float:
        if n > 2:
            return 2.0 * (math.log(n - 1) + 0.5772156649) - (2.0 * (n - 1) / n)
        if n == 2:
            return 1.0
        return 0.0

    @dataclass
    class _ITreeNode:
        feature: int = -1
        threshold: float = 0.0
        size: int = 0
        left: _ITreeNode | None = None
        right: _ITreeNode | None = None

    class _PureStandardScaler:
        def __init__(self) -> None:
            self.mean_: np.ndarray = np.array([])
            self.scale_: np.ndarray = np.array([])

        def fit(self, x: np.ndarray) -> _PureStandardScaler:
            self.mean_ = np.mean(x, axis=0)
            std = np.std(x, axis=0)
            self.scale_ = np.where(std < 1e-9, 1.0, std)
            return self

        def transform(self, x: np.ndarray) -> np.ndarray:
            return np.asarray((x - self.mean_) / self.scale_, dtype=float)

    class _PureIsolationForest:
        """Pure-NumPy Liu-Ting-Zhou (2008) Isolation Forest fallback when sklearn C extensions are blocked."""

        def __init__(self, n_estimators: int = 150, contamination: float = 0.08, random_state: int = 42) -> None:
            self.n_estimators = n_estimators
            self.contamination = contamination
            self.random_state = random_state
            self._trees: list[_ITreeNode] = []
            self._sample_size = 256

        def _build_tree(self, x: np.ndarray, depth: int, max_depth: int, rng: np.random.Generator) -> _ITreeNode:
            n_rows, n_cols = x.shape
            if depth >= max_depth or n_rows <= 1:
                return _ITreeNode(size=n_rows)

            feat_order = rng.permutation(n_cols)
            for feat in feat_order:
                col_vals = x[:, int(feat)]
                cmin = float(np.min(col_vals))
                cmax = float(np.max(col_vals))
                if cmax > cmin + 1e-12:
                    split = float(rng.uniform(cmin, cmax))
                    mask = col_vals < split
                    return _ITreeNode(
                        feature=int(feat),
                        threshold=split,
                        size=n_rows,
                        left=self._build_tree(x[mask], depth + 1, max_depth, rng),
                        right=self._build_tree(x[~mask], depth + 1, max_depth, rng),
                    )
            return _ITreeNode(size=n_rows)

        def _path_len(self, row: np.ndarray, node: _ITreeNode, depth: int) -> float:
            if node.left is None or node.right is None:
                return float(depth) + _c_factor(node.size)
            if float(row[node.feature]) < node.threshold:
                return self._path_len(row, node.left, depth + 1)
            return self._path_len(row, node.right, depth + 1)

        def _raw_scores(self, x: np.ndarray) -> np.ndarray:
            c_norm = max(_c_factor(self._sample_size), 1e-6)
            scores = np.zeros(x.shape[0], dtype=float)
            for i in range(x.shape[0]):
                avg_h = float(np.mean([self._path_len(x[i], tree, 0) for tree in self._trees]))
                anomaly_s = 2.0 ** (-avg_h / c_norm)
                scores[i] = -anomaly_s
            return scores

        def fit(self, x: np.ndarray) -> _PureIsolationForest:
            rng = np.random.default_rng(self.random_state)
            n_rows = x.shape[0]
            self._sample_size = min(256, n_rows)
            max_depth = max(1, math.ceil(math.log2(max(2, self._sample_size))))
            self._trees = []
            for _ in range(self.n_estimators):
                idx = rng.choice(n_rows, size=self._sample_size, replace=False)
                self._trees.append(self._build_tree(x[idx], 0, max_depth, rng))
            train_raw = self._raw_scores(x)
            self.offset_ = float(np.percentile(train_raw, 100.0 * float(np.clip(self.contamination, 0.02, 0.25))))
            return self

        def decision_function(self, x: np.ndarray) -> np.ndarray:
            return self._raw_scores(x) - self.offset_

    class Pipeline:  # type: ignore[no-redef]
        def __init__(self, steps: list[tuple[str, Any]]) -> None:
            self.steps = steps

        def fit(self, x: np.ndarray) -> Pipeline:
            cur = x
            for idx, (_, est) in enumerate(self.steps):
                est.fit(cur)
                if idx < len(self.steps) - 1:
                    cur = est.transform(cur)
            return self

        def decision_function(self, x: np.ndarray) -> np.ndarray:
            cur = x
            for _, est in self.steps[:-1]:
                cur = est.transform(cur)
            return np.asarray(self.steps[-1][1].decision_function(cur), dtype=float)

    StandardScaler = _PureStandardScaler  # type: ignore[misc,assignment]
    IsolationForest = _PureIsolationForest  # type: ignore[misc,assignment]

    def confusion_matrix(y_true: np.ndarray, y_pred: np.ndarray, labels: list[int] | None = None) -> np.ndarray:  # type: ignore[no-redef]
        tn = int(np.sum((y_true == 0) & (y_pred == 0)))
        fp = int(np.sum((y_true == 0) & (y_pred == 1)))
        fn = int(np.sum((y_true == 1) & (y_pred == 0)))
        tp = int(np.sum((y_true == 1) & (y_pred == 1)))
        return np.array([[tn, fp], [fn, tp]], dtype=int)

    def precision_score(y_true: np.ndarray, y_pred: np.ndarray, zero_division: int = 0) -> float:  # type: ignore[no-redef]
        tp = int(np.sum((y_true == 1) & (y_pred == 1)))
        fp = int(np.sum((y_true == 0) & (y_pred == 1)))
        return tp / (tp + fp) if (tp + fp) > 0 else float(zero_division)

    def recall_score(y_true: np.ndarray, y_pred: np.ndarray, zero_division: int = 0) -> float:  # type: ignore[no-redef]
        tp = int(np.sum((y_true == 1) & (y_pred == 1)))
        fn = int(np.sum((y_true == 1) & (y_pred == 0)))
        return tp / (tp + fn) if (tp + fn) > 0 else float(zero_division)

    def f1_score(y_true: np.ndarray, y_pred: np.ndarray, zero_division: int = 0) -> float:  # type: ignore[no-redef]
        p = precision_score(y_true, y_pred, zero_division=0)
        r = recall_score(y_true, y_pred, zero_division=0)
        return (2.0 * p * r / (p + r)) if (p + r) > 0 else float(zero_division)


FEATURE_COLUMNS = [
    "cpu_pct",
    "memory_pct",
    "disk_pct",
    "disk_io_mbps",
    "network_kbps",
    "load_avg_1m",
    "cpu_rolling_mean",
    "cpu_rolling_std",
    "memory_delta_15m",
    "disk_io_zscore",
]

FEATURE_LABELS = {
    "cpu_pct": "CPU utilization (%)",
    "memory_pct": "Memory utilization (%)",
    "disk_pct": "Disk capacity used (%)",
    "disk_io_mbps": "Disk I/O throughput (MB/s)",
    "network_kbps": "Network throughput (kbps)",
    "load_avg_1m": "1-minute load average",
    "cpu_rolling_mean": "Rolling CPU mean (%)",
    "cpu_rolling_std": "CPU volatility (std)",
    "memory_delta_15m": "15m memory growth (%)",
    "disk_io_zscore": "Disk I/O baseline Z-score",
}

MIN_FEATURE_SCALE = {
    "cpu_pct": 6.0,
    "memory_pct": 5.0,
    "disk_pct": 3.0,
    "disk_io_mbps": 12.0,
    "network_kbps": 150.0,
    "load_avg_1m": 0.6,
    "cpu_rolling_mean": 5.0,
    "cpu_rolling_std": 3.0,
    "memory_delta_15m": 1.5,
    "disk_io_zscore": 0.8,
}


@dataclass
class ScoredAnomalyPoint:
    anomaly_score: float
    raw_decision_score: float
    threshold_used: float
    is_anomaly: bool
    severity: str
    confidence: float
    feature_contributions: list[dict[str, Any]]
    baseline_comparison: dict[str, Any]
    explanation_summary: str


@dataclass
class TrainedAnomalyArtifacts:
    pipeline: Pipeline
    decision_threshold: float
    score_min: float
    score_max: float
    contamination: float
    training_samples: int
    test_samples: int
    metrics: dict[str, Any]
    baselines_by_machine: dict[str, dict[str, dict[str, float]]]
    global_baseline: dict[str, dict[str, float]]


def _extract_feature_vector(rec: Any) -> list[float]:
    return [float(getattr(rec, col, 0.0) or 0.0) for col in FEATURE_COLUMNS]


def _compute_baseline_stats(records: list[Any]) -> dict[str, dict[str, float]]:
    stats: dict[str, dict[str, float]] = {}
    for col in FEATURE_COLUMNS:
        vals = np.array([float(getattr(r, col, 0.0) or 0.0) for r in records], dtype=float)
        if len(vals) == 0:
            stats[col] = {"median": 0.0, "iqr": 1.0, "q25": 0.0, "q75": 0.0}
            continue
        q25 = float(np.percentile(vals, 25))
        med = float(np.percentile(vals, 50))
        q75 = float(np.percentile(vals, 75))
        iqr = max(q75 - q25, MIN_FEATURE_SCALE[col])
        stats[col] = {"median": round(med, 3), "iqr": round(iqr, 3), "q25": round(q25, 3), "q75": round(q75, 3)}
    return stats


def _weak_operational_label(rec: Any) -> int:
    """
    Transparent operational reference label used solely to evaluate anomaly detector separation
    when ground-truth hardware failure labels do not exist.
    """
    cpu = float(getattr(rec, "cpu_pct", 0.0) or 0.0)
    mem = float(getattr(rec, "memory_pct", 0.0) or 0.0)
    disk = float(getattr(rec, "disk_pct", 0.0) or 0.0)
    io_z = float(getattr(rec, "disk_io_zscore", 0.0) or 0.0)
    temp = getattr(rec, "temperature_c", None)
    temp_high = temp is not None and float(temp) >= 83.0
    if cpu >= 85.0 or mem >= 85.0 or disk >= 88.0 or io_z >= 2.2 or temp_high:
        return 1
    return 0


def _raw_to_normalized_score(raw_decision: float, _score_min: float, _score_max: float) -> float:
    """
    IsolationForest decision_function returns >= 0 for inliers and < 0 for outliers relative to offset_.
    Map smoothly via logistic curve centered at decision boundary (0.0 -> 0.55), preserving [0.0, 1.0].
    """
    prob_like = 1.0 / (1.0 + math.exp(float(np.clip(raw_decision * 14.0 - 0.2, -20.0, 20.0))))
    return round(float(np.clip(prob_like, 0.0, 1.0)), 4)


class ExplainableAnomalyDetector:
    """
    Time-aware Isolation Forest anomaly detection with counterfactual feature contributions
    and per-machine robust baseline comparisons.
    """

    def train_and_evaluate(
        self,
        records: list[Any],
        contamination: float = 0.08,
    ) -> TrainedAnomalyArtifacts:
        if len(records) < 12:
            raise ValueError("At least 12 telemetry records are required to train Isolation Forest.")

        ordered = sorted(records, key=lambda r: r.timestamp)
        split_idx = max(8, int(len(ordered) * 0.65))
        if split_idx >= len(ordered):
            split_idx = len(ordered) - 4

        train_records = ordered[:split_idx]
        test_records = ordered[split_idx:]

        x_train = np.array([_extract_feature_vector(r) for r in train_records], dtype=float)
        x_test = np.array([_extract_feature_vector(r) for r in test_records], dtype=float)

        # Fit ONLY on chronological training split to prevent time-series data leakage
        pipeline = Pipeline(
            [
                ("scaler", StandardScaler()),
                (
                    "iforest",
                    IsolationForest(
                        n_estimators=150,
                        contamination=float(np.clip(contamination, 0.02, 0.25)),
                        random_state=42,
                    ),
                ),
            ]
        )
        pipeline.fit(x_train)

        train_raw = pipeline.decision_function(x_train)
        score_min = float(np.min(train_raw)) - 0.08
        score_max = float(np.max(train_raw)) + 0.05

        train_norm = np.array([_raw_to_normalized_score(float(s), score_min, score_max) for s in train_raw])
        threshold = round(float(np.quantile(train_norm, 1.0 - float(np.clip(contamination, 0.02, 0.25)))), 4)
        threshold = max(0.55, min(threshold, 0.82))

        # Evaluate strictly on chronological hold-out slice
        test_raw = pipeline.decision_function(x_test)
        test_norm = np.array([_raw_to_normalized_score(float(s), score_min, score_max) for s in test_raw])
        y_pred = np.array(
            [
                1
                if (
                    float(test_norm[i]) >= threshold
                    and (
                        float(test_records[i].cpu_pct) >= 65.0
                        or float(test_records[i].memory_pct) >= 72.0
                        or float(test_records[i].disk_pct) >= 82.0
                        or float(test_records[i].disk_io_mbps) >= 60.0
                    )
                )
                else 0
                for i in range(len(test_records))
            ],
            dtype=int,
        )
        y_ref = np.array([_weak_operational_label(r) for r in test_records], dtype=int)

        precision = round(float(precision_score(y_ref, y_pred, zero_division=0)), 4)
        recall = round(float(recall_score(y_ref, y_pred, zero_division=0)), 4)
        f1 = round(float(f1_score(y_ref, y_pred, zero_division=0)), 4)
        cm = confusion_matrix(y_ref, y_pred, labels=[0, 1])
        tn, fp, fn, tp = int(cm[0, 0]), int(cm[0, 1]), int(cm[1, 0]), int(cm[1, 1])
        fpr = round(fp / max(1, fp + tn), 4)

        # Performance over chronological test slices (3 buckets)
        bucket_size = max(1, len(test_records) // 3)
        over_time: list[dict[str, Any]] = []
        for b_idx in range(0, len(test_records), bucket_size):
            end_idx = min(len(test_records), b_idx + bucket_size)
            yt = y_ref[b_idx:end_idx]
            yp = y_pred[b_idx:end_idx]
            if len(yt) == 0:
                continue
            over_time.append(
                {
                    "window_label": f"Window {len(over_time) + 1}",
                    "samples": int(len(yt)),
                    "f1_score": round(float(f1_score(yt, yp, zero_division=0)), 3),
                    "precision": round(float(precision_score(yt, yp, zero_division=0)), 3),
                    "recall": round(float(recall_score(yt, yp, zero_division=0)), 3),
                }
            )

        # Compute baselines using training slice only (leakage-free)
        by_machine_train: dict[str, list[Any]] = defaultdict(list)
        for rec in train_records:
            by_machine_train[rec.machine_id].append(rec)

        global_baseline = _compute_baseline_stats(train_records)
        baselines_by_machine: dict[str, dict[str, dict[str, float]]] = {}
        for mid, m_records in by_machine_train.items():
            if len(m_records) >= 5:
                baselines_by_machine[mid] = _compute_baseline_stats(m_records)
            else:
                baselines_by_machine[mid] = global_baseline

        metrics = {
            "precision": precision,
            "recall": recall,
            "f1_score": f1,
            "false_positive_rate": fpr,
            "confusion_matrix": {"tn": tn, "fp": fp, "fn": fn, "tp": tp},
            "time_split_summary": (
                f"Chronological 65%/35% split ({len(train_records)} training / {len(test_records)} hold-out records). "
                "Evaluation uses operational pressure reference labels (not verified hardware failure ground truth)."
            ),
            "performance_over_time": over_time,
        }

        return TrainedAnomalyArtifacts(
            pipeline=pipeline,
            decision_threshold=threshold,
            score_min=score_min,
            score_max=score_max,
            contamination=contamination,
            training_samples=len(train_records),
            test_samples=len(test_records),
            metrics=metrics,
            baselines_by_machine=baselines_by_machine,
            global_baseline=global_baseline,
        )

    def score_record(
        self,
        rec: Any,
        artifacts: TrainedAnomalyArtifacts,
    ) -> ScoredAnomalyPoint:
        machine_id = rec.machine_id
        baseline = artifacts.baselines_by_machine.get(machine_id, artifacts.global_baseline)
        vec = np.array([_extract_feature_vector(rec)], dtype=float)
        raw_if = float(artifacts.pipeline.decision_function(vec)[0])

        # Guard against small-sample Isolation Forest boundary blind spots when points fall >3.5 IQR-Z outside baseline
        max_z = 0.0
        for idx, col in enumerate(FEATURE_COLUMNS):
            obs_val = float(vec[0, idx])
            med = baseline[col]["median"]
            iqr = baseline[col]["iqr"]
            rz = abs(obs_val - med) / max(iqr * 0.7413, MIN_FEATURE_SCALE[col])
            if rz > max_z:
                max_z = rz
        oob_penalty = max(0.0, min(max_z - 3.5, 10.0)) * 0.025
        raw_score = raw_if - oob_penalty

        norm_score = _raw_to_normalized_score(raw_score, artifacts.score_min, artifacts.score_max)
        threshold = artifacts.decision_threshold

        # Counterfactual Isolation Forest attribution:
        # Measure how much the decision_function improves if feature i is reset to baseline median.
        contributions: list[dict[str, Any]] = []
        baseline_comparison: dict[str, Any] = {}
        has_elevated_pressure = (
            float(rec.cpu_pct) >= 65.0
            or float(rec.memory_pct) >= 72.0
            or float(rec.disk_pct) >= 82.0
            or float(rec.disk_io_mbps) >= 60.0
        )

        for idx, col in enumerate(FEATURE_COLUMNS):
            obs_val = float(vec[0, idx])
            med = baseline[col]["median"]
            iqr = baseline[col]["iqr"]
            robust_z = (obs_val - med) / max(iqr * 0.7413, MIN_FEATURE_SCALE[col])

            cf_vec = vec.copy()
            cf_vec[0, idx] = med
            cf_raw = float(artifacts.pipeline.decision_function(cf_vec)[0])
            # Positive raw_delta means resetting feature to baseline made the point MORE normal
            raw_delta = max(0.0, cf_raw - raw_if)
            impact = round(raw_delta + max(0.0, abs(robust_z) - 1.2) * 0.015, 4)

            direction = "normal"
            if robust_z >= 1.0:
                direction = "elevated"
            elif robust_z <= -1.0:
                direction = "suppressed"

            baseline_comparison[col] = {
                "label": FEATURE_LABELS[col],
                "observed": round(obs_val, 2),
                "baseline_median": round(med, 2),
                "baseline_iqr": round(iqr, 2),
                "robust_z": round(float(robust_z), 2),
                "direction": direction,
            }

            contributions.append(
                {
                    "feature": col,
                    "label": FEATURE_LABELS[col],
                    "observed": round(obs_val, 2),
                    "baseline_median": round(med, 2),
                    "robust_z": round(float(robust_z), 2),
                    "impact_score": impact,
                    "direction": direction,
                }
            )

        total_impact = sum(c["impact_score"] for c in contributions) or 1.0
        for c in contributions:
            c["contribution_pct"] = round((c["impact_score"] / total_impact) * 100.0, 1)
        contributions.sort(key=lambda c: c["impact_score"], reverse=True)

        has_elevated_driver = any(c["direction"] == "elevated" and c["robust_z"] >= 1.35 for c in contributions)
        is_anomaly = bool(norm_score >= threshold and (has_elevated_pressure or has_elevated_driver))

        if not is_anomaly:
            severity = "normal"
        elif norm_score >= min(0.95, threshold + 0.18):
            severity = "critical"
        elif norm_score >= min(0.90, threshold + 0.08):
            severity = "warning"
        else:
            severity = "advisory"

        margin = abs(norm_score - threshold)
        confidence = round(float(np.clip(0.52 + margin * 1.45, 0.45, 0.96)), 2)

        top_drivers = [c for c in contributions if c["direction"] != "normal"][:3]
        if not top_drivers:
            top_drivers = contributions[:2]

        if is_anomaly:
            driver_str = ", ".join(
                f"{d['label']} ({d['observed']} vs baseline {d['baseline_median']})"
                for d in top_drivers
            )
            explanation_summary = (
                f"Isolation Forest flagged an inferred {severity} behavioral deviation "
                f"(score {norm_score:.2f} >= threshold {threshold:.2f}). Primary drivers: {driver_str}."
            )
        else:
            explanation_summary = (
                f"Telemetry aligns within machine baseline envelope "
                f"(score {norm_score:.2f} < threshold {threshold:.2f})."
            )

        return ScoredAnomalyPoint(
            anomaly_score=norm_score,
            raw_decision_score=round(raw_score, 4),
            threshold_used=threshold,
            is_anomaly=is_anomaly,
            severity=severity,
            confidence=confidence,
            feature_contributions=contributions[:5],
            baseline_comparison=baseline_comparison,
            explanation_summary=explanation_summary,
        )


def estimate_proxy_risk_score(
    recent_records: list[Any],
    recent_anomalies: list[Any],
    elevated_log_count: int,
) -> float:
    """
    Documented Proxy Risk Heuristic (0..100).
    Does NOT predict physical hardware failure with proven accuracy; estimates operational attention priority.
    """
    if not recent_records:
        return 10.0

    ordered = sorted(recent_records, key=lambda r: r.timestamp)
    latest = ordered[-1]
    window = ordered[-4:]

    # 1. Recent anomaly score component (0..35)
    if recent_anomalies:
        anom_scores = [float(getattr(a, "anomaly_score", 0.0)) for a in recent_anomalies[-4:]]
        anom_component = min(35.0, float(np.mean(anom_scores)) * 42.0)
    else:
        anom_component = 4.0

    # 2. Resource headroom compression (0..35)
    cpu_p = max(0.0, (float(latest.cpu_pct) - 55.0) / 45.0)
    mem_p = max(0.0, (float(latest.memory_pct) - 55.0) / 45.0)
    disk_p = max(0.0, (float(latest.disk_pct) - 65.0) / 35.0)
    headroom_component = min(35.0, (0.40 * cpu_p + 0.40 * mem_p + 0.20 * disk_p) * 42.0)

    # 3. Positive upward growth slope across recent window (0..20)
    mem_slope = max(0.0, float(window[-1].memory_pct) - float(window[0].memory_pct))
    cpu_slope = max(0.0, float(window[-1].cpu_pct) - float(window[0].cpu_pct))
    slope_component = min(20.0, mem_slope * 0.8 + cpu_slope * 0.25)

    # 4. Elevated log density (0..10)
    log_component = min(10.0, elevated_log_count * 1.6)

    score = anom_component + headroom_component + slope_component + log_component
    return round(float(np.clip(score, 2.0, 98.0)), 1)
