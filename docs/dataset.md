# Dataset notes

## Synthetic demo lab

On an empty database, LabSense creates nine sample machines across three rooms and 72 observations per machine, five minutes apart (648 rows total). The records cover roughly six hours, use `synthetic-demo` as their source, and include routine variation plus deterministic CPU, memory, and latency changes on a few machines. Three example incident records demonstrate open, investigating, and resolved states. The timestamp anchor is the time the database is initialized, so the times remain useful in the UI.

The demo data is generated in `backend/app/database.py`; it does not represent a real institution or real people. Turning off the synthetic environment hides synthetic machines from the application views but keeps their database rows. No telemetry is mixed without a source label.

## Model-training examples

The logistic baseline creates 800 reproducible examples with random seed `24061` in `backend/app/analytics.py`. Each example contains current CPU, memory, disk, and latency values; a simulated six-hour future load; and a binary label indicating whether any documented guide threshold is crossed in that synthetic future window. This training set is generated in memory and its feature scales, weights, label, seed, and source note are stored in `model_versions`.

These generated examples are not the demo telemetry table and are not real operational outcomes. The resulting model is for transparent product exploration only.

## Imported and local observations

CSV rows are validated and tagged `csv-import`. The optional local collector samples aggregate CPU, memory, disk space, network byte counters, disk I/O counters, and uptime and tags them `local-agent`. It does not inspect a person's documents, login, browsing, or processes. Network latency is left unknown by the included collector unless a source supplies a measurement. Operators choose the machine name, destination, and interval.
