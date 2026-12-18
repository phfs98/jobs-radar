"""Fontes de vagas com API pública e gratuita (verificadas em 23/11/2026).

Todas as três só publicam vagas REMOTAS. Termos de uso respeitados:
- Remotive: citar a fonte, linkar a URL original, no máximo ~4 consultas/dia.
- Jobicy: citar a fonte e mandar o botão de candidatura para a URL original.
- Himalayas: uso da API pública de busca.
Por isso existe cache: a mesma busca não é repetida antes do tempo mínimo.
"""
import asyncio
import json
import time
from datetime import datetime, timezone

import httpx

from .countries import get_country, places_in
from .textutil import clean_text, html_to_text, matches_location, safe_url

USER_AGENT = "jobs-warns/1.0 (app pessoal, uso local)"
TIMEOUT = httpx.Timeout(20.0, connect=10.0)
MAX_BYTES = 8 * 1024 * 1024  # não aceitamos respostas maiores que 8 MB

SOURCES = {
    "remotive": {
        "name": "Remotive",
        "site": "https://remotive.com",
        "domains": ["remotive.com"],
        "cache_seconds": 6 * 3600,
        "covers": "Vagas remotas do mundo todo. A API gratuita traz só as ~15 vagas mais recentes (sem busca), então aproveitamos as que batem com o perfil e aceitam o país.",
        "terms": "Pede para citar a fonte, linkar a vaga original e consultar no máximo ~4 vezes por dia. As vagas aparecem com 24h de atraso.",
    },
    "himalayas": {
        "name": "Himalayas",
        "site": "https://himalayas.app",
        "domains": ["himalayas.app"],
        "cache_seconds": 3600,
        "covers": "Vagas remotas, com filtro por país de residência.",
        "terms": "API pública de busca, 20 vagas por página.",
    },
    "jobicy": {
        "name": "Jobicy",
        "site": "https://jobicy.com",
        "domains": ["jobicy.com"],
        "cache_seconds": 3600,
        "covers": "Vagas remotas, com filtro por país (geo).",
        "terms": "Pede para citar a fonte e mandar a candidatura para a URL original.",
    },
}

_cache: dict[tuple, tuple[float, list]] = {}


class SourceError(Exception):
    pass


async def _get_json(client: httpx.AsyncClient, url: str, params: dict):
    async with client.stream("GET", url, params=params) as resp:
        if resp.status_code != 200:
            raise SourceError(f"respondeu HTTP {resp.status_code}")
        chunks, size = [], 0
        async for chunk in resp.aiter_bytes():
            size += len(chunk)
            if size > MAX_BYTES:
                raise SourceError("resposta grande demais, ignorada")
            chunks.append(chunk)
    try:
        return json.loads(b"".join(chunks))
    except ValueError:
        raise SourceError("resposta não é JSON válido")


def _iso_from_epoch(value) -> str:
    try:
        return datetime.fromtimestamp(int(value), tz=timezone.utc).isoformat()
    except (TypeError, ValueError, OSError):
        return ""


def _iso_from_text(value) -> str:
    if not value or not isinstance(value, str):
        return ""
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return ""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


_INTERN_WORDS = ("intern", "internship", "estagio", "estagiario", "estagiaria", "trainee", "graduate program")


def contract_type(title, raw_types) -> str:
    """estagio | efetivo | contrato | nao_informado.

    Usa o tipo informado pela fonte; o título só serve para detectar estágio
    (ex.: 'Software Engineering Intern'). Não adivinhamos quando a fonte não informa.
    """
    import unicodedata
    norm = lambda s: unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    t = " " + norm(title) + " "
    if any(f" {w} " in t.replace("-", " ").replace("/", " ") for w in _INTERN_WORDS):
        return "estagio"
    types = raw_types if isinstance(raw_types, list) else [raw_types]
    joined = " ".join(norm(x) for x in types if x)
    if "intern" in joined:
        return "estagio"
    if any(w in joined for w in ("contract", "freelance", "temporary", "temp")):
        return "contrato"
    if any(w in joined for w in ("full", "part", "permanent")):
        return "efetivo"
    return "nao_informado"


def _job(source, ext_id, title, company, location, url, excerpt, salary, published, country, contract,
         description=""):
    return {
        "origin": "site",
        "contract": contract,
        "description": html_to_text(description),
        "id": f"{source}:{ext_id}",
        "source": source,
        "title": clean_text(title, 200),
        "company": clean_text(company, 120),
        "location": clean_text(location, 160) or "Não informado",
        "modality": "remoto",  # todas as fontes de API atuais são só de vagas remotas
        "country": country,
        "url": url,
        "excerpt": clean_text(excerpt, 400),
        "salary": clean_text(salary, 80),
        "published_at": published,
    }


# ---------- parsers (separados da rede para poderem ser testados) ----------

def parse_remotive(data, country_code):
    c = get_country(country_code)
    out = []
    for item in (data or {}).get("jobs", []) or []:
        loc = item.get("candidate_required_location") or ""
        if not matches_location(loc, c["location_terms"]):
            continue
        url = safe_url(item.get("url"), SOURCES["remotive"]["domains"])
        if not url or not item.get("id") or not item.get("title"):
            continue
        out.append(_job("remotive", item["id"], item["title"], item.get("company_name"),
                        loc, url, item.get("description"), item.get("salary"),
                        _iso_from_text(item.get("publication_date")), country_code,
                        contract_type(item["title"], item.get("job_type")),
                        item.get("description")))
    return out


def parse_himalayas(data, country_code):
    c = get_country(country_code)
    out = []
    for item in (data or {}).get("jobs", []) or []:
        restrictions = item.get("locationRestrictions") or []
        loc = ", ".join(str(r) for r in restrictions) if restrictions else "Worldwide"
        if restrictions and not matches_location(loc, c["location_terms"] + [c["name_en"].lower()]):
            continue
        url = safe_url(item.get("applicationLink") or item.get("guid"), SOURCES["himalayas"]["domains"])
        ext_id = item.get("guid") or item.get("applicationLink")
        if not url or not ext_id or not item.get("title"):
            continue
        salary = ""
        if item.get("minSalary") and item.get("maxSalary"):
            salary = f"{item['minSalary']}–{item['maxSalary']} {item.get('currency') or ''} ({item.get('salaryPeriod') or ''})"
        out.append(_job("himalayas", ext_id, item["title"], item.get("companyName"), loc, url,
                        item.get("excerpt"), salary, _iso_from_epoch(item.get("pubDate")), country_code,
                        contract_type(item["title"], item.get("employmentType")),
                        item.get("description")))
    return out


def parse_jobicy(data, country_code):
    out = []
    for item in (data or {}).get("jobs", []) or []:
        url = safe_url(item.get("url"), SOURCES["jobicy"]["domains"])
        if not url or not item.get("id") or not item.get("jobTitle"):
            continue
        # geo=europe também traz vagas só da Polônia, Romênia etc.: na Europa ficam só os 10 países
        if country_code == "EU" and not places_in(item.get("jobGeo") or "", "EU"):
            continue
        salary = ""
        if item.get("annualSalaryMin") and item.get("annualSalaryMax"):
            salary = f"{item['annualSalaryMin']}–{item['annualSalaryMax']} {item.get('salaryCurrency') or ''}/ano"
        out.append(_job("jobicy", item["id"], item["jobTitle"], item.get("companyName"),
                        item.get("jobGeo"), url, item.get("jobExcerpt"), salary,
                        _iso_from_text(item.get("pubDate")), country_code,
                        contract_type(item["jobTitle"], item.get("jobType")),
                        item.get("jobDescription")))
    return out


# ---------- busca na rede ----------
# Observação (testado em 23/11/2026): a API gratuita do Remotive ignora busca e
# categoria e devolve sempre as mesmas ~15 vagas recentes. Por isso fazemos
# UMA consulta (com cache de 6h) e aproveitamos só as que batem com o perfil.

PAUSE_BETWEEN_CALLS = 1.5  # segundos entre consultas à mesma fonte (evita bloqueio)


async def _cached(name, key, coro_factory):
    full_key = (name, *key)
    cached = _cache.get(full_key)
    if cached and time.time() - cached[0] < SOURCES[name]["cache_seconds"]:
        return cached[1], False
    result = await coro_factory()
    _cache[full_key] = (time.time(), result)
    return result, True


async def _fetch_remotive(client, plan, country):
    data, _ = await _cached("remotive", (country,), lambda: _get_json(
        client, "https://remotive.com/api/remote-jobs", {"limit": 200}))
    return parse_remotive(data, country)


class PartialResult(Exception):
    """Algumas consultas funcionaram e outras falharam: guardamos o que veio."""

    def __init__(self, jobs, message):
        super().__init__(message)
        self.jobs = jobs


async def _many(name, keys_and_calls):
    """Faz várias consultas à mesma fonte, uma por vez e com pausa.

    Se a fonte pedir para parar (HTTP 429 = consultas demais), paramos na hora
    e mantemos as vagas que já chegaram. Falhas não entram no cache, então a
    próxima busca tenta de novo.
    """
    jobs, failures = [], []
    for key, call in keys_and_calls:
        try:
            result, fresh = await _cached(name, key, call)
        except SourceError as e:
            failures.append(str(e))
            if "429" in str(e):
                failures.append("a fonte pediu uma pausa; tente de novo mais tarde")
                break
            continue
        jobs += result
        if fresh:
            await asyncio.sleep(PAUSE_BETWEEN_CALLS)
    if failures and not jobs:
        raise SourceError("; ".join(dict.fromkeys(failures)))
    if failures:
        raise PartialResult(jobs, "parte das consultas falhou: " + "; ".join(dict.fromkeys(failures)))
    return jobs


async def _fetch_himalayas(client, plan, country):
    if country == "EU":
        # A API aceita UM país por consulta (docs, 17/12/2026). Para não multiplicar consultas
        # (10 países x termos), pedimos as vagas de cada país sem termo, 2 páginas, e o filtro
        # por título (classify) separa as da área.
        def make_page(code, page):
            async def call():
                return parse_himalayas(await _get_json(
                    client, "https://himalayas.app/jobs/api/search", {"country": code, "page": page}), country)
            return call
        members = get_country("EU")["members"]
        return await _many("himalayas", [(("EU", code, page), make_page(code, page))
                                         for code in members for page in (1, 2)])

    def make(term):
        async def call():
            return parse_himalayas(await _get_json(
                client, "https://himalayas.app/jobs/api/search", {"q": term, "country": country}), country)
        return call
    return await _many("himalayas", [((country, t.lower()), make(t)) for t in plan["terms"]])


async def _fetch_jobicy(client, plan, country):
    geo = get_country(country)["jobicy_geo"]

    def make(industry):
        async def call():
            return parse_jobicy(await _get_json(
                client, "https://jobicy.com/api/v2/remote-jobs",
                {"count": 50, "geo": geo, "industry": industry}), country)
        return call
    return await _many("jobicy", [((country, i), make(i)) for i in plan["jobicy_industries"]])


_FETCHERS = {"himalayas": _fetch_himalayas, "jobicy": _fetch_jobicy, "remotive": _fetch_remotive}


async def search_profile(profile_id: str, country: str):
    """Busca todas as subáreas de um perfil num país.

    Devolve (vagas, erros_por_fonte, descartadas). Cada vaga ganha 'profile' e
    'subarea'. Vagas cujo título não tem relação com o perfil são descartadas.
    """
    from .profiles import classify, get_profile, search_terms

    get_country(country)
    profile = get_profile(profile_id)
    # termos de estágio: o filtro por título depois garante que a vaga é da área do perfil
    intern_terms = ["intern"] + (["estágio"] if country == "BR" else [])
    plan = {
        "terms": search_terms(profile_id, None, country) + intern_terms,
        "jobicy_industries": [s["jobicy_industry"] for s in profile["subareas"].values() if s["jobicy_industry"]],
    }
    raw, errors = [], {}
    async with httpx.AsyncClient(timeout=TIMEOUT, headers={"User-Agent": USER_AGENT},
                                 follow_redirects=False, verify=True) as client:
        names = list(_FETCHERS)
        results = await asyncio.gather(*(_FETCHERS[n](client, plan, country) for n in names),
                                       return_exceptions=True)
    for name, res in zip(names, results):
        if isinstance(res, PartialResult):
            raw += res.jobs
            errors[SOURCES[name]["name"]] = str(res)
        elif isinstance(res, Exception):
            msg = str(res) if isinstance(res, SourceError) else type(res).__name__
            errors[SOURCES[name]["name"]] = msg or "falhou"
        else:
            raw += res

    jobs, seen, discarded = [], set(), 0
    for j in raw:
        if j["id"] in seen:
            continue
        seen.add(j["id"])
        sub = classify(j["title"], profile_id)
        if not sub:
            discarded += 1
            continue
        jobs.append({**j, "profile": profile_id, "subarea": sub})
    return jobs, errors, discarded
