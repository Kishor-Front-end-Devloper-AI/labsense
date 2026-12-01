# Software Requirements Specification (SRS) — LabSense

## 1. Functional Requirements
| ID | Module | Requirement |
| --- | --- | --- |
| FR-01 | Landing Page | Public entry at `/` introducing LabSense, 7-stage workflow, live component preview, AI transparency, privacy commitments, and CTAs without fabricated stats. |
| FR-02 | Dashboard | Displays overall health index, machine counts, active incidents, telemetry & risk charts, investigations, and recommended actions for the active data mode. |
| FR-03 | Machines | Searchable/filterable host directory (`/app/machines`) and deep machine view (`/app/machines/:id`) with telemetry history, baseline breakdown, config notes, and monitoring toggle. |
| FR-04 | Incidents & Investigation | Filterable incident list (`/app/incidents`) and evidence workspace (`/app/incidents/:id`) detailing observed symptoms, ML evidence, ranked hypotheses (for/against/missing), and status updates. |
| FR-05 | Insights & ML Eval | Displays repeated anomaly patterns, time-split Isolation Forest evaluation metrics, confusion matrix, NLP log clusters, and Data Quality audit records. |
| FR-06 | Topology | Interactive graph (`/app/topology`) separating confirmed switch/NAS/license edges from inferred temporal anomaly correlations. |
| FR-07 | What-If Simulator | Interactive parameter explorer (`/app/simulator`) projecting RAM, workload, disk cleanup, and maintenance effects without altering real hosts. |
| FR-08 | Reports | Snapshot generator (`/app/reports`) with CSV, JSON, PDF, and print views including data source and generation timestamp. |
| FR-09 | Feedback Governance | Structured outcome capture (`/app/feedback`) with quality curation gating before any calibration eligibility. |
| FR-10 | Data Modes & Settings | Switch cleanly across Demo, Opt-In Local (`psutil`), and CSV Import modes; configure thresholds, privacy opt-ins, and Light/Dark Royal Mineral themes. |

## 2. Non-Functional Requirements
- **Privacy & Security:** Strict opt-in local collection; zero file-content/password/history capture; input sanitization; `.csv`-only bounded uploads; optional API token enforcement in production; no stack trace exposure.
- **Reliability & Portability:** SQLite zero-config default for local dev; PostgreSQL-compatible SQLAlchemy ORM + Alembic migrations for production.
- **Usability & Accessibility:** WCAG-conscious contrast in Warm Porcelain (light) and Black Plum (dark) themes, keyboard focus indicators, reduced-motion support, and progressive disclosure.
- **Zero Paid LLM Dependency:** All ML, NLP log clustering, and explanation generation operate locally with `scikit-learn` and transparent rules.
