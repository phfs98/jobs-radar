"""Plano de estudos a partir do que as vagas pedem.

- Os CONTEÚDOS abaixo são de fontes oficiais ou reconhecidas, e cada link
  foi testado (abriu com HTTP 200) em 24/11/2026. Links que falharam no
  teste (ex.: British Council, Databricks, Tableau) ficaram de fora.
- O PLANO é uma sugestão: as habilidades entram em ordem de quanto as vagas
  pedem (dados reais do app), organizadas em fases. As frases de "o que fazer"
  são orientações práticas, não dados.
"""

FREE = "Gratuito"
FREE_CERT = "Gratuito para estudar (certificado pago)"
OFFICIAL = "Página oficial, gratuita"


def r(title, provider, url, cost=FREE, lang="EN", country=None):
    return {"title": title, "provider": provider, "url": url, "cost": cost, "lang": lang, "country": country}


# ---------------------------------------------------------------- conteúdos
RESOURCES = {
    # ---------- Ferramentas e dados ----------
    "Excel": [r("Ajuda e aprendizado do Excel", "Microsoft", "https://support.microsoft.com/en-us/excel")],
    "Power BI": [r("Trilhas de Power BI", "Microsoft Learn", "https://learn.microsoft.com/en-us/training/powerplatform/power-bi")],
    # ---------- Idiomas ----------
    "Inglês": [r("BBC Learning English", "BBC", "https://www.bbc.co.uk/learningenglish")],
    "Espanhol": [r("Instituto Cervantes", "Instituto Cervantes", "https://www.cervantes.es/", "Pago (cursos oficiais)", "ES")],
    # ---------- Tecnologia ----------
    "Python": [r("Tutorial oficial de Python", "Python.org", "https://docs.python.org/3/tutorial/")],
    "Java": [r("Learn Java", "dev.java (Oracle)", "https://dev.java/learn/")],
    "JavaScript": [r("Guia de JavaScript", "MDN (Mozilla)", "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide")],
    "TypeScript": [r("TypeScript Handbook", "typescriptlang.org", "https://www.typescriptlang.org/docs/handbook/intro.html")],
    "Go": [r("A Tour of Go", "go.dev", "https://go.dev/tour/")],
    "C#/.NET": [r("Trilhas de .NET", "Microsoft Learn", "https://learn.microsoft.com/en-us/training/dotnet/")],
    "Kotlin": [r("Getting started", "kotlinlang.org", "https://kotlinlang.org/docs/getting-started.html")],
    "Swift": [r("The Swift Programming Language", "swift.org", "https://docs.swift.org/swift-book/")],
    "Rust": [r("Learn Rust", "rust-lang.org", "https://www.rust-lang.org/learn")],
    "Ruby": [r("Ruby em 20 minutos", "ruby-lang.org", "https://www.ruby-lang.org/en/documentation/quickstart/")],
    "PHP": [r("Getting started", "php.net", "https://www.php.net/manual/en/getting-started.php")],
    "Scala": [r("Tour of Scala", "scala-lang.org", "https://docs.scala-lang.org/tour/tour-of-scala.html")],
    "SQL": [r("Tutorial do PostgreSQL (SQL)", "postgresql.org", "https://www.postgresql.org/docs/current/tutorial.html")],
    "PostgreSQL": [r("Tutorial do PostgreSQL", "postgresql.org", "https://www.postgresql.org/docs/current/tutorial.html")],
    "React": [r("Learn React", "react.dev", "https://react.dev/learn")],
    "Angular": [r("Tutoriais", "angular.dev", "https://angular.dev/tutorials")],
    "Vue": [r("Tutorial", "vuejs.org", "https://vuejs.org/tutorial/")],
    "Node.js": [r("Learn Node.js", "nodejs.org", "https://nodejs.org/en/learn")],
    "Django": [r("Tutorial oficial", "djangoproject.com", "https://docs.djangoproject.com/en/stable/intro/tutorial01/")],
    "Spring": [r("Guias", "spring.io", "https://spring.io/guides")],
    "Flutter": [r("Primeiro app (codelab)", "flutter.dev", "https://docs.flutter.dev/get-started/codelab")],
    "AWS": [r("AWS Skill Builder", "Amazon Web Services", "https://skillbuilder.aws/", "Gratuito (alguns cursos pagos)")],
    "Azure": [r("Trilhas de Azure", "Microsoft Learn", "https://learn.microsoft.com/en-us/training/azure/")],
    "Google Cloud": [r("Google Cloud Skills Boost", "Google", "https://www.cloudskillsboost.google/", "Gratuito e pago")],
    "Docker": [r("Get started", "Docker", "https://docs.docker.com/get-started/")],
    "Kubernetes": [r("Tutoriais", "kubernetes.io", "https://kubernetes.io/docs/tutorials/")],
    "Terraform": [r("Tutoriais", "HashiCorp", "https://developer.hashicorp.com/terraform/tutorials")],
    "CI/CD": [r("GitHub Actions (documentação)", "GitHub", "https://docs.github.com/en/actions")],
    "Linux": [r("Introduction to Linux (LFS101)", "The Linux Foundation",
                "https://training.linuxfoundation.org/training/introduction-to-linux/", FREE_CERT)],
    "Machine Learning": [r("Machine Learning Crash Course", "Google",
                           "https://developers.google.com/machine-learning/crash-course")],
    "IA generativa / LLM": [r("LLM Course", "Hugging Face", "https://huggingface.co/learn/llm-course")],
    "Spark": [r("Quick start", "Apache Spark", "https://spark.apache.org/docs/latest/quick-start.html")],
    "Airflow": [r("Tutorial", "Apache Airflow", "https://airflow.apache.org/docs/apache-airflow/stable/tutorial/index.html")],
    "dbt": [r("dbt Learn", "dbt Labs", "https://learn.getdbt.com/")],
    "Snowflake": [r("Getting started", "Snowflake", "https://docs.snowflake.com/en/user-guide-getting-started")],
    "MongoDB": [r("Getting started", "MongoDB", "https://www.mongodb.com/docs/manual/tutorial/getting-started/")],
    "Redis": [r("Redis Learn", "Redis", "https://redis.io/learn")],
    "Kafka": [r("Quickstart", "Apache Kafka", "https://kafka.apache.org/quickstart")],
    "GraphQL": [r("Learn GraphQL", "graphql.org", "https://graphql.org/learn/")],
    "Git": [r("Pro Git (livro completo)", "git-scm.com", "https://git-scm.com/book/en/v2")],
    "Ágil / Scrum": [r("O Guia do Scrum", "scrumguides.org", "https://scrumguides.org/")],
    "Testes automatizados": [r("Getting started com pytest", "pytest", "https://docs.pytest.org/en/stable/getting-started.html")],
}

GENERAL = {
    "tech": [
        r("Roadmaps por carreira", "roadmap.sh", "https://roadmap.sh/"),
        r("Currículo completo e gratuito", "freeCodeCamp", "https://www.freecodecamp.org/learn"),
        r("OWASP Top 10 (segurança)", "OWASP", "https://owasp.org/www-project-top-ten/"),
    ],
}

# ---------------------------------------------------------------- plano
PHASES = [
    ("fundamentos", "Fase 1 · Fundamentos", "Semanas 1 a 4"),
    ("tecnico", "Fase 2 · Conhecimento técnico", "Semanas 5 a 8"),
    ("diferenciais", "Fase 3 · Diferenciais", "Semanas 9 a 12"),
    ("continuo", "Durante todo o plano · Idiomas", "20 a 30 minutos por dia"),
]

PHASE_OF = {
    "tech": {  # por grupo: fundamentos = linguagens e práticas; técnico = frameworks, bancos, cloud; diferenciais = dados/IA etc.
        "fundamentos": ["Linguagens", "Práticas"],
        "tecnico": ["Frameworks", "Bancos de dados", "Cloud e DevOps"],
        "diferenciais": ["Dados e IA"],
    },
}

ONLY_IN: dict[str, str] = {}  # habilidades que só fazem sentido num país (nenhuma no perfil Tecnologia)

ACTIONS = {
    "Excel": "Pratique PROCV/PROCX, tabela dinâmica e gráficos com uma base de dados pública.",
    "Power BI": "Monte um painel simples com uma base de dados pública e publique no seu portfólio.",
    "Inglês": "Estude todos os dias, com foco em vocabulário da área e em escrever e-mails e participar de reuniões.",
    "Espanhol": "Muito pedido em vagas com a América Latina. Comece pelo básico de conversação e e-mails.",
}
# Base da profissão: entra no plano mesmo quando as vagas coletadas quase não citam
# (a amostra pode ser pequena). Aparece marcada como "base da profissão".
CORE = {
    "tech": {},
}
CORE_MIN_PCT = 10  # abaixo disso, consideramos "pouco citado nas vagas coletadas"

DEFAULT_ACTION = "Siga o conteúdo indicado e pratique com um projeto pequeno, aplicando o que aprendeu."


def resources_for(skill: str, country: str | None):
    items = RESOURCES.get(skill, [])
    return [x for x in items if not country or country == "ALL" or not x["country"] or x["country"] == country]


def build_plan(profile: str, skills: list[dict], languages: list[dict], country: str = "ALL",
               per_phase: int = 4) -> dict:
    """skills/languages: listas do build_metrics (skill, group, pct, count), já em ordem de demanda."""
    def phase_for(item):
        mapping = PHASE_OF[profile]
        key = item["group"]
        for phase, members in mapping.items():
            if key in members:
                return phase
        return "diferenciais"

    buckets = {p[0]: [] for p in PHASES}
    for item in skills:
        if item["pct"] <= 0:
            continue
        only = ONLY_IN.get(item["skill"])
        if only and country not in ("ALL", only):
            continue
        buckets[phase_for(item)].append(item)
    for item in languages:
        if item["pct"] > 0 and item["skill"] != "Português":
            buckets["continuo"].append(item)

    by_name = {it["skill"]: it for it in skills}
    phases = []
    for key, title, when in PHASES:
        chosen = buckets[key][:per_phase if key != "continuo" else 2]
        core = [c for c in CORE.get(profile, {}).get(key, [])
                if not (ONLY_IN.get(c) and country not in ("ALL", ONLY_IN[c]))]
        missing = [c for c in core if c not in {it["skill"] for it in chosen} or by_name.get(c, {}).get("pct", 0) < CORE_MIN_PCT]
        chosen = [it for it in chosen if it["skill"] not in missing]
        core_items = [{**by_name.get(c, {"skill": c, "pct": 0, "count": 0}), "core": True} for c in missing]
        chosen = (core_items + chosen)[:max(per_phase, len(core_items))]
        phases.append({
            "id": key, "title": title, "when": when,
            "items": [{
                "skill": it["skill"], "pct": it["pct"], "count": it["count"], "core": bool(it.get("core")),
                "action": ACTIONS.get(it["skill"], DEFAULT_ACTION),
                "resources": resources_for(it["skill"], country),
            } for it in chosen],
        })
    general = [x for x in GENERAL.get(profile, []) if country == "ALL" or not x["country"] or x["country"] == country]
    return {"phases": phases, "general": general, "hours_per_week": "5 a 6 horas por semana"}
