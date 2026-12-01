from __future__ import annotations

import io


def test_health_and_demo_dashboard_flow(client) -> None:
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["active_data_mode"] == "demo"
    assert body["local_monitoring_enabled"] is False

    dash = client.get("/api/dashboard?data_source=demo")
    assert dash.status_code == 200
    d = dash.json()
    assert d["machines_monitored"] == 9
    assert d["active_incidents_count"] >= 2
    assert len(d["recent_telemetry_series"]) >= 10


def test_machines_incidents_and_investigation_update(client) -> None:
    machines_resp = client.get("/api/machines?data_source=demo&status=critical")
    assert machines_resp.status_code == 200
    assert len(machines_resp.json()) >= 1

    incidents_resp = client.get("/api/incidents?data_source=demo")
    assert incidents_resp.status_code == 200
    incidents = incidents_resp.json()
    assert len(incidents) >= 2

    inc_id = incidents[0]["id"]
    detail_resp = client.get(f"/api/incidents/{inc_id}")
    assert detail_resp.status_code == 200
    detail = detail_resp.json()
    assert detail["investigation"] is not None
    assert len(detail["investigation"]["possible_explanations_json"]) >= 2

    patch_resp = client.patch(
        f"/api/incidents/{inc_id}",
        json={"status": "resolved", "resolution_notes": "Cleared orphaned container.", "confirmed_cause": "Memory leak"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["epistemic_label"] == "user_confirmed"


def test_simulator_insights_topology_reports_and_feedback(client) -> None:
    sim_resp = client.post(
        "/api/simulator/run",
        json={
            "machine_id": "ws-201-04",
            "additional_memory_gb": 16.0,
            "workload_reduction_pct": 25.0,
            "disk_cleanup_pct": 10.0,
            "scheduled_maintenance": True,
        },
    )
    assert sim_resp.status_code == 200
    sim = sim_resp.json()
    assert sim["epistemic_status"] == "simulated"
    assert sim["estimated_risk_after"] < sim["estimated_risk_before"]
    assert len(sim["documented_assumptions"]) >= 3

    insights = client.get("/api/insights?data_source=demo").json()
    assert insights["model_version"]["is_synthetic_eval"] is True
    assert insights["log_nlp_summary"]["total_logs"] > 0

    topo = client.get("/api/topology?data_source=demo").json()
    statuses = {e["epistemic_status"] for e in topo["edges"]}
    assert "confirmed" in statuses
    assert "inferred" in statuses

    rep = client.post("/api/reports/generate", json={"title": "Test Audit", "data_source": "demo"}).json()
    csv_export = client.get(f"/api/reports/{rep['id']}/export?format=csv")
    assert csv_export.status_code == 200
    assert b"LabSense Diagnostic Report" in csv_export.content

    pdf_export = client.get(f"/api/reports/{rep['id']}/export?format=pdf")
    assert pdf_export.status_code == 200
    assert pdf_export.content.startswith(b"%PDF")

    inc_id = client.get("/api/incidents?data_source=demo").json()[0]["id"]
    fb = client.post(
        "/api/feedback",
        json={
            "incident_id": inc_id,
            "explanation_useful": "yes",
            "action_attempted": "yes",
            "issue_improved": "improved",
            "cause_confirmed": "inconclusive",
            "confirmed_cause_label": "",
            "maintenance_notes": "Restarted daemon and verified memory dropped cleanly.",
        },
    )
    assert fb.status_code == 201
    fb_id = fb.json()["id"]
    assert fb.json()["used_for_calibration"] is False

    # Governance rejection if trying to promote without verified_curated
    bad_gov = client.patch(
        f"/api/feedback/{fb_id}/governance",
        json={"quality_status": "pending_review", "promote_to_calibration": True},
    )
    assert bad_gov.status_code == 400


def test_local_opt_in_and_csv_import_validation(client) -> None:
    # Local capture blocked while opt-in is false
    blocked = client.post("/api/telemetry/local/snapshot")
    assert blocked.status_code == 403

    # Enable opt-in local monitoring and capture real psutil snapshot
    client.patch("/api/settings", json={"local_monitoring_enabled": True, "active_data_mode": "local"})
    captured = client.post("/api/telemetry/local/snapshot")
    assert captured.status_code == 200
    assert captured.json()["records_valid"] == 1

    # Reject non-csv upload
    bad_file = client.post(
        "/api/telemetry/import-csv",
        files={"file": ("evil.exe", io.BytesIO(b"MZ"), "application/octet-stream")},
    )
    assert bad_file.status_code == 400

    # Valid CSV upload pipeline -> ML -> Dashboard
    tpl = client.get("/api/telemetry/csv-template").content
    good_csv = client.post(
        "/api/telemetry/import-csv",
        files={"file": ("lab.csv", io.BytesIO(tpl), "text/csv")},
    )
    assert good_csv.status_code == 200
    assert good_csv.json()["records_valid"] == 8
    assert "csv-node-01" in good_csv.json()["machines_registered"]
