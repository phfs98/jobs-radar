import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi import Path as ApiPath
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator, model_validator

from . import companies, cv, db, news, scheduler, security
from .countries import COUNTRIES, EUROPE
from .profiles import PROFILES, public_profiles
from .shortcuts import CONTRACTS, MODALITIES, build_shortcuts
from .learning import build_plan
from .skills import build_metrics
from .sources import SOURCES

STATIC = Path(__file__).resolve().parent.parent / "static"

Country = Literal["BR", "EU"]
Profile = Literal["tech"]


ATS_NAMES = {"greenhouse": "Greenhouse", "lever": "Lever", "ashby": "Ashby", "smartrecruiters": "SmartRecruiters"}


class Settings:
    lan_mode = False
    allowed_hosts = {"localhost", "127.0.0.1"}


settings = Settings()


@asynccontextmanager
async def lifespan(app):
    db.init()
    from .profiles import classify
    with db.connect() as conn:
        db.reclassify(conn, classify)  # mantém as vagas guardadas de acordo com a regra atual
    task = asyncio.create_task(scheduler.loop())
    yield
    task.cancel()


# docs_url/openapi desligados: não expor um mapa da API para ninguém.
app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)

PUBLIC_API = {"/api/login", "/api/session"}
UNSAFE = {"POST", "PUT", "PATCH", "DELETE"}
LOGIN_MAX_BYTES = 1024


@app.middleware("http")
async def guard(request: Request, call_next):
    host = request.headers.get("host")
    if not security.host_allowed(host, settings.allowed_hosts):
        return _secure(JSONResponse({"detail": "Host não permitido"}, status_code=403))
    if request.method in UNSAFE and not security.origin_allowed(request.headers.get("origin"), host):
        return _secure(JSONResponse({"detail": "Origem não permitida"}, status_code=403))
    path = request.url.path
    if path.startswith("/api/") and request.headers.get("sec-fetch-site") == "cross-site":
        # outro site tentando acionar a API pelo navegador (mesmo só com GET)
        return _secure(JSONResponse({"detail": "Origem não permitida"}, status_code=403))
    if path == "/api/login":
        size = request.headers.get("content-length")
        if not size or not size.isdigit() or int(size) > LOGIN_MAX_BYTES:
            return _secure(JSONResponse({"detail": "Pedido grande demais"}, status_code=413))
    if settings.lan_mode and path.startswith("/api/") and path not in PUBLIC_API:
        if not security.valid_session(request.cookies.get(security.SESSION_COOKIE)):
            return _secure(JSONResponse({"detail": "Faça login"}, status_code=401))
    return _secure(await call_next(request))


def _secure(response):
    is_image = response.headers.get("x-jw-image") == "1"
    for k, v in security.SECURITY_HEADERS.items():
        response.headers[k] = v
    if is_image:  # imagens de capa: podem ficar em cache e nunca executam nada
        del response.headers["x-jw-image"]
        response.headers["Cache-Control"] = "private, max-age=86400"
        response.headers["Content-Security-Policy"] = "default-src 'none'; sandbox"
    return response


# ---------- modelos (validação de tudo que entra) ----------

def country_ok(profile: str, country: str) -> bool:
    """Cada perfil só tem os seus países (Tecnologia: Brasil e Europa)."""
    return country == "ALL" or country in PROFILES[profile]["countries"]


def check_country(profile: str, country: str):
    if not country_ok(profile, country):
        raise HTTPException(422, "País não disponível para este perfil")


class Target(BaseModel):
    profile: Profile
    country: Country

    @model_validator(mode="after")
    def country_of_profile(self):
        if not country_ok(self.profile, self.country):
            raise ValueError("país não disponível para este perfil")
        return self


class AlertIn(Target):
    weekly: bool
    weekday: int = Field(ge=0, le=6)
    hour: int = Field(ge=0, le=23)


class LoginIn(BaseModel):
    password: str = Field(max_length=200)


class ShortcutQuery(BaseModel):
    keywords: str = Field(min_length=2, max_length=100)

    @field_validator("keywords")
    @classmethod
    def strip(cls, v):
        v = " ".join(v.split())
        if len(v) < 2:
            raise ValueError("muito curto")
        return v


# ---------- sessão ----------

@app.get("/api/session")
def session(request: Request):
    logged = (not settings.lan_mode) or security.valid_session(request.cookies.get(security.SESSION_COOKIE))
    return {"login_required": settings.lan_mode, "logged_in": logged}


@app.post("/api/login")
def login(body: LoginIn, request: Request):
    ip = request.client.host if request.client else "?"
    if not security.try_attempt(ip):   # conta a tentativa antes do scrypt (pedidos em paralelo não furam o limite)
        raise HTTPException(429, "Muitas tentativas. Espere 5 minutos.")
    if not security.check_password(body.password):
        raise HTTPException(401, "Senha incorreta")
    security.clear_fails(ip)
    resp = JSONResponse({"ok": True})
    resp.set_cookie(security.SESSION_COOKIE, security.new_session(), max_age=security.SESSION_SECONDS,
                    httponly=True, samesite="strict", path="/")
    return resp


@app.post("/api/logout")
def logout(request: Request):
    security.end_session(request.cookies.get(security.SESSION_COOKIE))
    resp = JSONResponse({"ok": True})
    resp.delete_cookie(security.SESSION_COOKIE, path="/")
    return resp


# ---------- dados ----------

@app.get("/api/meta")
def meta():
    with db.connect() as conn:
        counts = db.new_counts(conn)
        opened = db.open_counts(conn)
    return {
        "countries": [{"code": c["code"], "name": c["name"]} for c in COUNTRIES.values()],
        "europe": [{"code": k, "name": v["name"], "flag": v["flag"]} for k, v in EUROPE.items()],
        "profiles": public_profiles(),
        "modalities": [{"id": k, "label": v["label"]} for k, v in MODALITIES.items()],
        "contracts": [{"id": k, "label": v["label"]} for k, v in CONTRACTS.items()],
        "sources": [{"id": k, **v} for k, v in SOURCES.items()],
        "ats": ATS_NAMES,
        "companies": [{"name": c["name"], "ats": ATS_NAMES[c["ats"]]} for c in companies.COMPANIES],
        "new_counts": counts,
        "open_counts": opened,
    }


@app.get("/api/jobs")
def jobs(profile: Profile, country: Country):
    check_country(profile, country)
    with db.connect() as conn:
        return {"jobs": db.list_jobs(conn, profile, country),
                "alert": db.get_alert(conn, profile, country)}


JOB_ID_RULES = {"min_length": 3, "max_length": 400,
                "pattern": r"^(remotive|himalayas|jobicy|greenhouse|lever|ashby|smartrecruiters):"}


class SeenIn(Target):
    job_id: str | None = Field(None, **JOB_ID_RULES)


class StatusIn(Target):
    job_id: str = Field(**JOB_ID_RULES)
    applied: bool | None = None
    hidden: bool | None = None


@app.get("/api/job")
async def job_detail(profile: Profile, id: str = Query(max_length=400)):
    with db.connect() as conn:
        job = db.get_job(conn, profile, id)
    if not job:
        raise HTTPException(404, "Vaga não encontrada")
    if not job.get("description") and job["source"] in ("greenhouse", "smartrecruiters"):
        # essas APIs não mandam a descrição na lista: buscamos só desta vaga, e guardamos
        try:
            text = await companies.fetch_description(job["id"])
        except Exception:
            text = None
        if text:
            job["description"] = text
            with db.connect() as conn:
                db.set_description(conn, job["id"], text)
    return job


@app.post("/api/jobs/seen")
def seen(body: SeenIn):
    with db.connect() as conn:
        db.mark_seen(conn, body.profile, body.country, body.job_id)
    return {"ok": True}


@app.post("/api/jobs/status")
def status(body: StatusIn):
    with db.connect() as conn:
        db.set_status(conn, body.profile, body.country, body.job_id, body.applied, body.hidden)
    return {"ok": True}


@app.post("/api/refresh")
async def refresh(body: Target):
    return await scheduler.run_search(body.profile, body.country)


@app.get("/api/metrics")
def metrics(profile: Profile = "tech", country: Literal["BR", "EU", "ALL"] = "ALL",
            area: str = Query("", max_length=30, pattern=r"^[a-z]*$"),
            role: str = Query("", max_length=30, pattern=r"^[a-z_]*$")):
    check_country(profile, country)
    names = {s["id"]: s["name"] for p in public_profiles() if p["id"] == profile for s in p["subareas"]}
    with db.connect() as conn:
        jobs = db.jobs_for_metrics(conn, profile, None if country == "ALL" else country)
    m = build_metrics(jobs, names, profile)
    chosen = next((a for a in m["areas"] if a["id"] == area), None)
    chosen_role = next((r for r in chosen["roles"] if r["id"] == role), None) if chosen and role else None
    if chosen_role:  # plano só com as vagas daquele cargo
        m["plan"] = build_plan(profile, chosen_role["skills"], chosen_role["languages"], country)
        m["plan"]["scope"] = f"{chosen['name']} · {chosen_role['name']}"
        if chosen_role["small_sample"]:  # avisa na tela do plano: poucas vagas por trás das porcentagens
            m["plan"]["small_sample"] = chosen_role["with_description"]
    elif chosen:
        m["plan"] = build_plan(profile, chosen["skills"], chosen["languages"], country)
        m["plan"]["scope"] = chosen["name"]
    else:
        m["plan"] = build_plan(profile, m["top_skills"], m["languages"], country)
        m["plan"]["scope"] = "todas as áreas"
    return m


@app.get("/api/cv")
def get_cv(profile: Profile = "tech"):
    with db.connect() as conn:
        out = cv.load(conn, profile)
    out["catalog"] = cv.catalog(profile)
    return out


@app.put("/api/cv")
def put_cv(body: cv.CvIn, profile: Profile = "tech"):
    with db.connect() as conn:
        cv.save(conn, profile, body, db.now_iso())
        return cv.load(conn, profile)


@app.get("/api/cv/analysis")
def cv_analysis(profile: Profile = "tech", country: Literal["BR", "EU", "ALL"] = "ALL",
                area: str = Query("", max_length=30, pattern=r"^[a-z]*$")):
    check_country(profile, country)
    with db.connect() as conn:
        data = cv.load(conn, profile)["cv"]
        jobs = db.jobs_for_metrics(conn, profile, None if country == "ALL" else country)
    if area:
        jobs = [j for j in jobs if j["subarea"] == area]
    return cv.analyze(data, jobs, profile)


@app.get("/api/news/img/{token}")
async def news_image(token: str = ApiPath(pattern=r"^[0-9a-f]{24}$")):
    try:
        got = await news.fetch_image(token)
    except Exception:
        got = None
    if not got:
        raise HTTPException(404, "Imagem indisponível")
    kind, data = got
    return Response(content=data, media_type=kind, headers={"x-jw-image": "1"})


@app.get("/api/news")
async def news_feed(profile: Profile):
    return await news.get_news(profile)


@app.put("/api/alert")
def put_alert(body: AlertIn):
    with db.connect() as conn:
        db.set_alert(conn, body.profile, body.country, body.weekly, body.weekday, body.hour)
        return db.get_alert(conn, body.profile, body.country)


@app.get("/api/shortcuts")
def shortcuts(country: Country, keywords: str = Query(min_length=2, max_length=100),
              modalities: str = Query("", max_length=60),
              contract: Literal["estagio", "efetivo", "contrato", ""] = "",
              profile: Literal["tech", ""] = "",
              place: str = Query("", max_length=2, pattern=r"^([A-Z]{2})?$")):
    if profile:
        check_country(profile, country)
    if country == "EU" and place not in EUROPE:  # Europa: os atalhos são de um país por vez
        raise HTTPException(422, "Escolha um país da Europa")
    try:
        kw = ShortcutQuery(keywords=keywords).keywords
    except ValueError:
        raise HTTPException(422, "Termo de busca inválido")
    mods = [m for m in modalities.split(",") if m in MODALITIES]
    return {"links": build_shortcuts(kw, country, mods, contract or None, profile or None, place or None)}


# ---------- interface ----------

app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/manifest.webmanifest")
def manifest():
    return FileResponse(STATIC / "manifest.webmanifest", media_type="application/manifest+json")
