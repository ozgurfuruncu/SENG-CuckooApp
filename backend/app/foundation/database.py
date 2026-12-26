import os
from pathlib import Path

from sqlalchemy import Engine, create_engine
from sqlalchemy.engine import URL, make_url


def create_database_engine(database_url: str | None = None) -> Engine:
    address = database_url if database_url is not None else os.getenv("DATABASE_URL")
    password_file = os.getenv("CUCKOO_LOCAL_APP_PASSWORD_FILE")
    if address is not None and address.strip():
        url = make_url(address)
    elif address is None and password_file and os.getenv("CUCKOO_ENV") == "development":
        password = Path(password_file).read_text().strip()
        if not password:
            raise RuntimeError("Empty local database password file")
        url = URL.create("postgresql+psycopg", username="cuckoo_app", password=password,
                         host="db", database="cuckoo")
    else:
        raise RuntimeError("DATABASE_URL is required")
    connect_args = {}
    if url.get_backend_name() == "postgresql":
        connect_args = {"connect_timeout": 3, "options": "-c statement_timeout=3000"}
    return create_engine(url, pool_pre_ping=True, connect_args=connect_args, hide_parameters=True)
