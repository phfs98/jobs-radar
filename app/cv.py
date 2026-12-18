"""Meu currículo: dados profissionais do usuário e comparação com o que as vagas pedem.

- Tudo fica no banco local (data/jobs.db, permissão 600). Nada sai do Mac.
- Tudo que entra é validado (tamanho, formato, links só https).
- A análise usa as MESMAS regras de palavra-chave das métricas (skills.py):
  conta em quantas vagas cada habilidade aparece e compara com o que o
  usuário marcou ou escreveu no currículo. É contagem, não opinião.
"""
import json
import re
from collections import Counter
from typing import Literal
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .skills import SKILLS_BY_PROFILE, skills_in

YM = r"^(\d{4}-(0[1-9]|1[0-2]))?$"  # "2024-03" ou vazio
MAX_JOBS_MATCH = 12


def _https(v: str) -> str:
    v = (v or "").strip()
    if not v:
        return ""
    u = urlparse(v)
    if u.scheme != "https" or not u.netloc or " " in v:
        raise ValueError("use um link completo que comece com https://")
    return v


class _Base(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Experience(_Base):
    role: str = Field("", max_length=120)
    role_en: str = Field("", max_length=120)
    company: str = Field("", max_length=120)
    city: str = Field("", max_length=120)
    start: str = Field("", pattern=YM)
    end: str = Field("", pattern=YM)
    current: bool = False
    bullets_pt: str = Field("", max_length=2500)
    bullets_en: str = Field("", max_length=2500)


class Education(_Base):
    course: str = Field("", max_length=160)
    course_en: str = Field("", max_length=160)
    school: str = Field("", max_length=160)
    start: str = Field("", pattern=YM)
    end: str = Field("", pattern=YM)
    current: bool = False


class Certification(_Base):
    name: str = Field("", max_length=160)
    issuer: str = Field("", max_length=120)
    year: str = Field("", pattern=r"^(\d{4})?$")


class Language(_Base):
    language: str = Field("", max_length=60)
    level: Literal["", "basico", "intermediario", "avancado", "fluente", "nativo"] = ""


class Project(_Base):
    name: str = Field("", max_length=120)
    url: str = Field("", max_length=300)
    desc_pt: str = Field("", max_length=700)
    desc_en: str = Field("", max_length=700)

    @field_validator("url")
    @classmethod
    def link(cls, v):
        return _https(v)


class CvIn(_Base):
    name: str = Field("", max_length=120)
    headline_pt: str = Field("", max_length=160)
    headline_en: str = Field("", max_length=160)
    city: str = Field("", max_length=120)
    email: str = Field("", max_length=200, pattern=r"^([^@\s<>]+@[^@\s<>]+\.[^@\s<>]+)?$")
    phone: str = Field("", max_length=40, pattern=r"^[0-9+()\-. ]*$")
    linkedin: str = Field("", max_length=300)
    github: str = Field("", max_length=300)
    portfolio: str = Field("", max_length=300)
    target_areas: list[str] = Field(default_factory=list, max_length=10)
    level: Literal["", "estagio", "junior", "pleno", "senior"] = ""
    summary_pt: str = Field("", max_length=1500)
    summary_en: str = Field("", max_length=1500)
    skills: list[str] = Field(default_factory=list, max_length=100)
    extra_skills: list[str] = Field(default_factory=list, max_length=40)
    experiences: list[Experience] = Field(default_factory=list, max_length=15)
    education: list[Education] = Field(default_factory=list, max_length=8)
    certifications: list[Certification] = Field(default_factory=list, max_length=20)
    languages: list[Language] = Field(default_factory=list, max_length=10)
    projects: list[Project] = Field(default_factory=list, max_length=10)

    @field_validator("linkedin", "github", "portfolio")
    @classmethod
    def links(cls, v):
        return _https(v)

    @field_validator("target_areas")
    @classmethod
    def areas(cls, v):
        if any(not re.fullmatch(r"[a-z]{1,30}", a) for a in v):
            raise ValueError("área inválida")
        return list(dict.fromkeys(v))

    @field_validator("skills", "extra_skills")
    @classmethod
    def skill_names(cls, v):
        out = []
        for s in v:
            s = " ".join(str(s).split())
            if not s or len(s) > 60:
                raise ValueError("habilidade inválida")
            out.append(s)
        return list(dict.fromkeys(out))


def catalog(profile: str) -> list[dict]:
    return [{"name": n, "group": g} for n, g, _ in SKILLS_BY_PROFILE[profile] if g != "Idiomas"]


# ---------- banco ----------

def load(conn, profile: str) -> dict:
    r = conn.execute("SELECT data, updated_at FROM cv WHERE profile = ?", (profile,)).fetchone()
    if not r:
        return {"cv": CvIn().model_dump(), "updated_at": None}
    try:
        data = CvIn.model_validate(json.loads(r["data"])).model_dump()
    except Exception:  # dado antigo/corrompido: começa vazio em vez de quebrar a tela
        data = CvIn().model_dump()
    return {"cv": data, "updated_at": r["updated_at"]}


def save(conn, profile: str, cv: CvIn, now: str):
    known = {c["name"] for c in catalog(profile)}
    data = cv.model_dump()
    data["skills"] = [s for s in data["skills"] if s in known]  # só nomes da lista oficial
    conn.execute(
        """INSERT INTO cv (profile, data, updated_at) VALUES (?,?,?)
           ON CONFLICT(profile) DO UPDATE SET data = excluded.data, updated_at = excluded.updated_at""",
        (profile, json.dumps(data, ensure_ascii=False), now))


# ---------- análise ----------

def cv_text(cv: dict) -> str:
    parts = [cv.get("headline_pt", ""), cv.get("headline_en", ""), cv.get("summary_pt", ""), cv.get("summary_en", "")]
    for e in cv.get("experiences", []):
        parts += [e.get("role", ""), e.get("role_en", ""), e.get("bullets_pt", ""), e.get("bullets_en", "")]
    for p in cv.get("projects", []):
        parts += [p.get("name", ""), p.get("desc_pt", ""), p.get("desc_en", "")]
    parts += [c.get("name", "") for c in cv.get("certifications", [])]
    parts += cv.get("extra_skills", [])
    return "\n".join(parts)


def analyze(cv: dict, jobs: list[dict], profile: str = "tech") -> dict:
    """jobs: vagas do escopo escolhido (área/país), com description/title/company."""
    group_of = {n: g for n, g, _ in SKILLS_BY_PROFILE[profile]}
    written = skills_in(cv_text(cv), "", profile)
    marked = set(cv.get("skills", []))
    have = {s for s in (marked | written) if group_of.get(s) != "Idiomas"}

    described = [j for j in jobs if (j.get("description") or "").strip()]
    n = len(described)
    counts = Counter()
    per_job = []
    for j in described:
        found = {s for s in skills_in(f"{j['title']}\n{j['description']}", j.get("company") or "", profile)
                 if group_of.get(s) != "Idiomas"}
        counts.update(found)
        per_job.append((j, found))

    demand = [{"skill": s, "group": group_of[s], "count": c, "pct": round(100 * c / n) if n else 0,
               "have": s in have, "in_text": s in written}
              for s, c in counts.most_common()]
    top = demand[:15]
    weight = sum(d["count"] for d in top)
    score = round(100 * sum(d["count"] for d in top if d["have"]) / weight) if weight else 0

    matches = []
    for j, found in per_job:
        if not found or j.get("applied_at"):
            continue
        ok = sorted(found & have)
        if not ok:  # nada em comum: não é uma vaga "que combina"
            continue
        matches.append({"id": j["id"], "title": j["title"], "company": j.get("company") or "",
                        "country": j.get("country"), "subarea": j.get("subarea"),
                        "pct": round(100 * len(ok) / len(found)), "matched": ok, "missing": sorted(found - have)})
    # vaga que cita só 1 ou 2 habilidades chega fácil a 100%: ela pesa menos na ordem
    matches.sort(key=lambda m: (-m["pct"] * min(len(m["matched"]) + len(m["missing"]), 5), -len(m["matched"])))

    return {
        "jobs": len(jobs), "with_description": n, "score": score,
        "have": [d for d in demand if d["have"]],
        "missing": [d for d in demand if not d["have"]][:15],
        # habilidades que você marcou, são pedidas, mas não aparecem escritas no currículo (os filtros ATS leem o texto)
        "not_written": [d["skill"] for d in top if d["have"] and not d["in_text"] and d["skill"] in marked],
        "matches": matches[:MAX_JOBS_MATCH],
    }
