# LabSense — Know Your Lab Before It Breaks

**LabSense** is a full-stack computer-lab intelligence and investigation platform designed for educational institutions, training centres, and small IT teams. Rather than acting as a passive CPU/memory chart viewer, LabSense guides operators through an evidence-based diagnostic workflow:

**Observe → Detect → Explain → Investigate → Simulate → Verify → Learn**

Built with the **Royal Mineral — Quiet Intelligence** design system, LabSense strictly distinguishes measured facts (**Observed**), statistical/ML outputs (**Inferred**), candidate root causes (**Possible**), counterfactual interventions (**Simulated**), and operator-verified diagnoses (**User-Confirmed**).

## Key Capabilities
- **Three Safe Telemetry Modes:**
  - **Demo Mode:** Pre-seeded 24-hour synthetic lab dataset (`CS Teaching Lab 201`) with realistic multi-machine failure & contention scenarios.
  - **Local Monitoring Mode (Opt-In):** Privacy-preserving host collection powered by `psutil` (disabled by default; collects aggregate CPU, memory, disk, I/O, network throughput, and uptime only).
  - **CSV Import Mode:** Upload `.csv` telemetry datasets with schema validation, deduplication, imputation, outlier clipping, and automatic ML scoring.
- **Explainable Anomaly Detection:** Time-ordered `StandardScaler + IsolationForest` trained chronologically (preventing data leakage) with counterfactual feature contributions and robust per-machine baseline comparisons.
- **NLP Log Analysis:** Local TF-IDF + template-normalization log parser and clusterer (no paid LLM API required).
- **Investigation & Reasoning Engine:** Generates structured evidence ledgers pairing supporting evidence, contradicting evidence, uncertainty notes, and missing information.
- **What-If Maintenance Simulator:** Evaluates hypothetical RAM upgrades, workload reductions, disk cleanups, and scheduled maintenance using documented equations and the active ML model without modifying real machines.
- **Reports & Responsible Feedback:** Institutional summary generator with CSV, JSON, PDF (`ReportLab`), and printable outputs, plus gated operator feedback curation preventing blind model retraining on unverified entries.

## Quick Local Start

### 1. Backend (FastAPI + SQLite + scikit-learn)
```powershell
cd d:\Projects\labsense\backend
py -3.12 -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```
The API and OpenAPI docs will be available at `http://127.0.0.1:8000/docs`. Demo data seeds automatically on first startup.

### 2. Frontend (React + TypeScript + Vite)
```powershell
cd d:\Projects\labsense\frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

### 3. Docker Compose (Full Stack + PostgreSQL)
```bash
docker compose up --build
```
- Frontend: `http://localhost:3000`
- Backend API: `http://localhost:8000/api/health`

## Documentation Index
- [PROJECT_OVERVIEW.md](PROJECT_OVERVIEW.md) — Vision, audience, and epistemic standards
- [SRS.md](SRS.md) — Functional & non-functional software requirements specification
- [ARCHITECTURE.md](ARCHITECTURE.md) — System architecture & Mermaid diagrams
- [DATABASE_DESIGN.md](DATABASE_DESIGN.md) — Relational schema & SQLite/PostgreSQL portability
- [API_DOCUMENTATION.md](API_DOCUMENTATION.md) — REST endpoints, payloads, and security headers
- [ML_DOCUMENTATION.md](ML_DOCUMENTATION.md) — Isolation Forest, proxy risk, evaluation & NLP logs
- [DATA_PIPELINE.md](DATA_PIPELINE.md) — Validation, cleaning, feature engineering, and CSV/psutil ingestion
- [SECURITY_AND_PRIVACY.md](SECURITY_AND_PRIVACY.md) — Opt-in collection, upload limits, auth, and privacy bounds
- [TESTING.md](TESTING.md) — Test suites, type checks, linting, and verification commands
- [DEPLOYMENT.md](DEPLOYMENT.md) — Docker, Render/Cloud deployment, migrations, and production checklist
- [USER_GUIDE.md](USER_GUIDE.md) — Step-by-step guide for lab administrators
- [LIMITATIONS.md](LIMITATIONS.md) — Known system limits and what LabSense cannot reliably determine
- [PRESENTATION_OUTLINE.md](PRESENTATION_OUTLINE.md) — Academic final-semester defense outline
- [REVERSE_ENGINEERING_STUDY_GUIDE.md](REVERSE_ENGINEERING_STUDY_GUIDE.md) — Bottom-up & top-down code learning path
