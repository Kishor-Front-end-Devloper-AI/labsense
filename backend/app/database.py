"""Small SQLite persistence layer; no telemetry leaves this service by default."""
from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path


DB_PATH = Path(os.getenv("LABSENSE_DB", "data/labsense.db"))


def connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    return db


@contextmanager
def connection():
    db=connect()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def init_db() -> None:
    with connection() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS machines (
          id TEXT PRIMARY KEY, name TEXT NOT NULL, room TEXT NOT NULL DEFAULT 'Unassigned',
          os TEXT NOT NULL DEFAULT 'Unknown', source TEXT NOT NULL DEFAULT 'synthetic-demo',
          created_at TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS telemetry (
          id INTEGER PRIMARY KEY AUTOINCREMENT, machine_id TEXT NOT NULL REFERENCES machines(id),
          observed_at TEXT NOT NULL, cpu REAL, memory REAL, disk REAL, network_rx REAL DEFAULT 0,
          network_tx REAL DEFAULT 0, latency REAL, uptime REAL, disk_read REAL DEFAULT 0,
          disk_write REAL DEFAULT 0, source TEXT NOT NULL,
          UNIQUE(machine_id, observed_at, source)
        );
        CREATE INDEX IF NOT EXISTS telemetry_machine_time ON telemetry(machine_id, observed_at);
        CREATE TABLE IF NOT EXISTS incidents (
          id TEXT PRIMARY KEY, machine_id TEXT NOT NULL REFERENCES machines(id), title TEXT NOT NULL,
          severity TEXT NOT NULL, status TEXT NOT NULL, summary TEXT NOT NULL, possible_cause TEXT NOT NULL,
          detected_at TEXT NOT NULL, resolved_at TEXT
        );
        CREATE TABLE IF NOT EXISTS feedback (
          id INTEGER PRIMARY KEY AUTOINCREMENT, incident_id TEXT, machine_id TEXT,
          action TEXT NOT NULL, improved INTEGER NOT NULL, useful INTEGER NOT NULL,
          notes TEXT NOT NULL DEFAULT '', resolution_status TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS settings (
          key TEXT PRIMARY KEY, value TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS model_versions (
          id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, version TEXT NOT NULL,
          metadata TEXT NOT NULL, trained_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS users (
          id TEXT PRIMARY KEY, email TEXT NOT NULL COLLATE NOCASE UNIQUE,
          display_name TEXT NOT NULL, password_hash TEXT NOT NULL,
          role TEXT NOT NULL CHECK(role IN ('admin','staff')),
          active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS login_failures (
          subject_hash TEXT NOT NULL, occurred_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS login_failures_subject_time ON login_failures(subject_hash, occurred_at);
        CREATE TABLE IF NOT EXISTS sessions (
          id INTEGER PRIMARY KEY AUTOINCREMENT, user_id TEXT NOT NULL REFERENCES users(id),
          token_hash TEXT NOT NULL UNIQUE, created_at TEXT NOT NULL, expires_at TEXT NOT NULL,
          revoked_at TEXT
        );
        CREATE INDEX IF NOT EXISTS sessions_user ON sessions(user_id);
        CREATE TABLE IF NOT EXISTS invitations (
          id TEXT PRIMARY KEY, token_hash TEXT NOT NULL UNIQUE,
          created_by TEXT NOT NULL REFERENCES users(id), created_at TEXT NOT NULL,
          expires_at TEXT NOT NULL, used_at TEXT
        );
        CREATE TABLE IF NOT EXISTS device_tokens (
          id TEXT PRIMARY KEY, machine_id TEXT NOT NULL REFERENCES machines(id),
          token_hash TEXT NOT NULL UNIQUE, created_at TEXT NOT NULL,
          last_used_at TEXT, revoked_at TEXT
        );
        CREATE INDEX IF NOT EXISTS device_tokens_machine ON device_tokens(machine_id);
        """)
        machine_columns = {item["name"] for item in db.execute("PRAGMA table_info(machines)").fetchall()}
        if "active" not in machine_columns:
            db.execute("ALTER TABLE machines ADD COLUMN active INTEGER NOT NULL DEFAULT 1")
        demo_config = os.getenv("LABSENSE_DEMO")
        demo_enabled = (demo_config or "false").lower() == "true"
        defaults = {
          "demo_mode": demo_enabled, "collection_interval_seconds": 60, "retention_days": 90,
          "anomaly_sensitivity": 3.5, "low_confidence_cutoff": 0.58,
        }
        for key, value in defaults.items():
            db.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)", (key, json.dumps(value)))
        db.execute("UPDATE settings SET value=? WHERE key='demo_mode'", (json.dumps(demo_enabled),))
        if demo_enabled and not db.execute("SELECT 1 FROM machines LIMIT 1").fetchone():
            _seed_demo(db)


def _seed_demo(db: sqlite3.Connection) -> None:
    now = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    hosts = [
      ("pc-101", "Orion-01", "North / A1", "Windows 11"), ("pc-102", "Orion-02", "North / A1", "Windows 11"),
      ("pc-103", "Orion-03", "North / A1", "Ubuntu 24.04"), ("pc-104", "Lyra-01", "South / B2", "Windows 11"),
      ("pc-105", "Lyra-02", "South / B2", "Ubuntu 24.04"), ("pc-106", "Lyra-03", "South / B2", "Windows 10"),
      ("pc-107", "Vega-01", "East / C1", "Ubuntu 24.04"), ("pc-108", "Vega-02", "East / C1", "Windows 11"),
      ("pc-109", "Vega-03", "East / C1", "Windows 11"),
    ]
    db.executemany("INSERT INTO machines(id,name,room,os,source,created_at) VALUES(?,?,?,?,?,?)",
      [(i,n,r,o,"synthetic-demo",now.isoformat()) for i,n,r,o in hosts])
    samples = []
    for index, (machine_id, *_rest) in enumerate(hosts):
        for step in range(72):
            mins = 5 * (71-step)
            phase = (step * 0.41) + index * 1.7
            cpu = 29 + (index % 3) * 5 + 8 * __import__("math").sin(phase)
            memory = 44 + (index % 4) * 4 + 5 * __import__("math").sin(phase * .45)
            disk = 38 + index * 2.1 + step * .035
            latency = 12 + (index % 3) * 4 + 2 * __import__("math").sin(phase * .6)
            if index == 3 and step > 54:
                cpu += 44 * (step - 54) / 17
            if index == 4 and step > 61:
                memory += 43 * (step - 61) / 10
            if index == 6 and step > 58:
                latency += 48 * (step - 58) / 14
            samples.append((machine_id, (now-timedelta(minutes=mins)).isoformat(), round(min(cpu,99),2),
              round(min(memory,99),2), round(min(disk,99),2), 3_200_000+index*200_000,
              1_700_000+index*150_000, round(latency,2), 86_400*12+step*300,
              8_000_000+step*2500, 5_000_000+step*1700, "synthetic-demo"))
    db.executemany("""INSERT INTO telemetry(machine_id,observed_at,cpu,memory,disk,network_rx,network_tx,
      latency,uptime,disk_read,disk_write,source) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""", samples)
    incidents = [
      ("INC-204", "pc-104", "CPU pressure during session startup", "high", "investigating",
       "CPU use rose quickly during the last lab session. Other resource signals remain moderate.",
       "A workload or scheduled process may be competing for CPU time.", (now-timedelta(minutes=75)).isoformat(), None),
      ("INC-203", "pc-105", "Memory use is trending upward", "medium", "open",
       "Memory use is higher than the machine's recent baseline and continues to climb.",
       "A long-running application may be retaining more memory than usual.", (now-timedelta(minutes=110)).isoformat(), None),
      ("INC-198", "pc-107", "Network response recovered", "low", "resolved",
       "Network latency briefly increased. The latest observations are closer to baseline.",
       "A temporary link or shared-network slowdown is one possible explanation.", (now-timedelta(hours=8)).isoformat(), (now-timedelta(hours=7)).isoformat()),
    ]
    db.executemany("INSERT INTO incidents VALUES(?,?,?,?,?,?,?,?,?)", incidents)


def rows(sql: str, values: tuple = ()) -> list[dict]:
    with connection() as db:
        return [dict(row) for row in db.execute(sql, values).fetchall()]


def row(sql: str, values: tuple = ()) -> dict | None:
    with connection() as db:
        item = db.execute(sql, values).fetchone()
        return dict(item) if item else None
