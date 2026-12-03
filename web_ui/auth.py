"""Google Sign-In & signed HttpOnly session cookie auth for Shuden Stories Web UI.

Public visitors get read-only access to the showcase, past evaluations, architecture,
and live/replayed production runs. Only allowlisted admin Google accounts can trigger
agents, Writers' Room ideation, evaluations, or creative-gate approvals.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from typing import Any

from fastapi import HTTPException, Request, Response
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token

COOKIE_NAME = "shuden_admin_session"
SESSION_TTL_SECONDS = 7 * 24 * 3600

DEFAULT_ADMIN_EMAILS = (
    "zhenyang.bai@gmail.com",
    "admin@zhenyangbai.altostrat.com",
)

# Ephemeral fallback secret if SESSION_SECRET is not provided via Secret Manager
_FALLBACK_SECRET = secrets.token_urlsafe(32)


def get_admin_emails() -> set[str]:
    raw = os.environ.get("ADMIN_EMAILS", "").strip()
    if not raw:
        return {e.lower() for e in DEFAULT_ADMIN_EMAILS}
    return {e.strip().lower() for e in raw.split(",") if e.strip()}


def get_google_client_id() -> str:
    return os.environ.get("GOOGLE_OAUTH_CLIENT_ID", "").strip()


def is_public_mode() -> bool:
    """True on Cloud Run (K_SERVICE set) or when PUBLIC_READ_ONLY=true locally."""
    flag = os.environ.get("PUBLIC_READ_ONLY", "").strip().lower()
    if flag in {"1", "true", "yes"}:
        return True
    if flag in {"0", "false", "no"}:
        return False
    return bool(os.environ.get("K_SERVICE"))


def _session_secret() -> bytes:
    return (os.environ.get("SESSION_SECRET") or _FALLBACK_SECRET).encode("utf-8")


def _sign(payload_b64: str) -> str:
    return hmac.new(_session_secret(), payload_b64.encode("ascii"), hashlib.sha256).hexdigest()


def create_session_token(email: str) -> str:
    payload = json.dumps(
        {"email": email.lower(), "exp": int(time.time()) + SESSION_TTL_SECONDS},
        separators=(",", ":"),
    ).encode("utf-8")
    b64 = base64.urlsafe_b64encode(payload).decode("ascii").rstrip("=")
    return f"{b64}.{_sign(b64)}"


def verify_session_token(token: str) -> str | None:
    if not token or "." not in token:
        return None
    b64, sig = token.rsplit(".", 1)
    if not hmac.compare_digest(_sign(b64), sig):
        return None
    try:
        pad = "=" * (-len(b64) % 4)
        data = json.loads(base64.urlsafe_b64decode(b64 + pad).decode("utf-8"))
        email = str(data.get("email") or "").lower()
        exp = int(data.get("exp") or 0)
        if exp < int(time.time()):
            return None
        if email not in get_admin_emails():
            return None
        return email
    except Exception:  # noqa: BLE001
        return None


def get_current_admin(request: Request) -> str | None:
    """Return authenticated admin email, 'local-dev' in local dev mode, or None."""
    if not is_public_mode():
        return "local-dev"
    cookie = request.cookies.get(COOKIE_NAME, "")
    return verify_session_token(cookie)


def require_admin(request: Request) -> str:
    """FastAPI dependency protecting all mutating and billable endpoints."""
    admin = get_current_admin(request)
    if not admin:
        raise HTTPException(
            status_code=401,
            detail="Owner sign-in required. Public visitors have read-only access.",
        )
    return admin


def verify_google_id_token(credential: str) -> dict[str, Any]:
    """Cryptographically verify a Google Identity Services ID token against ADMIN_EMAILS."""
    client_id = get_google_client_id()
    if not client_id:
        raise HTTPException(
            status_code=503,
            detail="GOOGLE_OAUTH_CLIENT_ID is not configured on the server.",
        )
    try:
        info = id_token.verify_oauth2_token(
            credential,
            google_requests.Request(),
            audience=client_id,
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=401, detail=f"Invalid Google ID token: {exc}") from exc

    email = str(info.get("email") or "").lower()
    if not info.get("email_verified"):
        raise HTTPException(status_code=403, detail="Google account email is not verified.")
    if email not in get_admin_emails():
        raise HTTPException(
            status_code=403,
            detail=f"Account {email!r} is not authorized as an owner.",
        )
    return {
        "email": email,
        "name": str(info.get("name") or email),
        "picture": str(info.get("picture") or ""),
    }


def set_session_cookie(response: Response, email: str) -> None:
    token = create_session_token(email)
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        max_age=SESSION_TTL_SECONDS,
        httponly=True,
        samesite="lax",
        secure=bool(os.environ.get("K_SERVICE")),
        path="/",
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(key=COOKIE_NAME, path="/")
