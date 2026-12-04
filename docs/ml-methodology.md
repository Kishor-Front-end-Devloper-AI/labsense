# Data and model methodology

## Pipeline

```text
observation -> request validation -> source-aware storage -> time-window selection
  -> missing-field handling -> robust anomaly checks and baseline risk estimate
  -> contribution summary -> UI with confidence and limitation notes
```

The API rejects utilization outside 0–100 and negative counters. Samples are uniquely identified by machine, timestamp, and source, so a repeated upload does not silently duplicate a reading. Timestamps are stored in UTC. The current release retains source provenance and missing fields rather than inventing measurements.

## Risk baseline

The application fits a regularized logistic regression with batch gradient descent in `analytics.py`. It uses four standardized features (CPU, memory, disk, and network latency) and 800 deterministic examples from a fixed seed. The synthetic label is a resource threshold crossing in a documented six-hour window. A logistic output is a model estimate, not a measured failure rate. It is not validated on real laboratory outcomes and should not be used as an automated operational decision.

The response includes the event window, probability, model confidence, top signed feature contributions, and a plain-language limitation. Missing feature values are centered at the training mean; sparse data should lead to abstention rather than a diagnosis. Feedback is stored for review and never triggers automatic retraining.

## Anomaly flags

For a sufficiently populated machine window, each metric is compared with its recent median using median absolute deviation (MAD) scaled by 1.4826. The sensitivity setting controls the absolute robust-deviation score needed to flag a sample. This is a descriptive outlier check, not a fault classifier. It can flag legitimate workload variation.

## Explainability and investigation

Incident evidence is derived from actual stored telemetry, threshold comparisons, and anomaly outputs. The hypothesis ranker uses transparent evidence-count rules and displays missing context. No observational edge or model score proves that one component caused another. Log categorization uses local keyword patterns and is explicitly labeled as a clue.

## Evaluation status and next step

The reproducible synthetic data generator and metadata are persisted, but this release does not claim real-world precision, recall, F1, false-positive rate, or model calibration. To evaluate those metrics, collect consented, operational telemetry with verified time-bounded event labels; separate data by time and machine where appropriate; keep an untouched test set; compare a statistical baseline; and report confidence intervals and data quality. Do not interpret synthetic results as production performance.
