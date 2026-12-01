# Known Limitations — LabSense

LabSense enforces strict scientific and engineering honesty about what telemetry alone can and cannot determine:

1. **No Ground-Truth Hardware Failure Labels:** Standard telemetry lacks labeled physical component failures (e.g., failing SSD NAND blocks or degraded thermal paste). Therefore, LabSense's risk metric is an **Estimated Proxy Risk Heuristic** and model evaluation uses operational pressure threshold labels.
2. **Synthetic Demo Evaluation:** Metrics computed in Demo Mode (`is_synthetic_eval=True`) measure separation on synthetic scenarios and must not be cited as real-world institutional accuracy.
3. **Correlation vs. Causation in Topology:** Inferred edges (`correlated_anomaly`) reflect temporal co-occurrence of anomaly windows across hosts and do not prove root-cause propagation.
4. **Privacy Blind Spots:** Because LabSense intentionally omits per-process command lines, user identities, file paths, and packet contents, it cannot identify *which specific application binary or user script* triggered a memory leak without local inspection.
5. **OS Sensor Variability:** Temperature sensors (`psutil.sensors_temperatures()`) are unavailable on many Windows configurations and virtualized Linux guests; LabSense leaves `temperature_c` null rather than fabricating numbers.
6. **Single-Host Local Agent:** Built-in `psutil` polling monitors the host running the backend process; multi-machine production monitoring requires either pushing JSON batches to `/api/telemetry/ingest` from lightweight remote agents or importing CSV exports.
7. **Simulator Assumptions:** Counterfactual projections rely on simplified linear/elasticity equations and cannot capture non-linear hardware lockups, kernel bugs, or failing power supplies.
