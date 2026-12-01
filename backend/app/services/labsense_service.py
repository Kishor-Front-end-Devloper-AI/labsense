from __future__ import annotations

import asyncio
from collections import defaultdict
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging import logger
from app.core.security import sanitize_text
from app.ml.anomaly_detector import (
    FEATURE_COLUMNS,
    ExplainableAnomalyDetector,
    TrainedAnomalyArtifacts,
    estimate_proxy_risk_score,
)
from app.ml.nlp_logs import parse_log_entries
from app.models import (
    AnomalyDetection,
    DataQualityLog,
    FeedbackRecord,
    Incident,
    Investigation,
    Lab,
    LogEvent,
    Machine,
    ModelVersion,
    Recommendation,
    ReportRecord,
    TelemetryRecord,
    TopologyLink,
    UserSettings,
)
from app.pipeline.demo_seed import (
    build_demo_lab_spec,
    build_demo_machines_spec,
    generate_demo_dataset,
)
from app.pipeline.local_collector import SafeLocalTelemetryCollector
from app.pipeline.processor import TelemetryPipeline
from app.reasoning.investigator import EvidenceInvestigationEngine
from app.reports.generator import build_report_payload
from app.schemas.domain import TelemetryPointIn
from app.simulator.engine import WhatIfMaintenanceSimulator

# Per-data-source in-memory cache of fitted Isolation Forest pipelines
_ARTIFACTS_CACHE: dict[str, TrainedAnomalyArtifacts] = {}


def get_or_create_settings(db: Session) -> UserSettings:
    cfg = get_settings()
    row = db.get(UserSettings, 1)
    if row is None:
        row = UserSettings(
            id=1,
            lab_name="CS Teaching Lab 201",
            active_data_mode=cfg.default_data_mode,
            local_monitoring_enabled=cfg.enable_local_collection,
            local_collection_interval_sec=cfg.local_collection_interval_seconds,
            retention_days=cfg.telemetry_retention_days,
        )
        db.add(row)
        db.commit()
        db.refresh(row)
    return row


def ensure_demo_seeded(db: Session, force_reseed: bool = False) -> None:
    """Idempotently populate the Demo Lab dataset if not yet seeded (or when reset)."""
    existing_lab = db.get(Lab, "lab-cs-201")
    if existing_lab and not force_reseed:
        return

    if force_reseed:
        _clear_data_source(db, "demo")

    lab_spec = build_demo_lab_spec()
    db.add(Lab(**lab_spec))

    for m_spec in build_demo_machines_spec():
        db.add(
            Machine(
                id=m_spec["id"],
                lab_id="lab-cs-201",
                hostname=m_spec["hostname"],
                role=m_spec["role"],
                os_name=m_spec["os_name"],
                cpu_model=m_spec["cpu_model"],
                cpu_cores=m_spec["cpu_cores"],
                total_memory_gb=m_spec["total_memory_gb"],
                total_disk_gb=m_spec["total_disk_gb"],
                ip_address=m_spec["ip_address"],
                switch_port=m_spec["switch_port"],
                data_source="demo",
                configuration_json=m_spec["configuration_json"],
            )
        )
    db.flush()

    raw_telemetry, raw_logs, confirmed_links = generate_demo_dataset()
    for link in confirmed_links:
        db.add(TopologyLink(lab_id="lab-cs-201", **link))
    db.flush()

    ingest_and_analyze_batch(
        db=db,
        raw_points=raw_telemetry,
        data_source="demo",
        batch_label="Demo Lab 24h Telemetry Seed",
        raw_logs=raw_logs,
    )

    # Seed one verified historical feedback example on lic-201-01 so Feedback workflow has a realistic starter
    lic_inc = db.execute(
        select(Incident).where(Incident.data_source == "demo", Incident.primary_machine_id == "lic-201-01")
    ).scalar_one_or_none()
    if lic_inc:
        lic_inc.status = "mitigated"
        lic_inc.resolution_notes = "Restarted flexnet-daemon after afternoon checkout queue stalled; monitoring retry frequency."
        db.add(
            FeedbackRecord(
                incident_id=lic_inc.id,
                explanation_useful="yes",
                action_attempted="yes",
                issue_improved="improved",
                cause_confirmed="inconclusive",
                confirmed_cause_label="",
                maintenance_notes="Daemon restart cleared checkout backlog; switch drop counters still unverified.",
                quality_status="verified_curated",
                used_for_calibration=False,
            )
        )
    db.commit()
    logger.info("Seeded LabSense demo lab dataset.")


def _clear_data_source(db: Session, data_source: str) -> None:
    _ARTIFACTS_CACHE.pop(data_source, None)
    machine_ids = list(db.scalars(select(Machine.id).where(Machine.data_source == data_source)).all())
    if machine_ids:
        db.execute(delete(Recommendation).where(Recommendation.machine_id.in_(machine_ids)))
        db.execute(delete(Incident).where(Incident.data_source == data_source))
        db.execute(delete(AnomalyDetection).where(AnomalyDetection.data_source == data_source))
        db.execute(delete(LogEvent).where(LogEvent.data_source == data_source))
        db.execute(delete(TelemetryRecord).where(TelemetryRecord.data_source == data_source))
        db.execute(delete(Machine).where(Machine.data_source == data_source))
    db.execute(delete(Lab).where(Lab.data_source == data_source))
    db.execute(delete(ModelVersion).where(ModelVersion.data_source_trained == data_source))
    db.execute(delete(DataQualityLog).where(DataQualityLog.data_source == data_source))
    db.flush()


def _health_from_metrics(cpu: float, mem: float, disk: float, is_anom: bool, risk: float, settings: UserSettings) -> str:
    if risk >= 75.0 or cpu >= 93.0 or mem >= 92.0 or disk >= 94.0:
        return "critical"
    if (
        is_anom
        or cpu >= settings.cpu_warning_threshold
        or mem >= settings.memory_warning_threshold
        or disk >= settings.disk_warning_threshold
        or risk >= 52.0
    ):
        return "attention"
    if risk >= 30.0:
        return "watch"
    return "healthy"


def _ensure_artifacts(db: Session, data_source: str, sensitivity: float) -> TrainedAnomalyArtifacts | None:
    if data_source in _ARTIFACTS_CACHE:
        return _ARTIFACTS_CACHE[data_source]

    records = list(
        db.scalars(
            select(TelemetryRecord)
            .where(TelemetryRecord.data_source == data_source)
            .order_by(TelemetryRecord.timestamp.asc())
        ).all()
    )
    if len(records) < 12:
        return None

    detector = ExplainableAnomalyDetector()
    artifacts = detector.train_and_evaluate(records, contamination=sensitivity)
    _ARTIFACTS_CACHE[data_source] = artifacts
    return artifacts


def ingest_and_analyze_batch(
    db: Session,
    raw_points: Sequence[TelemetryPointIn | dict[str, Any]],
    data_source: str,
    batch_label: str,
    raw_logs: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Run full pipeline: Clean -> Store -> Parse Logs -> Train/Score ML -> Investigate Incidents -> Update Topology."""
    settings = get_or_create_settings(db)
    pipeline = TelemetryPipeline()
    batch_result = pipeline.process_batch(raw_points, data_source=data_source, batch_label=batch_label)

    quality_row = DataQualityLog(
        data_source=data_source,
        batch_label=batch_label,
        records_received=batch_result.records_received,
        records_valid=batch_result.records_valid,
        missing_values_imputed=batch_result.missing_values_imputed,
        duplicates_removed=batch_result.duplicates_removed,
        outliers_clipped=batch_result.outliers_clipped,
        invalid_rows_rejected=batch_result.invalid_rows_rejected,
        notes=batch_result.notes,
    )
    db.add(quality_row)

    stored_records: list[TelemetryRecord] = []
    touched_machines: set[str] = set()

    for pt in batch_result.cleaned_points:
        touched_machines.add(pt.machine_id)
        rec = TelemetryRecord(
            machine_id=pt.machine_id,
            timestamp=pt.timestamp,
            data_source=data_source,
            cpu_pct=pt.cpu_pct,
            memory_pct=pt.memory_pct,
            disk_pct=pt.disk_pct,
            disk_io_mbps=pt.disk_io_mbps,
            network_kbps=pt.network_kbps,
            uptime_hours=pt.uptime_hours,
            load_avg_1m=pt.load_avg_1m,
            temperature_c=pt.temperature_c,
            process_count=pt.process_count,
            service_health_json=pt.service_health,
            cpu_rolling_mean=pt.cpu_rolling_mean,
            cpu_rolling_std=pt.cpu_rolling_std,
            memory_delta_15m=pt.memory_delta_15m,
            disk_io_zscore=pt.disk_io_zscore,
            combined_pressure_index=pt.combined_pressure_index,
            quality_flags_json=pt.quality_flags,
            epistemic_status="observed",
        )
        db.add(rec)
        stored_records.append(rec)

    if raw_logs:
        parsed_logs, _log_summary = parse_log_entries(raw_logs)
        for item, parsed in zip(raw_logs, parsed_logs, strict=False):
            db.add(
                LogEvent(
                    machine_id=item["machine_id"],
                    timestamp=item["timestamp"],
                    data_source=data_source,
                    raw_message=parsed.raw_message,
                    normalized_template=parsed.normalized_template,
                    severity=parsed.severity,
                    category=parsed.category,
                    cluster_id=parsed.cluster_id,
                    keywords_json=parsed.keywords,
                )
            )

    db.flush()

    # Train/refresh Isolation Forest on chronological history for this data source
    all_records = list(
        db.scalars(
            select(TelemetryRecord)
            .where(TelemetryRecord.data_source == data_source)
            .order_by(TelemetryRecord.timestamp.asc())
        ).all()
    )

    detector = ExplainableAnomalyDetector()
    artifacts: TrainedAnomalyArtifacts | None = None
    active_model: ModelVersion | None = None

    if len(all_records) >= 12:
        artifacts = detector.train_and_evaluate(all_records, contamination=settings.anomaly_sensitivity)
        _ARTIFACTS_CACHE[data_source] = artifacts

        # Mark previous model versions for this data source inactive
        prev_models = list(
            db.scalars(select(ModelVersion).where(ModelVersion.data_source_trained == data_source)).all()
        )
        for pm in prev_models:
            pm.is_active = False

        active_model = ModelVersion(
            model_name=f"IsolationForest-{data_source}-v1",
            algorithm="StandardScaler + IsolationForest (n_estimators=150, counterfactual attribution)",
            data_source_trained=data_source,
            is_synthetic_eval=(data_source == "demo"),
            features_json=FEATURE_COLUMNS,
            training_samples=artifacts.training_samples,
            test_samples=artifacts.test_samples,
            contamination=artifacts.contamination,
            decision_threshold=artifacts.decision_threshold,
            metrics_json=artifacts.metrics,
            limitations=(
                "Trained without ground-truth hardware failure labels; evaluation metrics reflect operational "
                "pressure threshold separation. Synthetic demo evaluation must not be extrapolated to production hardware accuracy."
                if data_source == "demo"
                else "Unsupervised anomaly scores reflect deviation from observed local/imported machine history; transient benign spikes can trigger advisory flags."
            ),
            is_active=True,
        )
        db.add(active_model)
        db.flush()

    # Score records (score tail window up to latest 16 per touched machine so newly imported & demo points get scored cleanly)
    records_by_machine: dict[str, list[TelemetryRecord]] = defaultdict(list)
    for rec in all_records:
        if rec.machine_id in touched_machines:
            records_by_machine[rec.machine_id].append(rec)

    anomalies_created = 0
    for mid, m_recs in records_by_machine.items():
        machine = db.get(Machine, mid)
        if not machine:
            continue
        score_targets = m_recs[-16:] if len(stored_records) > 12 else stored_records
        score_targets = [r for r in score_targets if r.machine_id == mid]

        machine_anomalies: list[AnomalyDetection] = []
        for rec in score_targets:
            if artifacts is not None:
                scored = detector.score_record(rec, artifacts)
            else:
                # Honest statistical fallback while < 12 samples exist
                high = (
                    rec.cpu_pct >= settings.cpu_warning_threshold
                    or rec.memory_pct >= settings.memory_warning_threshold
                    or rec.disk_pct >= settings.disk_warning_threshold
                )
                score_val = round(min(0.95, rec.combined_pressure_index / 100.0), 4)
                scored_summary = (
                    f"Statistical threshold fallback (<12 historical points for Isolation Forest): "
                    f"CPU {rec.cpu_pct:.1f}%, Mem {rec.memory_pct:.1f}%, Disk {rec.disk_pct:.1f}%."
                )
                anom = AnomalyDetection(
                    machine_id=mid,
                    telemetry_record_id=rec.id,
                    model_version_id=None,
                    detected_at=rec.timestamp,
                    data_source=data_source,
                    anomaly_score=score_val,
                    raw_decision_score=0.0,
                    threshold_used=0.75,
                    is_anomaly=high,
                    severity="warning" if high else "normal",
                    confidence=0.48,
                    feature_contributions_json=[],
                    baseline_comparison_json={},
                    explanation_summary=scored_summary,
                    epistemic_status="inferred",
                )
                db.add(anom)
                machine_anomalies.append(anom)
                if high:
                    anomalies_created += 1
                continue

            anom = AnomalyDetection(
                machine_id=mid,
                telemetry_record_id=rec.id,
                model_version_id=active_model.id if active_model else None,
                detected_at=rec.timestamp,
                data_source=data_source,
                anomaly_score=scored.anomaly_score,
                raw_decision_score=scored.raw_decision_score,
                threshold_used=scored.threshold_used,
                is_anomaly=scored.is_anomaly,
                severity=scored.severity,
                confidence=scored.confidence,
                feature_contributions_json=scored.feature_contributions,
                baseline_comparison_json=scored.baseline_comparison,
                explanation_summary=scored.explanation_summary,
                epistemic_status="inferred",
            )
            db.add(anom)
            machine_anomalies.append(anom)
            if scored.is_anomaly:
                anomalies_created += 1

        db.flush()

        # Update machine summary & estimated proxy risk
        latest_rec = m_recs[-1]
        machine_logs = list(
            db.scalars(
                select(LogEvent).where(LogEvent.machine_id == mid, LogEvent.data_source == data_source)
            ).all()
        )
        elevated_logs = [lg for lg in machine_logs if lg.severity in {"warning", "error", "critical"}]
        risk = estimate_proxy_risk_score(m_recs, machine_anomalies, len(elevated_logs))
        latest_anom = machine_anomalies[-1] if machine_anomalies else None
        is_flagged = any(a.is_anomaly for a in machine_anomalies[-3:])

        machine.last_seen_at = latest_rec.timestamp
        machine.latest_cpu_pct = latest_rec.cpu_pct
        machine.latest_memory_pct = latest_rec.memory_pct
        machine.latest_disk_pct = latest_rec.disk_pct
        machine.latest_anomaly_score = latest_anom.anomaly_score if latest_anom else 0.0
        machine.estimated_risk_score = risk
        machine.health_status = _health_from_metrics(
            latest_rec.cpu_pct,
            latest_rec.memory_pct,
            latest_rec.disk_pct,
            is_flagged,
            risk,
            settings,
        )

    db.flush()

    # Discover temporal inferred topology links between co-anomalous machines in same lab
    _refresh_inferred_topology_links(db, data_source)

    # Generate/refresh Incidents and structured Evidence-Based Investigations for attention/critical machines
    incidents_opened = _reconcile_incidents_and_investigations(db, data_source, touched_machines)

    db.commit()
    return {
        "quality_log_id": quality_row.id,
        "records_valid": batch_result.records_valid,
        "anomalies_flagged": anomalies_created,
        "incidents_opened_or_updated": incidents_opened,
        "notes": batch_result.notes,
    }


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _refresh_inferred_topology_links(db: Session, data_source: str) -> None:
    labs = list(db.scalars(select(Lab).where(Lab.data_source == data_source)).all())
    for lab in labs:
        db.execute(
            delete(TopologyLink).where(
                TopologyLink.lab_id == lab.id,
                TopologyLink.epistemic_status == "inferred",
            )
        )
        lab_machines = list(db.scalars(select(Machine).where(Machine.lab_id == lab.id)).all())
        m_ids = [m.id for m in lab_machines]
        flagged = list(
            db.scalars(
                select(AnomalyDetection).where(
                    AnomalyDetection.machine_id.in_(m_ids),
                    AnomalyDetection.is_anomaly.is_(True),
                )
            ).all()
        )
        by_m: dict[str, list[datetime]] = defaultdict(list)
        for a in flagged:
            by_m[a.machine_id].append(_as_utc(a.detected_at))

        machine_list = sorted(by_m.keys())
        for i in range(len(machine_list)):
            for j in range(i + 1, len(machine_list)):
                m1, m2 = machine_list[i], machine_list[j]
                overlaps = 0
                for t1 in by_m[m1]:
                    if any(abs((t1 - t2).total_seconds()) <= 5400 for t2 in by_m[m2]):
                        overlaps += 1
                if overlaps >= 2:
                    conf = round(min(0.84, 0.45 + overlaps * 0.08), 2)
                    db.add(
                        TopologyLink(
                            lab_id=lab.id,
                            source_node_id=m1,
                            target_node_id=m2,
                            source_type="machine",
                            target_type="machine",
                            relationship_type="correlated_anomaly",
                            epistemic_status="inferred",
                            confidence=conf,
                            evidence_summary=(
                                f"Observed {overlaps} temporally overlapping anomaly windows within 90 minutes across {m1} and {m2}. "
                                "Inferred correlation — does not prove causal dependency."
                            ),
                        )
                    )


def _reconcile_incidents_and_investigations(db: Session, data_source: str, machine_ids: set[str]) -> int:
    engine = EvidenceInvestigationEngine()
    count = 0

    for mid in sorted(machine_ids):
        machine = db.get(Machine, mid)
        if not machine:
            continue

        flagged = list(
            db.scalars(
                select(AnomalyDetection)
                .where(AnomalyDetection.machine_id == mid, AnomalyDetection.data_source == data_source, AnomalyDetection.is_anomaly.is_(True))
                .order_by(AnomalyDetection.detected_at.asc())
            ).all()
        )
        if not flagged or (machine.health_status == "healthy" and len(flagged) < 2):
            continue

        all_anomalies = list(
            db.scalars(
                select(AnomalyDetection)
                .where(AnomalyDetection.machine_id == mid, AnomalyDetection.data_source == data_source)
                .order_by(AnomalyDetection.detected_at.asc())
            ).all()
        )
        telemetry = list(
            db.scalars(
                select(TelemetryRecord)
                .where(TelemetryRecord.machine_id == mid, TelemetryRecord.data_source == data_source)
                .order_by(TelemetryRecord.timestamp.asc())
            ).all()
        )
        logs = list(
            db.scalars(
                select(LogEvent)
                .where(LogEvent.machine_id == mid, LogEvent.data_source == data_source)
                .order_by(LogEvent.timestamp.asc())
            ).all()
        )
        topo = list(
            db.scalars(
                select(TopologyLink).where(
                    TopologyLink.lab_id == machine.lab_id,
                    (TopologyLink.source_node_id == mid) | (TopologyLink.target_node_id == mid),
                )
            ).all()
        )

        # Look for existing open/investigating/mitigated incident for this machine & source
        existing = db.execute(
            select(Incident).where(
                Incident.primary_machine_id == mid,
                Incident.data_source == data_source,
                Incident.status.in_(["open", "investigating", "mitigated"]),
            )
        ).scalar_one_or_none()

        sev = "critical" if machine.health_status == "critical" else "warning" if flagged or machine.health_status == "attention" else "advisory"
        related_ids = sorted(
            {
                lk.target_node_id if lk.source_node_id == mid else lk.source_node_id
                for lk in topo
                if lk.epistemic_status == "inferred"
            }
        )

        bundle = engine.investigate(
            machine=machine,
            telemetry_records=telemetry,
            anomalies=all_anomalies,
            logs=logs,
            topology_links=topo,
            confirmed_cause=existing.confirmed_cause if existing else None,
        )

        top_hyp_title = bundle.possible_explanations[0]["title"] if bundle.possible_explanations else "Unusual behaviour"
        inc_title = f"{machine.hostname}: {top_hyp_title}"[:210]

        if existing is None:
            existing_count = len(list(db.scalars(select(Incident.id)).all())) + 1
            inc_id = f"INC-{datetime.now(UTC).year}-{existing_count:03d}"
            existing = Incident(
                id=inc_id,
                lab_id=machine.lab_id,
                primary_machine_id=mid,
                related_machine_ids_json=related_ids,
                title=inc_title,
                summary=bundle.plain_language_summary,
                severity=sev,
                status="investigating" if mid == "ws-201-04" else "open",
                data_source=data_source,
                opened_at=flagged[0].detected_at if flagged else datetime.now(UTC),
                updated_at=datetime.now(UTC),
                epistemic_label="inferred",
            )
            db.add(existing)
            db.flush()
        else:
            existing.related_machine_ids_json = related_ids
            existing.severity = sev
            existing.summary = bundle.plain_language_summary
            existing.updated_at = datetime.now(UTC)

        inv = existing.investigation
        if inv is None:
            inv = Investigation(
                incident_id=existing.id,
                observed_symptoms_json=bundle.observed_symptoms,
                relevant_evidence_json=bundle.relevant_evidence,
                possible_explanations_json=bundle.possible_explanations,
                plain_language_summary=bundle.plain_language_summary,
                uncertainty_notes=bundle.uncertainty_notes,
                missing_information_json=bundle.missing_information,
                recommended_next_step=bundle.recommended_next_step,
                reasoning_trace_json=bundle.reasoning_trace,
            )
            db.add(inv)
        else:
            inv.generated_at = datetime.now(UTC)
            inv.observed_symptoms_json = bundle.observed_symptoms
            inv.relevant_evidence_json = bundle.relevant_evidence
            inv.possible_explanations_json = bundle.possible_explanations
            inv.plain_language_summary = bundle.plain_language_summary
            inv.uncertainty_notes = bundle.uncertainty_notes
            inv.missing_information_json = bundle.missing_information
            inv.recommended_next_step = bundle.recommended_next_step
            inv.reasoning_trace_json = bundle.reasoning_trace

        # Refresh pending recommendations for this incident
        db.execute(
            delete(Recommendation).where(
                Recommendation.incident_id == existing.id,
                Recommendation.status == "pending",
            )
        )
        for rec_spec in bundle.recommendations:
            db.add(
                Recommendation(
                    incident_id=existing.id,
                    machine_id=mid,
                    title=rec_spec["title"],
                    rationale=rec_spec["rationale"],
                    action_type=rec_spec["action_type"],
                    priority=rec_spec["priority"],
                    expected_impact=rec_spec["expected_impact"],
                    status="pending",
                    simulator_preset_json=rec_spec["simulator_preset"],
                )
            )
        count += 1

    return count


def capture_local_machine_snapshot(db: Session) -> dict[str, Any]:
    """Capture a single opt-in telemetry point from the local machine using psutil."""
    settings = get_or_create_settings(db)
    collector = SafeLocalTelemetryCollector()
    meta = collector.get_machine_metadata()

    local_lab = db.get(Lab, "lab-local-host")
    if local_lab is None:
        local_lab = Lab(
            id="lab-local-host",
            name="Local Agent Workstation",
            location="Local Machine (Opt-In psutil Agent)",
            description="Live privacy-preserving telemetry stream collected on this host.",
            subnet_cidr="127.0.0.1/32",
            data_source="local",
        )
        db.add(local_lab)
        db.flush()

    local_machine = db.get(Machine, meta["id"])
    if local_machine is None:
        local_machine = Machine(
            id=meta["id"],
            lab_id="lab-local-host",
            hostname=meta["hostname"],
            role="local_host",
            os_name=meta["os_name"],
            cpu_model=meta["cpu_model"],
            cpu_cores=meta["cpu_cores"],
            total_memory_gb=meta["total_memory_gb"],
            total_disk_gb=meta["total_disk_gb"],
            ip_address="127.0.0.1",
            switch_port="LOCAL-LOOPBACK",
            data_source="local",
            monitoring_enabled=True,
            configuration_json={"watched_services": ["python", "node"]},
        )
        db.add(local_machine)
        db.flush()

    watched = local_machine.configuration_json.get("watched_services", [])
    snapshot = collector.collect_snapshot(
        collect_network=settings.privacy_collect_network,
        collect_service_health=settings.privacy_collect_service_health,
        watched_services=watched,
    )

    return ingest_and_analyze_batch(
        db=db,
        raw_points=[snapshot],
        data_source="local",
        batch_label="Local psutil Snapshot",
    )


def register_csv_machines(
    db: Session,
    machine_meta: dict[str, dict[str, Any]],
) -> None:
    """Create/update Lab and Machine metadata for uploaded CSV telemetry."""
    csv_lab = db.get(Lab, "lab-csv-import")
    if csv_lab is None:
        csv_lab = Lab(
            id="lab-csv-import",
            name="Imported CSV Telemetry Lab",
            location="Uploaded Dataset",
            description="Machines reconstructed from user-uploaded CSV telemetry datasets.",
            subnet_cidr="csv-imported",
            data_source="csv",
        )
        db.add(csv_lab)
        db.flush()

    for mid, meta in machine_meta.items():
        machine = db.get(Machine, mid)
        if machine is None:
            db.add(
                Machine(
                    id=mid,
                    lab_id="lab-csv-import",
                    hostname=meta.get("hostname", mid),
                    role=meta.get("role", "student_workstation"),
                    os_name=meta.get("os_name", "Imported Workstation"),
                    cpu_model="CSV Imported Spec",
                    cpu_cores=8,
                    total_memory_gb=16.0,
                    total_disk_gb=512.0,
                    ip_address="csv-node",
                    switch_port="CSV-IMPORT",
                    data_source="csv",
                    configuration_json={"imported": True},
                )
            )
    db.flush()


def build_dashboard_summary(db: Session, data_source: str) -> dict[str, Any]:
    settings = get_or_create_settings(db)
    machines = list(
        db.scalars(select(Machine).where(Machine.data_source == data_source).order_by(Machine.id.asc())).all()
    )
    incidents = list(
        db.scalars(
            select(Incident)
            .where(Incident.data_source == data_source)
            .order_by(Incident.opened_at.desc())
        ).all()
    )
    anomalies = list(
        db.scalars(
            select(AnomalyDetection)
            .where(AnomalyDetection.data_source == data_source)
            .order_by(AnomalyDetection.detected_at.desc())
        ).all()
    )
    telemetry = list(
        db.scalars(
            select(TelemetryRecord)
            .where(TelemetryRecord.data_source == data_source)
            .order_by(TelemetryRecord.timestamp.asc())
        ).all()
    )
    recs = list(
        db.scalars(
            select(Recommendation)
            .where(Recommendation.machine_id.in_([m.id for m in machines]))
            .order_by(Recommendation.id.desc())
        ).all()
    ) if machines else []
    quality_log = db.execute(
        select(DataQualityLog)
        .where(DataQualityLog.data_source == data_source)
        .order_by(DataQualityLog.id.desc())
        .limit(1)
    ).scalar_one_or_none()

    attention_machines = [m for m in machines if m.health_status in {"attention", "critical", "watch"}]
    active_incidents = [i for i in incidents if i.status in {"open", "investigating"}]
    flagged_anoms = [a for a in anomalies if a.is_anomaly]

    if machines:
        avg_risk = sum(m.estimated_risk_score for m in machines) / len(machines)
        health_index = round(max(5.0, min(100.0, 100.0 - avg_risk * 0.85)), 1)
    else:
        health_index = 100.0

    health_label = "Nominal" if health_index >= 80 else "Elevated Watch" if health_index >= 60 else "Attention Required"

    # Aggregate telemetry time-series across machines by timestamp bucket
    by_ts: dict[str, list[TelemetryRecord]] = defaultdict(list)
    for rec in telemetry:
        key = rec.timestamp.strftime("%H:%M")
        by_ts[key].append(rec)

    recent_series = []
    for ts_label, bucket in list(by_ts.items())[-20:]:
        recent_series.append(
            {
                "time": ts_label,
                "avg_cpu": round(sum(r.cpu_pct for r in bucket) / len(bucket), 1),
                "avg_memory": round(sum(r.memory_pct for r in bucket) / len(bucket), 1),
                "avg_disk": round(sum(r.disk_pct for r in bucket) / len(bucket), 1),
                "max_pressure": round(max(r.combined_pressure_index for r in bucket), 1),
            }
        )

    risk_trend_series = [
        {
            "machine": m.id,
            "estimated_risk": m.estimated_risk_score,
            "anomaly_score": round(m.latest_anomaly_score * 100.0, 1),
            "status": m.health_status,
        }
        for m in sorted(machines, key=lambda x: x.estimated_risk_score, reverse=True)
    ]

    recent_investigations = []
    for inc in incidents[:4]:
        inv = inc.investigation
        top_hyp = (
            inv.possible_explanations_json[0]
            if inv and inv.possible_explanations_json
            else None
        )
        recent_investigations.append(
            {
                "incident_id": inc.id,
                "title": inc.title,
                "machine_id": inc.primary_machine_id,
                "severity": inc.severity,
                "status": inc.status,
                "epistemic_label": inc.epistemic_label,
                "leading_hypothesis": top_hyp["title"] if top_hyp else "Investigation pending",
                "confidence": top_hyp["confidence_score"] if top_hyp else 0.5,
            }
        )

    lab_row = db.execute(select(Lab).where(Lab.data_source == data_source).limit(1)).scalar_one_or_none()
    return {
        "active_data_mode": data_source,
        "lab_name": lab_row.name if lab_row else settings.lab_name,
        "overall_health_index": health_index,
        "overall_health_label": health_label,
        "machines_monitored": len(machines),
        "machines_requiring_attention": len(attention_machines),
        "active_incidents_count": len(active_incidents),
        "anomalies_detected_24h": len(flagged_anoms),
        "recent_telemetry_series": recent_series,
        "risk_trend_series": risk_trend_series,
        "recent_investigations": recent_investigations,
        "recommended_next_actions": recs[:5],
        "machines_snapshot": machines,
        "data_quality_summary": quality_log,
    }


def run_simulation(db: Session, payload: Any) -> Any:
    machine = db.get(Machine, payload.machine_id)
    if machine is None:
        raise ValueError(f"Machine '{payload.machine_id}' not found.")

    records = list(
        db.scalars(
            select(TelemetryRecord)
            .where(TelemetryRecord.machine_id == machine.id, TelemetryRecord.data_source == machine.data_source)
            .order_by(TelemetryRecord.timestamp.asc())
        ).all()
    )
    anomalies = list(
        db.scalars(
            select(AnomalyDetection)
            .where(AnomalyDetection.machine_id == machine.id, AnomalyDetection.data_source == machine.data_source)
            .order_by(AnomalyDetection.detected_at.asc())
        ).all()
    )
    elevated_logs = list(
        db.scalars(
            select(LogEvent).where(
                LogEvent.machine_id == machine.id,
                LogEvent.data_source == machine.data_source,
                LogEvent.severity.in_(["warning", "error", "critical"]),
            )
        ).all()
    )
    settings = get_or_create_settings(db)
    artifacts = _ensure_artifacts(db, machine.data_source, settings.anomaly_sensitivity)
    sim = WhatIfMaintenanceSimulator()
    return sim.simulate(
        request=payload,
        machine=machine,
        recent_records=records,
        recent_anomalies=anomalies,
        elevated_log_count=len(elevated_logs),
        artifacts=artifacts,
    )


def create_report_snapshot(db: Session, title: str | None, data_source: str) -> ReportRecord:
    settings = get_or_create_settings(db)
    lab = db.execute(select(Lab).where(Lab.data_source == data_source).limit(1)).scalar_one_or_none()
    machines = list(db.scalars(select(Machine).where(Machine.data_source == data_source).order_by(Machine.id.asc())).all())
    incidents = list(db.scalars(select(Incident).where(Incident.data_source == data_source).order_by(Incident.opened_at.desc())).all())
    anomalies = list(db.scalars(select(AnomalyDetection).where(AnomalyDetection.data_source == data_source)).all())
    model_version = db.execute(
        select(ModelVersion)
        .where(ModelVersion.data_source_trained == data_source, ModelVersion.is_active.is_(True))
        .order_by(ModelVersion.id.desc())
        .limit(1)
    ).scalar_one_or_none()
    recs = list(
        db.scalars(
            select(Recommendation).where(Recommendation.machine_id.in_([m.id for m in machines]))
        ).all()
    ) if machines else []
    qlog = db.execute(
        select(DataQualityLog).where(DataQualityLog.data_source == data_source).order_by(DataQualityLog.id.desc()).limit(1)
    ).scalar_one_or_none()

    existing_count = len(list(db.scalars(select(ReportRecord.id)).all())) + 1
    report_id = f"RPT-{datetime.now(UTC).strftime('%Y%m%d')}-{existing_count:03d}"
    clean_title = sanitize_text(title, 180) if title else f"{lab.name if lab else settings.lab_name} ({data_source.upper()}) Snapshot"

    payload = build_report_payload(
        lab_name=lab.name if lab else settings.lab_name,
        data_source=data_source,
        machines=machines,
        incidents=incidents,
        anomalies=anomalies,
        model_version=model_version,
        recommendations=recs,
        quality_log=qlog,
    )
    report = ReportRecord(
        id=report_id,
        title=clean_title,
        data_source=data_source,
        summary_json=payload,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return report


class LocalCollectorBackgroundRunner:
    """Async background task that polls local psutil ONLY when explicitly enabled by user settings."""

    def __init__(self, session_factory: Any) -> None:
        self._session_factory = session_factory
        self._task: asyncio.Task[None] | None = None
        self._stop_event = asyncio.Event()

    def start(self) -> None:
        if self._task is None or self._task.done():
            self._stop_event.clear()
            self._task = asyncio.create_task(self._loop())

    async def stop(self) -> None:
        self._stop_event.set()
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

    async def _loop(self) -> None:
        while not self._stop_event.is_set():
            interval = 15
            try:
                with self._session_factory() as db:
                    settings = get_or_create_settings(db)
                    interval = max(5, settings.local_collection_interval_sec)
                    if settings.local_monitoring_enabled and settings.active_data_mode == "local":
                        capture_local_machine_snapshot(db)
            except Exception as exc:
                logger.warning("Local telemetry collector cycle warning: %s", exc)
            try:
                await asyncio.wait_for(self._stop_event.wait(), timeout=interval)
            except TimeoutError:
                continue
