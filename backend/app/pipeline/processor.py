from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from statistics import median
from typing import Any

import numpy as np

from app.schemas.domain import TelemetryPointIn


@dataclass
class CleanedTelemetryPoint:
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
    service_health: dict[str, str]
    cpu_rolling_mean: float = 0.0
    cpu_rolling_std: float = 0.0
    memory_delta_15m: float = 0.0
    disk_io_zscore: float = 0.0
    combined_pressure_index: float = 0.0
    quality_flags: list[str] = field(default_factory=list)


@dataclass
class PipelineBatchResult:
    cleaned_points: list[CleanedTelemetryPoint]
    records_received: int
    records_valid: int
    missing_values_imputed: int
    duplicates_removed: int
    outliers_clipped: int
    invalid_rows_rejected: int
    notes: str


def normalize_timestamp(raw_ts: str | datetime) -> datetime:
    """Parse timestamps of varying formats and normalize to timezone-aware UTC."""
    if isinstance(raw_ts, datetime):
        dt = raw_ts
    elif isinstance(raw_ts, str):
        text = raw_ts.strip()
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        dt = datetime.fromisoformat(text)
    else:
        raise ValueError(f"Unsupported timestamp format: {raw_ts!r}")

    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _clip_metric(value: float, low: float, high: float) -> tuple[float, bool]:
    if value < low:
        return low, True
    if value > high:
        return high, True
    return value, False


class TelemetryPipeline:
    """
    Implements the LabSense data pipeline:
    Collect -> Validate -> Clean -> Transform -> Feature Engineer -> Ready for Store & ML.
    """

    def process_batch(
        self,
        raw_points: Sequence[TelemetryPointIn | dict[str, Any]],
        data_source: str,
        batch_label: str = "telemetry-batch",
    ) -> PipelineBatchResult:
        received = len(raw_points)
        invalid_rejected = 0
        missing_imputed = 0
        outliers_clipped = 0
        duplicates_removed = 0

        parsed_rows: list[dict[str, Any]] = []
        for item in raw_points:
            try:
                point = item if isinstance(item, TelemetryPointIn) else TelemetryPointIn.model_validate(item)
                ts = normalize_timestamp(point.timestamp)
                machine_id = point.machine_id.strip()
                if not machine_id:
                    invalid_rejected += 1
                    continue
                parsed_rows.append({"point": point, "timestamp": ts, "machine_id": machine_id})
            except Exception:
                invalid_rejected += 1

        # Deduplicate by (machine_id, timestamp rounded to second)
        dedup_map: dict[tuple[str, datetime], dict[str, Any]] = {}
        duplicate_keys: set[tuple[str, datetime]] = set()
        for row in parsed_rows:
            ts_key = row["timestamp"].replace(microsecond=0)
            key = (row["machine_id"], ts_key)
            if key in dedup_map:
                duplicates_removed += 1
                duplicate_keys.add(key)
            dedup_map[key] = row

        # Group by machine for per-machine imputation and time-series feature engineering
        by_machine: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for key, row in dedup_map.items():
            row["had_duplicate"] = key in duplicate_keys
            by_machine[row["machine_id"]].append(row)

        cleaned_points: list[CleanedTelemetryPoint] = []

        for machine_id, rows in by_machine.items():
            rows.sort(key=lambda r: r["timestamp"])

            cpu_vals = [r["point"].cpu_pct for r in rows if r["point"].cpu_pct is not None]
            mem_vals = [r["point"].memory_pct for r in rows if r["point"].memory_pct is not None]
            disk_vals = [r["point"].disk_pct for r in rows if r["point"].disk_pct is not None]

            med_cpu = float(median(cpu_vals)) if cpu_vals else 28.0
            med_mem = float(median(mem_vals)) if mem_vals else 48.0
            med_disk = float(median(disk_vals)) if disk_vals else 52.0

            machine_cleaned: list[CleanedTelemetryPoint] = []

            for row in rows:
                pt: TelemetryPointIn = row["point"]
                flags: list[str] = []
                if row["had_duplicate"]:
                    flags.append("duplicate_collapsed")

                # Missing value handling
                if pt.cpu_pct is None:
                    cpu = med_cpu
                    missing_imputed += 1
                    flags.append("imputed_cpu")
                else:
                    cpu = float(pt.cpu_pct)

                if pt.memory_pct is None:
                    mem = med_mem
                    missing_imputed += 1
                    flags.append("imputed_memory")
                else:
                    mem = float(pt.memory_pct)

                if pt.disk_pct is None:
                    disk = med_disk
                    missing_imputed += 1
                    flags.append("imputed_disk")
                else:
                    disk = float(pt.disk_pct)

                disk_io = float(pt.disk_io_mbps) if pt.disk_io_mbps is not None else 0.0
                net_kbps = float(pt.network_kbps) if pt.network_kbps is not None else 0.0
                uptime = float(pt.uptime_hours) if pt.uptime_hours is not None else 0.0
                proc_count = int(pt.process_count) if pt.process_count is not None else 120

                if pt.load_avg_1m is None:
                    load_1m = round((cpu / 100.0) * 4.0, 2)
                    missing_imputed += 1
                    flags.append("estimated_load_avg")
                else:
                    load_1m = float(pt.load_avg_1m)

                # Outlier clipping for impossible readings
                cpu, c1 = _clip_metric(cpu, 0.0, 100.0)
                mem, c2 = _clip_metric(mem, 0.0, 100.0)
                disk, c3 = _clip_metric(disk, 0.0, 100.0)
                disk_io, c4 = _clip_metric(disk_io, 0.0, 5000.0)
                net_kbps, c5 = _clip_metric(net_kbps, 0.0, 2_000_000.0)
                temp = pt.temperature_c
                c6 = False
                if temp is not None:
                    temp, c6 = _clip_metric(float(temp), 10.0, 115.0)

                clipped_here = sum([c1, c2, c3, c4, c5, c6])
                if clipped_here:
                    outliers_clipped += clipped_here
                    flags.append("outlier_clipped")

                machine_cleaned.append(
                    CleanedTelemetryPoint(
                        machine_id=machine_id,
                        timestamp=row["timestamp"],
                        data_source=data_source,
                        cpu_pct=round(cpu, 2),
                        memory_pct=round(mem, 2),
                        disk_pct=round(disk, 2),
                        disk_io_mbps=round(disk_io, 2),
                        network_kbps=round(net_kbps, 2),
                        uptime_hours=round(uptime, 2),
                        load_avg_1m=round(load_1m, 2),
                        temperature_c=round(temp, 2) if temp is not None else None,
                        process_count=proc_count,
                        service_health=dict(pt.service_health or {}),
                        quality_flags=flags,
                    )
                )

            # Time-series feature engineering per machine
            io_values = np.array([p.disk_io_mbps for p in machine_cleaned], dtype=float)
            io_mean = float(np.mean(io_values)) if len(io_values) else 0.0
            io_std = float(np.std(io_values)) if len(io_values) else 1.0
            io_std = max(io_std, 1.0)

            for idx, cleaned_pt in enumerate(machine_cleaned):
                window = machine_cleaned[max(0, idx - 3) : idx + 1]
                cpu_window = np.array([w.cpu_pct for w in window], dtype=float)
                cleaned_pt.cpu_rolling_mean = round(float(np.mean(cpu_window)), 2)
                cleaned_pt.cpu_rolling_std = round(float(np.std(cpu_window)), 2)

                prev_idx = max(0, idx - 1)
                cleaned_pt.memory_delta_15m = round(
                    cleaned_pt.memory_pct - machine_cleaned[prev_idx].memory_pct, 2
                )
                cleaned_pt.disk_io_zscore = round((cleaned_pt.disk_io_mbps - io_mean) / io_std, 2)
                cleaned_pt.combined_pressure_index = round(
                    min(
                        100.0,
                        0.40 * cleaned_pt.cpu_pct
                        + 0.35 * cleaned_pt.memory_pct
                        + 0.15 * cleaned_pt.disk_pct
                        + 0.10 * min(cleaned_pt.disk_io_mbps / 2.5, 100.0),
                    ),
                    2,
                )

            cleaned_points.extend(machine_cleaned)

        cleaned_points.sort(key=lambda p: (p.timestamp, p.machine_id))
        notes = (
            f"Batch '{batch_label}' processed {received} rows: "
            f"{len(cleaned_points)} valid, {missing_imputed} imputed, "
            f"{duplicates_removed} duplicates collapsed, {outliers_clipped} outliers clipped, "
            f"{invalid_rejected} rejected."
        )

        return PipelineBatchResult(
            cleaned_points=cleaned_points,
            records_received=received,
            records_valid=len(cleaned_points),
            missing_values_imputed=missing_imputed,
            duplicates_removed=duplicates_removed,
            outliers_clipped=outliers_clipped,
            invalid_rows_rejected=invalid_rejected,
            notes=notes,
        )
