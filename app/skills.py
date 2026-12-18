"""Métricas do mercado de Tecnologia a partir das vagas guardadas.

Como funciona (transparente e local, nada sai do Mac):
- Conta quantas vagas citam cada habilidade na descrição + título,
  por palavra-chave (lista abaixo). É uma CONTAGEM DE MENÇÕES, não uma
  interpretação: se a vaga diz "Python é um diferencial", conta como menção.
- Só entram vagas que têm descrição; a cobertura (quantas têm) é informada.
"""
import re
from collections import Counter, defaultdict

from app.roles import OTHER, role_of

SMALL_SAMPLE = 5  # cargo com menos vagas com descrição que isso: "amostra pequena"

# (nome exibido, grupo, regex). Regex com fronteira de palavra para evitar falsos positivos.
_I = re.I
TECH_SKILLS = [
    # linguagens
    ("Python", "Linguagens", re.compile(r"\bpython\b", _I)),
    ("Java", "Linguagens", re.compile(r"\bjava\b(?!\s*script)", _I)),
    ("JavaScript", "Linguagens", re.compile(r"\bjavascript\b|\bjs\b", _I)),
    ("TypeScript", "Linguagens", re.compile(r"\btypescript\b", _I)),
    ("Go", "Linguagens", re.compile(r"\bgolang\b|\bGo\b(?![\s-]*(?:to|live|forward|beyond|deep|back|further)\b)")),
    ("C#/.NET", "Linguagens", re.compile(r"\bc#|\.net\b|\bdotnet\b", _I)),
    ("C++", "Linguagens", re.compile(r"\bc\+\+", _I)),
    ("Kotlin", "Linguagens", re.compile(r"\bkotlin\b", _I)),
    ("Swift", "Linguagens", re.compile(r"\bswift\b(?!ly)", _I)),
    ("Rust", "Linguagens", re.compile(r"\bRust\b")),
    ("Ruby", "Linguagens", re.compile(r"\bruby\b", _I)),
    ("PHP", "Linguagens", re.compile(r"\bphp\b", _I)),
    ("Scala", "Linguagens", re.compile(r"\bscala\b", _I)),
    ("SQL", "Linguagens", re.compile(r"\bsql\b", _I)),
    # frameworks
    ("React", "Frameworks", re.compile(r"\breact(?:\.js|js)?\b(?!\s*native)", _I)),
    ("React Native", "Frameworks", re.compile(r"\breact\s*native\b", _I)),
    ("Angular", "Frameworks", re.compile(r"\bangular\b", _I)),
    ("Vue", "Frameworks", re.compile(r"\bvue(?:\.js|js)?\b", _I)),
    ("Node.js", "Frameworks", re.compile(r"\bnode(?:\.js|js)?\b", _I)),
    ("Django", "Frameworks", re.compile(r"\bdjango\b", _I)),
    ("Spring", "Frameworks", re.compile(r"\bSpring(?:\s*Boot)?\b")),
    ("Flutter", "Frameworks", re.compile(r"\bflutter\b", _I)),
    # cloud e devops
    ("AWS", "Cloud e DevOps", re.compile(r"\baws\b|amazon web services", _I)),
    ("Azure", "Cloud e DevOps", re.compile(r"\bazure\b", _I)),
    ("Google Cloud", "Cloud e DevOps", re.compile(r"\bgcp\b|google cloud", _I)),
    ("Docker", "Cloud e DevOps", re.compile(r"\bdocker\b", _I)),
    ("Kubernetes", "Cloud e DevOps", re.compile(r"\bkubernetes\b|\bk8s\b", _I)),
    ("Terraform", "Cloud e DevOps", re.compile(r"\bterraform\b", _I)),
    ("CI/CD", "Cloud e DevOps", re.compile(r"\bci\s*/\s*cd\b|continuous (?:integration|delivery|deployment)", _I)),
    ("Linux", "Cloud e DevOps", re.compile(r"\blinux\b", _I)),
    # dados e IA
    ("Machine Learning", "Dados e IA", re.compile(r"machine learning|\bml\b|aprendizado de m[aá]quina", _I)),
    ("IA generativa / LLM", "Dados e IA", re.compile(r"\bllms?\b|generative ai|genai|ia generativa|large language model", _I)),
    ("Spark", "Dados e IA", re.compile(r"\bspark\b", _I)),
    ("Airflow", "Dados e IA", re.compile(r"\bairflow\b", _I)),
    ("dbt", "Dados e IA", re.compile(r"\bdbt\b", _I)),
    ("Snowflake", "Dados e IA", re.compile(r"\bsnowflake\b", _I)),
    ("Databricks", "Dados e IA", re.compile(r"\bdatabricks\b", _I)),
    ("Power BI", "Dados e IA", re.compile(r"\bpower\s*bi\b", _I)),
    ("Tableau", "Dados e IA", re.compile(r"\btableau\b", _I)),
    ("Excel", "Dados e IA", re.compile(r"\bexcel\b", _I)),
    # bancos e mensageria
    ("PostgreSQL", "Bancos de dados", re.compile(r"\bpostgres(?:ql)?\b", _I)),
    ("MySQL", "Bancos de dados", re.compile(r"\bmysql\b", _I)),
    ("MongoDB", "Bancos de dados", re.compile(r"\bmongo(?:db)?\b", _I)),
    ("Redis", "Bancos de dados", re.compile(r"\bredis\b", _I)),
    ("Kafka", "Bancos de dados", re.compile(r"\bkafka\b", _I)),
    # práticas
    ("APIs REST", "Práticas", re.compile(r"\brest(?:ful)?\s*apis?\b|\bapis?\s*rest", _I)),
    ("GraphQL", "Práticas", re.compile(r"\bgraphql\b", _I)),
    ("Microsserviços", "Práticas", re.compile(r"micro-?servi[cç]",  _I)),
    ("Git", "Práticas", re.compile(r"\bgit\b|\bgithub\b|\bgitlab\b", _I)),
    ("Ágil / Scrum", "Práticas", re.compile(r"\bagile\b|\b[aá]gil\b|\bscrum\b|\bkanban\b", _I)),
    ("Testes automatizados", "Práticas", re.compile(r"automated test|test automation|testes automatizados|\bunit tests?\b|\btdd\b", _I)),
    # idiomas
    ("Inglês", "Idiomas", re.compile(r"\benglish\b|\bingl[eê]s\b", _I)),
    ("Espanhol", "Idiomas", re.compile(r"\bspanish\b|\bespanhol\b", _I)),
    ("Português", "Idiomas", re.compile(r"\bportuguese\b|\bportugu[eê]s\b", _I)),
    ("Alemão", "Idiomas", re.compile(r"\bgerman\b|\balem[aã]o\b", _I)),
]

SKILLS_BY_PROFILE = {"tech": TECH_SKILLS}
SKILLS = TECH_SKILLS  # compatibilidade

SENIORITY = [  # olhamos só o TÍTULO; o primeiro que bater vence
    ("Estágio", re.compile(r"\bintern(ship)?\b|\bestagi[aá]ri[oa]\b|\best[aá]gio\b", _I)),
    ("Júnior", re.compile(r"\bjunior\b|\bj[uú]nior\b|\bjr\.?\b|\bgraduate\b|\bentry[- ]level\b|\bassociate\b", _I)),
    ("Pleno", re.compile(r"\bpleno\b|\bmid[- ]?level\b|\bpl\b|\bii\b", _I)),
    ("Sênior", re.compile(r"\bsenior\b|\bs[eê]nior\b|\bsr\.?\b|\biii\b", _I)),
    ("Staff / Principal / Lead", re.compile(r"\bstaff\b|\bprincipal\b|\blead\b|\btech lead\b|\barchitect\b|\barquitet", _I)),
    ("Gestão", re.compile(r"\bmanager\b|\bgerente\b|\bhead of\b|\bdirector\b|\bdiretor", _I)),
]

_YEARS = re.compile(r"(\d{1,2})\s*\+?\s*(?:years|anos)", _I)


def skills_in(text: str, company: str = "", profile: str = "tech") -> set[str]:
    """Habilidades citadas. O nome da PRÓPRIA empresa não conta (ex.: vagas da MongoDB
    citam "MongoDB" por ser o nome da empresa, não por pedirem a habilidade)."""
    return {name for name, _group, rx in SKILLS_BY_PROFILE[profile]
            if rx.search(text or "") and not (company and rx.search(company))}


def seniority_of(title: str) -> str:
    for name, rx in SENIORITY:
        if rx.search(title or ""):
            return name
    return "Não informado"


def years_asked(text: str) -> int | None:
    """Menor número de anos de experiência citado (ex.: '3+ years' -> 3). Ignora valores absurdos."""
    found = [int(n) for n in _YEARS.findall(text or "") if 0 < int(n) <= 15]
    return min(found) if found else None


GROUP_OF = {name: group for skills in SKILLS_BY_PROFILE.values() for name, group, _ in skills}


def build_metrics(jobs: list[dict], subarea_names: dict[str, str], profile: str = "tech") -> dict:
    """jobs: vagas (com description, title, subarea, modality, contract, company)."""
    group_of = {name: group for name, group, _ in SKILLS_BY_PROFILE[profile]}
    total = len(jobs)
    with_desc = [j for j in jobs if (j.get("description") or "").strip()]
    by_sub = defaultdict(list)
    for j in jobs:
        by_sub[j["subarea"]].append(j)

    def dist(items, key):
        c = Counter(key(x) for x in items)
        return [{"label": k, "count": v} for k, v in c.most_common()]

    # habilidades de cada vaga calculadas UMA vez e reaproveitadas na área, no cargo e no total
    found = {id(j): skills_in(f"{j['title']}\n{j['description']}", j.get("company") or "", profile) for j in with_desc}

    def group_stats(group_jobs):
        """Estatísticas de um conjunto de vagas (uma área inteira ou um cargo)."""
        described = [j for j in group_jobs if (j.get("description") or "").strip()]
        skill_counts = Counter()
        years = []
        for j in described:
            skill_counts.update(found[id(j)])
            y = years_asked(j["description"])
            if y is not None:
                years.append(y)
        n = len(described)
        top = [{"skill": s, "group": group_of[s], "count": c, "pct": round(100 * c / n) if n else 0}
               for s, c in skill_counts.most_common()]
        return {
            "jobs": len(group_jobs),
            "with_description": n,
            "skills": [t for t in top if t["group"] != "Idiomas"][:12],
            "languages": [t for t in top if t["group"] == "Idiomas"],
            "seniority": dist(group_jobs, lambda j: seniority_of(j["title"])),
            "modality": dist(group_jobs, lambda j: j.get("modality") or "nao_informado"),
            "years_median": sorted(years)[len(years) // 2] if years else None,
            "years_count": len(years),
            "top_companies": dist(group_jobs, lambda j: j.get("company") or "Não informado")[:5],
        }

    def role_stats(sub_id, sub_jobs):
        """Um item por cargo (pelo título), do maior para o menor; "Outros títulos" sempre no fim."""
        by_role, names = defaultdict(list), {}
        for j in sub_jobs:
            role_id, role_name = role_of(j["title"], profile, sub_id)
            by_role[role_id].append(j)
            names[role_id] = role_name
        out = []
        for role_id, role_jobs in sorted(by_role.items(), key=lambda kv: (kv[0] == OTHER[0], -len(kv[1]))):
            stats = group_stats(role_jobs)
            item = {"id": role_id, "name": names[role_id], **stats,
                    "small_sample": stats["with_description"] < SMALL_SAMPLE}
            if role_id == OTHER[0]:
                item["examples"] = list(dict.fromkeys(j["title"] for j in role_jobs))[:5]
            out.append(item)
        return out

    areas = []
    for sub_id, sub_jobs in sorted(by_sub.items(), key=lambda kv: -len(kv[1])):
        areas.append({"id": sub_id, "name": subarea_names.get(sub_id, sub_id),
                      **group_stats(sub_jobs), "roles": role_stats(sub_id, sub_jobs)})

    overall = Counter()
    for j in with_desc:
        overall.update(found[id(j)])
    n_all = len(with_desc)
    return {
        "total": total,
        "with_description": n_all,
        "areas": areas,
        "top_skills": [{"skill": s, "group": group_of[s], "count": c, "pct": round(100 * c / n_all) if n_all else 0}
                       for s, c in overall.most_common() if group_of[s] != "Idiomas"][:15],
        "languages": [{"skill": s, "group": "Idiomas", "count": c, "pct": round(100 * c / n_all) if n_all else 0}
                      for s, c in overall.most_common() if group_of[s] == "Idiomas"],
        "modality": dist(jobs, lambda j: j.get("modality") or "nao_informado"),
        "seniority": dist(jobs, lambda j: seniority_of(j["title"])),
    }
