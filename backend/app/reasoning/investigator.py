from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class InvestigationBundle:
    observed_symptoms: list[dict[str, Any]]
    relevant_evidence: list[dict[str, Any]]
    possible_explanations: list[dict[str, Any]]
    plain_language_summary: str
    uncertainty_notes: str
    missing_information: list[str]
    recommended_next_step: str
    reasoning_trace: dict[str, Any]
    recommendations: list[dict[str, Any]]


class EvidenceInvestigationEngine:
    """
    Evidence-based investigation and reasoning engine connecting:
    Telemetry -> Anomalies -> Parsed Logs -> Topology Relationships -> Candidate Explanations.

    Strictly separates Observed facts, Inferred model outputs, Possible explanations,
    and User-confirmed causes. Never invents evidence or presents correlation as causation.
    """

    def investigate(
        self,
        machine: Any,
        telemetry_records: list[Any],
        anomalies: list[Any],
        logs: list[Any],
        topology_links: list[Any],
        confirmed_cause: str | None = None,
    ) -> InvestigationBundle:
        ordered_tel = sorted(telemetry_records, key=lambda r: r.timestamp)
        latest = ordered_tel[-1] if ordered_tel else None
        recent = ordered_tel[-6:] if ordered_tel else []
        flagged_anomalies = [a for a in anomalies if a.is_anomaly]
        latest_anom = flagged_anomalies[-1] if flagged_anomalies else (anomalies[-1] if anomalies else None)
        elevated_logs = [lg for lg in logs if lg.severity in {"warning", "error", "critical"}]

        # 1. Observed Symptoms (Measured facts ONLY)
        observed_symptoms: list[dict[str, Any]] = []
        if latest:
            observed_symptoms.append(
                {
                    "id": "obs-cpu-mem",
                    "statement": (
                        f"Measured CPU {latest.cpu_pct:.1f}%, Memory {latest.memory_pct:.1f}%, "
                        f"Disk {latest.disk_pct:.1f}% on {machine.hostname}."
                    ),
                    "timestamp": latest.timestamp.isoformat(),
                    "epistemic_status": "observed",
                }
            )
            if len(recent) >= 2:
                mem_delta = latest.memory_pct - recent[0].memory_pct
                cpu_delta = latest.cpu_pct - recent[0].cpu_pct
                if mem_delta >= 8.0:
                    observed_symptoms.append(
                        {
                            "id": "obs-mem-climb",
                            "statement": f"Memory utilization climbed +{mem_delta:.1f} percentage points across recent {len(recent)} intervals.",
                            "timestamp": latest.timestamp.isoformat(),
                            "epistemic_status": "observed",
                        }
                    )
                if cpu_delta >= 20.0 or latest.cpu_pct >= 85.0:
                    observed_symptoms.append(
                        {
                            "id": "obs-cpu-elevated",
                            "statement": f"Sustained CPU load reached {latest.cpu_pct:.1f}% (1m load avg {latest.load_avg_1m:.2f}).",
                            "timestamp": latest.timestamp.isoformat(),
                            "epistemic_status": "observed",
                        }
                    )
            if latest.temperature_c is not None and latest.temperature_c >= 80.0:
                observed_symptoms.append(
                    {
                        "id": "obs-thermal",
                        "statement": f"Host temperature sensor measured {latest.temperature_c:.1f} °C.",
                        "timestamp": latest.timestamp.isoformat(),
                        "epistemic_status": "observed",
                    }
                )
            if latest.disk_io_mbps >= 80.0 or latest.disk_pct >= 85.0:
                observed_symptoms.append(
                    {
                        "id": "obs-disk",
                        "statement": f"Disk activity measured {latest.disk_io_mbps:.1f} MB/s with {latest.disk_pct:.1f}% volume usage.",
                        "timestamp": latest.timestamp.isoformat(),
                        "epistemic_status": "observed",
                    }
                )
            degraded_svcs = [k for k, v in (latest.service_health_json or {}).items() if v != "healthy"]
            if degraded_svcs:
                observed_symptoms.append(
                    {
                        "id": "obs-services",
                        "statement": f"Configured services reporting non-healthy state: {', '.join(degraded_svcs)}.",
                        "timestamp": latest.timestamp.isoformat(),
                        "epistemic_status": "observed",
                    }
                )

        # 2. Relevant Evidence (ML signals, Parsed log clusters, Topology links)
        relevant_evidence: list[dict[str, Any]] = []
        if latest_anom:
            relevant_evidence.append(
                {
                    "source": "Isolation Forest Anomaly Detector",
                    "detail": latest_anom.explanation_summary,
                    "epistemic_status": "inferred",
                    "confidence": latest_anom.confidence,
                }
            )
            # Add contradicting baseline signals if any feature stayed normal
            normal_feats = [
                v["label"]
                for v in (latest_anom.baseline_comparison_json or {}).values()
                if v.get("direction") == "normal"
            ]
            if normal_feats:
                relevant_evidence.append(
                    {
                        "source": "Baseline Comparison Check",
                        "detail": f"Metrics remaining within normal machine baseline: {', '.join(normal_feats[:4])}.",
                        "epistemic_status": "observed",
                        "confidence": 0.9,
                    }
                )

        if elevated_logs:
            cats = sorted({lg.category.replace("_", " ") for lg in elevated_logs})
            relevant_evidence.append(
                {
                    "source": "NLP Log Analysis",
                    "detail": f"{len(elevated_logs)} warning/error log entries grouped into categories: {', '.join(cats)}.",
                    "epistemic_status": "observed",
                    "confidence": 0.92,
                }
            )

        inferred_links = [lk for lk in topology_links if lk.epistemic_status == "inferred"]
        confirmed_links = [lk for lk in topology_links if lk.epistemic_status == "confirmed"]
        if inferred_links:
            relevant_evidence.append(
                {
                    "source": "Topology Correlation Analysis",
                    "detail": (
                        f"Temporal anomaly overlap detected across {len(inferred_links)} inferred link(s). "
                        "Temporal correlation suggests shared stress but does not prove causal fault propagation."
                    ),
                    "epistemic_status": "inferred",
                    "confidence": round(sum(lk.confidence for lk in inferred_links) / len(inferred_links), 2),
                }
            )
        if confirmed_links:
            relevant_evidence.append(
                {
                    "source": "Confirmed Infrastructure Topology",
                    "detail": f"Machine is connected via {len(confirmed_links)} confirmed infrastructure link(s) (switch/shared resource).",
                    "epistemic_status": "observed",
                    "confidence": 1.0,
                }
            )

        # 3. Evaluate Candidate Hypotheses Transparently
        log_categories = {lg.category for lg in elevated_logs}
        mem_now = latest.memory_pct if latest else 0.0
        cpu_now = latest.cpu_pct if latest else 0.0
        disk_now = latest.disk_pct if latest else 0.0
        io_now = latest.disk_io_mbps if latest else 0.0
        temp_now = latest.temperature_c if latest else None
        mem_growth = (
            (latest.memory_pct - recent[0].memory_pct)
            if (latest is not None and len(recent) >= 2)
            else 0.0
        )
        degraded_services = [
            k for k, v in ((latest.service_health_json if latest else {}) or {}).items() if v != "healthy"
        ]

        hypotheses: list[dict[str, Any]] = []

        # Candidate A: Unreleased memory / leak pattern
        if mem_now >= 75.0 or "memory_pressure" in log_categories or mem_growth >= 10.0:
            support = []
            contra = []
            missing = [
                "Per-process resident memory (RSS) table is withheld by LabSense privacy safeguards.",
                "Process exit/container cleanup history is not logged directly.",
            ]
            score = 0.42
            if mem_now >= 82.0:
                support.append(f"Observed memory utilization is elevated at {mem_now:.1f}%.")
                score += 0.18
            if mem_growth >= 10.0:
                support.append(f"Memory climbed +{mem_growth:.1f}% across the observed window without dropping between sessions.")
                score += 0.16
            if "memory_pressure" in log_categories:
                support.append("Parsed logs include memory/swap pressure or OOM warning events.")
                score += 0.14
            if cpu_now < 50.0:
                contra.append(f"CPU remains moderate ({cpu_now:.1f}%), suggesting retained allocations rather than compute thrashing.")
            elif cpu_now >= 85.0:
                contra.append(f"High concurrent CPU ({cpu_now:.1f}%) could mean a legitimate heavy batch workload rather than a pure leak.")
                score -= 0.08
            hypotheses.append(
                {
                    "id": "hyp-memory-leak",
                    "title": "Unreleased memory growth or lingering lab session processes",
                    "category": "memory_pressure",
                    "supporting_evidence": support,
                    "contradicting_evidence": contra or ["No strong contradicting telemetry observed for memory accumulation."],
                    "confidence_score": round(min(0.89, max(0.25, score)), 2),
                    "confidence_label": "high" if score >= 0.72 else "moderate" if score >= 0.5 else "low",
                    "missing_information": missing,
                    "epistemic_status": "user_confirmed" if confirmed_cause and "memory" in confirmed_cause.lower() else "possible",
                }
            )

        # Candidate B: Sustained compute / thermal load
        if cpu_now >= 78.0 or (temp_now is not None and temp_now >= 78.0) or "thermal_throttle" in log_categories:
            support = []
            contra = []
            missing = [
                "Cooling fan RPM and GPU die telemetry are unavailable across standard OS sensors.",
                "Lab timetable schedule (whether a scheduled compute class is running) is unlinked.",
            ]
            score = 0.38
            if latest is not None and cpu_now >= 82.0:
                support.append(f"CPU utilization reached {cpu_now:.1f}% with elevated load average ({latest.load_avg_1m:.2f}).")
                score += 0.18
            if temp_now is not None and temp_now >= 80.0:
                support.append(f"Host temperature sensor reached {temp_now:.1f} °C.")
                score += 0.2
            elif temp_now is None:
                missing.append("Host thermal sensor reading is unavailable in current OS environment.")
            if "thermal_throttle" in log_categories:
                support.append("System logs reference thermal throttling or temperature threshold events.")
                score += 0.15
            if mem_now < 65.0:
                contra.append(f"Memory utilization ({mem_now:.1f}%) remains healthy, isolating pressure to compute/thermals.")
            hypotheses.append(
                {
                    "id": "hyp-compute-thermal",
                    "title": "Sustained compute saturation and thermal throttling risk",
                    "category": "thermal_throttle",
                    "supporting_evidence": support,
                    "contradicting_evidence": contra or ["No contradicting metric directly rules out compute/thermal load."],
                    "confidence_score": round(min(0.88, max(0.25, score)), 2),
                    "confidence_label": "high" if score >= 0.72 else "moderate" if score >= 0.5 else "low",
                    "missing_information": missing,
                    "epistemic_status": "user_confirmed" if confirmed_cause and "thermal" in confirmed_cause.lower() else "possible",
                }
            )

        # Candidate C: Disk / Shared NAS I/O contention
        if disk_now >= 80.0 or io_now >= 75.0 or "disk_io" in log_categories or inferred_links:
            support = []
            contra = []
            missing = [
                "Switch port queue depth and NAS storage controller SMART latency metrics are not ingested.",
            ]
            score = 0.36
            if disk_now >= 82.0:
                support.append(f"Disk space usage is elevated at {disk_now:.1f}%, shrinking OS cache and swap headroom.")
                score += 0.18
            if io_now >= 75.0:
                support.append(f"Disk I/O throughput spiked to {io_now:.1f} MB/s (high I/O wait risk).")
                score += 0.18
            if "disk_io" in log_categories or "network_timeout" in log_categories:
                support.append("Logs show I/O wait, disk latency, or shared storage timeout patterns.")
                score += 0.15
            if inferred_links:
                support.append("Correlated timing with shared storage/subnet neighbor node observed on topology graph.")
                score += 0.08
            if disk_now < 65.0:
                contra.append(f"Disk volume fill ({disk_now:.1f}%) is moderate, pointing toward transient I/O bursts rather than full disk.")
            hypotheses.append(
                {
                    "id": "hyp-disk-io",
                    "title": "Local disk saturation or shared lab storage I/O contention",
                    "category": "disk_io",
                    "supporting_evidence": support or ["Moderate disk/network correlation warrants monitoring."],
                    "contradicting_evidence": contra or ["No direct contradiction recorded for storage contention."],
                    "confidence_score": round(min(0.86, max(0.25, score)), 2),
                    "confidence_label": "high" if score >= 0.72 else "moderate" if score >= 0.5 else "low",
                    "missing_information": missing,
                    "epistemic_status": "user_confirmed" if confirmed_cause and ("disk" in confirmed_cause.lower() or "nas" in confirmed_cause.lower()) else "possible",
                }
            )

        # Candidate D: Configured daemon/service instability or benign class burst (always include alternative hypothesis for honesty!)
        alt_support = []
        alt_contra = []
        if degraded_services or "service_restart" in log_categories or "network_timeout" in log_categories:
            alt_support.append(
                f"Configured service health flags ({', '.join(degraded_services) or 'service restart logs'}) indicate application-level instability."
            )
            alt_title = "Configured lab daemon instability or intermittent network stall"
            alt_score = 0.62
        else:
            alt_support.append("Scheduled academic lab sessions naturally produce temporary multi-metric bursts without hardware defects.")
            if latest_anom and latest_anom.anomaly_score >= 0.75:
                alt_contra.append(
                    f"Anomaly magnitude ({latest_anom.anomaly_score:.2f}) substantially exceeds typical baseline session variance."
                )
            alt_title = "Benign peak educational workload (false-positive / expected class burst)"
            alt_score = 0.34

        hypotheses.append(
            {
                "id": "hyp-service-or-benign",
                "title": alt_title,
                "category": "service_restart",
                "supporting_evidence": alt_support,
                "contradicting_evidence": alt_contra or ["Cannot be ruled out without comparing against lab class timetable."],
                "confidence_score": round(alt_score, 2),
                "confidence_label": "moderate" if alt_score >= 0.5 else "low",
                "missing_information": ["Instructor class timetable and intended job submission logs are external to telemetry."],
                "epistemic_status": "user_confirmed" if confirmed_cause and ("service" in confirmed_cause.lower() or "benign" in confirmed_cause.lower()) else "possible",
            }
        )

        hypotheses.sort(key=lambda h: h["confidence_score"], reverse=True)
        top_hyp = hypotheses[0]

        missing_info = list(
            dict.fromkeys(m for h in hypotheses[:2] for m in h["missing_information"])
        )[:5]

        if confirmed_cause:
            plain_summary = (
                f"Operator verified cause: '{confirmed_cause}'. Earlier telemetry and ML evidence on {machine.hostname} "
                f"highlighted {top_hyp['title'].lower()}."
            )
        else:
            plain_summary = (
                f"LabSense detected unusual behaviour on {machine.hostname} "
                f"(leading candidate explanation: {top_hyp['title']}, confidence {int(top_hyp['confidence_score']*100)}%). "
                "This remains a possible explanation supported by telemetry and log correlations — not a confirmed root cause."
            )

        uncertainty_notes = (
            "Distinction preserved: Telemetry metrics and parsed logs are Observed facts; Isolation Forest scores and "
            "topology overlays are Inferred signals; ranked diagnoses are Possible hypotheses until verified by a technician."
        )

        # Build actionable recommendations mapped to Simulator presets
        recommendations: list[dict[str, Any]] = []
        if mem_now >= 75.0 or top_hyp["category"] == "memory_pressure":
            recommendations.append(
                {
                    "title": f"Reclaim stagnant memory / inspect idle lab sessions on {machine.hostname}",
                    "rationale": f"Memory utilization reached {mem_now:.1f}%. Clearing stale student session processes or increasing RAM headroom reduces swap pressure.",
                    "action_type": "memory_reclaim",
                    "priority": "high" if mem_now >= 85.0 else "medium",
                    "expected_impact": "Simulated reduction of 15–28% memory pressure and lower swap I/O.",
                    "simulator_preset": {
                        "machine_id": machine.id,
                        "additional_memory_gb": 16.0,
                        "workload_reduction_pct": 20.0,
                        "disk_cleanup_pct": 0.0,
                        "scheduled_maintenance": False,
                    },
                }
            )
        if cpu_now >= 78.0 or (temp_now is not None and temp_now >= 78.0):
            recommendations.append(
                {
                    "title": f"Throttle background compute & inspect cooling airflow on {machine.hostname}",
                    "rationale": f"CPU reached {cpu_now:.1f}% (temp: {f'{temp_now:.1f}°C' if temp_now else 'unavailable'}). Deferring background jobs tests thermal recovery.",
                    "action_type": "workload_throttle",
                    "priority": "high" if cpu_now >= 90.0 else "medium",
                    "expected_impact": "Simulated 25–35% reduction in compute saturation and thermal load.",
                    "simulator_preset": {
                        "machine_id": machine.id,
                        "additional_memory_gb": 0.0,
                        "workload_reduction_pct": 35.0,
                        "disk_cleanup_pct": 0.0,
                        "scheduled_maintenance": True,
                    },
                }
            )
        if disk_now >= 78.0 or io_now >= 70.0:
            recommendations.append(
                {
                    "title": f"Clean temporary build caches & stagger NAS syncs for {machine.hostname}",
                    "rationale": f"Disk fill is {disk_now:.1f}% and I/O hit {io_now:.1f} MB/s. Reclaiming cache space prevents filesystem stalls.",
                    "action_type": "disk_cleanup",
                    "priority": "high" if disk_now >= 88.0 else "medium",
                    "expected_impact": "Simulated 15–25% disk capacity relief and reduced I/O queue latency.",
                    "simulator_preset": {
                        "machine_id": machine.id,
                        "additional_memory_gb": 0.0,
                        "workload_reduction_pct": 10.0,
                        "disk_cleanup_pct": 25.0,
                        "scheduled_maintenance": False,
                    },
                }
            )
        if not recommendations:
            recommendations.append(
                {
                    "title": f"Schedule preventive inspection for {machine.hostname}",
                    "rationale": "Anomalous variance was detected relative to baseline; verify logs and run a controlled simulation.",
                    "action_type": "schedule_maintenance",
                    "priority": "low",
                    "expected_impact": "Establishes verified baseline or confirms benign class peak.",
                    "simulator_preset": {
                        "machine_id": machine.id,
                        "additional_memory_gb": 0.0,
                        "workload_reduction_pct": 15.0,
                        "disk_cleanup_pct": 10.0,
                        "scheduled_maintenance": True,
                    },
                }
            )

        next_step = (
            f"Run '{recommendations[0]['title']}' in the What-If Simulator or inspect host diagnostics locally, "
            "then record whether the action resolved the issue in Feedback."
        )

        reasoning_trace = {
            "rules_evaluated": [
                {"rule": "memory_accumulation_check", "triggered": mem_now >= 75.0 or mem_growth >= 10.0},
                {"rule": "compute_thermal_saturation_check", "triggered": cpu_now >= 78.0 or (temp_now is not None and temp_now >= 78.0)},
                {"rule": "disk_and_shared_io_contention_check", "triggered": disk_now >= 80.0 or io_now >= 75.0 or bool(inferred_links)},
                {"rule": "service_and_benign_alternative_check", "triggered": True},
            ],
            "ml_anomaly_present": bool(flagged_anomalies),
            "elevated_log_count": len(elevated_logs),
            "inferred_topology_links": len(inferred_links),
        }

        return InvestigationBundle(
            observed_symptoms=observed_symptoms,
            relevant_evidence=relevant_evidence,
            possible_explanations=hypotheses,
            plain_language_summary=plain_summary,
            uncertainty_notes=uncertainty_notes,
            missing_information=missing_info,
            recommended_next_step=next_step,
            reasoning_trace=reasoning_trace,
            recommendations=recommendations,
        )
