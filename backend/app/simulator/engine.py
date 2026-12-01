from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np

from app.ml.anomaly_detector import (
    ExplainableAnomalyDetector,
    TrainedAnomalyArtifacts,
    estimate_proxy_risk_score,
)
from app.schemas.domain import SimulatorMetricComparison, SimulatorRequest, SimulatorResponse


@dataclass
class _SimulatedRecordProxy:
    machine_id: str
    timestamp: Any
    cpu_pct: float
    memory_pct: float
    disk_pct: float
    disk_io_mbps: float
    network_kbps: float
    load_avg_1m: float
    cpu_rolling_mean: float
    cpu_rolling_std: float
    memory_delta_15m: float
    disk_io_zscore: float
    temperature_c: float | None


class WhatIfMaintenanceSimulator:
    """
    Documented mathematical what-if simulator for hypothetical maintenance actions.
    Never modifies real machines or claims guaranteed real-world outcomes.
    """

    def simulate(
        self,
        request: SimulatorRequest,
        machine: Any,
        recent_records: list[Any],
        recent_anomalies: list[Any],
        elevated_log_count: int,
        artifacts: TrainedAnomalyArtifacts | None = None,
    ) -> SimulatorResponse:
        if not recent_records:
            raise ValueError(f"No telemetry history available for machine '{machine.id}' to simulate.")

        ordered = sorted(recent_records, key=lambda r: r.timestamp)
        latest = ordered[-1]

        cpu_before = float(latest.cpu_pct)
        mem_before = float(latest.memory_pct)
        disk_before = float(latest.disk_pct)
        io_before = float(latest.disk_io_mbps)
        temp_before = float(latest.temperature_c) if latest.temperature_c is not None else 55.0

        # 1. Additional Memory Effect: proportional working-set dilution + swap I/O relief
        total_ram = max(4.0, float(machine.total_memory_gb or 16.0))
        used_ram_gb = (mem_before / 100.0) * total_ram
        new_total_ram = total_ram + request.additional_memory_gb
        mem_after_upgrade = (used_ram_gb / new_total_ram) * 100.0

        # Workload reduction also trims active application memory footprint (35% elasticity)
        mem_after = mem_after_upgrade * (1.0 - (request.workload_reduction_pct / 100.0) * 0.35)
        if request.scheduled_maintenance:
            # Preventive restart clears fragmented caches/stale student buffers by ~12% relative
            mem_after *= 0.88
        mem_after = round(float(np.clip(mem_after, 8.0, 99.5)), 2)

        # 2. Workload Reduction Effect on CPU, Load Avg, and Thermals
        cpu_factor = 1.0 - (request.workload_reduction_pct / 100.0) * 0.85
        if request.scheduled_maintenance:
            cpu_factor *= 0.90
        cpu_after = round(float(np.clip(cpu_before * cpu_factor, 4.0, 99.0)), 2)

        load_after = round(max(0.1, float(latest.load_avg_1m) * (cpu_after / max(1.0, cpu_before))), 2)

        # 3. Disk Cleanup Effect on Disk Capacity & Swap/Disk I/O
        disk_after = disk_before - request.disk_cleanup_pct
        if request.scheduled_maintenance:
            disk_after -= 3.5
        disk_after = round(float(np.clip(disk_after, 10.0, 99.0)), 2)

        # Swap reduction from extra RAM + disk/workload easing reduces Disk I/O
        swap_relief = 1.0
        if mem_before > 78.0 and mem_after < mem_before:
            swap_relief -= min(0.55, (mem_before - mem_after) * 0.018)
        io_after = io_before * swap_relief * (1.0 - (request.workload_reduction_pct / 100.0) * 0.40)
        if request.disk_cleanup_pct > 0:
            io_after *= 0.86
        io_after = round(float(np.clip(io_after, 1.0, 5000.0)), 2)

        # Thermal response: ambient floor ~34C plus linear load scaling + 4C maintenance fan/dust improvement
        ambient_floor = 34.0
        thermal_delta_ratio = cpu_after / max(5.0, cpu_before)
        temp_after = ambient_floor + max(0.0, temp_before - ambient_floor) * (0.35 + 0.65 * thermal_delta_ratio)
        if request.scheduled_maintenance:
            temp_after -= 4.5
        temp_after = round(float(np.clip(temp_after, 30.0, 105.0)), 1)

        # Compute simulated anomaly score via real trained Isolation Forest if available
        sim_proxy = _SimulatedRecordProxy(
            machine_id=machine.id,
            timestamp=latest.timestamp,
            cpu_pct=cpu_after,
            memory_pct=mem_after,
            disk_pct=disk_after,
            disk_io_mbps=io_after,
            network_kbps=float(latest.network_kbps) * (1.0 - (request.workload_reduction_pct / 100.0) * 0.25),
            load_avg_1m=load_after,
            cpu_rolling_mean=round(cpu_after, 2),
            cpu_rolling_std=round(float(latest.cpu_rolling_std) * (0.25 if request.scheduled_maintenance else 0.45), 2),
            memory_delta_15m=round(min(0.0, float(latest.memory_delta_15m) * 0.15), 2),
            disk_io_zscore=round(float(latest.disk_io_zscore) * (io_after / max(1.0, io_before)), 2),
            temperature_c=temp_after if latest.temperature_c is not None else None,
        )

        detector = ExplainableAnomalyDetector()
        if artifacts is not None:
            before_anom = float(recent_anomalies[-1].anomaly_score) if recent_anomalies else detector.score_record(latest, artifacts).anomaly_score
            after_scored = detector.score_record(sim_proxy, artifacts)
            after_anom = after_scored.anomaly_score
        else:
            before_anom = float(machine.latest_anomaly_score or 0.35)
            pressure_ratio = (0.4 * cpu_after + 0.4 * mem_after + 0.2 * disk_after) / max(
                1.0, (0.4 * cpu_before + 0.4 * mem_before + 0.2 * disk_before)
            )
            after_anom = round(float(np.clip(before_anom * pressure_ratio, 0.05, 0.98)), 4)

        risk_before = float(machine.estimated_risk_score or estimate_proxy_risk_score(ordered, recent_anomalies, elevated_log_count))
        sim_window = ordered[-3:] + [sim_proxy]
        sim_anom_proxy = type("SimAnom", (), {"anomaly_score": after_anom})()
        risk_after = estimate_proxy_risk_score(
            sim_window,
            [sim_anom_proxy],
            max(0, elevated_log_count - (2 if request.scheduled_maintenance else 1)),
        )
        risk_reduction_pct = round(((risk_before - risk_after) / max(1.0, risk_before)) * 100.0, 1)

        comparisons = [
            SimulatorMetricComparison(
                metric="CPU Utilization",
                observed_before=round(cpu_before, 1),
                simulated_after=round(cpu_after, 1),
                delta=round(cpu_after - cpu_before, 1),
                unit="%",
            ),
            SimulatorMetricComparison(
                metric="Memory Utilization",
                observed_before=round(mem_before, 1),
                simulated_after=round(mem_after, 1),
                delta=round(mem_after - mem_before, 1),
                unit="%",
            ),
            SimulatorMetricComparison(
                metric="Disk Capacity Used",
                observed_before=round(disk_before, 1),
                simulated_after=round(disk_after, 1),
                delta=round(disk_after - disk_before, 1),
                unit="%",
            ),
            SimulatorMetricComparison(
                metric="Disk I/O Rate",
                observed_before=round(io_before, 1),
                simulated_after=round(io_after, 1),
                delta=round(io_after - io_before, 1),
                unit="MB/s",
            ),
        ]
        if latest.temperature_c is not None:
            comparisons.append(
                SimulatorMetricComparison(
                    metric="Estimated Core Temp",
                    observed_before=round(temp_before, 1),
                    simulated_after=round(temp_after, 1),
                    delta=round(temp_after - temp_before, 1),
                    unit="°C",
                )
            )

        assumptions = [
            f"Memory scaling assumes constant active resident dataset ({used_ram_gb:.1f} GB) spread across {new_total_ram:.1f} GB total RAM, plus 35% memory elasticity from workload reduction.",
            "CPU reduction applies an 85% effective pass-through factor to account for unavoidable OS kernel overhead.",
            "Swap I/O relief estimates up to 55% I/O drop when simulated RAM moves out of high-pressure (>78%) paging territory.",
            "Simulated anomaly score re-evaluates the counterfactual metric vector through the active Isolation Forest pipeline without changing real machine state.",
        ]
        if request.scheduled_maintenance:
            assumptions.append(
                "Scheduled maintenance assumes stale process buffer reclamation (~12% memory relief), temp cache purge (-3.5% disk), and thermal cooling inspection (-4.5°C offset)."
            )

        return SimulatorResponse(
            machine_id=machine.id,
            hostname=machine.hostname,
            epistemic_status="simulated",
            disclaimer="SIMULATED ESTIMATE ONLY — Does not modify real host systems and does not guarantee equivalent production behaviour.",
            comparisons=comparisons,
            estimated_anomaly_score_before=round(before_anom, 3),
            estimated_anomaly_score_after=round(after_anom, 3),
            estimated_risk_before=round(risk_before, 1),
            estimated_risk_after=round(risk_after, 1),
            estimated_risk_reduction_pct=risk_reduction_pct,
            documented_assumptions=assumptions,
            confidence_note="Simulation fidelity is higher when the primary stressor is measured directly in CPU/Memory/Disk telemetry; unobserved hardware faults cannot be modeled here.",
        )
