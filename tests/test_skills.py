import pytest

from app.skills import build_metrics, seniority_of, skills_in, years_asked


@pytest.mark.parametrize("text,present,absent", [
    ("Experience with Java and Spring Boot", {"Java", "Spring"}, {"JavaScript"}),
    ("Strong JavaScript / TypeScript, React.js", {"JavaScript", "TypeScript", "React"}, {"Java", "React Native"}),
    ("Mobile with React Native", {"React Native"}, {"React"}),
    ("We use Go and Kubernetes", {"Go", "Kubernetes"}, set()),
    ("Our go to market team; go-live support", set(), {"Go"}),
    ("PostgreSQL and SQL", {"PostgreSQL", "SQL"}, set()),
    ("Scalable systems, trust and swiftly", set(), {"Scala", "Rust", "Swift"}),
    ("Inglês avançado e espanhol", {"Inglês", "Espanhol"}, set()),
    ("CI/CD, Docker, AWS", {"CI/CD", "Docker", "AWS"}, set()),
    ("spring season", set(), {"Spring"}),
])
def test_skills_in(text, present, absent):
    found = skills_in(text)
    assert present <= found, found
    assert not (absent & found), found


@pytest.mark.parametrize("title,expected", [
    ("Senior Software Engineer", "Sênior"),
    ("Desenvolvedor Pleno", "Pleno"),
    ("Analista Jr de Dados", "Júnior"),
    ("Software Engineering Intern", "Estágio"),
    ("Staff Engineer", "Staff / Principal / Lead"),
    ("Engineering Manager", "Gestão"),
    ("Software Engineer", "Não informado"),
])
def test_seniority(title, expected):
    assert seniority_of(title) == expected


def test_years_asked():
    assert years_asked("You have 5+ years of experience, 3 years with Python") == 3
    assert years_asked("Mínimo de 2 anos de experiência") == 2
    assert years_asked("Founded 120 years ago") is None
    assert years_asked("sem número") is None


def test_build_metrics_counts_and_coverage():
    jobs = [
        {"title": "Data Engineer", "description": "Python, SQL, Airflow. English.", "subarea": "data", "modality": "hibrido", "company": "A"},
        {"title": "Data Analyst", "description": "SQL and Power BI", "subarea": "data", "modality": "presencial", "company": "B"},
        {"title": "Backend Dev", "description": "", "subarea": "dev", "modality": "remoto", "company": "A"},
    ]
    m = build_metrics(jobs, {"data": "Dados e IA", "dev": "Desenvolvimento"})
    assert m["total"] == 3 and m["with_description"] == 2
    data = next(a for a in m["areas"] if a["id"] == "data")
    assert data["jobs"] == 2 and data["with_description"] == 2
    sql = next(s for s in data["skills"] if s["skill"] == "SQL")
    assert sql["count"] == 2 and sql["pct"] == 100
    assert data["languages"][0]["skill"] == "Inglês"
    dev = next(a for a in m["areas"] if a["id"] == "dev")
    assert dev["with_description"] == 0 and dev["skills"] == []   # sem descrição: não inventa
    assert m["areas"][0]["id"] == "data"                            # ordenado por nº de vagas


def test_company_own_name_is_not_a_skill():
    text = "MongoDB is hiring a Product Manager. Experience with Python and Git."
    assert "MongoDB" not in skills_in(text, "MongoDB")
    assert {"Python", "Git"} <= skills_in(text, "MongoDB")
    assert "Git" not in skills_in("Join GitLab. Python required.", "GitLab")
    assert "MongoDB" in skills_in("We use MongoDB", "Stripe")


# ---------- cargos dentro da área ----------

def test_build_metrics_has_roles_per_area():
    jobs = [  # 3 engenheiros de dados (2 com descrição), 1 analista, 1 sem cargo
        {"title": "Data Engineer", "description": "Python, SQL, Spark", "subarea": "data", "modality": "remoto", "company": "A"},
        {"title": "Senior Data Engineer", "description": "SQL, Airflow", "subarea": "data", "modality": "remoto", "company": "B"},
        {"title": "Engenheiro de Dados", "description": "", "subarea": "data", "modality": "remoto", "company": "A"},
        {"title": "Data Analyst", "description": "SQL, Power BI", "subarea": "data", "modality": "hibrido", "company": "C"},
        {"title": "AI QA Trainer", "description": "LLM", "subarea": "data", "modality": "remoto", "company": "D"},
    ]
    data = next(a for a in build_metrics(jobs, {"data": "Dados e IA"})["areas"] if a["id"] == "data")
    roles = {r["id"]: r for r in data["roles"]}
    assert data["roles"][0]["id"] == "data_eng" and data["roles"][-1]["id"] == "other"
    assert roles["data_eng"]["name"] == "Engenheiro(a) de Dados"
    assert roles["data_eng"]["jobs"] == 3 and roles["data_eng"]["with_description"] == 2
    assert {s["skill"]: s["pct"] for s in roles["data_eng"]["skills"]}["SQL"] == 100
    assert roles["data_eng"]["small_sample"] is True
    assert roles["other"]["examples"] == ["AI QA Trainer"]
    assert "examples" not in roles["data_eng"]
    assert data["skills"] and data["jobs"] == 5  # estatística da área continua igual


def test_role_is_not_small_sample_from_five_described_jobs():
    jobs = [{"title": "Data Analyst", "description": "SQL", "subarea": "data", "modality": "", "company": "X"}] * 5
    r = build_metrics(jobs, {})["areas"][0]["roles"][0]
    assert r["with_description"] == 5 and r["small_sample"] is False


def test_role_without_descriptions_has_no_skills_and_no_crash():
    m = build_metrics([{"title": "Data Analyst", "description": "", "subarea": "data", "modality": "", "company": ""}], {})
    r = m["areas"][0]["roles"][0]
    assert r["skills"] == [] and r["small_sample"] is True and r["years_median"] is None


def test_skills_are_counted_once_per_job(monkeypatch):
    import app.skills as sk
    calls = []
    real = sk.skills_in
    monkeypatch.setattr(sk, "skills_in", lambda *a, **k: calls.append(1) or real(*a, **k))
    jobs = [{"title": "Data Engineer", "description": "SQL", "subarea": "data", "modality": "", "company": "X"} for _ in range(3)]
    sk.build_metrics(jobs, {})
    assert len(calls) == 3  # área, cargo e total geral reaproveitam o mesmo cálculo
