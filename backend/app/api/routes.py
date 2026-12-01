from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile, status
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import sanitize_text, validate_upload_metadata, verify_optional_api_token
from app.ml.nlp_logs import parse_log_entries
from app.models import (
    AnomalyDetection,
    DataQualityLog,
    FeedbackRecord,
    Incident,
    Lab,
    LogEvent,
    Machine,
    ModelVersion,
    Recommendation,
    ReportRecord,
    TelemetryRecord,
    TopologyLink,
)
from app.pipeline.csv_importer import get_sample_csv_template, parse_telemetry_csv
from app.reports.generator import render_report_csv, render_report_pdf
from app.schemas import (
    AnomalyOut,
    DashboardSummaryOut,
    DataQualityLogOut,
    FeedbackCreate,
    FeedbackGovernanceAction,
    FeedbackOut,
    IncidentDetailOut,
    IncidentOut,
    IncidentUpdate,
    InvestigationOut,
    LogEventOut,
    MachineConfigUpdate,
    MachineDetailOut,
    MachineOut,
    ModelVersionOut,
    RecommendationOut,
    ReportGenerateRequest,
    ReportOut,
    SimulatorRequest,
    SimulatorResponse,
    TelemetryPointIn,
    TopologyEdgeOut,
    TopologyNode,
    TopologyResponse,
    UserSettingsOut,
    UserSettingsUpdate,
)
from app.services.labsense_service import (
    build_dashboard_summary,
    capture_local_machine_snapshot,
    create_report_snapshot,
    ensure_demo_seeded,
    get_or_create_settings,
    ingest_and_analyze_batch,
    register_csv_machines,
    run_simulation,
)

router = APIRouter()


def _resolve_mode(db: Session, data_source: str | None) -> str:
    if data_source in {"demo", "local", "csv"}:
        return data_source
    return get_or_create_settings(db).active_data_mode


@router.get("/health")
def health_check(db: Session = Depends(get_db)) -> dict[str, Any]:
    """Liveness & database readiness endpoint."""
    cfg = get_settings()
    db.execute(text("SELECT 1"))
    settings = get_or_create_settings(db)
    return {
        "status": "ok",
        "service": cfg.labsense_app_name,
        "version": cfg.labsense_app_version,
        "environment": cfg.labsense_env,
        "active_data_mode": settings.active_data_mode,
        "local_monitoring_enabled": settings.local_monitoring_enabled,
        "timestamp": datetime.now(UTC).isoformat(),
    }


@router.get("/dashboard", response_model=DashboardSummaryOut)
def get_dashboard(
    data_source: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> Any:
    mode = _resolve_mode(db, data_source)
    return build_dashboard_summary(db, mode)


@router.get("/machines", response_model=list[MachineOut])
def list_machines(
    data_source: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    role: str | None = Query(default=None),
    q: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> Any:
    mode = _resolve_mode(db, data_source)
    stmt = select(Machine).where(Machine.data_source == mode).order_by(Machine.id.asc())
    if status_filter:
        stmt = stmt.where(Machine.health_status == status_filter)
    if role:
        stmt = stmt.where(Machine.role == role)
    machines = list(db.scalars(stmt).all())
    if q:
        needle = q.strip().lower()
        machines = [
            m
            for m in machines
            if needle in m.id.lower() or needle in m.hostname.lower() or needle in m.os_name.lower()
        ]
    return machines


@router.get("/machines/{machine_id}", response_model=MachineDetailOut)
def get_machine_detail(machine_id: str, db: Session = Depends(get_db)) -> Any:
    machine = db.get(Machine, machine_id)
    if not machine:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Machine not found.")

    telemetry = list(
        db.scalars(
            select(TelemetryRecord)
            .where(TelemetryRecord.machine_id == machine_id, TelemetryRecord.data_source == machine.data_source)
            .order_by(TelemetryRecord.timestamp.asc())
        ).all()
    )
    anomalies = list(
        db.scalars(
            select(AnomalyDetection)
            .where(AnomalyDetection.machine_id == machine_id, AnomalyDetection.data_source == machine.data_source)
            .order_by(AnomalyDetection.detected_at.desc())
        ).all()
    )
    incidents = list(
        db.scalars(
            select(Incident)
            .where(Incident.primary_machine_id == machine_id, Incident.data_source == machine.data_source)
            .order_by(Incident.opened_at.desc())
        ).all()
    )
    logs = list(
        db.scalars(
            select(LogEvent)
            .where(LogEvent.machine_id == machine_id, LogEvent.data_source == machine.data_source)
            .order_by(LogEvent.timestamp.desc())
        ).all()
    )
    recs = list(
        db.scalars(
            select(Recommendation)
            .where(Recommendation.machine_id == machine_id)
            .order_by(Recommendation.id.desc())
        ).all()
    )
    return {
        "machine": machine,
        "telemetry": telemetry,
        "anomalies": anomalies,
        "incidents": incidents,
        "logs": logs,
        "recommendations": recs,
    }


@router.patch(
    "/machines/{machine_id}/config",
    response_model=MachineOut,
    dependencies=[Depends(verify_optional_api_token)],
)
def update_machine_config(
    machine_id: str,
    payload: MachineConfigUpdate,
    db: Session = Depends(get_db),
) -> Any:
    machine = db.get(Machine, machine_id)
    if not machine:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Machine not found.")
    if payload.monitoring_enabled is not None:
        machine.monitoring_enabled = payload.monitoring_enabled
    cfg = dict(machine.configuration_json or {})
    if payload.watched_services is not None:
        cfg["watched_services"] = [sanitize_text(s, 64) for s in payload.watched_services[:12]]
    if payload.notes is not None:
        cfg["operator_notes"] = sanitize_text(payload.notes, 500)
    machine.configuration_json = cfg
    db.commit()
    db.refresh(machine)
    return machine


@router.get("/incidents", response_model=list[IncidentOut])
def list_incidents(
    data_source: str | None = Query(default=None),
    severity: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    q: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> Any:
    mode = _resolve_mode(db, data_source)
    stmt = select(Incident).where(Incident.data_source == mode).order_by(Incident.opened_at.desc())
    if severity:
        stmt = stmt.where(Incident.severity == severity)
    if status_filter:
        stmt = stmt.where(Incident.status == status_filter)
    rows = list(db.scalars(stmt).all())
    if q:
        needle = q.strip().lower()
        rows = [
            r
            for r in rows
            if needle in r.id.lower()
            or needle in r.title.lower()
            or needle in r.primary_machine_id.lower()
        ]
    return rows


@router.get("/incidents/{incident_id}", response_model=IncidentDetailOut)
def get_incident_detail(incident_id: str, db: Session = Depends(get_db)) -> Any:
    inc = db.get(Incident, incident_id)
    if not inc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")

    anomalies = list(
        db.scalars(
            select(AnomalyDetection)
            .where(
                AnomalyDetection.machine_id == inc.primary_machine_id,
                AnomalyDetection.data_source == inc.data_source,
            )
            .order_by(AnomalyDetection.detected_at.desc())
            .limit(12)
        ).all()
    )
    logs = list(
        db.scalars(
            select(LogEvent)
            .where(
                LogEvent.machine_id == inc.primary_machine_id,
                LogEvent.data_source == inc.data_source,
            )
            .order_by(LogEvent.timestamp.desc())
            .limit(20)
        ).all()
    )
    recs = list(
        db.scalars(
            select(Recommendation).where(Recommendation.incident_id == inc.id).order_by(Recommendation.id.asc())
        ).all()
    )
    return IncidentDetailOut(
        **IncidentOut.model_validate(inc).model_dump(),
        investigation=InvestigationOut.model_validate(inc.investigation) if inc.investigation else None,
        anomalies=[AnomalyOut.model_validate(a) for a in anomalies],
        logs=[LogEventOut.model_validate(lg) for lg in logs],
        recommendations=[RecommendationOut.model_validate(r) for r in recs],
    )


@router.patch(
    "/incidents/{incident_id}",
    response_model=IncidentOut,
    dependencies=[Depends(verify_optional_api_token)],
)
def update_incident(incident_id: str, payload: IncidentUpdate, db: Session = Depends(get_db)) -> Any:
    inc = db.get(Incident, incident_id)
    if not inc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")

    if payload.status is not None:
        inc.status = payload.status
        if payload.status == "resolved":
            inc.resolved_at = datetime.now(UTC)
    if payload.resolution_notes is not None:
        inc.resolution_notes = sanitize_text(payload.resolution_notes, 2000)
    if payload.confirmed_cause is not None:
        clean_cause = sanitize_text(payload.confirmed_cause, 220)
        inc.confirmed_cause = clean_cause or None
        if clean_cause:
            inc.epistemic_label = "user_confirmed"
            if inc.investigation:
                updated_exps = []
                for hyp in inc.investigation.possible_explanations_json:
                    h = dict(hyp)
                    if clean_cause.lower() in h.get("title", "").lower():
                        h["epistemic_status"] = "user_confirmed"
                    updated_exps.append(h)
                inc.investigation.possible_explanations_json = updated_exps
    inc.updated_at = datetime.now(UTC)
    db.commit()
    db.refresh(inc)
    return inc


@router.get("/insights")
def get_insights(data_source: str | None = Query(default=None), db: Session = Depends(get_db)) -> dict[str, Any]:
    mode = _resolve_mode(db, data_source)
    anomalies = list(
        db.scalars(
            select(AnomalyDetection)
            .where(AnomalyDetection.data_source == mode)
            .order_by(AnomalyDetection.detected_at.asc())
        ).all()
    )
    machines = list(db.scalars(select(Machine).where(Machine.data_source == mode)).all())
    logs = list(db.scalars(select(LogEvent).where(LogEvent.data_source == mode)).all())
    model = db.execute(
        select(ModelVersion)
        .where(ModelVersion.data_source_trained == mode, ModelVersion.is_active.is_(True))
        .order_by(ModelVersion.id.desc())
        .limit(1)
    ).scalar_one_or_none()
    quality_logs = list(
        db.scalars(
            select(DataQualityLog).where(DataQualityLog.data_source == mode).order_by(DataQualityLog.id.desc()).limit(5)
        ).all()
    )

    flagged = [a for a in anomalies if a.is_anomaly]
    repeated_by_machine: dict[str, int] = {}
    for a in flagged:
        repeated_by_machine[a.machine_id] = repeated_by_machine.get(a.machine_id, 0) + 1

    repeated_issues = [
        {
            "machine_id": mid,
            "flagged_windows": cnt,
            "status": next((m.health_status for m in machines if m.id == mid), "unknown"),
            "estimated_risk": next((m.estimated_risk_score for m in machines if m.id == mid), 0.0),
        }
        for mid, cnt in sorted(repeated_by_machine.items(), key=lambda kv: kv[1], reverse=True)
    ]

    # Log NLP summary on stored logs
    _, log_nlp_summary = parse_log_entries(
        [{"raw_message": lg.raw_message, "severity": lg.severity} for lg in logs]
    )

    data_warnings: list[str] = []
    if mode == "demo":
        data_warnings.append(
            "Active dataset is SYNTHETIC DEMO DATA. Evaluation metrics reflect synthetic operational threshold separation, not real hardware failure labels."
        )
    if len(machines) == 0:
        data_warnings.append("No machines recorded in the active data mode yet. Capture a local snapshot or upload a CSV dataset.")
    if quality_logs and (quality_logs[0].missing_values_imputed > 0 or quality_logs[0].outliers_clipped > 0):
        ql = quality_logs[0]
        data_warnings.append(
            f"Latest pipeline pass cleaned {ql.missing_values_imputed} missing values, collapsed {ql.duplicates_removed} duplicates, and clipped {ql.outliers_clipped} outliers."
        )

    return {
        "data_source": mode,
        "total_anomalies_scored": len(anomalies),
        "flagged_anomalies_count": len(flagged),
        "repeated_issues": repeated_issues,
        "machine_risk_distribution": [
            {
                "machine_id": m.id,
                "hostname": m.hostname,
                "estimated_risk_score": m.estimated_risk_score,
                "latest_anomaly_score": m.latest_anomaly_score,
                "cpu_pct": m.latest_cpu_pct,
                "memory_pct": m.latest_memory_pct,
                "disk_pct": m.latest_disk_pct,
            }
            for m in sorted(machines, key=lambda x: x.estimated_risk_score, reverse=True)
        ],
        "anomaly_timeline": [
            {
                "time": a.detected_at.strftime("%H:%M"),
                "machine_id": a.machine_id,
                "anomaly_score": a.anomaly_score,
                "threshold": a.threshold_used,
                "is_anomaly": a.is_anomaly,
            }
            for a in anomalies[-45:]
        ],
        "model_version": ModelVersionOut.model_validate(model).model_dump() if model else None,
        "log_nlp_summary": log_nlp_summary,
        "data_quality_logs": [DataQualityLogOut.model_validate(q).model_dump() for q in quality_logs],
        "data_quality_warnings": data_warnings,
    }


@router.get("/topology", response_model=TopologyResponse)
def get_topology(data_source: str | None = Query(default=None), db: Session = Depends(get_db)) -> Any:
    mode = _resolve_mode(db, data_source)
    lab = db.execute(select(Lab).where(Lab.data_source == mode).limit(1)).scalar_one_or_none()
    machines = list(db.scalars(select(Machine).where(Machine.data_source == mode)).all())
    incidents = list(
        db.scalars(
            select(Incident).where(Incident.data_source == mode, Incident.status.in_(["open", "investigating"]))
        ).all()
    )

    nodes: list[TopologyNode] = []
    edges: list[TopologyEdgeOut] = []

    if lab:
        nodes.append(
            TopologyNode(
                id="sw-201-a" if mode == "demo" else f"switch-{lab.id}",
                label="Row A Switch (SW-201-A)" if mode == "demo" else f"{lab.name} Gateway",
                node_type="switch",
                status="healthy",
                subtitle=lab.subnet_cidr,
            )
        )
        if mode == "demo":
            nodes.append(
                TopologyNode(
                    id="sw-201-b",
                    label="Row B Switch (SW-201-B)",
                    node_type="switch",
                    status="healthy",
                    subtitle="10.24.201.0/24",
                )
            )

    for m in machines:
        is_shared_resource = m.role in {"shared_nas", "license_server"}
        nodes.append(
            TopologyNode(
                id=m.id,
                label=m.hostname.split(".")[0],
                node_type="resource" if is_shared_resource else "machine",
                status=m.health_status,
                subtitle=f"{m.role.replace('_', ' ')} • {m.ip_address}",
                metrics={
                    "cpu_pct": m.latest_cpu_pct,
                    "memory_pct": m.latest_memory_pct,
                    "disk_pct": m.latest_disk_pct,
                    "estimated_risk_score": m.estimated_risk_score,
                },
            )
        )

    for idx, inc in enumerate(incidents):
        inc_node_id = f"node-{inc.id}"
        nodes.append(
            TopologyNode(
                id=inc_node_id,
                label=inc.id,
                node_type="incident",
                status=inc.severity,
                subtitle=inc.title[:48],
            )
        )
        edges.append(
            TopologyEdgeOut(
                id=9000 + idx,
                source_node_id=inc.primary_machine_id,
                target_node_id=inc_node_id,
                relationship_type="incident_impact",
                epistemic_status="confirmed",
                confidence=1.0,
                evidence_summary=f"Active incident opened from {inc.primary_machine_id} telemetry/anomalies.",
            )
        )

    if lab:
        db_links = list(db.scalars(select(TopologyLink).where(TopologyLink.lab_id == lab.id)).all())
        for lk in db_links:
            edges.append(
                TopologyEdgeOut(
                    id=lk.id,
                    source_node_id=lk.source_node_id,
                    target_node_id=lk.target_node_id,
                    relationship_type=lk.relationship_type,
                    epistemic_status="inferred" if lk.epistemic_status == "inferred" else "confirmed",
                    confidence=lk.confidence,
                    evidence_summary=lk.evidence_summary,
                )
            )
        if not db_links and machines:
            gw_id = f"switch-{lab.id}"
            for i, m in enumerate(machines):
                edges.append(
                    TopologyEdgeOut(
                        id=8000 + i,
                        source_node_id=gw_id,
                        target_node_id=m.id,
                        relationship_type="subnet_switch",
                        epistemic_status="confirmed",
                        confidence=1.0,
                        evidence_summary=f"Observed {mode} dataset host attached to {lab.name}.",
                    )
                )

    return TopologyResponse(
        lab_id=lab.id if lab else "unassigned",
        data_source=mode,
        nodes=nodes,
        edges=edges,
        correlation_disclaimer=(
            "Solid lines denote confirmed infrastructure or incident links; dashed lines denote inferred temporal correlations "
            "between co-occurring anomalies and must not be interpreted as proven root-cause propagation."
        ),
    )


@router.post(
    "/simulator/run",
    response_model=SimulatorResponse,
    dependencies=[Depends(verify_optional_api_token)],
)
def run_what_if_simulator(payload: SimulatorRequest, db: Session = Depends(get_db)) -> Any:
    try:
        return run_simulation(db, payload)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/reports", response_model=list[ReportOut])
def list_reports(db: Session = Depends(get_db)) -> Any:
    return list(db.scalars(select(ReportRecord).order_by(ReportRecord.generated_at.desc())).all())


@router.post(
    "/reports/generate",
    response_model=ReportOut,
    dependencies=[Depends(verify_optional_api_token)],
)
def generate_report(payload: ReportGenerateRequest, db: Session = Depends(get_db)) -> Any:
    mode = _resolve_mode(db, payload.data_source)
    return create_report_snapshot(db, payload.title, mode)


@router.get("/reports/{report_id}/export")
def export_report(
    report_id: str,
    format: str = Query(default="csv", pattern="^(csv|json|pdf)$"),
    db: Session = Depends(get_db),
) -> Response:
    report = db.get(ReportRecord, report_id)
    if not report:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")

    if format == "csv":
        content = render_report_csv(report)
        return Response(
            content=content,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{report.id}.csv"'},
        )
    if format == "pdf":
        content = render_report_pdf(report)
        return Response(
            content=content,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{report.id}.pdf"'},
        )
    import json

    return Response(
        content=json.dumps(report.summary_json, indent=2),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{report.id}.json"'},
    )


@router.get("/feedback", response_model=list[FeedbackOut])
def list_feedback(db: Session = Depends(get_db)) -> Any:
    return list(db.scalars(select(FeedbackRecord).order_by(FeedbackRecord.created_at.desc())).all())


@router.post(
    "/feedback",
    response_model=FeedbackOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_optional_api_token)],
)
def submit_feedback(payload: FeedbackCreate, db: Session = Depends(get_db)) -> Any:
    inc = db.get(Incident, payload.incident_id)
    if not inc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Referenced incident not found.")

    clean_notes = sanitize_text(payload.maintenance_notes, 2000)
    clean_cause = sanitize_text(payload.confirmed_cause_label, 200)

    # Quality gate: low-detail or contradictory reports stay pending_review and are NEVER auto-trained
    has_detail = len(clean_notes) >= 12 or payload.cause_confirmed == "user_confirmed"
    initial_quality = "pending_review" if has_detail else "low_quality_excluded"

    fb = FeedbackRecord(
        incident_id=payload.incident_id,
        recommendation_id=payload.recommendation_id,
        explanation_useful=payload.explanation_useful,
        action_attempted=payload.action_attempted,
        issue_improved=payload.issue_improved,
        cause_confirmed=payload.cause_confirmed,
        confirmed_cause_label=clean_cause,
        maintenance_notes=clean_notes,
        quality_status=initial_quality,
        used_for_calibration=False,
    )
    db.add(fb)

    if payload.recommendation_id:
        rec = db.get(Recommendation, payload.recommendation_id)
        if rec:
            rec.status = "verified_helpful" if payload.issue_improved == "improved" else "attempted"

    if payload.cause_confirmed == "user_confirmed" and clean_cause:
        inc.confirmed_cause = clean_cause
        inc.epistemic_label = "user_confirmed"
        inc.updated_at = datetime.now(UTC)

    db.commit()
    db.refresh(fb)
    return fb


@router.patch(
    "/feedback/{feedback_id}/governance",
    response_model=FeedbackOut,
    dependencies=[Depends(verify_optional_api_token)],
)
def govern_feedback(
    feedback_id: int,
    payload: FeedbackGovernanceAction,
    db: Session = Depends(get_db),
) -> Any:
    fb = db.get(FeedbackRecord, feedback_id)
    if not fb:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Feedback record not found.")

    if payload.promote_to_calibration and payload.quality_status != "verified_curated":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Feedback must be marked 'verified_curated' before promoting to calibration.",
        )

    fb.quality_status = payload.quality_status
    fb.used_for_calibration = payload.promote_to_calibration and payload.quality_status == "verified_curated"
    db.commit()
    db.refresh(fb)
    return fb


@router.get("/settings", response_model=UserSettingsOut)
def get_user_settings(db: Session = Depends(get_db)) -> Any:
    return get_or_create_settings(db)


@router.patch(
    "/settings",
    response_model=UserSettingsOut,
    dependencies=[Depends(verify_optional_api_token)],
)
def update_user_settings(payload: UserSettingsUpdate, db: Session = Depends(get_db)) -> Any:
    row = get_or_create_settings(db)
    data = payload.model_dump(exclude_unset=True)
    for key, val in data.items():
        if key == "lab_name" and isinstance(val, str):
            val = sanitize_text(val, 160)
        setattr(row, key, val)
    row.updated_at = datetime.now(UTC)
    db.commit()
    db.refresh(row)
    return row


@router.post(
    "/telemetry/local/snapshot",
    dependencies=[Depends(verify_optional_api_token)],
)
def trigger_local_snapshot(db: Session = Depends(get_db)) -> dict[str, Any]:
    """Explicit opt-in capture of a single live local telemetry sample using psutil."""
    settings = get_or_create_settings(db)
    if not settings.local_monitoring_enabled:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Local monitoring is currently disabled (strict opt-in). Enable local monitoring in Settings first.",
        )
    result = capture_local_machine_snapshot(db)
    return {"status": "captured", "data_source": "local", **result}


@router.post(
    "/telemetry/ingest",
    dependencies=[Depends(verify_optional_api_token)],
)
def ingest_telemetry_points(
    points: list[TelemetryPointIn],
    data_source: str = Query(default="local", pattern="^(demo|local|csv)$"),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    if not points:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Telemetry point list is empty.")
    result = ingest_and_analyze_batch(
        db=db,
        raw_points=points,
        data_source=data_source,
        batch_label=f"API Telemetry Ingest ({len(points)} pts)",
    )
    return {"status": "ingested", "data_source": data_source, **result}


@router.get("/telemetry/csv-template")
def download_csv_template() -> Response:
    return Response(
        content=get_sample_csv_template(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="labsense_telemetry_template.csv"'},
    )


@router.post(
    "/telemetry/import-csv",
    dependencies=[Depends(verify_optional_api_token)],
)
async def upload_telemetry_csv(
    file: UploadFile = File(...),
    switch_to_csv_mode: bool = Query(default=True),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    content = await file.read()
    safe_name = validate_upload_metadata(file.filename or "telemetry.csv", len(content))
    batch_result, machine_meta = parse_telemetry_csv(content, batch_label=f"CSV Import: {safe_name}")
    register_csv_machines(db, machine_meta)

    raw_points = [
        TelemetryPointIn(
            machine_id=p.machine_id,
            timestamp=p.timestamp,
            cpu_pct=p.cpu_pct,
            memory_pct=p.memory_pct,
            disk_pct=p.disk_pct,
            disk_io_mbps=p.disk_io_mbps,
            network_kbps=p.network_kbps,
            uptime_hours=p.uptime_hours,
            load_avg_1m=p.load_avg_1m,
            temperature_c=p.temperature_c,
            process_count=p.process_count,
            service_health=p.service_health,
        )
        for p in batch_result.cleaned_points
    ]
    summary = ingest_and_analyze_batch(
        db=db,
        raw_points=raw_points,
        data_source="csv",
        batch_label=f"CSV Upload ({safe_name})",
    )
    if switch_to_csv_mode:
        settings = get_or_create_settings(db)
        settings.active_data_mode = "csv"
        settings.updated_at = datetime.now(UTC)
        db.commit()

    return {
        "status": "imported",
        "filename": safe_name,
        "machines_registered": sorted(machine_meta.keys()),
        "data_source": "csv",
        **summary,
    }


@router.post(
    "/demo/reset",
    dependencies=[Depends(verify_optional_api_token)],
)
def reset_demo_lab(db: Session = Depends(get_db)) -> dict[str, str]:
    ensure_demo_seeded(db, force_reseed=True)
    return {"status": "ok", "message": "Demo dataset reseeded cleanly."}


@router.get("/search")
def global_search(
    q: str = Query(..., min_length=1, max_length=100),
    data_source: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    mode = _resolve_mode(db, data_source)
    needle = q.strip().lower()
    machines = [
        {"id": m.id, "label": m.hostname, "status": m.health_status, "path": f"/app/machines/{m.id}"}
        for m in db.scalars(select(Machine).where(Machine.data_source == mode)).all()
        if needle in m.id.lower() or needle in m.hostname.lower() or needle in m.role.lower()
    ]
    incidents = [
        {"id": i.id, "label": i.title, "status": i.severity, "path": f"/app/incidents/{i.id}"}
        for i in db.scalars(select(Incident).where(Incident.data_source == mode)).all()
        if needle in i.id.lower() or needle in i.title.lower() or needle in i.primary_machine_id.lower()
    ]
    return {"machines": machines[:6], "incidents": incidents[:6]}
