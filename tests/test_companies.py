import asyncio
import sqlite3

from app import companies, db
from app.companies import (BY_ID, countries_in, fetch_description, parse_ashby, parse_greenhouse,
                           parse_lever, parse_smartrecruiters)


def test_countries_in():
    assert countries_in("Dublin, Ireland") == {"IE"}
    assert countries_in("São Paulo, Brasil") == {"BR"}
    assert countries_in("Remote - Brazil; Dublin") == {"BR", "IE"}
    assert countries_in("New York") == set()


def test_parse_greenhouse_filters_country_and_domain():
    comp = BY_ID["stripe"]
    data = {"jobs": [
        {"id": 1, "title": "Software Engineer", "absolute_url": "https://stripe.com/jobs/1", "location": {"name": "Dublin"}},
        {"id": 2, "title": "Data Analyst", "absolute_url": "https://stripe.com/jobs/2", "location": {"name": "Remote in Ireland"}},
        {"id": 3, "title": "Engineer", "absolute_url": "https://evil.example/jobs/3", "location": {"name": "Dublin"}},
        {"id": 4, "title": "Engineer", "absolute_url": "https://stripe.com/jobs/4", "location": {"name": "Seattle"}},
    ]}
    jobs = parse_greenhouse(comp, data)
    assert [j["id"] for j in jobs] == ["greenhouse:stripe:1", "greenhouse:stripe:2"]
    assert jobs[0]["modality"] == "nao_informado"          # Greenhouse não informa: não inventamos
    assert jobs[1]["modality"] == "remoto"
    assert jobs[0]["origin"] == "empresa" and jobs[0]["company"] == "Stripe"


def test_parse_lever_workplace_and_contract():
    comp = BY_ID["farfetch"]
    data = [{"id": "abc", "text": "Desenvolvedor Backend", "hostedUrl": "https://jobs.lever.co/farfetch/abc",
             "categories": {"commitment": "Full-Time", "location": "São Paulo", "allLocations": ["São Paulo"]},
             "workplaceType": "hybrid", "createdAt": 1793718911368, "descriptionPlain": "Descrição"},
            {"id": "x", "text": "Intern", "hostedUrl": "https://jobs.lever.co/farfetch/x",
             "categories": {"location": "Chicago"}, "workplaceType": "onsite"}]
    jobs = parse_lever(comp, data)
    assert len(jobs) == 1
    assert jobs[0]["modality"] == "hibrido" and jobs[0]["contract"] == "efetivo" and jobs[0]["countries"] == {"BR"}
    assert jobs[0]["description"] == "Descrição"


def test_parse_ashby():
    comp = BY_ID["notion"]
    data = {"jobs": [{"id": "1", "title": "Product Designer", "location": "Dublin", "workplaceType": "OnSite",
                      "employmentType": "FullTime", "jobUrl": "https://jobs.ashbyhq.com/notion/1", "isListed": True,
                      "descriptionPlain": "x"},
                     {"id": "2", "title": "Hidden", "location": "Dublin", "jobUrl": "https://jobs.ashbyhq.com/notion/2",
                      "isListed": False}]}
    jobs = parse_ashby(comp, data)
    assert len(jobs) == 1 and jobs[0]["modality"] == "presencial" and jobs[0]["countries"] == {"IE"}


def test_parse_smartrecruiters_builds_official_url():
    comp = BY_ID["endava"]
    data = {"content": [{"id": "744000", "name": "Senior Java Developer", "releasedDate": "2026-11-20T10:00:00Z",
                         "location": {"fullLocation": "Dublin, Ireland", "remote": False, "hybrid": True},
                         "typeOfEmployment": {"label": "Full-time"}}]}
    j = parse_smartrecruiters(comp, data, "IE")[0]
    assert j["url"] == "https://jobs.smartrecruiters.com/Endava/744000-senior-java-developer"
    assert j["modality"] == "hibrido" and j["contract"] == "efetivo"


def test_search_companies_classifies_by_profile(monkeypatch):
    raw = [
        {"id": "greenhouse:stripe:1", "title": "Software Engineer", "countries": {"IE"}},
        {"id": "smartrecruiters:endava:2", "title": "Air Export Agent", "countries": {"IE"}},
        {"id": "greenhouse:stripe:3", "title": "Account Executive", "countries": {"IE"}},
    ]

    async def fake_fetch():
        return [dict(r) for r in raw], {}
    monkeypatch.setattr(companies, "fetch_all_companies", fake_fetch)
    tech, _, tech_disc = asyncio.run(companies.search_companies("tech", "EU"))
    assert [j["title"] for j in tech] == ["Software Engineer"] and tech_disc == 2
    assert asyncio.run(companies.search_companies("tech", "BR"))[0] == []


def test_fetch_description_rejects_unknown_or_malformed_ids():
    # Nenhuma dessas chega à rede: protege contra usar o app para acessar endereços arbitrários
    for bad in ["greenhouse:naoexiste:123", "greenhouse:stripe:../../x", "lever:loadsmart:1",
                "greenhouse:expeditors:1", "http://evil.com", "", "greenhouse:stripe:1?x=1"]:
        assert asyncio.run(fetch_description(bad)) is None, bad


def test_migration_v4_to_v5_keeps_applied(tmp_path):
    path = tmp_path / "old.db"
    conn = sqlite3.connect(path)
    conn.executescript(db.SCHEMA.replace("    origin TEXT NOT NULL DEFAULT 'site',\n", ""))
    conn.execute("INSERT INTO jobs (id, source, title, modality, country, url, first_seen_at) "
                 "VALUES ('himalayas:x', 'himalayas', 'Dev', 'remoto', 'BR', 'https://himalayas.app/x', '2026-11-23')")
    conn.execute("INSERT INTO matches (profile, country, job_id, subarea, applied_at) "
                 "VALUES ('tech', 'BR', 'himalayas:x', 'dev', '2026-11-23T10:00:00')")
    conn.execute("PRAGMA user_version = 4")
    conn.commit(); conn.close()

    db.init(path)
    with db.connect(path) as c:
        j = db.list_jobs(c, "tech", "BR")[0]
        assert j["applied_at"] == "2026-11-23T10:00:00" and j["origin"] == "site"
        assert c.execute("PRAGMA user_version").fetchone()[0] == db.SCHEMA_VERSION


def test_location_cleanup_and_dedupe(monkeypatch):
    comp = BY_ID["endava"]
    data = {"content": [{"id": "1", "name": "Analista de Sistemas", "location": {"fullLocation": "São Paulo, , Brazil"}}]}
    assert parse_smartrecruiters(comp, data, "BR")[0]["location"] == "São Paulo, Brazil"

    async def fake_fetch():
        base = {"company": "QuintoAndar", "title": "Data Analyst", "location": "Brasil", "countries": {"BR"}}
        return [{**base, "id": "greenhouse:quintoandar:1"}, {**base, "id": "greenhouse:quintoandar:2"}], {}
    monkeypatch.setattr(companies, "fetch_all_companies", fake_fetch)
    assert len(asyncio.run(companies.search_companies("tech", "BR"))[0]) == 1


def test_greenhouse_modality_from_title():
    comp = BY_ID["stone"]
    data = {"jobs": [
        {"id": 1, "title": "Staff Data Engineer (Remoto)", "absolute_url": "https://job-boards.greenhouse.io/stone/jobs/1", "location": {"name": "Brasil"}},
        {"id": 2, "title": "Engenheiro híbrido Florianópolis", "absolute_url": "https://job-boards.greenhouse.io/stone/jobs/2", "location": {"name": "Brasil"}},
        {"id": 3, "title": "Engineer", "absolute_url": "https://job-boards.greenhouse.io/stone/jobs/3", "location": {"name": "São Paulo"}},
    ]}
    assert [j["modality"] for j in parse_greenhouse(comp, data)] == ["remoto", "hibrido", "nao_informado"]
