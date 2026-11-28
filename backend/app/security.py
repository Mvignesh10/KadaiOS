"""Prototype session authentication shared by the account and shop routes."""

from hashlib import sha256
import secrets
import sqlite3
from time import time
from urllib.parse import urlsplit

from argon2 import PasswordHasher
from fastapi import HTTPException, Request

from app.config import CORS_ORIGINS
from app.database import get_db

SESSION_COOKIE = "kadaios_session"
SESSION_SECONDS = 7 * 24 * 60 * 60
PASSWORDS = PasswordHasher()
DUMMY_PASSWORD_HASH = PASSWORDS.hash(secrets.token_urlsafe(32))
TRUSTED_ORIGINS = [origin for origin in CORS_ORIGINS if origin != "*"]


def check_request_origin(request: Request) -> None:
    origin = request.headers.get("origin")
    site = request.headers.get("sec-fetch-site")
    if site == "cross-site":
        raise HTTPException(403, "untrusted_origin")
    if not origin:
        return
    if origin in TRUSTED_ORIGINS:
        return
    # The existing Docker reverse proxy forwards the hostname without the port.
    try:
        origin_host = urlsplit(origin).hostname
    except ValueError:
        raise HTTPException(403, "untrusted_origin") from None
    if site == "same-origin" and origin_host == request.url.hostname:
        return
    raise HTTPException(403, "untrusted_origin")


def session_token(request: Request) -> str | None:
    authorization = request.headers.get("authorization")
    if authorization is not None:
        scheme, _, token = authorization.partition(" ")
        return token if scheme.lower() == "bearer" else ""
    return request.cookies.get(SESSION_COOKIE)


def token_hash(token: str) -> str:
    return sha256(token.encode("utf-8")).hexdigest()


def issue_session(conn: sqlite3.Connection, user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    conn.execute(
        "INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (?, ?, ?)",
        (token_hash(token), user_id, int(time()) + SESSION_SECONDS),
    )
    return token


def session_user_id(conn: sqlite3.Connection, request: Request) -> int | None:
    token = session_token(request)
    if token is None:
        return None
    row = conn.execute(
        """SELECT user_id FROM sessions
           WHERE token_hash = ? AND revoked_at IS NULL AND expires_at > ?""",
        (token_hash(token), int(time())),
    ).fetchone()
    if row is None:
        raise HTTPException(401, "session_required")
    return int(row["user_id"])


def optional_user_id(request: Request) -> int | None:
    if session_token(request) is None:
        return None
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        check_request_origin(request)
    with get_db() as conn:
        return session_user_id(conn, request)


def require_user_id(request: Request) -> int:
    user_id = optional_user_id(request)
    if user_id is None:
        raise HTTPException(401, "session_required")
    return user_id
