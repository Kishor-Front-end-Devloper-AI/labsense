# Academic Final-Semester Project Presentation Outline — LabSense

## Slide 1: Title & Core Thesis
- **Title:** LabSense — Know Your Lab Before It Breaks
- **Subtitle:** Explainable Telemetry Intelligence & Evidence-Based Investigation for Educational Computer Labs
- **Core Loop:** Observe → Detect → Explain → Investigate → Simulate → Verify → Learn

## Slide 2: Problem Statement & Motivation
- Why ordinary CPU/RAM charts fail non-specialist lab staff
- Reactive vs. proactive maintenance in teaching & exam computer labs
- Why black-box AI alerts and correlation-as-causation erode operator trust

## Slide 3: System Architecture & Tech Stack
- React + TypeScript + Vite + Tailwind CSS ("Royal Mineral — Quiet Intelligence" design tokens)
- Python FastAPI + Pydantic v2 + SQLAlchemy 2.0 + Alembic (SQLite / PostgreSQL)
- Telemetry (`psutil` + CSV pipeline) + ML (`scikit-learn` Isolation Forest + TF-IDF NLP) + PDF (`ReportLab`)

## Slide 4: Privacy-First Telemetry & Data Pipeline
- 7-Stage pipeline: Collect → Validate → Clean → Transform → Feature Engineer → Store → Analyze
- Handling missing values, timestamp normalization, duplicate collapsing, outlier clipping, and `DataQualityLog`
- Privacy safeguards: strict opt-in local agent, zero personal file/keystroke/history capture

## Slide 5: Explainable ML & Local NLP Log Analysis
- Chronological 65%/35% split preventing time-series data leakage
- Counterfactual Isolation Forest feature contributions vs. machine baseline median/IQR
- Local TF-IDF cosine-similarity log clustering (zero paid LLM dependency)
- Honest disclosure: synthetic demo eval vs. operational heuristic proxy risk

## Slide 6: Evidence-Based Investigation & Topology Reasoning
- Epistemic taxonomy: **Observed**, **Inferred**, **Possible**, **Simulated**, **User-Confirmed**
- Supporting vs. contradicting evidence + missing information visibility
- Topology graph separating confirmed switch/NAS links from inferred temporal correlations

## Slide 7: What-If Simulator, Reporting & Feedback Governance
- Counterfactual capacity/workload simulation without touching real machines
- Exportable institutional PDF/CSV/JSON briefs
- Gated verification feedback preventing uncurated drift/auto-retraining

## Slide 8: Testing, Verification & Limitations
- Automated backend (`pytest`), ML/pipeline tests, frontend (`vitest`) tests, type checks, linting, and Docker readiness
- Live demo walkthrough & honest limitations summary
