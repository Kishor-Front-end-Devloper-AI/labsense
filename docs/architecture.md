# LabSense architecture

## Shape of the application

LabSense is a local-first web app. The browser renders a React single-page application; FastAPI owns validation and domain operations; SQLite stores machine inventory, telemetry, incidents, settings, feedback, and model metadata. The optional collector sends aggregate metrics to the API selected by its operator. No external model service is part of the core workflow.

```mermaid
flowchart LR
  UI[React and TypeScript UI] -->|REST / JSON| API[FastAPI]
  Agent[Opt-in psutil collector] -->|Configured local endpoint| API
  CSV[User-selected CSV] -->|Validated import| API
  API --> DB[(SQLite)]
  DB --> Pipe[Validation and feature processing]
  Pipe --> Model[Logistic baseline and robust anomaly checks]
  Model --> Explain[Evidence, estimates, and investigation hypotheses]
  Explain --> UI
  UI --> Sim[Deterministic what-if calculator]
  Sim --> UI
  UI -->|Reviewed maintenance outcome| API
```

## Request and data flow

```mermaid
sequenceDiagram
  participant C as Collector or CSV
  participant A as API
  participant D as SQLite
  participant M as Analysis modules
  participant U as UI
  C->>A: Aggregate observation with source and timestamp
  A->>A: Validate ranges, timestamp, and required fields
  A->>D: Upsert machine and deduplicated telemetry row
  U->>A: Request overview, machine, or incident data
  A->>D: Read time window and incident context
  A->>M: Compute anomaly, risk estimate, and evidence
  M-->>A: Values with confidence and limitations
  A-->>U: JSON response
  U->>A: Submit reviewed maintenance outcome
  A->>D: Store feedback; do not auto-retrain
```

## Module boundaries

- `backend/app/main.py` wires FastAPI routes, request models, and response shaping.
- `backend/app/database.py` defines the SQLite schema, seed data, and small connection helpers.
- `backend/app/analytics.py` trains the synthetic baseline, scores observations, detects deviations, and creates evidence summaries.
- `backend/app/simulator.py` computes hypothetical scenarios from explicit assumptions.
- `backend/app/agent.py` collects aggregate host counters only when explicitly started.
- `frontend/src/App.tsx` contains landing, dashboard, investigation, and settings user journeys.
- `frontend/src/styles.css`, `pages.css`, and `settings.css` define the responsive visual system.

SQLite keeps local setup light. Before multi-replica use, move persistence to PostgreSQL and introduce Alembic migrations. The schema uses portable text timestamps, foreign keys, and explicit source tags to make that migration straightforward.
