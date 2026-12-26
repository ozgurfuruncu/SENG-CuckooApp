"""One-shot migration and grants for the restricted application role."""

import os
import re
from pathlib import Path
from urllib.parse import urlsplit

from alembic import command
from alembic.config import Config
from psycopg import connect, sql
from sqlalchemy.engine import URL


def main():
    if os.getenv("CUCKOO_ENV") == "development":
        migrate(Path("/owner/password").read_text().strip(),
                Path("/runtime/password").read_text().strip())
        return
    origin = urlsplit(os.environ["CUCKOO_ORIGIN"])
    if (origin.scheme != "https" or not origin.hostname or origin.username is not None
            or origin.path or origin.query or origin.fragment or origin.port == 0):
        raise SystemExit("CUCKOO_ORIGIN must be an HTTPS origin without a path or credentials")
    migrate(os.environ["CUCKOO_DB_PASSWORD"], os.environ["CUCKOO_APP_PASSWORD"])


def migrate(admin, runtime):
    if admin == runtime or not all(re.fullmatch(r"[A-Za-z0-9_-]{32,128}", p) for p in (admin, runtime)):
        raise SystemExit("Use distinct 32-128 character database secrets containing only A-Z, a-z, 0-9, _ and -")
    settings = {"host": "db", "user": "cuckoo", "password": admin, "dbname": "cuckoo"}
    os.environ["DATABASE_URL"] = URL.create(
        "postgresql+psycopg", username="cuckoo", password=admin, host="db", database="cuckoo",
    ).render_as_string(hide_password=False)
    command.upgrade(Config("alembic.ini"), "head")
    with connect(**settings) as db:
        if not db.execute("SELECT 1 FROM pg_roles WHERE rolname = 'cuckoo_app'").fetchone():
            db.execute("CREATE ROLE cuckoo_app LOGIN")
        db.execute(sql.SQL("ALTER ROLE cuckoo_app PASSWORD {}").format(sql.Literal(runtime)))
        db.execute("REVOKE CREATE ON SCHEMA public FROM PUBLIC")
        db.execute("GRANT USAGE ON SCHEMA public TO cuckoo_app")
        db.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO cuckoo_app")
        db.execute("GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO cuckoo_app")
        db.execute("REVOKE INSERT, UPDATE, DELETE ON alembic_version FROM cuckoo_app")
        db.execute("REVOKE ALL ON payment_entries FROM cuckoo_app")


if __name__ == "__main__":
    main()
