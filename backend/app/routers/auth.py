"""Password registration and expiring web or native sessions."""

from time import time

from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import APIRouter, Depends, HTTPException, Request, Response

from app.account_schemas import AccountState, Login, Registration, SessionResponse
from app.business import account_state
from app.database import get_db
from app.security import (
    DUMMY_PASSWORD_HASH, PASSWORDS, SESSION_COOKIE, SESSION_SECONDS, check_request_origin,
    issue_session, require_user_id, session_token, token_hash,
)
from app.sqlite_driver import sqlite3

router = APIRouter(prefix="/api/auth", tags=["auth"])


def native_client(request: Request) -> bool:
    if request.headers.get("x-kadaios-client") != "native":
        return False
    if request.headers.get("origin") or request.headers.get("sec-fetch-site"):
        raise HTTPException(403, "untrusted_origin")
    return True


def signed_in(
    conn: sqlite3.Connection, user_id: int, native: bool, request: Request, response: Response,
) -> SessionResponse:
    previous = session_token(request)
    if previous:
        revoke(conn, previous)
    token = issue_session(conn, user_id)
    if not native:
        response.set_cookie(
            SESSION_COOKIE, token, max_age=SESSION_SECONDS, httponly=True, samesite="strict",
            secure=request.url.scheme == "https" or request.url.hostname not in {"localhost", "127.0.0.1", "::1"},
            path="/api",
        )
    state = account_state(conn, user_id)
    return SessionResponse(**state.model_dump(), session_token=token if native else None)


def revoke(conn: sqlite3.Connection, token: str) -> None:
    conn.execute(
        "UPDATE sessions SET revoked_at = ? WHERE token_hash = ? AND revoked_at IS NULL",
        (int(time()), token_hash(token)),
    )


@router.post("/register", response_model=SessionResponse, response_model_exclude_none=True, status_code=201)
def register(payload: Registration, request: Request, response: Response) -> SessionResponse:
    check_request_origin(request)
    native = native_client(request)
    hashed = PASSWORDS.hash(payload.password.get_secret_value())
    with get_db() as conn:
        try:
            row = conn.execute(
                "INSERT INTO users (owner_name, mobile, password_hash) VALUES (?, ?, ?)",
                (payload.owner_name, payload.mobile, hashed),
            )
        except sqlite3.IntegrityError as exc:
            raise HTTPException(409, "duplicate_mobile") from exc
        return signed_in(conn, int(row.lastrowid), native, request, response)


@router.post("/login", response_model=SessionResponse, response_model_exclude_none=True)
def login(payload: Login, request: Request, response: Response) -> SessionResponse:
    check_request_origin(request)
    native = native_client(request)
    with get_db() as conn:
        row = conn.execute("SELECT id, password_hash FROM users WHERE mobile = ?", (payload.mobile,)).fetchone()
        hashed = row["password_hash"] if row else DUMMY_PASSWORD_HASH
        try:
            PASSWORDS.verify(hashed, payload.password.get_secret_value())
        except (VerificationError, InvalidHashError) as exc:
            raise HTTPException(401, "bad_credentials") from exc
        if not row:
            raise HTTPException(401, "bad_credentials")
        if PASSWORDS.check_needs_rehash(hashed):
            conn.execute(
                "UPDATE users SET password_hash = ? WHERE id = ?",
                (PASSWORDS.hash(payload.password.get_secret_value()), row["id"]),
            )
        return signed_in(conn, row["id"], native, request, response)


@router.get("/me", response_model=AccountState)
def me(user_id: int = Depends(require_user_id)) -> AccountState:
    with get_db() as conn:
        return account_state(conn, user_id)


@router.post("/logout", status_code=204)
def logout(request: Request) -> Response:
    check_request_origin(request)
    token = session_token(request)
    if token:
        with get_db() as conn:
            revoke(conn, token)
    response = Response(status_code=204)
    response.delete_cookie(SESSION_COOKIE, path="/api", httponly=True, samesite="strict")
    return response
