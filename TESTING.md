# Testing & Quality Assurance — LabSense

## Automated Test Suites

### Backend (`pytest`)
Located in `backend/tests/`:
- `test_pipeline_ml_reasoning.py`:
  - Data validation, deduplication, imputation, outlier clipping, and feature engineering
  - Time-aware Isolation Forest training/scoring & counterfactual attributions
  - Local NLP log template normalization & TF-IDF clustering
  - Epistemic boundaries in `EvidenceInvestigationEngine`
- `test_api_integration.py`:
  - `/api/health`, `/api/dashboard`, `/api/machines`, `/api/incidents/{id}` lifecycle & `user_confirmed` promotion
  - Simulator reduction checks, Insights model metrics, Confirmed vs Inferred Topology edges
  - Report generation + CSV & PDF binary export checks
  - Responsible feedback quality gate (blocking promotion unless `verified_curated`)
  - Opt-in `403` guard on local snapshot + live `psutil` snapshot + malicious upload rejection + valid CSV import end-to-end

### Frontend (`vitest` + React Testing Library)
Located in `frontend/src/__tests__/labsense.test.tsx`:
- EpistemicBadge semantic states
- Landing Page hero, CTAs, and workflow sections
- AppShell navigation, dashboard rendering, and Royal Mineral Light/Dark theme switching
- Feedback form validation rules

## Verification Commands
```powershell
# Backend tests, lint, typecheck
cd d:\Projects\labsense\backend
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m ruff check app tests
.\.venv\Scripts\python.exe -m mypy app

# Frontend tests, typecheck, lint, production build
cd d:\Projects\labsense\frontend
npm run typecheck
npm run lint
npm test
npm run build
```
