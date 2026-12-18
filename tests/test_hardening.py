"""Endurecimento antes de publicar no GitHub (revisão de segurança de 18/12/2026)."""
import os
import stat
import sqlite3

import pytest

from app import db, main, security
from tests.test_api import ORIGIN, client  # noqa: F401  (fixture)


@pytest.fixture(autouse=True)
def _clean_fails():
    security._fails.clear()
    yield
    security._fails.clear()


def test_login_attempt_is_counted_before_the_password_check():
    # a tentativa é reservada de forma atômica: pedidos em paralelo não passam do limite
    assert all(security.try_attempt("1.2.3.4") for _ in range(security.MAX_FAILS))
    assert not security.try_attempt("1.2.3.4")
    assert security.try_attempt("5.6.7.8")          # outro IP não é afetado


def test_success_clears_the_counter(client):  # noqa: F811
    main.settings.lan_mode = True
    pw = security.set_new_password()
    for _ in range(security.MAX_FAILS - 1):
        assert client.post("/api/login", json={"password": "errada"}, headers=ORIGIN).status_code == 401
    assert client.post("/api/login", json={"password": pw}, headers=ORIGIN).status_code == 200
    assert client.post("/api/login", json={"password": "errada"}, headers=ORIGIN).status_code == 401


def test_too_many_attempts_are_locked(client):  # noqa: F811
    main.settings.lan_mode = True
    pw = security.set_new_password()
    for _ in range(security.MAX_FAILS):
        client.post("/api/login", json={"password": "errada"}, headers=ORIGIN)
    assert client.post("/api/login", json={"password": pw}, headers=ORIGIN).status_code == 429


def test_big_login_body_is_refused_before_reading(client):  # noqa: F811
    main.settings.lan_mode = True
    r = client.post("/api/login", content=b'{"password":"' + b"a" * 5000 + b'"}',
                    headers={**ORIGIN, "Content-Type": "application/json"})
    assert r.status_code == 413


def test_session_lasts_at_most_12_hours():
    assert security.SESSION_SECONDS <= 12 * 3600


def test_cross_site_get_to_api_is_refused(client):  # noqa: F811
    assert client.get("/api/meta", headers={"Sec-Fetch-Site": "cross-site"}).status_code == 403
    assert client.get("/api/meta", headers={"Sec-Fetch-Site": "same-origin"}).status_code == 200
    assert client.get("/api/meta").status_code == 200                       # navegador antigo / curl
    assert client.get("/", headers={"Sec-Fetch-Site": "cross-site"}).status_code == 200  # abrir o link do app


def test_init_tightens_permissions_of_existing_data(tmp_path):
    folder = tmp_path / "data"
    folder.mkdir(mode=0o755)
    path = folder / "jobs.db"
    sqlite3.connect(path).close()
    os.chmod(path, 0o644)
    db.init(path)
    assert stat.S_IMODE(os.stat(folder).st_mode) == 0o700
    assert stat.S_IMODE(os.stat(path).st_mode) == 0o600
