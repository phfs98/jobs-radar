from datetime import datetime, timezone

import pytest

from app import db, security
from app.scheduler import is_due, last_slot
from app.shortcuts import build_shortcuts, slugify
from app.sources import parse_himalayas, parse_jobicy, parse_remotive
from app.profiles import classify, search_terms
from app.sources import contract_type
from app.textutil import clean_text, html_to_text, matches_location, safe_url


# ---------- texto e links ----------

def test_clean_text_removes_html_and_hidden_tags():
    assert clean_text("<p>Olá <b>mundo</b></p>") == "Olá mundo"
    assert "<script>" not in clean_text("&lt;script&gt;alert(1)&lt;/script&gt;")
    assert clean_text("a" * 500, 10).endswith("…")


@pytest.mark.parametrize("url,ok", [
    ("https://remotive.com/jobs/1", True),
    ("https://sub.remotive.com/x", True),
    ("http://remotive.com/jobs/1", False),          # sem https
    ("javascript:alert(1)", False),
    ("https://remotive.com.evil.io/x", False),      # domínio falso
    ("https://evilremotive.com/x", False),
    ("", False),
])
def test_safe_url(url, ok):
    assert (safe_url(url, ["remotive.com"]) is not None) == ok


def test_matches_location_whole_words():
    assert matches_location("Brazil, LATAM", ["brazil"])
    assert matches_location("Worldwide", ["worldwide"])
    assert not matches_location("USA only", ["brazil", "eu"])
    assert not matches_location("Peru", ["eu"])


# ---------- fontes (formato real das APIs, conferido em 23/11/2026) ----------

def test_parse_remotive_filters_by_country():
    data = {"jobs": [
        {"id": 1, "url": "https://remotive.com/remote-jobs/a-1", "title": "Data Analyst",
         "company_name": "X", "candidate_required_location": "LATAM", "description": "<p>desc</p>",
         "salary": "", "publication_date": "2026-11-19T14:58:42"},
        {"id": 2, "url": "https://remotive.com/remote-jobs/b-2", "title": "Dev",
         "company_name": "Y", "candidate_required_location": "USA", "publication_date": ""},
        {"id": 3, "url": "https://malicioso.com/x", "title": "Golpe",
         "candidate_required_location": "Worldwide"},
    ]}
    jobs = parse_remotive(data, "BR")
    assert [j["id"] for j in jobs] == ["remotive:1"]
    assert jobs[0]["modality"] == "remoto"
    assert jobs[0]["excerpt"] == "desc"
    assert parse_remotive(data, "EU") == []


def test_parse_himalayas():
    data = {"jobs": [
        {"title": "A", "companyName": "C", "locationRestrictions": ["Ireland"],
         "applicationLink": "https://himalayas.app/companies/c/jobs/a", "guid": "https://himalayas.app/companies/c/jobs/a",
         "pubDate": 1795474148, "excerpt": "x"},
        {"title": "B", "companyName": "C", "locationRestrictions": ["United States"],
         "applicationLink": "https://himalayas.app/companies/c/jobs/b", "guid": "g2", "pubDate": 1},
        {"title": "C", "companyName": "C", "locationRestrictions": [],
         "applicationLink": "https://himalayas.app/companies/c/jobs/c", "guid": "g3", "pubDate": 1},
    ]}
    titles = [j["title"] for j in parse_himalayas(data, "EU")]
    assert titles == ["A", "C"]


def test_parse_jobicy():
    data = {"jobs": [{"id": 9, "url": "https://jobicy.com/jobs/9-x", "jobTitle": "PM",
                      "companyName": "T", "jobGeo": "Ireland, UK", "jobExcerpt": "e",
                      "pubDate": "2026-11-23T18:35:14+00:00"}]}
    j = parse_jobicy(data, "EU")[0]
    assert j["id"] == "jobicy:9" and j["location"] == "Ireland, UK"


# ---------- atalhos ----------

def test_slugify():
    assert slugify("Analista de Dados Sênior") == "analista-de-dados-senior"


def test_shortcuts_linkedin_modality_and_country():
    links = build_shortcuts("analista de dados", "BR", ["hibrido"], "estagio")
    li = next(l for l in links if l["site"] == "LinkedIn")
    assert "f_WT=3" in li["url"] and "location=Brazil" in li["url"] and "f_JT=I" in li["url"]
    catho = next(l for l in links if l["site"] == "Catho")
    assert catho["url"].endswith("/analista-de-dados-estagio/")
    assert all(l["url"].startswith("https://") for l in links)
    sites = {l["site"] for l in links}
    assert {"Catho", "InfoJobs", "Gupy"} <= sites
    ie_sites = {l["site"] for l in build_shortcuts("data", "EU", [], place="IE")}
    assert "Jobs.ie" in ie_sites and "Catho" not in ie_sites


# ---------- agendador ----------

def test_last_slot():
    now = datetime(2026, 11, 25, 10, 0)  # quarta
    assert last_slot(now, 0, 9) == datetime(2026, 11, 23, 9, 0)   # segunda anterior
    assert last_slot(now, 2, 11) == datetime(2026, 11, 18, 11, 0)  # quarta 11h ainda não chegou


def test_is_due():
    created = datetime(2026, 11, 20, 12, 0).astimezone().astimezone(timezone.utc).isoformat()
    a = {"weekly": True, "weekday": 0, "hour": 9, "created_at": created, "last_run_at": None}
    assert is_due(a, datetime(2026, 11, 23, 9, 1))
    assert not is_due(a, datetime(2026, 11, 23, 8, 59))
    ran = datetime(2026, 11, 23, 9, 1).astimezone().astimezone(timezone.utc).isoformat()
    assert not is_due({**a, "last_run_at": ran}, datetime(2026, 11, 25, 9, 0))
    assert not is_due({**a, "weekly": False}, datetime(2026, 11, 23, 9, 1))


# ---------- banco ----------

def _job(i="remotive:1", subarea="dev"):
    return {"id": i, "source": "remotive", "title": "T", "company": "C", "location": "L",
            "modality": "remoto", "contract": "efetivo", "country": "BR", "url": "https://remotive.com/x",
            "excerpt": "", "description": "desc", "salary": "", "published_at": "", "subarea": subarea}


def test_db_new_applied_and_per_profile(tmp_path):
    path = tmp_path / "t.db"
    db.init(path)
    with db.connect(path) as conn:
        assert db.save_jobs(conn, [_job()], "tech", "BR") == 1
        assert db.save_jobs(conn, [_job()], "tech", "BR") == 0          # nunca repete como nova
        assert db.save_jobs(conn, [{**_job(), "location": "Berlin, Germany"}], "tech", "EU") == 1  # outra região: separada
        db.set_status(conn, "tech", "BR", "remotive:1", applied=True)
        tech = db.list_jobs(conn, "tech", "BR")[0]
        europe = db.list_jobs(conn, "tech", "EU")[0]
        assert tech["applied_at"] and not tech["is_new"]
        assert europe["applied_at"] is None and europe["is_new"]         # não afeta a outra região
        assert db.get_job(conn, "tech", "remotive:1")["description"] == "desc"
        assert db.new_counts(conn) == {"tech|EU": 1}


# ---------- segurança ----------

def test_host_and_origin_checks():
    allowed = {"localhost", "127.0.0.1"}
    assert security.host_allowed("localhost:8765", allowed)
    assert not security.host_allowed("evil.com:8765", allowed)   # DNS rebinding
    assert not security.host_allowed(None, allowed)
    assert security.origin_allowed("http://localhost:8765", "localhost:8765")
    assert not security.origin_allowed("https://evil.com", "localhost:8765")
    assert not security.origin_allowed(None, "localhost:8765")


def test_password_hash_and_lockout(tmp_path, monkeypatch):
    monkeypatch.setattr(security, "CONFIG_PATH", tmp_path / "config.json")
    monkeypatch.setattr(security, "DATA_DIR", tmp_path)
    pw = security.set_new_password()
    assert pw not in (tmp_path / "config.json").read_text()   # só o hash é guardado
    assert security.check_password(pw)
    assert not security.check_password("errada")
    security._fails.clear()
    for _ in range(security.MAX_FAILS):
        assert security.try_attempt("1.2.3.4")
    assert not security.try_attempt("1.2.3.4")
    assert security.try_attempt("5.6.7.8")
    security._fails.clear()


# ---------- perfis, tipo de contrato, descrição ----------

@pytest.mark.parametrize("title,profile,expected", [
    ("Senior Data Engineer", "tech", "data"),
    ("Desenvolvedor Back-end Pleno", "tech", "dev"),
    ("Freelance Copywriter", "tech", None),
])
def test_classify(title, profile, expected):
    assert classify(title, profile) == expected


def test_search_terms_br_includes_portuguese():
    assert "desenvolvedor" in search_terms("tech", None, "BR")
    assert "desenvolvedor" not in search_terms("tech", None, "EU")


@pytest.mark.parametrize("title,raw,expected", [
    ("Software Engineering Intern", "Full Time", "estagio"),
    ("Estágio em Desenvolvimento", None, "estagio"),
    ("Developer", "Intern", "estagio"),
    ("Developer", ["Full-Time"], "efetivo"),
    ("Developer", "Contractor", "contrato"),
    ("Developer", "freelance", "contrato"),
    ("Developer", None, "nao_informado"),
    ("Internal Tools Engineer", "Full Time", "efetivo"),
])
def test_contract_type(title, raw, expected):
    assert contract_type(title, raw) == expected


def test_html_to_text_keeps_structure_and_drops_scripts():
    out = html_to_text("<p>Sobre</p><ul><li>Python</li><li>SQL</li></ul><script>alert(1)</script><img src=x onerror=alert(1)>")
    assert "• Python" in out and "• SQL" in out
    assert "alert" not in out and "<" not in out


# ---------- fonte que pede pausa (HTTP 429) no meio da busca ----------

def test_partial_results_kept_when_source_rate_limits(monkeypatch):
    import asyncio
    from app import sources

    sources._cache.clear()
    monkeypatch.setattr(sources, "PAUSE_BETWEEN_CALLS", 0)
    calls = {"n": 0}

    async def fake_get_json(client, url, params):
        if "himalayas" in url:
            calls["n"] += 1
            if calls["n"] == 1:
                return {"jobs": [{"title": "Backend Engineer", "companyName": "X", "locationRestrictions": ["Germany"],
                                  "applicationLink": "https://himalayas.app/c/x/jobs/1", "guid": "g1", "pubDate": 1}]}
            raise sources.SourceError("respondeu HTTP 429")
        return {"jobs": []}

    monkeypatch.setattr(sources, "_get_json", fake_get_json)
    jobs, errors, _ = asyncio.run(sources.search_profile("tech", "EU"))
    assert [j["title"] for j in jobs] == ["Backend Engineer"]      # o que chegou foi mantido
    assert "429" in errors["Himalayas"]
    assert calls["n"] == 2                                         # parou de insistir após o 429
    sources._cache.clear()


@pytest.mark.parametrize("title,profile,expected", [
    ("Customer Support Management Specialist", "tech", None),
    ("IT Support Analyst", "tech", "support"),
])
def test_classify_refinements(title, profile, expected):
    assert classify(title, profile) == expected


def test_reclassify_keeps_applied(tmp_path):
    path = tmp_path / "r.db"
    db.init(path)
    with db.connect(path) as conn:
        for i, (title, sub) in enumerate([("Freelance Copywriter", "dev"), ("Freelance Copywriter", "dev")]):
            jid = f"remotive:{i}"
            db.save_jobs(conn, [{**_job(jid, sub), "title": title}], "tech", "BR")
        db.set_status(conn, "tech", "BR", "remotive:1", applied=True)
        res = db.reclassify(conn, classify)
        ids = [j["id"] for j in db.list_jobs(conn, "tech", "BR")]
    assert res["removed"] == 1 and ids == ["remotive:1"]   # a aplicada fica




def test_list_jobs_reports_country_of_the_view(tmp_path):
    path = tmp_path / "c.db"
    db.init(path)
    with db.connect(path) as conn:
        job = _job("remotive:9")          # cadastrada primeiro como BR
        db.save_jobs(conn, [job], "tech", "BR")
        db.save_jobs(conn, [{**job, "country": "IE"}], "tech", "IE")
        assert db.list_jobs(conn, "tech", "IE")[0]["country"] == "IE"
        assert db.list_jobs(conn, "tech", "BR")[0]["country"] == "BR"
