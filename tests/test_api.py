import pytest
from fastapi.testclient import TestClient

from app import db, main, security


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(security, "CONFIG_PATH", tmp_path / "config.json")
    monkeypatch.setattr(security, "DATA_DIR", tmp_path)
    orig_connect, orig_init = db.connect, db.init
    monkeypatch.setattr(db, "connect", lambda path=tmp_path / "jobs.db": orig_connect(path))
    monkeypatch.setattr(db, "init", lambda path=tmp_path / "jobs.db": orig_init(path))

    async def noop_loop():
        return None
    monkeypatch.setattr(main.scheduler, "loop", noop_loop)
    main.settings.lan_mode = False
    main.settings.allowed_hosts = {"localhost", "127.0.0.1"}
    with TestClient(main.app, base_url="http://localhost:8765") as c:
        yield c
    main.settings.lan_mode = False


ORIGIN = {"Origin": "http://localhost:8765"}


def _seed(job_id="himalayas:https://himalayas.app/x"):
    with db.connect() as conn:
        db.save_jobs(conn, [{
            "id": job_id, "source": "himalayas", "title": "Data Analyst", "company": "C", "location": "Brazil",
            "modality": "remoto", "contract": "efetivo", "country": "BR", "url": "https://himalayas.app/x",
            "excerpt": "e", "description": "<b>não é html</b>", "salary": "", "published_at": "", "subarea": "data"}],
            "tech", "BR")
    return job_id


def test_index_and_security_headers(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "script-src 'self'" in r.headers["content-security-policy"]
    assert r.headers["x-frame-options"] == "DENY"
    assert r.headers["referrer-policy"] == "no-referrer"


def test_docs_disabled(client):
    assert client.get("/docs").status_code == 404
    assert client.get("/openapi.json").status_code == 404


def test_rejects_foreign_host(client):
    assert client.get("/api/meta", headers={"Host": "evil.example"}).status_code == 403


def test_post_requires_same_origin(client):
    body = {"profile": "tech", "country": "BR", "weekly": True, "weekday": 0, "hour": 9}
    assert client.put("/api/alert", json=body).status_code == 403
    assert client.put("/api/alert", json=body, headers={"Origin": "https://evil.com"}).status_code == 403
    r = client.put("/api/alert", json=body, headers=ORIGIN)
    assert r.status_code == 200 and r.json()["weekly"] is True


def test_input_validation(client):
    bad = [
        {"profile": "x", "country": "BR", "weekly": True, "weekday": 0, "hour": 9},
        {"profile": "tech", "country": "US", "weekly": True, "weekday": 0, "hour": 9},
        {"profile": "tech", "country": "BR", "weekly": True, "weekday": 9, "hour": 9},
        {"profile": "tech", "country": "BR", "weekly": True, "weekday": 0, "hour": 30},
    ]
    for b in bad:
        assert client.put("/api/alert", json=b, headers=ORIGIN).status_code == 422, b
    bad_status = {"profile": "tech", "country": "BR", "job_id": "qualquer:coisa", "applied": True}
    assert client.post("/api/jobs/status", json=bad_status, headers=ORIGIN).status_code == 422


def test_jobs_flow_applied_and_detail(client):
    jid = _seed()
    jobs = client.get("/api/jobs", params={"profile": "tech", "country": "BR"}).json()["jobs"]
    assert len(jobs) == 1 and jobs[0]["is_new"] == 1 and "description" not in jobs[0]
    detail = client.get("/api/job", params={"profile": "tech", "id": jid}).json()
    assert detail["description"] == "<b>não é html</b>"  # guardado como texto; a interface usa textContent
    r = client.post("/api/jobs/status", json={"profile": "tech", "country": "BR", "job_id": jid, "applied": True}, headers=ORIGIN)
    assert r.status_code == 200
    j = client.get("/api/jobs", params={"profile": "tech", "country": "BR"}).json()["jobs"][0]
    assert j["applied_at"] and j["is_new"] == 0
    assert client.get("/api/jobs", params={"profile": "comex", "country": "BR"}).status_code == 422   # perfil não existe
    assert client.get("/api/job", params={"profile": "tech", "id": "greenhouse:x:404"}).status_code == 404


def test_lan_mode_requires_login(client):
    main.settings.lan_mode = True
    pw = security.set_new_password()
    assert client.get("/api/jobs", params={"profile": "tech", "country": "BR"}).status_code == 401
    assert client.post("/api/login", json={"password": "errada"}, headers=ORIGIN).status_code == 401
    r = client.post("/api/login", json={"password": pw}, headers=ORIGIN)
    assert r.status_code == 200
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie
    assert client.get("/api/jobs", params={"profile": "tech", "country": "BR"}).status_code == 200


def test_shortcuts_endpoint(client):
    r = client.get("/api/shortcuts", params={"keywords": "analista de dados", "country": "BR",
                                             "modalities": "presencial", "contract": "estagio"})
    assert r.status_code == 200
    links = r.json()["links"]
    assert any(l["site"] == "LinkedIn" and "f_JT=I" in l["url"] for l in links)
    assert client.get("/api/shortcuts", params={"keywords": "x", "country": "BR"}).status_code == 422


def test_metrics_with_plan_and_news_validation(client, monkeypatch):
    _seed()
    r = client.get("/api/metrics", params={"profile": "tech", "country": "BR", "area": "data"})
    assert r.status_code == 200 and "plan" in r.json() and r.json()["plan"]["scope"]
    assert client.get("/api/metrics", params={"profile": "tech", "country": "ALL"}).status_code == 200
    assert client.get("/api/metrics", params={"profile": "tech", "area": "../x"}).status_code == 422

    async def fake_news(profile):
        return {"items": [], "errors": {}, "sources": []}
    monkeypatch.setattr(main.news, "get_news", fake_news)
    assert client.get("/api/news", params={"profile": "tech"}).status_code == 200
    assert client.get("/api/news", params={"profile": "hacker"}).status_code == 422


def test_news_image_endpoint_security(client, monkeypatch):
    assert client.get("/api/news/img/../../etc").status_code in (404, 422)
    assert client.get("/api/news/img/abc").status_code == 422
    assert client.get("/api/news/img/" + "0" * 24).status_code == 404   # token desconhecido: não busca nada

    async def fake_fetch(token):
        return ("image/png", b"\x89PNG\r\n\x1a\nfake")
    monkeypatch.setattr(main.news, "fetch_image", fake_fetch)
    r = client.get("/api/news/img/" + "a" * 24)
    assert r.status_code == 200 and r.headers["content-type"] == "image/png"
    assert "sandbox" in r.headers["content-security-policy"] and "x-jw-image" not in r.headers
    assert r.headers["x-content-type-options"] == "nosniff"


def test_metrics_plan_by_role(client):
    _seed()  # "Data Analyst", área data, Brasil
    get = lambda **p: client.get("/api/metrics", params={"profile": "tech", "country": "BR", "area": "data", **p})
    r = get(role="data_analyst")
    assert r.status_code == 200 and r.json()["plan"]["scope"] == "Dados e IA · Analista de Dados / BI"
    assert get(role="nao_existe").json()["plan"]["scope"] == "Dados e IA"
    assert get(role="").json()["plan"]["scope"] == "Dados e IA"
    assert get(role="../x").status_code == 422
    assert get(role="DATA").status_code == 422
    assert get(role="a" * 31).status_code == 422


def test_role_plan_warns_small_sample(client):
    _seed()  # 1 vaga: amostra pequena
    get = lambda **p: client.get("/api/metrics", params={"profile": "tech", "country": "BR", "area": "data", **p}).json()
    assert get(role="data_analyst")["plan"]["small_sample"] == 1  # nº de vagas com descrição do cargo
    assert "small_sample" not in get()["plan"]


# ---------- Europa (Tecnologia) ----------

def test_country_must_belong_to_profile(client):
    assert client.get("/api/jobs", params={"profile": "tech", "country": "EU"}).status_code == 200
    for country in ("IE", "XX"):
        assert client.get("/api/jobs", params={"profile": "tech", "country": country}).status_code == 422
    body = {"profile": "tech", "country": "IE"}
    for url in ("/api/jobs/seen", "/api/refresh"):
        assert client.post(url, json=body, headers=ORIGIN).status_code == 422
    assert client.put("/api/alert", json={**body, "weekly": True, "weekday": 1, "hour": 9}, headers=ORIGIN).status_code == 422
    assert client.get("/api/metrics", params={"profile": "tech", "country": "IE"}).status_code == 422
    assert client.get("/api/metrics", params={"profile": "tech", "country": "EU"}).status_code == 200


def test_meta_has_countries_per_profile_and_europe(client):
    m = client.get("/api/meta").json()
    by_id = {p["id"]: p for p in m["profiles"]}
    assert [c["code"] for c in by_id["tech"]["countries"]] == ["BR", "EU"]
    assert list(by_id) == ["tech"]
    assert {e["code"] for e in m["europe"]} == {"DE", "NL", "FR", "ES", "LU", "CH", "IE", "GB", "PT", "SE"}
    assert all(e["name"] and e["flag"] for e in m["europe"])
    assert by_id["tech"]["subareas"][0]["shortcut"]["EU"]


def test_shortcuts_europe_by_country(client):
    get = lambda **p: client.get("/api/shortcuts", params={"keywords": "software engineer", "profile": "tech", **p})
    r = get(country="EU", place="DE")
    assert r.status_code == 200
    links = {l["site"]: l for l in r.json()["links"]}
    assert "location=Germany" in links["LinkedIn"]["url"]
    assert {"StepStone", "EURES", "Relocate.me", "Arbeitnow"} <= set(links)
    assert all(l["url"].startswith("https://") for l in links.values())
    assert links["Indeed Alemanha"]["tested"] is False
    assert get(country="EU").status_code == 422             # Europa precisa do país
    assert get(country="EU", place="XX").status_code == 422
    assert get(country="EU", place="de").status_code == 422
    ch = {l["site"] for l in get(country="EU", place="CH").json()["links"]}
    assert "jobs.ch" in ch and "StepStone" not in ch
    assert get(country="BR").status_code == 200             # Brasil continua igual
