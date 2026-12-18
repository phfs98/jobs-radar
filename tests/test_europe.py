import pytest

from app.countries import COUNTRIES, EUROPE, places_in
from app.visa import visa_status


@pytest.mark.parametrize("text,expected", [
    ("Berlin, Germany", ["DE"]),
    ("Amsterdam; Remote - Europe", ["NL"]),
    ("Remote - EMEA", ["EU"]),
    ("Remote (Europe)", ["EU"]),
    ("Porto Alegre, Brazil", []),
    ("Porto, Portugal", ["PT"]),
    ("Lisboa", ["PT"]),
    ("Cambridge, MA", []),
    ("Birmingham, AL, United States", []),
    ("London, UK", ["GB"]),
    ("Zürich, Switzerland", ["CH"]),
    ("Luxembourg", ["LU"]),
    ("Berlin or Amsterdam", ["DE", "NL"]),
    ("Paris, France", ["FR"]),
    ("Madrid", ["ES"]),
    ("Stockholm", ["SE"]),
    ("Dublin, Ireland", ["IE"]),
    ("New York, NY", []),
    ("", []),
])
def test_places_in_europe(text, expected):
    assert places_in(text, "EU") == expected


def test_places_in_brazil_region():
    assert places_in("São Paulo, Brazil", "BR") == ["BR"]
    assert places_in("Remote - LATAM", "BR") == ["BR"]
    assert places_in("Dublin", "EU") == ["IE"]
    assert places_in("Berlin", "BR") == []


def test_europe_region_has_the_ten_countries():
    assert set(COUNTRIES["EU"]["members"]) == {"DE", "NL", "FR", "ES", "LU", "CH", "IE", "GB", "PT", "SE"}
    assert all(EUROPE[c]["name"] and EUROPE[c]["flag"] for c in COUNTRIES["EU"]["members"])


@pytest.mark.parametrize("text,expected", [
    ("We offer visa sponsorship for this role.", "sim"),
    ("Relocation support and visa assistance provided", "sim"),
    ("Eligible for the EU Blue Card", "sim"),
    ("We can sponsor your work permit", "sim"),
    ("We are unable to offer visa sponsorship.", "nao"),
    ("This role does not offer visa sponsorship", "nao"),
    ("Candidates must have the right to work in the UK.", "nao"),
    ("No sponsorship available", "nao"),
    ("Não oferecemos patrocínio de visto", "nao"),
    ("Oferecemos apoio com visto e relocation", "sim"),
    ("Python and SQL", ""),
    ("", ""),
])
def test_visa_status(text, expected):
    assert visa_status(text) == expected


@pytest.mark.parametrize("text", [
    "Afghanistan, Albania, Algeria, Andorra, Angola, Antarctica, Armenia, Austria, Azerbaijan, Belgium, France, Germany, Gr…",
    "Worldwide",
    "Anywhere in the world",
])
def test_long_country_lists_and_worldwide_are_remote_many_countries(text):
    assert places_in(text, "EU") == ["WW"]


def test_world_words_need_word_boundaries():
    assert places_in("Berlin (Globalization team)", "EU") == ["DE"]  # "Global" dentro de outra palavra não conta


# ---------- banco: migração v5 -> v6 e lista com país/visto ----------
import os
import stat
import sqlite3

from app import db


def _job(id_, location="Berlin, Germany", description="We offer visa sponsorship.", subarea="dev"):
    return {"id": id_, "source": "greenhouse", "origin": "empresa", "title": "Backend Engineer", "company": "C",
            "location": location, "modality": "remoto", "contract": "efetivo", "country": "IE",
            "url": "https://x.greenhouse.io/1", "excerpt": "", "description": description, "salary": "",
            "published_at": "", "subarea": subarea}


def _v5_db(path):
    db.init(path)
    with db.connect(path) as conn:
        db.save_jobs(conn, [_job("a"), _job("b", "Dublin", "")], "tech", "IE")
        db.set_status(conn, "tech", "IE", "a", applied=True)
        db.set_alert(conn, "tech", "IE", True, 1, 9)
        conn.execute("PRAGMA user_version = 5")


def test_migration_moves_tech_ireland_to_europe(tmp_path):
    path = tmp_path / "jobs.db"
    _v5_db(path)
    db.init(path)
    with db.connect(path) as conn:
        assert conn.execute("PRAGMA user_version").fetchone()[0] == 6
        assert db.list_jobs(conn, "tech", "IE") == []
        eu = {j["id"]: j for j in db.list_jobs(conn, "tech", "EU")}
        assert set(eu) == {"a", "b"} and eu["a"]["applied_at"]          # "já apliquei" preservado
        assert db.get_alert(conn, "tech", "EU")["weekly"]
        assert conn.execute("SELECT COUNT(*) FROM alerts WHERE profile='tech' AND country='IE'").fetchone()[0] == 0
    backup = tmp_path / "jobs.backup-v5.db"
    assert backup.exists() and stat.S_IMODE(os.stat(backup).st_mode) == 0o600


def test_migration_twice_changes_nothing(tmp_path):
    path = tmp_path / "jobs.db"
    _v5_db(path)
    db.init(path)
    db.init(path)
    with db.connect(path) as conn:
        assert len(db.list_jobs(conn, "tech", "EU")) == 2


def test_list_jobs_has_places_and_visa(tmp_path):
    path = tmp_path / "jobs.db"
    db.init(path)
    with db.connect(path) as conn:
        db.save_jobs(conn, [_job("a"), _job("b", "Remote - EMEA", "We are unable to offer visa sponsorship.")], "tech", "EU")
        db.save_jobs(conn, [_job("c", "São Paulo, Brazil", "")], "tech", "BR")
        eu = {j["id"]: j for j in db.list_jobs(conn, "tech", "EU")}
        assert eu["a"]["places"] == ["DE"] and eu["a"]["visa"] == "sim"
        assert eu["b"]["places"] == ["EU"] and eu["b"]["visa"] == "nao"
        assert "description" not in eu["a"]                              # lista continua sem a descrição
        assert db.list_jobs(conn, "tech", "BR")[0]["places"] == ["BR"]


# ---------- fontes com API ----------
import asyncio

from app import sources
from app.sources import parse_himalayas, parse_remotive


def test_remotive_accepts_europe_and_country_names_in_eu():
    data = {"jobs": [
        {"id": i, "url": f"https://remotive.com/remote-jobs/x-{i}", "title": "Dev", "company_name": "X",
         "candidate_required_location": loc, "publication_date": ""}
        for i, loc in enumerate(["Europe", "Germany", "USA only", "UK", "LATAM"], 1)]}
    assert [j["id"] for j in parse_remotive(data, "EU")] == ["remotive:1", "remotive:2", "remotive:4"]


def test_himalayas_eu_keeps_european_restrictions_only():
    mk = lambda g, r: {"title": "Dev", "companyName": "C", "guid": g, "pubDate": 1, "locationRestrictions": r,
                       "applicationLink": f"https://himalayas.app/companies/c/jobs/{g}"}
    data = {"jobs": [mk("a", ["Germany", "France"]), mk("b", ["United States"]), mk("c", [])]}
    assert [j["location"] for j in parse_himalayas(data, "EU")] == ["Germany, France", "Worldwide"]


def test_himalayas_eu_asks_one_country_at_a_time_without_term(monkeypatch):
    calls = []

    async def fake_get_json(client, url, params):
        calls.append(params)
        return {"jobs": []}
    monkeypatch.setattr(sources, "_get_json", fake_get_json)
    monkeypatch.setattr(sources, "PAUSE_BETWEEN_CALLS", 0)
    sources._cache.clear()
    asyncio.run(sources._fetch_himalayas(None, {"terms": ["developer"]}, "EU"))
    countries = sorted({p["country"] for p in calls})
    assert countries == sorted(COUNTRIES["EU"]["members"])
    assert all("q" not in p for p in calls) and {p.get("page") for p in calls} == {1, 2}


# ---------- empresas ----------
from app import companies
from app.companies import BY_ID, countries_in, parse_greenhouse


def test_countries_in_knows_europe():
    assert countries_in("Berlin, Germany") == {"DE"}
    assert countries_in("London; Remote - Europe") == {"GB", "EU"}
    assert countries_in("Dublin, Ireland") == {"IE"}
    assert countries_in("Porto Alegre, Brasil") == {"BR"}


def test_new_european_companies_are_listed_with_official_domains():
    for cid in ("adyen", "celonis", "hellofresh", "n26", "sumup", "doctolib", "qonto", "mollie",
                "farfetch", "deliveryhero", "continental", "endava", "lovable", "proton"):
        assert cid in BY_ID, cid
    assert "hellofresh.com" in BY_ID["hellofresh"]["domains"] and "n26.com" in BY_ID["n26"]["domains"]


def test_search_companies_europe_region(monkeypatch):
    comp = BY_ID["adyen"]
    data = {"jobs": [
        {"id": 1, "title": "Backend Engineer", "absolute_url": "https://job-boards.greenhouse.io/adyen/jobs/1", "location": {"name": "Amsterdam"}},
        {"id": 2, "title": "Data Engineer", "absolute_url": "https://job-boards.greenhouse.io/adyen/jobs/2", "location": {"name": "Remote - Europe"}},
        {"id": 3, "title": "Software Engineer", "absolute_url": "https://job-boards.greenhouse.io/adyen/jobs/3", "location": {"name": "São Paulo"}},
        {"id": 4, "title": "Software Engineer", "absolute_url": "https://job-boards.greenhouse.io/adyen/jobs/4", "location": {"name": "Chicago"}},
    ]}
    raw = parse_greenhouse(comp, data)

    async def fake_fetch():
        return raw, {}
    monkeypatch.setattr(companies, "fetch_all_companies", fake_fetch)
    eu, _, _ = asyncio.run(companies.search_companies("tech", "EU"))
    br, _, _ = asyncio.run(companies.search_companies("tech", "BR"))
    assert sorted(j["title"] for j in eu) == ["Backend Engineer", "Data Engineer"]
    assert all(j["country"] == "EU" for j in eu)
    assert [j["title"] for j in br] == ["Software Engineer"]


def test_jobicy_eu_drops_countries_outside_the_ten():
    from app.sources import parse_jobicy
    mk = lambda i, geo: {"id": i, "url": f"https://jobicy.com/jobs/{i}", "jobTitle": "Dev", "companyName": "C", "jobGeo": geo}
    data = {"jobs": [mk(1, "Poland"), mk(2, "Germany"), mk(3, "Europe"), mk(4, "Romania, Bulgaria"), mk(5, "Anywhere")]}
    assert [j["id"] for j in parse_jobicy(data, "EU")] == ["jobicy:2", "jobicy:3", "jobicy:5"]
    assert len(parse_jobicy(data, "BR")) == 5   # Brasil: comportamento de antes


def test_list_jobs_is_not_cut_at_1000(tmp_path):
    path = tmp_path / "jobs.db"
    db.init(path)
    with db.connect(path) as conn:
        db.save_jobs(conn, [_job(f"g{i}") for i in range(1500)], "tech", "EU")
        assert len(db.list_jobs(conn, "tech", "EU")) == 1500


def test_ashby_location_gets_country_from_address():
    from app.companies import parse_ashby
    data = {"jobs": [{"id": "1", "title": "Backend Engineer", "location": "Besançon", "jobUrl": "https://jobs.ashbyhq.com/p/1",
                      "address": {"postalAddress": {"addressCountry": "France"}}},
                     {"id": "2", "title": "Backend Engineer", "location": "Paris, France", "jobUrl": "https://jobs.ashbyhq.com/p/2",
                      "address": {"postalAddress": {"addressCountry": "France"}}}]}
    jobs = parse_ashby(BY_ID["pennylane"], data)
    assert [j["location"] for j in jobs] == ["Besançon, France", "Paris, France"]   # sem repetir o país
    assert places_in(jobs[0]["location"], "EU") == ["FR"]


def test_save_jobs_refreshes_location(tmp_path):
    path = tmp_path / "jobs.db"
    db.init(path)
    with db.connect(path) as conn:
        db.save_jobs(conn, [_job("a", "Besançon")], "tech", "EU")
        db.save_jobs(conn, [_job("a", "Besançon, France")], "tech", "EU")
        assert db.list_jobs(conn, "tech", "EU")[0]["places"] == ["FR"]


@pytest.mark.parametrize("text,expected", [
    ("Relocation assistance will not be provided for this role.", ""),
    ("We offer relocation assistance.", "reloc"),
    ("Relocation support in case of international mobility", "reloc"),
    ("Relocation support and visa sponsorship where applicable", "sim"),
    ("We can sponsor visas", "sim"),
    ("This position may be eligible for relocation assistance.", "reloc"),
])
def test_visa_vs_relocation(text, expected):
    assert visa_status(text) == expected


@pytest.mark.parametrize("text", [
    "Visa sponsorship is not available for this role.",
    "visa sponsorship is not offered",
    "Visa sponsorship: No",
    "Visa sponsorship is unavailable.",
    "We do not provide visa assistance.",
    "We are unable to provide visa support.",
    "Visa sponsorship and relocation support are not available.",
])
def test_negative_after_the_visa_phrase_is_nao(text):
    assert visa_status(text) == "nao"


def test_visa_reading_is_cached_between_list_calls(tmp_path):
    from app import visa
    path = tmp_path / "jobs.db"
    db.init(path)
    with db.connect(path) as conn:
        db.save_jobs(conn, [_job(f"v{i}", description=f"Job {i}. We offer visa sponsorship.") for i in range(50)], "tech", "EU")
        db.list_jobs(conn, "tech", "EU")
        before = visa.visa_status.cache_info().hits
        db.list_jobs(conn, "tech", "EU")
        assert visa.visa_status.cache_info().hits - before >= 50


def test_smartrecruiters_one_failing_country_keeps_the_others(monkeypatch):
    comp = BY_ID["deliveryhero"]
    asked = []

    async def fake_get_json(client, url, params=None):
        asked.append(params["country"])
        if params["country"] == "es":
            raise companies.CompanyError("HTTP 500")
        if params["country"] == "de":
            return {"totalFound": 1, "content": [{"id": "1", "name": "Backend Engineer",
                                                  "location": {"fullLocation": "Berlin, Germany"}}]}
        return {"totalFound": 0, "content": []}

    slept = []

    async def fake_sleep(sec):
        slept.append(sec)
    monkeypatch.setattr(companies, "_get_json", fake_get_json)
    monkeypatch.setattr(companies.asyncio, "sleep", fake_sleep)
    jobs = asyncio.run(companies._fetch(None, comp))
    assert [j["title"] for j in jobs] == ["Backend Engineer"]   # a falha da Espanha não apaga a Alemanha
    assert len(slept) >= len(asked) - 1                          # pausa entre todas as consultas
