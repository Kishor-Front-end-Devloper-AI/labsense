# API Documentation — LabSense

Base URL: `/api` (Interactive OpenAPI available at `/docs` and `/redoc`).
When `LABSENSE_API_TOKEN` is configured, write endpoints require either `Authorization: Bearer <token>` or `X-LabSense-Token: <token>`.

## Endpoints Overview

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Service status, version, DB connectivity check, active data mode |
| `GET` | `/api/dashboard` | Lab health index, telemetry time series, risk spectrum, recent investigations, recommendations |
| `GET` | `/api/machines` | List machines filtered by `data_source`, `status`, `role`, `q` |
| `GET` | `/api/machines/{id}` | Full machine telemetry history, anomalies, incidents, logs, recommendations |
| `PATCH` | `/api/machines/{id}/config` | Toggle host monitoring or save operator notes/watched services |
| `GET` | `/api/incidents` | Filter incidents by `data_source`, `severity`, `status`, `q` |
| `GET` | `/api/incidents/{id}` | Incident + structured investigation ledger, anomalies, logs, recommendations |
| `PATCH` | `/api/incidents/{id}` | Update lifecycle status, resolution notes, or `confirmed_cause` |
| `GET` | `/api/insights` | Repeated anomaly patterns, ML evaluation metrics, NLP log clusters, Data Quality logs |
| `GET` | `/api/topology` | Nodes + `confirmed`/`inferred` relationship edges and non-causation disclaimer |
| `POST` | `/api/simulator/run` | Counterfactual what-if simulation for RAM, workload, disk cleanup, maintenance |
| `GET` | `/api/reports` | List saved report snapshots |
| `POST` | `/api/reports/generate` | Persist a new lab report snapshot |
| `GET` | `/api/reports/{id}/export?format=csv\|pdf\|json` | Download formatted report artifact |
| `GET` | `/api/feedback` | List recorded verification feedback |
| `POST` | `/api/feedback` | Submit maintenance outcome feedback (enters quality gating) |
| `PATCH` | `/api/feedback/{id}/governance` | Curate feedback (`verified_curated` / `low_quality_excluded`) and opt into calibration |
| `GET` / `PATCH` | `/api/settings` | Read or update data source mode, thresholds, privacy opt-ins, theme |
| `POST` | `/api/telemetry/local/snapshot` | Capture opt-in `psutil` sample (403 if local monitoring is disabled) |
| `POST` | `/api/telemetry/ingest` | Ingest validated JSON telemetry batch |
| `GET` | `/api/telemetry/csv-template` | Download sample CSV schema file |
| `POST` | `/api/telemetry/import-csv` | Upload and process `.csv` dataset (<= 5 MB) |
| `POST` | `/api/demo/reset` | Reseed deterministic Demo Lab dataset |
| `GET` | `/api/search?q=...` | Global search across machines and incidents |
