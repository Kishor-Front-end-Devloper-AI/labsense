# Data Pipeline Documentation — LabSense

## Pipeline Stages
`Collect -> Validate -> Clean -> Transform -> Feature Engineer -> Store -> Analyze`

```mermaid
flowchart LR
    A["Collect (Demo / Opt-In psutil / CSV Upload)"] --> B["Validate Schema & UTC Timestamps"]
    B --> C["Deduplicate (machine_id, timestamp)"]
    C --> D["Impute Missing Numerics (Per-Machine Median)"]
    D --> E["Clip Out-of-Range Outliers"]
    E --> F["Engineer Rolling & Z-Score Features"]
    F --> G["Persist Telemetry + DataQualityLog"]
    G --> H["Score Isolation Forest & Run Investigation"]
```

## Cleaning & Feature Rules (`backend/app/pipeline/processor.py`)
1. **Timestamp Normalization:** Converts ISO8601 (`Z` or offset) or naive timestamps to timezone-aware UTC.
2. **Duplicate Collapsing:** Deduplicates identical `(machine_id, timestamp_to_second)` pairs and logs `duplicates_removed`.
3. **Missing Values:** Imputes missing `cpu_pct`, `memory_pct`, or `disk_pct` via per-machine median (leaving `temperature_c` `None` when OS sensors do not expose thermals).
4. **Outlier Clipping:** Clamps percentages to `[0, 100]`, disk I/O to `[0, 5000] MB/s`, and network throughput to `[0, 2,000,000] kbps`.
5. **Engineered Features:** `cpu_rolling_mean` (4-point window), `cpu_rolling_std`, `memory_delta_15m`, `disk_io_zscore`, and `combined_pressure_index`.
6. **Auditability:** Every ingestion batch persists a `DataQualityLog` record viewable on `/app/insights`.
