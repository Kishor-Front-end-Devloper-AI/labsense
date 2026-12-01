# Project Overview — LabSense

## Problem Statement
Computer laboratories in colleges, training institutes, and small IT departments often rely on reactive troubleshooting: administrators find out a workstation is thrashing memory, throttling thermally, or stalling on shared storage only after students report crashes during an exam or practical class. Meanwhile, generic infrastructure monitors overwhelm non-specialist staff with raw line charts and unexplained red alerts.

## Solution
**LabSense** transforms system telemetry and logs into calm, structured investigations:
1. **Observe** aggregate host health safely without invasive spying.
2. **Detect** subtle multi-dimensional behavioral shifts via Isolation Forest.
3. **Explain** *which* metrics deviated from each machine's own baseline and by how much.
4. **Investigate** correlated logs and shared infrastructure topology while explicitly surfacing contradicting evidence and missing information.
5. **Simulate** maintenance actions before touching live lab hardware.
6. **Verify** whether recommended actions worked in practice.
7. **Learn** through curated, human-reviewed feedback governance.

## Target Users
- **Lab Administrators & Technicians:** Triage malfunctioning nodes prior to lab classes.
- **Department Faculty & Coordinators:** Review lab readiness reports and plan hardware/RAM upgrades backed by simulated impact comparisons.
- **IT Students & Researchers:** Study transparent anomaly attribution, time-series feature engineering, and evidence reasoning.

## Epistemic Design Principle
Every insight in LabSense carries an explicit epistemic badge:
- **Observed:** Direct numeric measurements and recorded log events.
- **Inferred:** Isolation Forest scores, proxy risk scores, and temporal topology links.
- **Possible:** Candidate root-cause hypotheses paired with evidence for and against.
- **Simulated:** Counterfactual projections calculated under documented assumptions.
- **User-Confirmed:** Diagnoses explicitly verified by a technician.
