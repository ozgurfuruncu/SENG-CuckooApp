"""Run python -m app.identity.cli invite|recover EMAIL from the backend."""

import argparse
import os
from datetime import UTC, datetime
from secrets import token_urlsafe
from urllib.parse import urlsplit

from pydantic import EmailStr, TypeAdapter, ValidationError
from sqlalchemy import Engine, delete, insert, select

from ..foundation.database import create_database_engine
from .account import accounts
from .security import TOKEN_LIFETIMES, digest, tokens


def issue_token(engine: Engine, email: str, kind: str = "invite") -> str:
    email = TypeAdapter(EmailStr).validate_python(email).casefold()
    secret = token_urlsafe(32)
    with engine.begin() as connection:
        exists = connection.scalar(select(accounts.c.id).where(accounts.c.email == email))
        if kind == "recover" and not exists:
            raise ValueError("No account to recover")
        if kind == "invite" and exists:
            raise ValueError("Account already registered")
        connection.execute(delete(tokens).where(tokens.c.email == email, tokens.c.kind == kind))
        connection.execute(insert(tokens).values(
            digest=digest(secret), email=email, kind=kind, expires_at=datetime.now(UTC) + TOKEN_LIFETIMES[kind],
        ))
    return secret


def link_prefix(kind: str) -> str:
    origin = os.getenv("CUCKOO_ORIGIN", "").removesuffix("/")
    url = urlsplit(origin)
    local = os.getenv("CUCKOO_ENV") != "production" and url.hostname in {"localhost", "127.0.0.1"}
    if (not url.hostname or url.username is not None or url.path or url.query or url.fragment
            or url.scheme != "https" and not (local and url.scheme == "http")
            or url.geturl() != origin or "\\" in origin or any(c.isspace() for c in origin)
            or url.port == 0):
        raise ValueError("Invalid canonical origin")
    page = "signup" if kind == "invite" else "recover"
    return f"{origin}/{page}#token="


def main():
    parser = argparse.ArgumentParser(description="Issue a one-time code. Share privately with the email owner.")
    parser.add_argument("kind", choices=list(TOKEN_LIFETIMES))
    parser.add_argument("email")
    parser.add_argument("--link", action="store_true", help="Print a private link using CUCKOO_ORIGIN")
    args = parser.parse_args()
    try:
        prefix = link_prefix(args.kind) if args.link else ""
    except ValueError:
        parser.error("Set CUCKOO_ORIGIN to the canonical HTTPS origin or a local development origin")
    engine = create_database_engine()
    try:
        print(prefix + issue_token(engine, args.email, args.kind))
    except ValidationError:
        parser.error("Invalid email address")
    except ValueError as exc:
        parser.error(str(exc))
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
