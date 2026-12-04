"""Password and session helpers for LabSense staff access."""
from __future__ import annotations

import base64
import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta, timezone

from .database import row

SESSION_HOURS = 12
EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def iso_now() -> str:
    return now_utc().isoformat()


def normalize_email(value: str) -> str:
    email = value.strip().casefold()
    if len(email) > 254 or not EMAIL_RE.fullmatch(email):
        raise ValueError("Enter a valid email address.")
    return email


def validate_password(value: str) -> str:
    if len(value) < 12 or len(value) > 128:
        raise ValueError("Use a password between 12 and 128 characters.")
    return value


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    derived = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**15, r=8, p=1, dklen=64)
    return "$scrypt$32768$8$1$" + base64.urlsafe_b64encode(salt).decode() + "$" + base64.urlsafe_b64encode(derived).decode()


def verify_password(password: str, encoded: str) -> bool:
    try:
        scheme, algorithm, n, r, p, salt_text, expected_text = encoded.split("$", 6)
        if scheme or algorithm != "scrypt" or (int(n), int(r), int(p)) != (32768, 8, 1):
            return False
        salt = base64.urlsafe_b64decode(salt_text.encode())
        expected = base64.urlsafe_b64decode(expected_text.encode())
        actual = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=int(n), r=int(r), p=int(p), dklen=len(expected))
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError, MemoryError):
        return False


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_session(db, user_id: str) -> str:
    token = secrets.token_urlsafe(32)
    now = now_utc()
    db.execute("DELETE FROM sessions WHERE expires_at <= ? OR revoked_at IS NOT NULL", (now.isoformat(),))
    db.execute(
        "INSERT INTO sessions(user_id,token_hash,created_at,expires_at) VALUES(?,?,?,?)",
        (user_id, token_hash(token), now.isoformat(), (now + timedelta(hours=SESSION_HOURS)).isoformat()),
    )
    return token


def session_user(token: str) -> dict | None:
    return row(
        """SELECT u.id,u.email,u.display_name,u.role,u.active,s.id AS session_id,s.token_hash,s.expires_at
           FROM sessions s JOIN users u ON u.id=s.user_id
           WHERE s.token_hash=? AND s.revoked_at IS NULL AND s.expires_at>? AND u.active=1""",
        (token_hash(token), iso_now()),
    )


def staff_view(user: dict) -> dict:
    return {"id": user["id"], "email": user["email"], "display_name": user["display_name"], "role": user["role"]}
