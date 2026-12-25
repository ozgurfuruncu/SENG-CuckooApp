"""Policy checks using in-memory ASGI messages and SQL statements, without an external service."""

import asyncio
from datetime import UTC, datetime, timedelta
from http.cookies import SimpleCookie
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import pytest
from fastapi import Request, Response

import migrate
from app import main
from app.evidence import retention
from app.foundation.problems import Problem
from app.identity import cli, routes, security

ORIGIN = "https://pilot.example.com"
EMAIL = "operator-test@example.com"


@pytest.fixture(autouse=True)
def production(monkeypatch):
    monkeypatch.setenv("CUCKOO_ENV", "production")
    monkeypatch.setenv("CUCKOO_ORIGIN", ORIGIN)


def request(*, origin=ORIGIN, scheme="http", engine=None, **headers):
    if origin is not None:
        headers["origin"] = origin
    return Request({
        "type": "http", "method": "POST", "scheme": scheme, "path": "/",
        "headers": [(key.encode(), value.encode()) for key, value in headers.items()],
        "app": SimpleNamespace(state=SimpleNamespace(database_engine=engine)),
    })


def test_tls_terminated_upstream_still_uses_host_only_browser_session():
    db = Mock()
    response = Response()
    started = datetime.now(UTC)
    csrf = security.start_session(db, request(cookie="__Host-cuckoo=old"), response, "account", "CREATE")
    cookie = SimpleCookie(response.headers["set-cookie"])["__Host-cuckoo"]
    assert cookie["secure"] and cookie["httponly"] and cookie["path"] == "/"
    assert not cookie["domain"] and not cookie["expires"] and not cookie["max-age"]
    assert cookie["samesite"] == "lax"
    revoke, create = [call.args[0] for call in db.execute.call_args_list]
    assert revoke.is_delete and security.digest("old") in revoke.compile().params.values()
    values = create.compile().params
    assert create.is_insert and values["account_id"] == "account"
    assert values["active_role"] == "CREATE"
    assert values["digest"] == security.digest(cookie.value)
    assert cookie.value != csrf and csrf not in values.values() and cookie.value not in values.values()
    assert started + timedelta(minutes=30) <= values["idle_until"] <= datetime.now(UTC) + timedelta(minutes=30)
    assert values["expires_at"] - values["idle_until"] == timedelta(hours=7, minutes=30)
    security.check_csrf(request(**{"x-csrf-token": csrf}), cookie.value)
    logout = Response()
    security.revoke_current(db, request(cookie=f"__Host-cuckoo={cookie.value}"), logout)
    assert values["digest"] in db.execute.call_args.args[0].compile().params.values()
    assert SimpleCookie(logout.headers["set-cookie"])["__Host-cuckoo"]["max-age"] == "0"


@pytest.mark.parametrize("origin", [None, "null", "http://localhost:5173", "https://testserver",
                                    "http://pilot.example.com", ORIGIN + ".invalid", ORIGIN + ":8443"])
def test_matching_csrf_never_overrides_origin(origin):
    with pytest.raises(Problem) as denied:
        security.check_csrf(request(origin=origin, **{"x-csrf-token": security.csrf_token("secret")}), "secret")
    assert denied.value.body.code == "INVALID_ORIGIN"


def test_cross_site_or_stale_tab_denied_even_with_valid_origin():
    with pytest.raises(Problem) as cross_site:
        security.check_origin(request(**{"sec-fetch-site": "cross-site"}))
    assert cross_site.value.body.code == "INVALID_ORIGIN"
    with pytest.raises(Problem) as stale:
        security.check_csrf(request(**{"x-csrf-token": security.csrf_token("old")}), "new")
    assert stale.value.body.code == "INVALID_CSRF"


def test_missing_origin_configuration_and_dev_cookie_fail_closed(monkeypatch):
    monkeypatch.delenv("CUCKOO_ORIGIN")
    with pytest.raises(Problem) as forbidden:
        security.check_origin(request())
    assert forbidden.value.body.status == 403
    engine = Mock()
    with pytest.raises(Problem) as missing:
        routes.current_profile(request(engine=engine, cookie="cuckoo=dev"), Response(), None)
    assert missing.value.body.status == 401
    engine.connect.assert_not_called()


def test_concurrent_revocation_cannot_be_reversed_by_refresh():
    engine = MagicMock()
    db = engine.begin.return_value.__enter__.return_value
    db.execute.return_value.rowcount = 0
    with pytest.raises(Problem) as expired:
        routes.refresh(request(engine=engine, cookie="__Host-cuckoo=revoked"), SimpleNamespace(id="a"))
    assert expired.value.body.status == 401
    statement = db.execute.call_args.args[0]
    assert statement.is_update and security.digest("revoked") in statement.compile().params.values()
    assert db.execute.call_count == 1


def test_competing_role_change_never_recreates_a_revoked_session():
    db = Mock()
    db.execute.return_value.rowcount = 0
    response = Response()
    with pytest.raises(Problem) as expired:
        security.rotate_role(db, request(cookie="__Host-cuckoo=obsolete"), response, "a", "TAKE")
    assert expired.value.body.status == 401
    assert "set-cookie" not in response.headers
    db.execute.assert_called_once()
    assert db.execute.call_args.args[0].is_update


@pytest.mark.parametrize("role, permit, deny", [
    ("CREATE", routes.creator_profile, routes.taker_profile),
    ("TAKE", routes.taker_profile, routes.creator_profile),
])
def test_only_session_role_authorizes_access(role, permit, deny):
    req = request()
    req.state.active_role = role
    profile = SimpleNamespace(preference="TAKE" if role == "CREATE" else "CREATE")
    assert permit(req, profile) is profile
    with pytest.raises(Problem) as rejected:
        deny(req, profile)
    assert rejected.value.body.code == "ROLE_REQUIRED"


@pytest.mark.parametrize("kind, existing, lifetime", [
    ("invite", None, timedelta(hours=72)), ("recover", "account", timedelta(minutes=30)),
])
def test_operator_code_scope_and_storage(monkeypatch, capsys, kind, existing, lifetime):
    engine = MagicMock()
    db = engine.begin.return_value.__enter__.return_value
    db.scalar.return_value = existing
    monkeypatch.setattr(cli, "create_database_engine", lambda: engine)
    monkeypatch.setattr("sys.argv", ["cli", kind, EMAIL.upper()])
    start = datetime.now(UTC)
    cli.main()
    engine.dispose.assert_called_once()
    output = capsys.readouterr()
    code = output.out.strip()
    assert len(code.split()) == 1 and len(code) >= 32 and not output.err
    invalidate, create = [call.args[0] for call in db.execute.call_args_list]
    assert invalidate.is_delete and set(invalidate.compile().params.values()) == {kind, EMAIL}
    data = create.compile().params
    assert data["email"] == EMAIL and data["kind"] == kind
    assert data["digest"] == security.digest(code) and code not in data.values()
    assert start + lifetime <= data["expires_at"] <= datetime.now(UTC) + lifetime


@pytest.mark.parametrize("kind, page", [("invite", "signup"), ("recover", "recover")])
def test_operator_link_uses_canonical_origin_and_fragment(monkeypatch, capsys, kind, page):
    engine = MagicMock()
    monkeypatch.setattr(cli, "create_database_engine", lambda: engine)
    monkeypatch.setattr(cli, "issue_token", lambda *args: "one-time-code")
    monkeypatch.setenv("CUCKOO_ORIGIN", "https://pilot.example.test/")
    monkeypatch.setattr("sys.argv", ["cli", kind, EMAIL, "--link"])
    cli.main()
    assert capsys.readouterr().out.strip() == f"https://pilot.example.test/{page}#token=one-time-code"


@pytest.mark.parametrize("origin", [
    "", "https://host.test/path", "http://127.0.0.1:5173", "https://user@host.test", "https://host.test?token=x",
])
def test_bad_production_link_never_replaces_an_invite(monkeypatch, capsys, origin):
    create = MagicMock()
    monkeypatch.setattr(cli, "create_database_engine", create)
    monkeypatch.setenv("CUCKOO_ENV", "production")
    monkeypatch.setenv("CUCKOO_ORIGIN", origin)
    monkeypatch.setattr("sys.argv", ["cli", "invite", EMAIL, "--link"])
    with pytest.raises(SystemExit):
        cli.main()
    assert not capsys.readouterr().out
    create.assert_not_called()


@pytest.mark.parametrize("kind, email, existing", [
    ("invite", "invalid-address", None), ("recover", EMAIL, None), ("invite", EMAIL, "existing-account"),
])
def test_operator_errors_do_not_emit_a_code_or_modify_records(monkeypatch, capsys, kind, email, existing):
    engine = MagicMock()
    db = engine.begin.return_value.__enter__.return_value
    db.scalar.return_value = existing
    monkeypatch.setattr(cli, "create_database_engine", lambda: engine)
    monkeypatch.setattr("sys.argv", ["cli", kind, email])
    with pytest.raises(SystemExit) as failure:
        cli.main()
    output = capsys.readouterr()
    assert failure.value.code == 2 and not output.out and email not in output.err
    db.execute.assert_not_called()
    engine.dispose.assert_called_once()


@pytest.mark.parametrize("origin, runtime", [
    ("http://pilot.example.com", "B" * 32), ("https://name@pilot.example.com", "B" * 32),
    (ORIGIN + "/path", "B" * 32), (ORIGIN + "?key=value", "B" * 32),
    (ORIGIN, "A" * 32), (ORIGIN, "short"), (ORIGIN, "invalid/" * 6),
])
def test_migration_rejects_unsafe_settings_before_db_access(monkeypatch, origin, runtime):
    monkeypatch.setenv("CUCKOO_ORIGIN", origin)
    monkeypatch.setenv("CUCKOO_DB_PASSWORD", "A" * 32)
    monkeypatch.setenv("CUCKOO_APP_PASSWORD", runtime)
    upgrade, connect = Mock(), Mock()
    monkeypatch.setattr(migrate.command, "upgrade", upgrade)
    monkeypatch.setattr(migrate, "connect", connect)
    with pytest.raises(SystemExit) as failure:
        migrate.main()
    assert runtime not in str(failure.value)
    upgrade.assert_not_called()
    connect.assert_not_called()


def test_startup_stops_if_private_data_sweep_fails(monkeypatch):
    engine = Mock()
    sweep = Mock(side_effect=RuntimeError("maintenance failed"))
    monkeypatch.setattr(main, "create_database_engine", lambda: engine)
    monkeypatch.setattr(retention, "maintain_private_data", sweep)
    app = main.create_app()

    async def boot():
        async with app.router.lifespan_context(app):
            pytest.fail("API became ready before maintenance completed")

    with pytest.raises(RuntimeError, match="maintenance failed"):
        asyncio.run(boot())
    sweep.assert_called_once_with(engine)
