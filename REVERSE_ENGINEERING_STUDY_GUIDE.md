# Reverse Engineering Study Guide — Learning LabSense End-to-End

To master how **LabSense** works, explore it from the visible UI down through the API, database, pipeline, ML engine, investigation logic, and deployment layers in this exact order:

## Phase 1: Start from the UI & Routing (Top Layer)
1. Open [`frontend/src/App.tsx`](frontend/src/App.tsx) to see how `/` maps to `LandingPage` and `/app/*` wraps all 11 console routes inside `AppShell`.
2. Inspect [`frontend/src/styles/tokens.css`](frontend/src/styles/tokens.css) to see how Light (`Warm Porcelain`) and Dark (`Black Plum`) themes swap CSS custom properties cleanly without touching component logic.
3. Read [`frontend/src/lib/api.ts`](frontend/src/lib/api.ts) and [`frontend/src/types/labsense.ts`](frontend/src/types/labsense.ts) — notice how every frontend screen maps 1:1 to typed FastAPI responses.
4. Trace [`frontend/src/pages/app/IncidentDetailPage.tsx`](frontend/src/pages/app/IncidentDetailPage.tsx) and [`frontend/src/components/ui/EpistemicBadge.tsx`](frontend/src/components/ui/EpistemicBadge.tsx) to see how uncertainty (`Observed`, `Inferred`, `Possible`, `User-Confirmed`) is rendered cleanly.

## Phase 2: Trace the API Boundary
5. Open [`backend/app/main.py`](backend/app/main.py) to understand FastAPI lifespan startup (`Base.metadata.create_all`, `ensure_demo_seeded`, `LocalCollectorBackgroundRunner`), CORS setup, and safe global error masking.
6. Read [`backend/app/api/routes.py`](backend/app/api/routes.py) alongside [`backend/app/schemas/domain.py`](backend/app/schemas/domain.py). Notice how Pydantic validates every input before touching services or SQLAlchemy.
7. Check [`backend/app/core/security.py`](backend/app/core/security.py) for upload validation, text sanitization, and constant-time token checks.

## Phase 3: Understand Persistence & Relationships
8. Open [`backend/app/models/entities.py`](backend/app/models/entities.py) and follow the foreign keys: `Lab -> Machine -> TelemetryRecord -> AnomalyDetection`, and `Incident -> Investigation -> Recommendation -> FeedbackRecord`.
9. Check [`backend/alembic/env.py`](backend/alembic/env.py) and [`backend/app/core/database.py`](backend/app/core/database.py) to see how one ORM layer supports both SQLite WAL mode and PostgreSQL pooling.

## Phase 4: Follow the Telemetry & Data Pipeline
10. Read [`backend/app/pipeline/processor.py`](backend/app/pipeline/processor.py) line-by-line to trace validation, UTC timestamp normalization, duplicate collapsing, median imputation, outlier winsorizing, and rolling feature engineering.
11. Compare [`backend/app/pipeline/local_collector.py`](backend/app/pipeline/local_collector.py) (`psutil` opt-in safe collection), [`backend/app/pipeline/csv_importer.py`](backend/app/pipeline/csv_importer.py), and [`backend/app/pipeline/demo_seed.py`](backend/app/pipeline/demo_seed.py).

## Phase 5: Inspect the Intelligence Engines
12. Study [`backend/app/ml/anomaly_detector.py`](backend/app/ml/anomaly_detector.py):
    - Locate the chronological 65%/35% split in `train_and_evaluate()`.
    - Trace how counterfactual feature attribution resets one feature at a time to the machine's baseline median inside `score_record()`.
13. Study [`backend/app/ml/nlp_logs.py`](backend/app/ml/nlp_logs.py) to see regex template normalization and `TfidfVectorizer` clustering.
14. Study [`backend/app/reasoning/investigator.py`](backend/app/reasoning/investigator.py) to trace how symptoms, anomalies, logs, and topology edges are synthesized into competing hypotheses with evidence *for*, *against*, and *missing*.
15. Read [`backend/app/simulator/engine.py`](backend/app/simulator/engine.py) and [`backend/app/reports/generator.py`](backend/app/reports/generator.py) to see counterfactual simulation and ReportLab PDF generation.

## Phase 6: Trace Tests & Deployment
16. Run [`backend/tests/`](backend/tests/) and [`frontend/src/__tests__/labsense.test.tsx`](frontend/src/__tests__/labsense.test.tsx) to verify how each layer is tested in isolation and integration.
17. Review [`docker-compose.yml`](docker-compose.yml), [`deploy/`](deploy/), and [`.github/workflows/ci.yml`](.github/workflows/ci.yml) to see how the app ships to production.
