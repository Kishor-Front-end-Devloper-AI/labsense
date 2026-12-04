# LabSense software requirements specification

## 1. Purpose and scope

LabSense is a local-first monitoring and investigation tool for computer-lab administrators. It turns aggregate machine metrics into readable trends, anomaly flags, evidence-ranked investigation prompts, hypothetical scenario comparisons, and maintenance feedback records. It must not claim that observational data proves a root cause or make changes to monitored machines.

## 2. User roles

- **Lab administrator:** explores the lab overview, machine inventory, incidents, insights, topology, simulator, reports, and settings; records a reviewed maintenance outcome.
- **Collector operator:** starts the optional local collector on a machine they administer and selects its LabSense endpoint and interval.
- **Developer/deployer:** configures a local environment or prepares a container deployment.

This release does not implement accounts or role-based access.

## 3. Functional requirements

1. The public landing page explains the product and links to the interactive demo.
2. The dashboard summarizes machine status, active incidents, time-series metrics, and recent activity.
3. Machine search and status filters lead to machine details, metric history, source tags, incidents, anomaly flags, and model context.
4. Incident filtering and detail views show a summary, timeline context, evidence, model estimate, hypotheses, uncertainty, and practical next steps.
5. Insight views describe the model target and limitations, list anomalies and estimates, and categorize short logs using local patterns.
6. Topology visualizes machine and shared-service relationships and allows a node to be selected.
7. The simulator compares deterministic hypothetical interventions and discloses assumptions; it never contacts a machine.
8. Reports support machine CSV export and browser print-to-PDF.
9. Feedback records the action, improvement, usefulness, notes, and resolution status. It does not auto-retrain a model.
10. Settings persist the demo view, collection interval, anomaly sensitivity, low-confidence cutoff, and intended retention period.
11. Telemetry is accepted from an optional aggregate local agent or validated CSV import and retains its data-source label.
12. First-run onboarding is skippable and can be restarted from settings.

## 4. External interfaces

- Browser UI: React and TypeScript single-page application.
- Service API: FastAPI REST/JSON under `/api`; OpenAPI docs under `/docs`.
- Persistence: local SQLite by default.
- Collector: Python `psutil`, optional, sends JSON only to its configured API.
- Deployment: local development commands and a Docker Compose configuration.

## 5. Non-functional requirements

- Work locally without cloud credentials or a paid AI key.
- Validate values and keep timestamps and source provenance.
- Limit collection to aggregate operating-system health counters.
- Provide responsive layouts, visible keyboard focus, reduced-motion support, and readable error/empty/loading states.
- Document setup, architecture, data schema, API, model methodology, limitations, and deployment.
- Avoid automatic host remediation and automatic model retraining.

## 6. Constraints and acceptance notes

- Synthetic training data must be labeled and cannot support a real-world performance claim.
- A low-confidence model response may abstain.
- Public deployment requires authentication, TLS, access policy, backups, and cloud configuration not supplied here.
- The project can be run with Python and Node without Docker; container deployment requires Docker Engine/Desktop.
- No automated test suite was executed for this delivery; see [testing-report.md](testing-report.md).
