from __future__ import annotations

import csv
import io
from datetime import UTC, datetime
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def build_report_payload(
    lab_name: str,
    data_source: str,
    machines: list[Any],
    incidents: list[Any],
    anomalies: list[Any],
    model_version: Any | None,
    recommendations: list[Any],
    quality_log: Any | None,
) -> dict[str, Any]:
    healthy_count = sum(1 for m in machines if m.health_status == "healthy")
    attention_count = sum(1 for m in machines if m.health_status in {"attention", "critical", "watch"})
    avg_risk = round(sum(m.estimated_risk_score for m in machines) / max(1, len(machines)), 1)
    health_index = round(max(0.0, 100.0 - avg_risk * 0.85), 1)
    flagged_anoms = [a for a in anomalies if a.is_anomaly]

    return {
        "lab_name": lab_name,
        "data_source": data_source,
        "generated_at": datetime.now(UTC).isoformat(),
        "epistemic_note": (
            "Measured resource readings are Observed; Isolation Forest scores and proxy risk estimates are Inferred; "
            "candidate root causes remain Possible until verified by an operator."
        ),
        "lab_health_summary": {
            "overall_health_index": health_index,
            "machines_total": len(machines),
            "machines_healthy": healthy_count,
            "machines_needing_attention": attention_count,
            "active_incidents": sum(1 for i in incidents if i.status in {"open", "investigating"}),
            "flagged_anomalies": len(flagged_anoms),
        },
        "machine_statuses": [
            {
                "id": m.id,
                "hostname": m.hostname,
                "role": m.role,
                "health_status": m.health_status,
                "cpu_pct": round(m.latest_cpu_pct, 1),
                "memory_pct": round(m.latest_memory_pct, 1),
                "disk_pct": round(m.latest_disk_pct, 1),
                "anomaly_score": round(m.latest_anomaly_score, 3),
                "estimated_risk_score": round(m.estimated_risk_score, 1),
                "last_seen_at": m.last_seen_at.isoformat() if m.last_seen_at else "",
            }
            for m in machines
        ],
        "incident_history": [
            {
                "id": inc.id,
                "title": inc.title,
                "primary_machine_id": inc.primary_machine_id,
                "severity": inc.severity,
                "status": inc.status,
                "epistemic_label": inc.epistemic_label,
                "confirmed_cause": inc.confirmed_cause,
                "opened_at": inc.opened_at.isoformat() if inc.opened_at else "",
            }
            for inc in incidents
        ],
        "anomaly_trends": {
            "total_scored": len(anomalies),
            "flagged_count": len(flagged_anoms),
            "mean_flagged_score": round(
                sum(a.anomaly_score for a in flagged_anoms) / max(1, len(flagged_anoms)), 3
            ),
        },
        "model_performance": (
            {
                "model_name": model_version.model_name,
                "algorithm": model_version.algorithm,
                "is_synthetic_eval": model_version.is_synthetic_eval,
                "decision_threshold": model_version.decision_threshold,
                "metrics": model_version.metrics_json,
                "limitations": model_version.limitations,
            }
            if model_version
            else None
        ),
        "recommendations": [
            {
                "machine_id": r.machine_id,
                "title": r.title,
                "priority": r.priority,
                "status": r.status,
                "expected_impact": r.expected_impact,
            }
            for r in recommendations[:12]
        ],
        "data_quality": (
            {
                "batch_label": quality_log.batch_label,
                "records_valid": quality_log.records_valid,
                "missing_values_imputed": quality_log.missing_values_imputed,
                "duplicates_removed": quality_log.duplicates_removed,
                "outliers_clipped": quality_log.outliers_clipped,
                "notes": quality_log.notes,
            }
            if quality_log
            else None
        ),
    }


def render_report_csv(report: Any) -> bytes:
    summary = report.summary_json
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["LabSense Diagnostic Report", report.title])
    writer.writerow(["Report ID", report.id])
    writer.writerow(["Data Source", report.data_source])
    writer.writerow(["Generated At (UTC)", summary.get("generated_at", "")])
    writer.writerow([])

    writer.writerow(["SECTION: MACHINE STATUSES"])
    writer.writerow(
        [
            "Machine ID",
            "Hostname",
            "Role",
            "Health Status",
            "CPU % (Observed)",
            "Memory % (Observed)",
            "Disk % (Observed)",
            "Anomaly Score (Inferred)",
            "Estimated Risk (Proxy)",
        ]
    )
    for m in summary.get("machine_statuses", []):
        writer.writerow(
            [
                m["id"],
                m["hostname"],
                m["role"],
                m["health_status"],
                m["cpu_pct"],
                m["memory_pct"],
                m["disk_pct"],
                m["anomaly_score"],
                m["estimated_risk_score"],
            ]
        )

    writer.writerow([])
    writer.writerow(["SECTION: INCIDENTS"])
    writer.writerow(["Incident ID", "Machine", "Severity", "Status", "Epistemic Label", "Title", "Confirmed Cause"])
    for inc in summary.get("incident_history", []):
        writer.writerow(
            [
                inc["id"],
                inc["primary_machine_id"],
                inc["severity"],
                inc["status"],
                inc["epistemic_label"],
                inc["title"],
                inc.get("confirmed_cause") or "",
            ]
        )

    writer.writerow([])
    writer.writerow(["SECTION: RECOMMENDATIONS"])
    writer.writerow(["Machine", "Priority", "Status", "Action", "Expected Impact"])
    for rec in summary.get("recommendations", []):
        writer.writerow([rec["machine_id"], rec["priority"], rec["status"], rec["title"], rec["expected_impact"]])

    return output.getvalue().encode("utf-8")


def render_report_pdf(report: Any) -> bytes:
    """Generate a styled Royal Mineral PDF diagnostic report using ReportLab."""
    summary = report.summary_json
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=LETTER,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
    )

    styles = getSampleStyleSheet()
    aubergine = colors.HexColor("#2B1935")
    porcelain = colors.HexColor("#F2EBDD")
    brass = colors.HexColor("#C2A46D")
    graphite = colors.HexColor("#39343D")

    title_style = ParagraphStyle(
        "LabTitle",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=aubergine,
        spaceAfter=4,
    )
    sub_style = ParagraphStyle(
        "LabSub",
        parent=styles["Normal"],
        fontSize=9.5,
        textColor=graphite,
        spaceAfter=10,
    )
    h2_style = ParagraphStyle(
        "LabH2",
        parent=styles["Heading2"],
        fontSize=12,
        textColor=aubergine,
        spaceBefore=12,
        spaceAfter=6,
    )

    elements: list[Any] = []
    elements.append(Paragraph(f"LabSense Diagnostic Report — {report.title}", title_style))
    elements.append(
        Paragraph(
            f"Report ID: {report.id} &nbsp;|&nbsp; Active Data Source: <b>{report.data_source.upper()}</b> &nbsp;|&nbsp; Generated: {summary.get('generated_at', '')}",
            sub_style,
        )
    )
    elements.append(Paragraph(f"<i>Epistemic Standard:</i> {summary.get('epistemic_note', '')}", sub_style))

    health = summary.get("lab_health_summary", {})
    elements.append(Paragraph("1. Lab Health Overview", h2_style))
    overview_data = [
        ["Health Index", "Machines Monitored", "Needs Attention", "Active Incidents", "Flagged Anomalies"],
        [
            f"{health.get('overall_health_index', 0)} / 100",
            str(health.get("machines_total", 0)),
            str(health.get("machines_needing_attention", 0)),
            str(health.get("active_incidents", 0)),
            str(health.get("flagged_anomalies", 0)),
        ],
    ]
    t_over = Table(overview_data, colWidths=[1.3 * inch] * 5)
    t_over.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), aubergine),
                ("TEXTCOLOR", (0, 0), (-1, 0), porcelain),
                ("BACKGROUND", (0, 1), (-1, 1), porcelain),
                ("GRID", (0, 0), (-1, -1), 0.5, brass),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(t_over)

    elements.append(Paragraph("2. Machine Health Matrix", h2_style))
    m_rows = [["Machine", "Status", "CPU %", "Mem %", "Disk %", "Anomaly", "Est. Risk"]]
    for m in summary.get("machine_statuses", []):
        m_rows.append(
            [
                m["id"],
                m["health_status"],
                f"{m['cpu_pct']}%",
                f"{m['memory_pct']}%",
                f"{m['disk_pct']}%",
                str(m["anomaly_score"]),
                f"{m['estimated_risk_score']}",
            ]
        )
    t_machines = Table(m_rows, colWidths=[1.35 * inch, 0.9 * inch, 0.75 * inch, 0.75 * inch, 0.75 * inch, 0.85 * inch, 0.85 * inch])
    t_machines.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), aubergine),
                ("TEXTCOLOR", (0, 0), (-1, 0), porcelain),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#B8A4B7")),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("ALIGN", (2, 1), (-1, -1), "RIGHT"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elements.append(t_machines)

    elements.append(Paragraph("3. Active & Recent Incidents", h2_style))
    inc_rows = [["ID", "Machine", "Severity", "Status", "Epistemic Label", "Summary Title"]]
    for inc in summary.get("incident_history", [])[:10]:
        inc_rows.append(
            [
                inc["id"],
                inc["primary_machine_id"],
                inc["severity"],
                inc["status"],
                inc["epistemic_label"],
                inc["title"][:48],
            ]
        )
    if len(inc_rows) == 1:
        inc_rows.append(["—", "—", "—", "—", "—", "No incidents in active dataset"])
    t_inc = Table(inc_rows, colWidths=[0.95 * inch, 0.95 * inch, 0.7 * inch, 0.85 * inch, 0.95 * inch, 2.5 * inch])
    t_inc.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), aubergine),
                ("TEXTCOLOR", (0, 0), (-1, 0), porcelain),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#B8A4B7")),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elements.append(t_inc)

    mp = summary.get("model_performance")
    if mp:
        elements.append(Paragraph("4. Model Evaluation Disclosure", h2_style))
        metrics = mp.get("metrics", {})
        eval_label = "SYNTHETIC DEMO EVALUATION" if mp.get("is_synthetic_eval") else "LOCAL / IMPORTED DATASET EVALUATION"
        elements.append(
            Paragraph(
                f"<b>{mp.get('model_name')}</b> ({eval_label}) — Precision: {metrics.get('precision', 'N/A')}, "
                f"Recall: {metrics.get('recall', 'N/A')}, F1: {metrics.get('f1_score', 'N/A')}, "
                f"FPR: {metrics.get('false_positive_rate', 'N/A')}.<br/>"
                f"<i>Limitations:</i> {mp.get('limitations', '')}",
                sub_style,
            )
        )

    elements.append(Spacer(1, 10))
    elements.append(Paragraph("5. Top Maintenance Recommendations", h2_style))
    for rec in summary.get("recommendations", [])[:6]:
        elements.append(
            Paragraph(
                f"• <b>[{rec['priority'].upper()}] {rec['machine_id']}:</b> {rec['title']} — <i>{rec['expected_impact']}</i>",
                sub_style,
            )
        )

    doc.build(elements)
    return buf.getvalue()
