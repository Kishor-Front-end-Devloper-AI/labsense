# Database and API

## Data model

| Table | Purpose | Key fields |
| --- | --- | --- |
| `machines` | Machine identity and inventory metadata | `id`, `name`, `room`, `os`, `source` |
| `telemetry` | Time-series measurements; unique on machine, timestamp, and source | `machine_id`, `observed_at`, CPU, memory, disk, network, uptime, `source` |
| `incidents` | Investigation and resolution status | machine, severity, status, summary, possible cause, timestamps |
| `feedback` | Human-recorded actions and outcomes | action, improved, useful, notes, resolution status |
| `settings` | Persistent workspace preferences | key/value JSON |
| `model_versions` | Training source, target, parameters, and time | name, version, metadata JSON |

All timestamps are ISO 8601. Telemetry source values are `synthetic-demo`, `local-agent`, or `csv-import`. The SQLite file is configured by `LABSENSE_DB` and defaults to `data/labsense.db`.

## REST endpoints

All JSON endpoints are under `/api`; FastAPI OpenAPI documentation is served at `/docs`.

| Method and path | Purpose |
| --- | --- |
| `GET /api/health` | Health and database availability |
| `GET /api/overview` | Lab counts, machine status, trend, activity |
| `GET /api/machines?search=&status=` | Search and filter inventory |
| `GET /api/machines/{id}` | Telemetry, incident history, anomalies, risk, dependencies |
| `GET /api/incidents?search=&status=&severity=` | Filter investigation list |
| `GET /api/incidents/{id}` | Evidence, hypothesis ranking, estimate, next steps |
| `GET /api/insights` | Current anomalies and per-machine risk estimates |
| `GET /api/topology` | Nodes, edges, and relationship limitation note |
| `POST /api/simulations` | Compare explicit hypothetical interventions |
| `GET /api/reports/summary` | Report-ready lab, incident, and feedback data |
| `GET /api/reports/machines.csv` | Download current inventory CSV |
| `GET, POST /api/feedback` | Review and store maintenance outcomes |
| `GET, PATCH /api/settings` | Read and update local workspace settings |
| `POST /api/telemetry/ingest` | Store one validated local-agent snapshot |
| `POST /api/telemetry/import` | Import validated CSV text, max 2 MB |
| `POST /api/logs/analyze` | Normalize and categorize a short log sample locally |

Pydantic request models constrain field types, ranges, lengths, and allowed source/status values. SQLite transactions preserve related machine and observation updates. Errors use standard HTTP status codes and a readable `detail` string.

## CSV import schema

Required columns: `machine_name,timestamp,cpu_percent,memory_percent,disk_percent`.

Optional columns: `room,os,network_rx_bytes,network_tx_bytes,network_latency_ms,uptime_seconds,disk_read_bytes,disk_write_bytes`. Timestamps should include a timezone; naive timestamps are interpreted as UTC. Invalid rows are skipped and listed in the import response. An imported observation keeps the `csv-import` source.
