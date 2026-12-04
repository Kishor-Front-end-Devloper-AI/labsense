# Software requirements summary

## Intended users

Computer laboratory administrators who need a plain-language view of machine health, signals, investigations, and maintenance outcomes.

## Functional requirements

1. Show current lab health, machine status, telemetry trends, recent signals, and incidents.
2. Support machine search, status filtering, detail pages, resource history, source provenance, and related components.
3. Explain incident evidence, confidence, hypotheses, missing information, next steps, and the distinction between correlation and causality.
4. Present anomaly flags and risk estimates with model target, time window, major feature contributions, and limitations.
5. Visualize machine-to-service relationships and allow node selection.
6. Compare hypothetical interventions with deterministic estimates, stated assumptions, and no connection to a real host.
7. Save maintenance feedback and use it for review without automatic production retraining.
8. Export machine inventory as CSV and print the report view to PDF through the browser.
9. Allow optional local telemetry collection and validated CSV import with source labels.
10. Persist workspace settings and provide restartable first-run onboarding.

## Quality and safety requirements

- Validate incoming values and identify their source.
- Collect only aggregate operating-system counters when the local agent is run.
- Do not collect files, credentials, browsing history, or personal documents.
- Do not automatically change or remediate monitored hosts.
- Keep demo training and synthetic observations clearly identified.
- Abstain when evidence confidence is too low; disclose that the current baseline lacks real-world validation.
- Support keyboard focus, reduced-motion preferences, mobile navigation, responsive charts, and readable status text.
- Run locally without cloud credentials or an external LLM.

## Explicit exclusions in this release

User accounts and role-based access, remote fleet orchestration, real root-cause proof, production-grade failure prediction, automatic retraining, and hosted cloud account setup. These require deployment infrastructure or validated operational data that is not part of the supplied brief/workspace.
