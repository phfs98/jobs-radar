"""Vagas direto dos sites de carreira das empresas.

Usa as APIs PÚBLICAS e oficiais dos sistemas de recrutamento (feitas para
mostrar vagas em outros sites):
- Greenhouse:      https://boards-api.greenhouse.io/v1/boards/{token}/jobs
- Lever:           https://api.lever.co/v0/postings/{token}?mode=json
- Ashby:           https://api.ashbyhq.com/posting-api/job-board/{token}
- SmartRecruiters: https://api.smartrecruiters.com/v1/companies/{token}/postings

Cada empresa abaixo foi TESTADA em 23/11/2026: respondeu e tinha vagas no
Brasil e/ou na Irlanda. "domains" = domínios oficiais aceitos nos links de
candidatura (qualquer outro link é descartado por segurança).
Vagas só entram se o título tiver relação com o perfil (ver profiles.classify).
"""
import asyncio
import re
import time
from datetime import datetime, timezone

import httpx

from .countries import EU_ANY, EUROPE
from .textutil import clean_text, html_to_text, safe_url

GH = ["greenhouse.io"]
COMPANIES = [
    # ---- tecnologia (Greenhouse) ----
    {"id": "stripe", "name": "Stripe", "ats": "greenhouse", "token": "stripe", "domains": ["stripe.com"] + GH},
    {"id": "intercom", "name": "Intercom (Fin)", "ats": "greenhouse", "token": "intercom", "domains": GH},
    {"id": "datadog", "name": "Datadog", "ats": "greenhouse", "token": "datadog", "domains": ["datadoghq.com"] + GH},
    {"id": "squarespace", "name": "Squarespace", "ats": "greenhouse", "token": "squarespace", "domains": ["squarespace.com"] + GH},
    {"id": "dropbox", "name": "Dropbox", "ats": "greenhouse", "token": "dropbox", "domains": ["dropbox.com"] + GH},
    {"id": "figma", "name": "Figma", "ats": "greenhouse", "token": "figma", "domains": GH},
    {"id": "okta", "name": "Okta", "ats": "greenhouse", "token": "okta", "domains": ["okta.com"] + GH},
    {"id": "mongodb", "name": "MongoDB", "ats": "greenhouse", "token": "mongodb", "domains": ["mongodb.com"] + GH},
    {"id": "airbnb", "name": "Airbnb", "ats": "greenhouse", "token": "airbnb", "domains": ["airbnb.com"] + GH},
    {"id": "twilio", "name": "Twilio", "ats": "greenhouse", "token": "twilio", "domains": GH},
    {"id": "elastic", "name": "Elastic", "ats": "greenhouse", "token": "elastic", "domains": ["elastic.co"] + GH},
    {"id": "coinbase", "name": "Coinbase", "ats": "greenhouse", "token": "coinbase", "domains": ["coinbase.com"] + GH},
    {"id": "pinterest", "name": "Pinterest", "ats": "greenhouse", "token": "pinterest", "domains": ["pinterestcareers.com"] + GH},
    {"id": "tines", "name": "Tines", "ats": "greenhouse", "token": "tines", "domains": GH},
    {"id": "quintoandar", "name": "QuintoAndar", "ats": "greenhouse", "token": "quintoandar", "domains": GH},
    {"id": "vtex", "name": "VTEX", "ats": "greenhouse", "token": "vtex", "domains": GH},
    {"id": "wildlife", "name": "Wildlife Studios", "ats": "greenhouse", "token": "wildlifestudios", "domains": GH},
    {"id": "ebanx", "name": "EBANX", "ats": "greenhouse", "token": "ebanx", "domains": GH},
    {"id": "toast", "name": "Toast", "ats": "greenhouse", "token": "toast", "domains": ["toasttab.com"] + GH},
    {"id": "gitlab", "name": "GitLab", "ats": "greenhouse", "token": "gitlab", "domains": GH},
    # ---- tecnologia (Ashby / SmartRecruiters) ----
    {"id": "wayflyer", "name": "Wayflyer", "ats": "ashby", "token": "wayflyer", "domains": ["ashbyhq.com"]},
    {"id": "notion", "name": "Notion", "ats": "ashby", "token": "notion", "domains": ["ashbyhq.com"]},
    {"id": "openai", "name": "OpenAI", "ats": "ashby", "token": "openai", "domains": ["ashbyhq.com"]},
    {"id": "experian", "name": "Experian", "ats": "smartrecruiters", "token": "Experian", "domains": ["smartrecruiters.com"]},
    {"id": "version1", "name": "Version 1", "ats": "smartrecruiters", "token": "Version1", "domains": ["smartrecruiters.com"]},
    {"id": "servicenow", "name": "ServiceNow", "ats": "smartrecruiters", "token": "ServiceNow", "domains": ["smartrecruiters.com"]},
    # ---- empresas do Ibovespa com API pública (testadas em 24/11/2026) ----
    # Itaú tem conta na SmartRecruiters, mas só com vagas de TESTE de 2020: não incluída.
    {"id": "stone", "name": "Stone", "ats": "greenhouse", "token": "stone", "domains": GH},
    {"id": "btg", "name": "BTG Pactual", "ats": "greenhouse", "token": "btgpactual", "domains": ["btgpactual.com"] + GH},
    {"id": "xp", "name": "XP Inc", "ats": "greenhouse", "token": "xpinc", "domains": GH},
    {"id": "ambev", "name": "AB InBev / Ambev", "ats": "greenhouse", "token": "abinbev", "domains": GH},
    {"id": "nubank", "name": "Nubank", "ats": "ashby", "token": "nubank", "domains": ["ashbyhq.com"]},
    # ---- Europa (tecnologia): API pública testada em 17/12/2026, com vagas nos 10 países ----
    # domínios = para onde a própria API manda o link da vaga (conferido no mesmo dia)
    {"id": "adyen", "name": "Adyen", "ats": "greenhouse", "token": "adyen", "domains": GH},
    {"id": "celonis", "name": "Celonis", "ats": "greenhouse", "token": "celonis", "domains": GH},
    {"id": "hellofresh", "name": "HelloFresh", "ats": "greenhouse", "token": "hellofresh", "domains": ["hellofresh.com"] + GH},
    {"id": "n26", "name": "N26", "ats": "greenhouse", "token": "n26", "domains": ["n26.com"] + GH},
    {"id": "deliveroo", "name": "Deliveroo", "ats": "greenhouse", "token": "deliveroo", "domains": GH},
    {"id": "monzo", "name": "Monzo", "ats": "greenhouse", "token": "monzo", "domains": GH},
    {"id": "tide", "name": "Tide", "ats": "greenhouse", "token": "tide", "domains": GH},
    {"id": "gocardless", "name": "GoCardless", "ats": "greenhouse", "token": "gocardless", "domains": GH},
    {"id": "sumup", "name": "SumUp", "ats": "greenhouse", "token": "sumup", "domains": ["sumup.com"] + GH},
    {"id": "proton", "name": "Proton", "ats": "greenhouse", "token": "proton", "domains": GH},
    {"id": "scandit", "name": "Scandit", "ats": "greenhouse", "token": "scandit", "domains": ["scandit.com"] + GH},
    {"id": "feedzai", "name": "Feedzai", "ats": "greenhouse", "token": "feedzai", "domains": ["feedzai.com"] + GH},
    {"id": "catawiki", "name": "Catawiki", "ats": "greenhouse", "token": "catawiki", "domains": GH},
    {"id": "typeform", "name": "Typeform", "ats": "greenhouse", "token": "typeform", "domains": GH},
    {"id": "doctolib", "name": "Doctolib", "ats": "ashby", "token": "doctolib", "domains": ["ashbyhq.com"]},
    {"id": "alan", "name": "Alan", "ats": "ashby", "token": "alan", "domains": ["ashbyhq.com"]},
    {"id": "pennylane", "name": "Pennylane", "ats": "ashby", "token": "pennylane", "domains": ["ashbyhq.com"]},
    {"id": "qonto", "name": "Qonto", "ats": "ashby", "token": "qonto", "domains": ["ashbyhq.com"]},
    {"id": "mollie", "name": "Mollie", "ats": "ashby", "token": "mollie", "domains": ["ashbyhq.com"]},
    {"id": "getyourguide", "name": "GetYourGuide", "ats": "ashby", "token": "getyourguide", "domains": ["ashbyhq.com"]},
    {"id": "elevenlabs", "name": "ElevenLabs", "ats": "ashby", "token": "elevenlabs", "domains": ["ashbyhq.com"]},
    {"id": "synthesia", "name": "Synthesia", "ats": "ashby", "token": "synthesia", "domains": ["ashbyhq.com"]},
    {"id": "wayve", "name": "Wayve", "ats": "ashby", "token": "wayve", "domains": ["ashbyhq.com"]},
    {"id": "lovable", "name": "Lovable", "ats": "ashby", "token": "lovable", "domains": ["ashbyhq.com"]},
    {"id": "pleo", "name": "Pleo", "ats": "ashby", "token": "pleo", "domains": ["ashbyhq.com"]},
    {"id": "farfetch", "name": "Farfetch", "ats": "lever", "token": "farfetch", "domains": ["lever.co"]},
    {"id": "jobandtalent", "name": "Jobandtalent", "ats": "lever", "token": "jobandtalent", "domains": ["lever.co"]},
    {"id": "swile", "name": "Swile", "ats": "lever", "token": "swile", "domains": ["lever.co"]},
    {"id": "deliveryhero", "name": "Delivery Hero", "ats": "smartrecruiters", "token": "DeliveryHero", "domains": ["smartrecruiters.com"]},
    {"id": "continental", "name": "Continental", "ats": "smartrecruiters", "token": "Continental", "domains": ["smartrecruiters.com"]},
    {"id": "endava", "name": "Endava", "ats": "smartrecruiters", "token": "Endava", "domains": ["smartrecruiters.com"]},
]
BY_ID = {c["id"]: c for c in COMPANIES}

USER_AGENT = "jobs-warns/1.0 (app pessoal, uso local)"
TIMEOUT = httpx.Timeout(30.0, connect=10.0)
MAX_BYTES = 30 * 1024 * 1024
CACHE_SECONDS = 6 * 3600
PAUSE = 0.4

BR_RE = re.compile(r"\b(brazil|brasil|s[aã]o paulo|rio de janeiro|belo horizonte|curitiba|porto alegre|"
                   r"florian[oó]polis|recife|campinas|bras[ií]lia|salvador|fortaleza|goi[aâ]nia)\b", re.I)
REGION_CODES = {"BR": {"BR"}, "EU": set(EUROPE) | {"EU"}}  # que países cada região aceita

_cache: dict[str, tuple[float, list]] = {}


class CompanyError(Exception):
    pass


async def _get_json(client, url, params=None):
    async with client.stream("GET", url, params=params) as resp:
        if resp.status_code != 200:
            raise CompanyError(f"HTTP {resp.status_code}")
        chunks, size = [], 0
        async for chunk in resp.aiter_bytes():
            size += len(chunk)
            if size > MAX_BYTES:
                raise CompanyError("resposta grande demais")
            chunks.append(chunk)
    import json
    try:
        return json.loads(b"".join(chunks))
    except ValueError:
        raise CompanyError("resposta não é JSON")


def countries_in(text: str) -> set[str]:
    """Países citados na localização: BR, os 10 da Europa (inclui IE) e "EU" (só "Europe/EMEA")."""
    text = text or ""
    out = {"BR"} if BR_RE.search(text) else set()
    out |= {code for code, c in EUROPE.items() if c["rx"].search(text)}
    if EU_ANY.search(text):
        out.add("EU")
    return out


def _modality_from_text(text: str) -> str:
    """Só marca a modalidade quando o texto (local ou título) diz explicitamente."""
    t = (text or "").lower()
    if "hybrid" in t or "híbrido" in t or "hibrido" in t:
        return "hibrido"
    if "remote" in t or "remoto" in t or "home office" in t:
        return "remoto"
    if "presencial" in t or "on-site" in t or "onsite" in t or "in-office" in t:
        return "presencial"
    return "nao_informado"


_WP = {"onsite": "presencial", "on-site": "presencial", "hybrid": "hibrido", "remote": "remoto"}


def _iso(value) -> str:
    if value in (None, ""):
        return ""
    try:
        if isinstance(value, (int, float)):
            return datetime.fromtimestamp(value / 1000 if value > 10**11 else value, tz=timezone.utc).isoformat()
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return (dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)).astimezone(timezone.utc).isoformat()
    except (ValueError, OSError, OverflowError):
        return ""


def _job(comp, ext_id, title, location, url, countries, modality, raw_contract, published, description=""):
    from .sources import contract_type  # mesma regra de estágio/efetivo/contrato das outras fontes
    url = safe_url(url, comp["domains"])
    if not url or not title or not countries:
        return None
    text = html_to_text(description)
    location = re.sub(r"\s*,(\s*,)+\s*", ", ", location or "").strip(" ,")  # "São Paulo, , Brazil"
    return {
        "id": f"{comp['ats']}:{comp['id']}:{ext_id}",
        "source": comp["ats"],
        "origin": "empresa",
        "title": clean_text(title, 200),
        "company": comp["name"],
        "location": clean_text(location, 160) or "Não informado",
        "modality": modality,
        "contract": contract_type(title, raw_contract),
        "countries": countries,
        "url": url,
        "excerpt": clean_text(text, 300),
        "description": text,
        "salary": "",
        "published_at": published,
    }


# ---------- parsers (separados da rede para poderem ser testados) ----------

def parse_greenhouse(comp, data):
    out = []
    for j in (data or {}).get("jobs", []) or []:
        loc = (j.get("location") or {}).get("name", "")
        job = _job(comp, j.get("id"), j.get("title"), loc, j.get("absolute_url"), countries_in(loc),
                   _modality_from_text(f"{loc} {j.get('title') or ''}"), None,
                   _iso(j.get("first_published") or j.get("updated_at")),
                   j.get("content") or "")
        if job:
            out.append(job)
    return out


def parse_lever(comp, data):
    out = []
    for j in data if isinstance(data, list) else []:
        cat = j.get("categories") or {}
        locs = [cat.get("location") or ""] + list(cat.get("allLocations") or [])
        loc_text = ", ".join(dict.fromkeys(x for x in locs if x))
        cc = (j.get("country") or "").upper()  # a Lever manda o país (ISO) quando a empresa informa
        countries = countries_in(loc_text) | ({cc} if cc in REGION_CODES["EU"] | {"BR"} else set())
        modality = _WP.get((j.get("workplaceType") or "").lower(), _modality_from_text(loc_text))
        job = _job(comp, j.get("id"), j.get("text"), loc_text, j.get("hostedUrl"), countries, modality,
                   cat.get("commitment"), _iso(j.get("createdAt")), j.get("descriptionPlain") or j.get("description"))
        if job:
            out.append(job)
    return out


def parse_ashby(comp, data):
    out = []
    for j in (data or {}).get("jobs", []) or []:
        if j.get("isListed") is False:
            continue
        locs = [j.get("location") or ""] + [s.get("location", "") for s in (j.get("secondaryLocations") or [])]
        addr = ((j.get("address") or {}).get("postalAddress") or {}).get("addressCountry") or ""
        loc_text = ", ".join(dict.fromkeys(x for x in locs if x))
        if addr and addr.lower() not in loc_text.lower():  # "Besançon" -> "Besançon, France" (país visível na vaga)
            loc_text = f"{loc_text}, {addr}" if loc_text else addr
        modality = _WP.get((j.get("workplaceType") or "").lower(),
                           "remoto" if j.get("isRemote") else _modality_from_text(loc_text))
        job = _job(comp, j.get("id"), j.get("title"), loc_text, j.get("jobUrl"), countries_in(loc_text + " " + addr),
                   modality, j.get("employmentType"), _iso(j.get("publishedAt")),
                   j.get("descriptionPlain") or j.get("descriptionHtml"))
        if job:
            out.append(job)
    return out


def parse_smartrecruiters(comp, data, country):
    out = []
    for j in (data or {}).get("content", []) or []:
        loc = j.get("location") or {}
        if loc.get("remote"):
            modality = "remoto"
        elif loc.get("hybrid"):
            modality = "hibrido"
        else:
            modality = "presencial"  # a SmartRecruiters informa explicitamente remoto/híbrido
        slug = re.sub(r"[^a-z0-9]+", "-", (j.get("name") or "").lower()).strip("-")
        url = f"https://jobs.smartrecruiters.com/{comp['token']}/{j.get('id')}-{slug}"
        job = _job(comp, j.get("id"), j.get("name"), loc.get("fullLocation") or "", url, {country}, modality,
                   (j.get("typeOfEmployment") or {}).get("label"), _iso(j.get("releasedDate")))
        if job:
            out.append(job)
    return out


# ---------- rede ----------

async def _fetch(client, comp):
    ats, token = comp["ats"], comp["token"]
    if ats == "greenhouse":
        # content=true: a API oficial já manda a descrição de todas as vagas numa consulta só
        return parse_greenhouse(comp, await _get_json(client, f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs",
                                                      {"content": "true"}))
    if ats == "lever":
        return parse_lever(comp, await _get_json(client, f"https://api.lever.co/v0/postings/{token}", {"mode": "json"}))
    if ats == "ashby":
        return parse_ashby(comp, await _get_json(client, f"https://api.ashbyhq.com/posting-api/job-board/{token}"))
    if ats == "smartrecruiters":
        # 1 país por consulta (Brasil + os 10 da Europa): pausa entre TODAS as consultas e, se um
        # país falhar, os outros continuam. Só vira erro da empresa se todos falharem.
        jobs, failures, calls = [], [], 0
        countries = ("BR", *EUROPE)
        for country in countries:
            try:
                for offset in (0, 100, 200):
                    if calls:
                        await asyncio.sleep(PAUSE)
                    calls += 1
                    data = await _get_json(client, f"https://api.smartrecruiters.com/v1/companies/{token}/postings",
                                           {"country": country.lower(), "limit": 100, "offset": offset})
                    jobs += parse_smartrecruiters(comp, data, country)
                    if offset + 100 >= (data or {}).get("totalFound", 0):
                        break
            except CompanyError as e:
                failures.append(e)
        if failures and len(failures) == len(countries):
            raise failures[0]
        return jobs
    raise CompanyError("sistema desconhecido")


async def fetch_all_companies():
    """Busca todas as empresas (com cache de 6h). Devolve (vagas, erros por empresa)."""
    jobs, errors = [], {}
    async with httpx.AsyncClient(timeout=TIMEOUT, headers={"User-Agent": USER_AGENT},
                                 follow_redirects=False, verify=True) as client:
        async def run_ats(ats):
            for comp in [c for c in COMPANIES if c["ats"] == ats]:
                cached = _cache.get(comp["id"])
                if cached and time.time() - cached[0] < CACHE_SECONDS:
                    jobs.extend(cached[1]); continue
                try:
                    result = await _fetch(client, comp)
                    _cache[comp["id"]] = (time.time(), result)
                    jobs.extend(result)
                except Exception as e:  # uma empresa com problema não derruba as outras
                    errors[comp["name"]] = str(e) if isinstance(e, CompanyError) else type(e).__name__
                await asyncio.sleep(PAUSE)
        await asyncio.gather(*(run_ats(a) for a in ("greenhouse", "lever", "ashby", "smartrecruiters")))
    return jobs, errors


async def search_companies(profile_id: str, country: str):
    """Vagas das empresas para um perfil e país. Devolve (vagas, erros, descartadas)."""
    from .profiles import classify

    raw, errors = await fetch_all_companies()
    out, discarded, seen = [], 0, set()
    for j in raw:
        if not (j["countries"] & REGION_CODES[country]):
            continue
        # a mesma vaga às vezes é publicada 2x (uma por escritório/idioma): mostramos uma só
        key = (j.get("company"), j.get("title", "").lower(), j.get("location", "").lower())
        if key in seen:
            continue
        seen.add(key)
        sub = classify(j["title"], profile_id)
        if not sub:
            discarded += 1
            continue
        job = {k: v for k, v in j.items() if k != "countries"}
        out.append({**job, "country": country, "profile": profile_id, "subarea": sub})
    return out, errors, discarded


# ---------- descrição sob demanda (a SmartRecruiters não manda na lista) ----------

_ID_RE = re.compile(r"^(greenhouse|smartrecruiters):([a-z0-9]+):([0-9]{1,20})$")


async def fetch_description(job_id: str) -> str | None:
    """Busca a descrição completa de UMA vaga. Só aceita empresas da lista e id numérico
    (impede que alguém use o app para acessar endereços arbitrários)."""
    m = _ID_RE.match(job_id or "")
    if not m or m.group(2) not in BY_ID:
        return None
    ats, comp = m.group(1), BY_ID[m.group(2)]
    if comp["ats"] != ats:
        return None
    async with httpx.AsyncClient(timeout=TIMEOUT, headers={"User-Agent": USER_AGENT},
                                 follow_redirects=False, verify=True) as client:
        if ats == "greenhouse":
            d = await _get_json(client, f"https://boards-api.greenhouse.io/v1/boards/{comp['token']}/jobs/{m.group(3)}")
            return html_to_text((d or {}).get("content"))
        d = await _get_json(client, f"https://api.smartrecruiters.com/v1/companies/{comp['token']}/postings/{m.group(3)}")
        sections = ((d or {}).get("jobAd") or {}).get("sections") or {}
        parts = []
        for key in ("jobDescription", "qualifications", "additionalInformation", "companyDescription"):
            s = sections.get(key) or {}
            if s.get("text"):
                parts.append(f"<h3>{s.get('title') or ''}</h3>{s['text']}")
        return html_to_text("".join(parts))


async def enrich_descriptions(job_ids: list[str], limit: int = 40) -> dict[str, str]:
    """Busca descrições que faltam (uma por vez, com pausa). Devolve {id: texto}."""
    out = {}
    for job_id in job_ids[:limit]:
        try:
            text = await fetch_description(job_id)
        except Exception:
            text = None
        if text:
            out[job_id] = text
        await asyncio.sleep(PAUSE)
    return out
