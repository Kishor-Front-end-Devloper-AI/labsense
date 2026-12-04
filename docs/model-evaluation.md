# Model evaluation status

## Current status

The logistic regression implementation trains reproducibly on the generated synthetic dataset described in [dataset.md](dataset.md). This delivery does not report precision, recall, F1, false-positive rate, calibration, or a confusion matrix because no real labeled operational dataset or completed held-out evaluation is available. The synthetic training label is derived from a simulated six-hour utilization path and is not an independent real-world outcome.

The application's confidence reflects signal coverage and recent sample count; it is not a statistically calibrated confidence interval. The model can abstain below the workspace's low-confidence cutoff. Feature contributions explain the fitted linear score relative to the documented training means; they do not establish a cause.

## Evaluation needed before operational use

1. Define a lab event and six-hour prediction horizon with domain owners.
2. Gather consented telemetry with verified event timestamps and provenance.
3. Separate train, validation, and test data by time, and consider holding out entire machines or rooms to measure generalization.
4. Compare against a simple threshold baseline and report precision, recall, F1, false-positive rate, confusion matrix, calibration, and uncertainty.
5. Review false alarms, missed events, missing-data patterns, and subgroup performance with lab administrators.
6. Record a reviewed model version and evaluation dataset before any controlled retraining. Existing feedback entries are not training labels until verified.

Do not use the current score to automate shutdowns, remediation, or student access decisions.
