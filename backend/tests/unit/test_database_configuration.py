import pytest

from app.foundation.database import create_database_engine


@pytest.mark.parametrize("value", [None, "", "  "])
def test_database_configuration_required(monkeypatch, value):
    monkeypatch.delenv("CUCKOO_LOCAL_APP_PASSWORD_FILE", raising=False)
    if value is None:
        monkeypatch.delenv("DATABASE_URL", raising=False)
    else:
        monkeypatch.setenv("DATABASE_URL", value)
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        create_database_engine()


def test_local_password_is_development_only(monkeypatch, tmp_path):
    secret = tmp_path / "password"
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("CUCKOO_LOCAL_APP_PASSWORD_FILE", str(secret))
    monkeypatch.setenv("CUCKOO_ENV", "production")
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        create_database_engine()
    monkeypatch.setenv("CUCKOO_ENV", "development")
    with pytest.raises(FileNotFoundError):
        create_database_engine()
    secret.write_text(" ")
    with pytest.raises(RuntimeError, match="Empty local"):
        create_database_engine()
    secret.write_text("synthetic-test-value")
    engine = create_database_engine()
    assert engine.url.username == "cuckoo_app"
    assert engine.url.password == secret.read_text()
    assert secret.read_text() not in str(engine.url)
    engine.dispose()
