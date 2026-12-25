"""Server-side browser sessions and operator-issued, single-use credentials."""

import os
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from secrets import compare_digest, token_urlsafe

from fastapi import Request, Response
from pwdlib import PasswordHash
from sqlalchemy import Column, DateTime, Engine, MetaData, String, Table, Text, delete, insert, or_, update

from ..foundation.problems import Problem
from .account import ActiveRole

password_hash = PasswordHash.recommended()
dummy_hash = password_hash.hash(token_urlsafe(32))

IDLE_WINDOW = timedelta(minutes=30)
SESSION_LIFETIME = timedelta(hours=8)
TOKEN_LIFETIMES = {"invite": timedelta(hours=72), "recover": timedelta(minutes=30)}
sessions = Table(
    "auth_sessions", MetaData(),
    Column("digest", String(64), primary_key=True),
    Column("account_id", String(32), nullable=False),
    Column("active_role", String(6), nullable=False),
    Column("idle_until", DateTime(timezone=True), nullable=False),
    Column("expires_at", DateTime(timezone=True), nullable=False),
)
tokens = Table(
    "auth_tokens", MetaData(),
    Column("digest", String(64), primary_key=True),
    Column("email", Text, nullable=False),
    Column("kind", String(7), nullable=False),
    Column("expires_at", DateTime(timezone=True), nullable=False),
)


def digest(token: str) -> str:
    return sha256(token.encode()).hexdigest()


def csrf_token(token: str) -> str:
    return digest("csrf:" + token)


def check_origin(request: Request) -> None:
    origin = request.headers.get("origin")
    public = os.getenv("CUCKOO_ORIGIN", "").rstrip("/")
    allowed = {public} if public else set()
    if os.getenv("CUCKOO_ENV") != "production":
        allowed.update({
            "http://localhost:5173", "http://127.0.0.1:5173",
            "http://localhost:8000", "http://127.0.0.1:8000",
            "http://testserver", "https://testserver",
        })
    if origin not in allowed or request.headers.get("sec-fetch-site") == "cross-site":
        raise Problem(403, "INVALID_ORIGIN", "Request origin is not allowed")


def check_csrf(request: Request, token: str) -> None:
    check_origin(request)
    supplied = request.headers.get("x-csrf-token", "")
    if not compare_digest(supplied.encode(), csrf_token(token).encode()):
        raise Problem(403, "INVALID_CSRF", "Session validation failed")


def secure_cookie(request: Request) -> bool:
    return os.getenv("CUCKOO_ENV") == "production" or request.url.scheme == "https"


def cookie_name(request: Request) -> str:
    return "__Host-cuckoo" if secure_cookie(request) else "cuckoo"


def revoke_current(connection, request: Request, response: Response) -> None:
    name = cookie_name(request)
    token = request.cookies.get(name)
    if token:
        connection.execute(delete(sessions).where(sessions.c.digest == digest(token)))
    response.delete_cookie(name, secure=secure_cookie(request), httponly=True, samesite="lax")


def set_session_cookie(request: Request, response: Response, secret: str) -> str:
    response.set_cookie(cookie_name(request), secret, path="/", secure=secure_cookie(request),
                        httponly=True, samesite="lax")
    response.headers["Cache-Control"] = "private, no-store"
    return csrf_token(secret)


def start_session(connection, request: Request, response: Response, account_id: str, role: ActiveRole) -> str:
    name = cookie_name(request)
    previous = request.cookies.get(name)
    if previous:
        connection.execute(delete(sessions).where(sessions.c.digest == digest(previous)))
    now = datetime.now(UTC)
    secret = token_urlsafe(32)
    connection.execute(insert(sessions).values(
        digest=digest(secret), account_id=account_id, active_role=role,
        idle_until=now + IDLE_WINDOW, expires_at=now + SESSION_LIFETIME,
    ))
    return set_session_cookie(request, response, secret)


def rotate_role(connection, request: Request, response: Response, account_id: str, role: ActiveRole) -> str:
    # Changing the digest atomically consumes the previous session, retaining both time limits.
    previous = request.cookies[cookie_name(request)]
    secret = token_urlsafe(32)
    now = datetime.now(UTC)
    changed = connection.execute(update(sessions).where(
        sessions.c.digest == digest(previous), sessions.c.account_id == account_id,
        sessions.c.idle_until > now, sessions.c.expires_at > now,
    ).values(digest=digest(secret), active_role=role))
    if not changed.rowcount:
        raise Problem(401, "AUTHENTICATION_REQUIRED", "Authentication required or invalid")
    return set_session_cookie(request, response, secret)


def redeem(connection, token: str, kind: str, email: str | None = None) -> str:
    statement = delete(tokens).where(
        tokens.c.digest == digest(token), tokens.c.kind == kind, tokens.c.expires_at > datetime.now(UTC),
    )
    if email is not None:
        statement = statement.where(tokens.c.email == email)
    owner = connection.scalar(statement.returning(tokens.c.email))
    if owner is None:
        raise Problem(403, "INVALID_TOKEN", "This credential is invalid or has expired")
    return owner


def purge_auth(engine: Engine) -> None:
    now = datetime.now(UTC)
    with engine.begin() as connection:
        connection.execute(delete(tokens).where(tokens.c.expires_at <= now))
        connection.execute(delete(sessions).where(or_(sessions.c.expires_at <= now, sessions.c.idle_until <= now)))
