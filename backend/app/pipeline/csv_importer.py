from __future__ import annotations

import csv
import io
from typing import Any

from fastapi import HTTPException, status

from app.core.security import sanitize_text
from app.pipeline.processor import PipelineBatchResult, TelemetryPipeline

REQUIRED_CSV_COLUMNS = {"machine_id", "timestamp", "cpu_pct", "memory_pct", "disk_pct"}


def _to_float(val: str | None) -> float | None:
    if val is None:
        return None
    stripped = val.strip()
    if stripped == "" or stripped.lower() in {"na", "nan", "null", "none"}:
        return None
    return float(stripped)


def _to_int(val: str | None, default: int = 120) -> int:
    if val is None or not val.strip():
        return default
    return int(float(val.strip()))


def parse_telemetry_csv(csv_bytes: bytes, batch_label: str = "csv-upload") -> tuple[PipelineBatchResult, dict[str, dict[str, Any]]]:
    """
    Validate and parse an uploaded CSV telemetry file into normalized PipelineBatchResult
    plus extracted machine metadata descriptors.
    """
    try:
        decoded = csv_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="CSV file must be UTF-8 encoded text.",
        ) from exc

    reader = csv.DictReader(io.StringIO(decoded))
    if not reader.fieldnames:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="CSV file does not contain a valid header row.",
        )

    normalized_headers = {h.strip().lower() for h in reader.fieldnames if h}
    missing_headers = sorted(REQUIRED_CSV_COLUMNS - normalized_headers)
    if missing_headers:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"CSV is missing required columns: {', '.join(missing_headers)}.",
        )

    raw_rows: list[dict[str, Any]] = []
    machine_meta: dict[str, dict[str, Any]] = {}
    max_rows = 25000

    for idx, raw_row in enumerate(reader):
        if idx >= max_rows:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"CSV exceeds safety limit of {max_rows} telemetry rows per upload.",
            )
        row = {k.strip().lower(): v for k, v in raw_row.items() if k}
        machine_id = sanitize_text(row.get("machine_id"), max_length=64)
        timestamp = (row.get("timestamp") or "").strip()

        try:
            payload = {
                "machine_id": machine_id,
                "timestamp": timestamp,
                "cpu_pct": _to_float(row.get("cpu_pct")),
                "memory_pct": _to_float(row.get("memory_pct")),
                "disk_pct": _to_float(row.get("disk_pct")),
                "disk_io_mbps": _to_float(row.get("disk_io_mbps")) or 0.0,
                "network_kbps": _to_float(row.get("network_kbps")) or 0.0,
                "uptime_hours": _to_float(row.get("uptime_hours")) or 24.0,
                "load_avg_1m": _to_float(row.get("load_avg_1m")),
                "temperature_c": _to_float(row.get("temperature_c")),
                "process_count": _to_int(row.get("process_count"), 120),
            }
            raw_rows.append(payload)
            if machine_id and machine_id not in machine_meta:
                machine_meta[machine_id] = {
                    "hostname": sanitize_text(row.get("hostname") or machine_id, 128),
                    "os_name": sanitize_text(row.get("os_name") or "Imported Workstation", 128),
                    "role": sanitize_text(row.get("role") or "student_workstation", 64),
                }
        except ValueError:
            # Pass raw invalid shape so pipeline counts invalid_rows_rejected transparently
            raw_rows.append({"machine_id": "", "timestamp": ""})

    if not raw_rows:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="CSV file contains headers but no telemetry rows.",
        )

    pipeline = TelemetryPipeline()
    result = pipeline.process_batch(raw_rows, data_source="csv", batch_label=batch_label)
    if result.records_valid == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No valid telemetry rows found in uploaded CSV. Check timestamp ISO format and numeric fields.",
        )
    return result, machine_meta


def get_sample_csv_template() -> str:
    """Return a ready-to-import CSV template matching LabSense's schema."""
    return (
        "machine_id,hostname,timestamp,cpu_pct,memory_pct,disk_pct,disk_io_mbps,network_kbps,uptime_hours,load_avg_1m,temperature_c,process_count\n"
        "csv-node-01,lab-csv-01.edu,2026-12-01T08:00:00Z,24.5,42.0,51.2,12.4,480.0,48.0,1.1,49.0,118\n"
        "csv-node-01,lab-csv-01.edu,2026-12-01T08:30:00Z,28.1,44.5,51.3,14.2,520.0,48.5,1.2,50.5,121\n"
        "csv-node-01,lab-csv-01.edu,2026-12-01T09:00:00Z,88.4,86.2,52.0,165.0,1420.0,49.0,6.4,78.0,210\n"
        "csv-node-01,lab-csv-01.edu,2026-12-01T09:30:00Z,93.2,91.8,53.4,210.5,1680.0,49.5,7.9,84.5,245\n"
        "csv-node-02,lab-csv-02.edu,2026-12-01T08:00:00Z,19.0,38.0,40.1,8.5,310.0,72.0,0.8,44.0,96\n"
        "csv-node-02,lab-csv-02.edu,2026-12-01T08:30:00Z,21.2,39.4,40.1,9.0,335.0,72.5,0.9,45.0,98\n"
        "csv-node-02,lab-csv-02.edu,2026-12-01T09:00:00Z,22.8,40.1,40.2,10.2,350.0,73.0,1.0,46.0,101\n"
        "csv-node-02,lab-csv-02.edu,2026-12-01T09:30:00Z,20.5,39.8,40.2,8.1,320.0,73.5,0.9,45.2,99\n"
    )
