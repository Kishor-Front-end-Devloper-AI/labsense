# System Architecture — LabSense

## Overview
LabSense uses a decoupled client-server architecture:
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS with custom CSS design tokens (`Royal Mineral`), React Router v6, TanStack Query v5, and Recharts.
- **Backend:** Python 3.12 + FastAPI, Pydantic v2 validation, SQLAlchemy 2.0 ORM, Alembic migrations, ReportLab PDF rendering.
- **Intelligence Layer:** `TelemetryPipeline` -> `ExplainableAnomalyDetector` (`scikit-learn` Isolation Forest) -> `nlp_logs` (TF-IDF clustering) -> `EvidenceInvestigationEngine` -> `WhatIfMaintenanceSimulator`.
- **Persistence:** SQLite (`labsense.db`) in local dev; PostgreSQL (`psycopg` v3) in containerized/production deployments.

```mermaid
flowchart LR
    UI["React + Vite Console (Royal Mineral UI)"] -->|"REST /api/* JSON & FormData"| API["FastAPI Router & Security Guard"]
    API --> SVC["LabSense Orchestration Service"]
    SVC --> PIPE["Telemetry Pipeline (Validate, Clean, Engineer)"]
    PIPE --> DB[("SQLAlchemy ORM (SQLite / PostgreSQL)")]
    SVC --> ML["Isolation Forest + Baseline Attribution"]
    SVC --> NLP["Local TF-IDF Log Parser & Clusterer"]
    ML --> INV["Evidence Investigation Engine"]
    NLP --> INV
    DB --> INV
    INV --> DB
    SVC --> SIM["What-If Maintenance Simulator"]
    SVC --> RPT["ReportLab PDF / CSV / JSON Generator"]
```

## Technology Decisions & Rationale
1. **FastAPI + Python 3.12:** Native ecosystem compatibility with `psutil`, `scikit-learn`, `pandas`, `numpy`, and `ReportLab` in one unified backend process without microservice overhead.
2. **SQLAlchemy 2.0 + Alembic:** Portable schema working identically on zero-setup local SQLite and production PostgreSQL.
3. **Rule-Weighted + ML Reasoning Hybrid:** Instead of brittle opaque LLM prompts, combining Isolation Forest counterfactual contributions with deterministic evidence-against checks guarantees repeatable, inspectable, offline-capable explanations.
4. **Custom SVG Topology Graph:** Keeps bundle lean, obeys Royal Mineral color semantics strictly, and allows crisp differentiation of solid confirmed edges vs. dashed inferred correlation edges.
