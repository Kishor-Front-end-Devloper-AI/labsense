from __future__ import annotations

import csv
import hashlib
import hmac
import io
import json
import os
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, PlainTextResponse
from pydantic import BaseModel, Field

from .auth import create_session, hash_password, normalize_email, session_user, staff_view, token_hash, validate_password, verify_password
from .analytics import anomaly_flags, investigation, risk_for, summarize_log, train_risk_model
from .database import connection, init_db, row, rows
from .simulator import compare

init_db()
stored_model=row("SELECT metadata FROM model_versions ORDER BY id DESC LIMIT 1")
MODEL=json.loads(stored_model["metadata"]) if stored_model else train_risk_model()

app=FastAPI(title="LabSense API", version="1.0.0", description="Local-first, explainable computer lab monitoring API.")
origins=[value.strip() for value in os.getenv("LABSENSE_CORS_ORIGINS","http://localhost:5173,http://127.0.0.1:5173,http://localhost:8080,http://127.0.0.1:8080").split(",") if value.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET","POST","PATCH","DELETE","OPTIONS"], allow_headers=["Content-Type","Authorization","X-Agent-Token"])

PUBLIC_ROUTES = {
    ("GET", "/api/health"), ("GET", "/api/auth/status"),
    ("POST", "/api/auth/setup"), ("POST", "/api/auth/login"),
    ("POST", "/api/auth/invitations/accept"), ("POST", "/api/telemetry/ingest"),
}


@app.middleware("http")
async def require_staff_session(request: Request, call_next):
    path = request.url.path
    public_docs = path in {"/docs", "/openapi.json", "/redoc"}
    if request.method == "OPTIONS" or public_docs or (request.method, path) in PUBLIC_ROUTES:
        return await call_next(request)
    authorization = request.headers.get("authorization", "")
    scheme, _, token = authorization.partition(" ")
    user = session_user(token.strip()) if scheme.casefold() == "bearer" and token.strip() else None
    if not user:
        return JSONResponse({"detail": "Sign in to access this workspace."}, status_code=401, headers={"WWW-Authenticate": "Bearer"})
    request.state.user = user
    return await call_next(request)


def _staff(request: Request) -> dict:
    user = getattr(request.state, "user", None)
    if not user:
        raise HTTPException(401, "Sign in to continue.")
    return user


def _admin(request: Request) -> dict:
    user = _staff(request)
    if user["role"] != "admin":
        raise HTTPException(403, "A workspace administrator is required for this action.")
    return user


class Ingest(BaseModel):
    machine_id: str | None = None
    machine_name: str = Field(min_length=1,max_length=80)
    room: str = Field(default="Unassigned",max_length=100)
    os: str = Field(default="Unknown",max_length=100)
    observed_at: datetime | None = None
    cpu: float = Field(ge=0,le=100)
    memory: float = Field(ge=0,le=100)
    disk: float = Field(ge=0,le=100)
    network_rx: float = Field(default=0,ge=0)
    network_tx: float = Field(default=0,ge=0)
    latency: float | None = Field(default=None,ge=0)
    uptime: float = Field(default=0,ge=0)
    disk_read: float = Field(default=0,ge=0)
    disk_write: float = Field(default=0,ge=0)
    source: str = Field(default="local-agent",pattern="^(local-agent|csv-import)$")


class SimulationRequest(BaseModel):
    machine_id: str
    intervention: str
    workload_reduction: float = Field(default=20,ge=0,le=60)


class FeedbackRequest(BaseModel):
    incident_id: str | None = None
    machine_id: str | None = None
    action: str = Field(min_length=2,max_length=400)
    improved: bool
    useful: bool
    notes: str = Field(default="",max_length=2000)
    resolution_status: str = Field(default="monitoring",pattern="^(open|monitoring|resolved)$")


class SettingsUpdate(BaseModel):
    collection_interval_seconds: int | None = Field(default=None,ge=15,le=3600)
    retention_days: int | None = Field(default=None,ge=1,le=3650)
    anomaly_sensitivity: float | None = Field(default=None,ge=1.5,le=8)
    low_confidence_cutoff: float | None = Field(default=None,ge=.5,le=.95)


class SetupRequest(BaseModel):
    bootstrap_token: str = Field(min_length=32, max_length=512)
    email: str = Field(min_length=3, max_length=254)
    display_name: str = Field(min_length=2, max_length=100)
    password: str = Field(min_length=12, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class InvitationAccept(BaseModel):
    token: str = Field(min_length=32, max_length=512)
    email: str = Field(min_length=3, max_length=254)
    display_name: str = Field(min_length=2, max_length=100)
    password: str = Field(min_length=12, max_length=128)


class DeviceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    room: str = Field(default="Unassigned", max_length=100)


class InvitationCreate(BaseModel):
    expires_hours: int = Field(default=72, ge=1, le=168)


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=12, max_length=128)


def _latest(machine_id: str) -> dict:
    found=row("SELECT * FROM telemetry WHERE machine_id=? ORDER BY observed_at DESC LIMIT 1",(machine_id,))
    return found or {}


def _machine(machine: dict) -> dict:
    latest=_latest(machine["id"])
    score=max(float(latest.get(k) or 0) for k in ("cpu","memory","disk")) if latest else 0
    latency=latest.get("latency")
    observed_at=latest.get("observed_at")
    stale_after=max(300, int(_settings().get("collection_interval_seconds",60))*3)
    is_offline=not observed_at
    if observed_at:
        try:
            observed=datetime.fromisoformat(observed_at.replace("Z","+00:00"))
            if observed.tzinfo is None: observed=observed.replace(tzinfo=timezone.utc)
            is_offline=(datetime.now(timezone.utc)-observed.astimezone(timezone.utc)).total_seconds()>stale_after
        except (ValueError, TypeError):
            is_offline=True
    status="offline" if is_offline else "attention" if score>=85 or float(latency or 0)>=80 else "watch" if score>=70 or float(latency or 0)>=50 else "healthy"
    network_status="Not measured" if latency is None else "Slow" if latency>=80 else "Degraded" if latency>=50 else "Stable"
    return {**machine,"status":status,"cpu":latest.get("cpu"),"memory":latest.get("memory"),"disk":latest.get("disk"),
      "latency":latency,"network_status":network_status,"uptime":latest.get("uptime"),"observed_at":observed_at,
      "last_seen":observed_at,"is_online":not is_offline,"data_source":latest.get("source",machine.get("source"))}


def _all_machines(search: str="", status: str="") -> list[dict]:
    items=[_machine(m) for m in rows("SELECT * FROM machines WHERE active=1 ORDER BY name")]
    demo_setting=row("SELECT value FROM settings WHERE key='demo_mode'")
    if demo_setting and not json.loads(demo_setting["value"]):
        items=[m for m in items if m["source"]!="synthetic-demo"]
    if search:
        q=search.casefold(); items=[m for m in items if q in m["name"].casefold() or q in m["room"].casefold() or q in m["id"].casefold()]
    if status: items=[m for m in items if m["status"]==status]
    return items


def _visible_machine_ids() -> set[str]:
    return {machine["id"] for machine in _all_machines()}


def _settings() -> dict:
    return {item["key"]:json.loads(item["value"]) for item in rows("SELECT key,value FROM settings")}


@app.get("/api/health")
def health():
    return {"status":"ok","service":"labsense-api","database":"sqlite","time":datetime.now(timezone.utc).isoformat()}


@app.get("/api/auth/status")
def auth_status():
    user_count=row("SELECT COUNT(*) AS total FROM users")
    bootstrap=os.getenv("LABSENSE_BOOTSTRAP_TOKEN","")
    return {"setup_required":int(user_count["total"])==0,"bootstrap_configured":len(bootstrap)>=32}


@app.post("/api/auth/setup",status_code=201)
def setup_workspace(payload: SetupRequest):
    bootstrap=os.getenv("LABSENSE_BOOTSTRAP_TOKEN","")
    if len(bootstrap)<32:
        raise HTTPException(503,"The workspace bootstrap secret has not been configured by its deployer.")
    if not hmac.compare_digest(payload.bootstrap_token,bootstrap):
        raise HTTPException(401,"The setup code is not valid.")
    try:
        email=normalize_email(payload.email)
        password=validate_password(payload.password)
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from exc
    display_name=payload.display_name.strip()
    if len(display_name)<2:
        raise HTTPException(422,"Enter your name.")
    user_id=str(uuid.uuid4())
    try:
        with connection() as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT 1 FROM users LIMIT 1").fetchone():
                raise HTTPException(409,"Workspace setup has already been completed.")
            db.execute("INSERT INTO users(id,email,display_name,password_hash,role,created_at) VALUES(?,?,?,?,?,?)",
              (user_id,email,display_name,hash_password(password),"admin",datetime.now(timezone.utc).isoformat()))
            token=create_session(db,user_id)
    except HTTPException:
        raise
    return {"token":token,"user":{"id":user_id,"email":email,"display_name":display_name,"role":"admin"}}


@app.post("/api/auth/login")
def login(payload: LoginRequest):
    try:
        email=normalize_email(payload.email)
    except ValueError:
        email=payload.email.strip().casefold()
    subject_hash=hashlib.sha256(email.encode("utf-8")).hexdigest()
    now=datetime.now(timezone.utc)
    cutoff=(now-timedelta(minutes=15)).isoformat()
    with connection() as db:
        db.execute("DELETE FROM login_failures WHERE occurred_at<?",(cutoff,))
        failures=db.execute("SELECT COUNT(*) FROM login_failures WHERE subject_hash=? AND occurred_at>=?",(subject_hash,cutoff)).fetchone()[0]
    if failures>=8:
        raise HTTPException(429,"Too many unsuccessful sign-in attempts. Try again in 15 minutes.",headers={"Retry-After":"900"})
    user=row("SELECT * FROM users WHERE email=? AND active=1",(email,))
    if not user or not verify_password(payload.password,user["password_hash"]):
        with connection() as db:
            db.execute("INSERT INTO login_failures(subject_hash,occurred_at) VALUES(?,?)",(subject_hash,now.isoformat()))
        raise HTTPException(401,"Email or password is incorrect.")
    with connection() as db:
        db.execute("DELETE FROM login_failures WHERE subject_hash=?",(subject_hash,))
        token=create_session(db,user["id"])
    return {"token":token,"user":staff_view(user)}


@app.get("/api/auth/me")
def auth_me(request: Request):
    return {"user":staff_view(_staff(request))}


@app.post("/api/auth/logout")
def logout(request: Request):
    user=_staff(request)
    with connection() as db:
        db.execute("UPDATE sessions SET revoked_at=? WHERE id=?",(datetime.now(timezone.utc).isoformat(),user["session_id"]))
    return {"ok":True}


@app.patch("/api/auth/password")
def change_password(payload: PasswordChange,request: Request):
    user=_staff(request)
    stored=row("SELECT password_hash FROM users WHERE id=?",(user["id"],))
    if not stored or not verify_password(payload.current_password,stored["password_hash"]):
        raise HTTPException(401,"Current password is incorrect.")
    try:
        password=validate_password(payload.new_password)
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from exc
    now=datetime.now(timezone.utc).isoformat()
    with connection() as db:
        db.execute("UPDATE users SET password_hash=? WHERE id=?",(hash_password(password),user["id"]))
        db.execute("UPDATE sessions SET revoked_at=? WHERE user_id=? AND id<>? AND revoked_at IS NULL",(now,user["id"],user["session_id"]))
    return {"ok":True,"message":"Password changed. Other active sessions were signed out."}


@app.get("/api/auth/users")
def staff_users(request: Request):
    _admin(request)
    return {"items":[{"id":u["id"],"email":u["email"],"display_name":u["display_name"],"role":u["role"],"active":bool(u["active"]),"created_at":u["created_at"]} for u in rows("SELECT * FROM users ORDER BY created_at") ]}


@app.post("/api/auth/invitations",status_code=201)
def create_invitation(payload: InvitationCreate,request: Request):
    user=_admin(request)
    raw_token=secrets.token_urlsafe(32)
    now=datetime.now(timezone.utc)
    expires=now+timedelta(hours=payload.expires_hours)
    invitation_id=str(uuid.uuid4())
    with connection() as db:
        db.execute("INSERT INTO invitations(id,token_hash,created_by,created_at,expires_at) VALUES(?,?,?,?,?)",
          (invitation_id,token_hash(raw_token),user["id"],now.isoformat(),expires.isoformat()))
    return {"token":raw_token,"expires_at":expires.isoformat(),"id":invitation_id}


@app.post("/api/auth/invitations/accept",status_code=201)
def accept_invitation(payload: InvitationAccept):
    try:
        email=normalize_email(payload.email)
        password=validate_password(payload.password)
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from exc
    display_name=payload.display_name.strip()
    if len(display_name)<2:
        raise HTTPException(422,"Enter your name.")
    now=datetime.now(timezone.utc)
    user_id=str(uuid.uuid4())
    with connection() as db:
        db.execute("BEGIN IMMEDIATE")
        invitation=db.execute("SELECT * FROM invitations WHERE token_hash=? AND used_at IS NULL AND expires_at>?",
          (token_hash(payload.token),now.isoformat())).fetchone()
        if not invitation:
            raise HTTPException(400,"This staff invitation is invalid, expired, or already used.")
        if db.execute("SELECT 1 FROM users WHERE email=?",(email,)).fetchone():
            raise HTTPException(409,"An account with this email already exists.")
        db.execute("INSERT INTO users(id,email,display_name,password_hash,role,created_at) VALUES(?,?,?,?,?,?)",
          (user_id,email,display_name,hash_password(password),"staff",now.isoformat()))
        changed=db.execute("UPDATE invitations SET used_at=? WHERE id=? AND used_at IS NULL",(now.isoformat(),invitation["id"]))
        if changed.rowcount!=1:
            raise HTTPException(409,"This staff invitation has already been used.")
        session_token=create_session(db,user_id)
    return {"token":session_token,"user":{"id":user_id,"email":email,"display_name":display_name,"role":"staff"}}


@app.delete("/api/auth/users/{user_id}")
def deactivate_staff(user_id: str,request: Request):
    admin=_admin(request)
    if user_id==admin["id"]:
        raise HTTPException(400,"You cannot deactivate your own administrator account.")
    target=row("SELECT id,role,active FROM users WHERE id=?",(user_id,))
    if not target:
        raise HTTPException(404,"Staff account not found.")
    if target["role"]=="admin" and target["active"]:
        count=row("SELECT COUNT(*) AS total FROM users WHERE role='admin' AND active=1")
        if int(count["total"])<=1:
            raise HTTPException(409,"At least one active administrator must remain.")
    now=datetime.now(timezone.utc).isoformat()
    with connection() as db:
        db.execute("UPDATE users SET active=0 WHERE id=?",(user_id,))
        db.execute("UPDATE sessions SET revoked_at=? WHERE user_id=? AND revoked_at IS NULL",(now,user_id))
    return {"ok":True}


@app.get("/api/overview")
def overview():
    machines=_all_machines()
    visible_ids=_visible_machine_ids()
    incidents=[i for i in rows("SELECT * FROM incidents ORDER BY detected_at DESC") if i["machine_id"] in visible_ids][:20]
    active=[i for i in incidents if i["status"]!="resolved"]
    attention=[m for m in machines if m["status"]=="attention"]
    # Round timestamps into stable five-minute buckets for readable, comparable trends.
    trend=rows("""SELECT substr(observed_at,1,15)||'0' AS time, round(avg(cpu),1) cpu,
       round(avg(memory),1) memory, round(avg(disk),1) disk
       FROM telemetry WHERE observed_at >= datetime('now','-24 hours') AND source!='synthetic-demo'
       GROUP BY time ORDER BY time""")
    activity=[{"id":i["id"],"kind":"incident","title":i["title"],"detail":i["summary"],"time":i["detected_at"],"severity":i["severity"]} for i in incidents[:5]]
    return {"summary":{"machines":len(machines),"online":sum(m["is_online"] for m in machines),"offline":sum(not m["is_online"] for m in machines),"healthy":sum(m["status"]=="healthy" for m in machines),
      "watch":sum(m["status"]=="watch" for m in machines),"attention":len(attention),"active_incidents":len(active),
      "health":round(100-100*len(attention)/len(machines)) if machines else None} ,"machines":machines,"incidents":incidents[:5],
      "trend":trend,"activity":activity,"data_source":"Only registered computers and their received snapshots are shown."}


@app.post("/api/machines",status_code=201)
def create_machine(payload: DeviceCreate,request: Request):
    admin=_admin(request)
    name=payload.name.strip()
    room=payload.room.strip() or "Unassigned"
    if not name:
        raise HTTPException(422,"Enter a device name.")
    machine_id="lab-"+uuid.uuid4().hex[:12]
    raw_token=secrets.token_urlsafe(32)
    now=datetime.now(timezone.utc).isoformat()
    with connection() as db:
        db.execute("INSERT INTO machines(id,name,room,os,source,created_at,active) VALUES(?,?,?,?,?,?,1)",
          (machine_id,name,room,"Pending enrollment","local-agent",now))
        db.execute("INSERT INTO device_tokens(id,machine_id,token_hash,created_at) VALUES(?,?,?,?)",
          (str(uuid.uuid4()),machine_id,token_hash(raw_token),now))
    return {"machine":_machine(row("SELECT * FROM machines WHERE id=?",(machine_id,))),"token":raw_token}


@app.delete("/api/machines/{machine_id}")
def deactivate_machine(machine_id: str,request: Request):
    _admin(request)
    machine=row("SELECT id FROM machines WHERE id=? AND active=1",(machine_id,))
    if not machine:
        raise HTTPException(404,"Active device not found.")
    now=datetime.now(timezone.utc).isoformat()
    with connection() as db:
        db.execute("UPDATE machines SET active=0 WHERE id=?",(machine_id,))
        db.execute("UPDATE device_tokens SET revoked_at=? WHERE machine_id=? AND revoked_at IS NULL",(now,machine_id))
    return {"ok":True,"message":"Device access has been revoked. Its historical observations are retained."}


@app.get("/api/machines")
def machines(search: str="",status: str=""):
    if status and status not in ("healthy","watch","attention","offline"): raise HTTPException(400,"Unknown machine status.")
    return {"items":_all_machines(search,status)}


@app.get("/api/machines/{machine_id}")
def machine_detail(machine_id: str):
    machine=row("SELECT * FROM machines WHERE id=? AND active=1",(machine_id,))
    if not machine: raise HTTPException(404,"Machine not found.")
    latest=_machine(machine)
    history=rows("SELECT * FROM telemetry WHERE machine_id=? ORDER BY observed_at DESC LIMIT 144",(machine_id,))[::-1]
    incidents=rows("SELECT * FROM incidents WHERE machine_id=? ORDER BY detected_at DESC",(machine_id,))
    return {"machine":latest,"history":history,"incidents":incidents,
      "anomalies":anomaly_flags(history,_settings().get("anomaly_sensitivity",3.5)),
      "risk":risk_for({**history[-1],"sample_count":len(history)},MODEL,_settings().get("low_confidence_cutoff",0.58)) if history else None,
      "dependencies":[{"id":"network-core","name":"Shared network","relationship":"connects through"},
        {"id":"lab-image","name":"Lab image service","relationship":"uses"}],
      "source_note":"Samples retain their source. A machine may have synthetic, imported, or local-agent observations."}


@app.get("/api/incidents")
def incidents(search: str="",status: str="",severity: str=""):
    visible_ids=_visible_machine_ids()
    result=[i for i in rows("""SELECT i.*,m.name machine_name,m.room FROM incidents i JOIN machines m ON m.id=i.machine_id ORDER BY i.detected_at DESC""") if i["machine_id"] in visible_ids]
    if search:
        q=search.casefold(); result=[i for i in result if q in i["title"].casefold() or q in i["machine_name"].casefold() or q in i["id"].casefold()]
    if status: result=[i for i in result if i["status"]==status]
    if severity: result=[i for i in result if i["severity"]==severity]
    return {"items":result}


@app.get("/api/incidents/{incident_id}")
def incident_detail(incident_id: str):
    incident=row("SELECT * FROM incidents WHERE id=?",(incident_id,))
    if not incident: raise HTTPException(404,"Incident not found.")
    machine=row("SELECT * FROM machines WHERE id=?",(incident["machine_id"],))
    if not machine or machine["id"] not in _visible_machine_ids(): raise HTTPException(404,"Incident not found.")
    history=rows("SELECT * FROM telemetry WHERE machine_id=? AND observed_at>=? ORDER BY observed_at",(machine["id"],incident["detected_at"]))
    if len(history)<8: history=rows("SELECT * FROM telemetry WHERE machine_id=? ORDER BY observed_at DESC LIMIT 36",(machine["id"],))[::-1]
    return investigation(incident,_machine(machine),history,MODEL,_settings().get("low_confidence_cutoff",0.58))


@app.get("/api/insights")
def insights():
    settings=_settings(); items=[]
    for machine in _all_machines():
        history=rows("SELECT * FROM telemetry WHERE machine_id=? ORDER BY observed_at DESC LIMIT 36",(machine["id"],))[::-1]
        for anomaly in anomaly_flags(history,settings["anomaly_sensitivity"]):
            items.append({"id":f"{machine['id']}-{anomaly['metric']}","kind":"anomaly","machine_id":machine["id"],
              "machine_name":machine["name"],"severity":"medium","title":f"{anomaly['metric'].title()} differs from baseline",
              "detail":anomaly["explanation"],"time":history[-1]["observed_at"],"evidence":anomaly})
        if history:
            prediction=risk_for({**history[-1],"sample_count":len(history)},MODEL,settings.get("low_confidence_cutoff",0.58))
            items.append({"id":f"risk-{machine['id']}","kind":"risk","machine_id":machine["id"],"machine_name":machine["name"],
              "severity":"high" if prediction["label"]=="Elevated" else "low","title":f"{prediction['label']} resource-event estimate",
              "detail":f"{prediction['probability']:.0%} estimated chance in the {prediction['event_window']}; confidence {prediction['confidence']:.0%}.",
              "time":history[-1]["observed_at"],"prediction":prediction})
    version=row("SELECT version,trained_at,metadata FROM model_versions ORDER BY id DESC LIMIT 1")
    return {"items":items,"model":{"name":"Resource event logistic baseline","version":version["version"] if version else "1.0.0",
      "trained_at":version["trained_at"] if version else None,"training_source":MODEL["data_source"],"training_rows":MODEL["training_rows"],
      "target":MODEL["label"],"limitation":"This baseline has not been evaluated on real labeled laboratory data."}}


@app.get("/api/topology")
def topology():
    machines=_all_machines()
    nodes=[{"id":m["id"],"type":"machine","label":m["name"],"status":m["status"],"room":m["room"],
      "metrics":{"cpu":m["cpu"],"memory":m["memory"],"disk":m["disk"],"latency":m["latency"]}} for m in machines]
    return {"nodes":nodes,"edges":[],"note":"Only registered devices are shown. LabSense does not scan the network or infer device-to-service connections."}


@app.post("/api/simulations")
def simulate(request: SimulationRequest):
    machine=next((m for m in _all_machines() if m["id"]==request.machine_id),None)
    if not machine: raise HTTPException(404,"Machine not found.")
    if not machine.get("cpu"): raise HTTPException(422,"This machine has no telemetry to simulate.")
    try: return compare(machine,request.intervention,request.workload_reduction)
    except ValueError as exc: raise HTTPException(422,str(exc)) from exc


@app.get("/api/reports/summary")
def report_summary():
    visible_ids=_visible_machine_ids()
    return {"overview":overview(),"incidents":[i for i in rows("SELECT i.*,m.name machine_name FROM incidents i JOIN machines m ON m.id=i.machine_id ORDER BY detected_at DESC") if i["machine_id"] in visible_ids],
      "feedback":rows("SELECT * FROM feedback ORDER BY created_at DESC"),"model":{"name":"Resource event logistic baseline","source":MODEL["data_source"],"target":MODEL["label"]}}


@app.get("/api/reports/machines.csv")
def report_csv():
    output=io.StringIO(newline="")
    writer=csv.writer(output)
    writer.writerow(["machine_id","machine_name","room","status","cpu_percent","memory_percent","disk_percent","latency_ms","source","observed_at"])
    for m in _all_machines(): writer.writerow([m["id"],_csv_safe(m["name"]),_csv_safe(m["room"]),m["status"],m["cpu"],m["memory"],m["disk"],m["latency"],m["data_source"],m["observed_at"]])
    return PlainTextResponse(output.getvalue(),media_type="text/csv",headers={"Content-Disposition":"attachment; filename=labsense-machines.csv"})


def _csv_safe(value: Any) -> Any:
    if isinstance(value,str) and value.lstrip().startswith(("=","+","-","@")):
        return "'"+value
    return value


@app.get("/api/feedback")
def feedback():
    return {"items":rows("SELECT f.*,m.name machine_name FROM feedback f LEFT JOIN machines m ON m.id=f.machine_id ORDER BY f.created_at DESC")}


@app.post("/api/feedback",status_code=201)
def create_feedback(request: FeedbackRequest):
    if request.incident_id and not row("SELECT id FROM incidents WHERE id=?",(request.incident_id,)): raise HTTPException(404,"Incident not found.")
    if request.machine_id and not row("SELECT id FROM machines WHERE id=?",(request.machine_id,)): raise HTTPException(404,"Machine not found.")
    now=datetime.now(timezone.utc).isoformat()
    with connection() as db:
        cur=db.execute("INSERT INTO feedback(incident_id,machine_id,action,improved,useful,notes,resolution_status,created_at) VALUES(?,?,?,?,?,?,?,?)",
          (request.incident_id,request.machine_id,request.action,int(request.improved),int(request.useful),request.notes,request.resolution_status,now))
        feedback_id=cur.lastrowid
        if request.incident_id and request.resolution_status=="resolved": db.execute("UPDATE incidents SET status='resolved',resolved_at=? WHERE id=?",(now,request.incident_id))
    return {"id":feedback_id,"created_at":now,"message":"Feedback saved. It is kept for evaluation and does not automatically retrain the model."}


@app.get("/api/settings")
def settings():
    return _settings()


@app.patch("/api/settings")
def update_settings(payload: SettingsUpdate,request: Request):
    _admin(request)
    changes=payload.model_dump(exclude_none=True)
    with connection() as db:
        for key,value in changes.items(): db.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(key,json.dumps(value)))
    return _settings()


@app.post("/api/telemetry/ingest",status_code=201)
def ingest(request: Ingest,x_agent_token: str|None=Header(default=None)):
    if not x_agent_token:
        raise HTTPException(401,"A registered device token is required.")
    machine=row("""SELECT m.* FROM device_tokens t JOIN machines m ON m.id=t.machine_id
      WHERE t.token_hash=? AND t.revoked_at IS NULL AND m.active=1""",(token_hash(x_agent_token),))
    if not machine:
        raise HTTPException(401,"This device token is invalid or has been revoked.")
    machine_id=machine["id"]
    now=datetime.now(timezone.utc).isoformat()
    with connection() as db:
        db.execute("UPDATE machines SET os=? WHERE id=?",(request.os,machine_id))
        db.execute("UPDATE device_tokens SET last_used_at=? WHERE token_hash=?",(now,token_hash(x_agent_token)))
        db.execute("""INSERT INTO telemetry(machine_id,observed_at,cpu,memory,disk,network_rx,network_tx,latency,uptime,disk_read,disk_write,source)
          VALUES(?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(machine_id,observed_at,source) DO UPDATE SET cpu=excluded.cpu,memory=excluded.memory,disk=excluded.disk""",
          (machine_id,now,request.cpu,request.memory,request.disk,request.network_rx,request.network_tx,request.latency,request.uptime,request.disk_read,request.disk_write,"local-agent"))
        if max(request.cpu,request.memory,request.disk)>=92:
            active=db.execute("SELECT id FROM incidents WHERE machine_id=? AND status!='resolved'",(machine_id,)).fetchone()
            if not active:
                incident_id="INC-"+uuid.uuid4().hex[:6].upper()
                db.execute("INSERT INTO incidents(id,machine_id,title,severity,status,summary,possible_cause,detected_at) VALUES(?,?,?,?,?,?,?,?)",
                  (incident_id,machine_id,"Resource crossed a high-use guide level","high","open","A new observation exceeded an illustrative resource threshold.","Review the workload and confirm the observation before taking action.",now))
    return {"machine_id":machine_id,"machine_name":machine["name"],"observed_at":now,"source":"local-agent","message":"Snapshot stored."}


@app.post("/api/telemetry/import")
def import_csv(payload: dict[str,Any],request: Request):
    _admin(request)
    text=payload.get("csv")
    if not isinstance(text,str) or not text.strip() or len(text)>2_000_000: raise HTTPException(422,"Provide CSV text smaller than 2 MB.")
    reader=csv.DictReader(io.StringIO(text))
    required={"machine_name","timestamp","cpu_percent","memory_percent","disk_percent"}
    if not reader.fieldnames or not required.issubset(set(reader.fieldnames)): raise HTTPException(422,"CSV needs machine_name,timestamp,cpu_percent,memory_percent,disk_percent columns.")
    accepted=0; skipped=[]
    for line,record in enumerate(reader,start=2):
        try:
            timestamp=datetime.fromisoformat(record["timestamp"].replace("Z","+00:00"))
            if timestamp.tzinfo is None: timestamp=timestamp.replace(tzinfo=timezone.utc)
            sample=Ingest(machine_name=record["machine_name"].strip(),room=record.get("room") or "CSV import",
              os=record.get("os") or "Unknown",observed_at=timestamp,cpu=float(record["cpu_percent"]),
              memory=float(record["memory_percent"]),disk=float(record["disk_percent"]),
              network_rx=float(record.get("network_rx_bytes") or 0),network_tx=float(record.get("network_tx_bytes") or 0),
              latency=float(record.get("network_latency_ms") or 0),uptime=float(record.get("uptime_seconds") or 0),
        disk_read=float(record.get("disk_read_bytes") or 0),disk_write=float(record.get("disk_write_bytes") or 0),source="csv-import")
            ingest(sample); accepted+=1
        except Exception as exc:
            skipped.append({"line":line,"reason":str(exc)[:180]})
    return {"imported":accepted,"skipped":skipped[:100],"source":"csv-import","message":"Imported rows are stored separately by source."}


@app.post("/api/logs/analyze")
def analyze_log(payload: dict[str,Any]):
    text=payload.get("text")
    if not isinstance(text,str) or not text.strip(): raise HTTPException(422,"Paste a log entry to analyze.")
    if len(text)>20_000: raise HTTPException(413,"Keep a log sample below 20,000 characters.")
    return summarize_log(text)
