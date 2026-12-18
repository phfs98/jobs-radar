"""Perfil de busca: Tecnologia (Brasil + Europa).

Cada subárea tem:
- search_pt / search_en: termos enviados às fontes (pt para Brasil, en para Europa;
  no Brasil enviamos também os termos em inglês, pois muitas vagas remotas são em inglês).
- title_terms: a vaga só entra se o TÍTULO tiver um desses termos (palavra inteira,
  sem diferença de acento). É isso que elimina resultados sem relação.
- jobicy_industry: categoria oficial do Jobicy (lista conferida em 23/11/2026), se houver.
"""
import re
import unicodedata

PROFILES = {
    "tech": {
        "id": "tech",
        "name": "Tecnologia",
        "countries": ["BR", "EU"],  # Brasil + Europa (10 países), pedido de 17/12/2026
        "icon": "💻",
        "subareas": {
            "dev": {
                "name": "Desenvolvimento",
                "search_pt": ["desenvolvedor"],
                "search_en": ["software engineer", "developer"],
                "title_terms": ["developer", "desenvolvedor", "desenvolvedora", "engineer", "engenheiro",
                                "engenheira", "programador", "programadora", "frontend", "front-end",
                                "backend", "back-end", "full stack", "fullstack", "full-stack", "mobile",
                                "ios", "android", "software"],
                "jobicy_industry": "engineering",
            },
            "data": {
                "name": "Dados e IA",
                "search_pt": ["analista de dados"],
                "search_en": ["data"],
                "title_terms": ["data", "dados", "analytics", "bi", "business intelligence",
                                "machine learning", "ml", "ai", "ia", "cientista"],
                "jobicy_industry": "data-science",
            },
            "infra": {
                "name": "Cloud e DevOps",
                "search_pt": [],
                "search_en": ["devops", "cloud"],
                "title_terms": ["devops", "cloud", "sre", "site reliability", "infra", "infraestrutura",
                                "infrastructure", "platform", "plataforma", "sysadmin", "noc", "network", "redes"],
                "jobicy_industry": "admin",
            },
            "qa": {
                "name": "QA e Testes",
                "search_pt": ["qa"],
                "search_en": ["qa", "test"],
                "title_terms": ["qa", "quality assurance", "test", "tests", "testes", "tester", "sdet"],
                "jobicy_industry": "qa-testing",
            },
            "support": {
                "name": "Suporte e TI",
                "search_pt": ["suporte técnico"],
                "search_en": ["it support"],
                "title_terms": ["support", "suporte", "help desk", "helpdesk", "service desk", "it", "ti"],
                # atendimento ao cliente não é Suporte de TI
                "exclude_terms": ["customer", "cliente", "clientes", "atendimento"],
                "jobicy_industry": "technical-support",
            },
            "security": {
                "name": "Segurança",
                "search_pt": ["segurança da informação"],
                "search_en": ["security"],
                "title_terms": ["security", "segurança", "cyber", "cybersecurity", "soc", "infosec", "pentest"],
                "jobicy_industry": "cybersecurity",
            },
            "product": {
                "name": "Produto e UX",
                "search_pt": ["product designer"],
                "search_en": ["product manager", "ux"],
                "title_terms": ["product manager", "product owner", "product designer", "produto",
                                "ux", "ui", "pm", "po"],
                "jobicy_industry": "web-app-design",
            },
        },
    },
}


GENERIC_LAST = {"dev", "support"}


def get_profile(pid: str) -> dict:
    if pid not in PROFILES:
        raise ValueError(f"Perfil desconhecido: {pid}")
    return PROFILES[pid]


def selected_subareas(pid: str, subareas: list[str] | None) -> dict:
    subs = get_profile(pid)["subareas"]
    chosen = {k: v for k, v in subs.items() if not subareas or k in subareas}
    return chosen or subs


def search_terms(pid: str, subareas, country: str) -> list[str]:
    terms = []
    for sub in selected_subareas(pid, subareas).values():
        if country == "BR":
            terms += sub["search_pt"]
        terms += sub["search_en"]
    seen, out = set(), []
    for t in terms:
        if t.lower() not in seen:
            seen.add(t.lower()); out.append(t)
    return out


def shortcut_term(sub: dict, country: str) -> str:
    """Termo principal da subárea para montar os links dos Atalhos."""
    if country == "BR" and sub["search_pt"]:
        return sub.get("shortcut_pt") or sub["search_pt"][0]
    return sub["search_en"][0]


def public_profiles() -> list[dict]:
    """Versão enviada para a interface."""
    from .countries import COUNTRIES
    return [{
        "id": p["id"], "name": p["name"], "icon": p["icon"],
        "countries": [{"code": c, "name": COUNTRIES[c]["name"]} for c in p["countries"]],
        "subareas": [{"id": k, "name": s["name"],
                      "shortcut": {c: shortcut_term(s, c) for c in p["countries"]}}
                     for k, s in p["subareas"].items()],
    } for p in PROFILES.values()]


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower()
    return " " + re.sub(r"[^a-z0-9/+#]+", " ", text) + " "


def classify(title: str, pid: str, subareas=None) -> str | None:
    """Devolve a subárea cujo termo aparece no título, ou None se não tiver relação."""
    t = _norm(title)
    subs = selected_subareas(pid, subareas)
    # subáreas genéricas por último: "Data Engineer" deve cair em Dados, não em Desenvolvimento
    ordered = sorted(subs.items(), key=lambda kv: kv[0] in GENERIC_LAST)
    for key, sub in ordered:
        if any(_norm(x) in t for x in sub.get("exclude_terms", [])):
            continue
        for term in sub["title_terms"]:
            if _norm(term) in t:
                return key
    return None
