"""Meu currículo: validação, segurança da API e análise de compatibilidade (dados fictícios)."""
import pytest
from pydantic import ValidationError

from app import cv, db
from tests.test_api import ORIGIN, client  # noqa: F401  (fixture)

FICTICIO = {  # dados fictícios, só para teste
    "name": "Pessoa Exemplo", "email": "pessoa@example.com", "phone": "+55 (11) 90000-0000",
    "linkedin": "https://www.linkedin.com/in/exemplo", "target_areas": ["data"], "level": "junior",
    "summary_pt": "Analista com foco em Python.", "skills": ["SQL", "Docker", "Habilidade Inventada"],
    "experiences": [{"role": "Analista", "role_en": "Analyst", "company": "Empresa X", "start": "2023-01", "current": True,
                     "bullets_pt": "Automatizei relatórios com Python e Airflow."}],
}


def test_cv_model_rejects_bad_input():
    with pytest.raises(ValidationError):
        cv.CvIn(linkedin="javascript:alert(1)")
    with pytest.raises(ValidationError):
        cv.CvIn(linkedin="http://linkedin.com/in/x")  # só https
    with pytest.raises(ValidationError):
        cv.CvIn(email="nao-e-email")
    with pytest.raises(ValidationError):
        cv.CvIn(phone="<script>")
    with pytest.raises(ValidationError):
        cv.CvIn(experiences=[{"start": "2024-13"}])
    with pytest.raises(ValidationError):
        cv.CvIn(target_areas=["DROP TABLE"])
    with pytest.raises(ValidationError):
        cv.CvIn(summary_pt="x" * 1501)
    with pytest.raises(ValidationError):
        cv.CvIn(campo_estranho="x")  # campos desconhecidos são recusados
    with pytest.raises(ValidationError):
        cv.CvIn(experiences=[{}] * 16)


def test_cv_api_requires_same_origin(client):  # noqa: F811
    assert client.put("/api/cv", json=FICTICIO).status_code == 403
    assert client.put("/api/cv", json=FICTICIO, headers={"Origin": "https://evil.com"}).status_code == 403


def test_cv_roundtrip_keeps_only_known_skills(client):  # noqa: F811
    r = client.get("/api/cv")
    assert r.status_code == 200 and r.json()["updated_at"] is None
    assert any(c["name"] == "Python" for c in r.json()["catalog"])
    assert not any(c["group"] == "Idiomas" for c in r.json()["catalog"])

    r = client.put("/api/cv", json=FICTICIO, headers=ORIGIN)
    assert r.status_code == 200
    saved = r.json()["cv"]
    assert saved["name"] == "Pessoa Exemplo"
    assert saved["skills"] == ["SQL", "Docker"]  # nome fora da lista oficial é descartado
    assert client.get("/api/cv").json()["cv"]["experiences"][0]["company"] == "Empresa X"


def test_cv_put_rejects_invalid_and_keeps_old(client):  # noqa: F811
    client.put("/api/cv", json=FICTICIO, headers=ORIGIN)
    bad = {**FICTICIO, "github": "javascript:alert(1)"}
    assert client.put("/api/cv", json=bad, headers=ORIGIN).status_code == 422
    assert client.get("/api/cv").json()["cv"]["github"] == ""


def test_analysis_counts_skills_from_marked_and_written():
    me = cv.CvIn(**FICTICIO).model_dump()
    jobs = [  # vagas fictícias
        {"id": "a", "title": "Data Engineer", "company": "A", "description": "Python, SQL e Airflow", "subarea": "data"},
        {"id": "b", "title": "Data Analyst", "company": "B", "description": "SQL e Power BI", "subarea": "data"},
        {"id": "c", "title": "Sem descrição", "company": "C", "description": "", "subarea": "data"},
    ]
    a = cv.analyze(me, jobs)
    assert a["jobs"] == 3 and a["with_description"] == 2
    have = {d["skill"] for d in a["have"]}
    assert {"SQL", "Python", "Airflow"} <= have  # Python/Airflow vieram do texto da experiência
    assert [d["skill"] for d in a["missing"]] == ["Power BI"]
    assert a["matches"][0]["id"] == "a" and a["matches"][0]["pct"] == 100
    assert a["matches"][1]["missing"] == ["Power BI"]
    assert 0 < a["score"] < 100


def test_analysis_endpoint(client):  # noqa: F811
    with db.connect() as conn:
        db.save_jobs(conn, [{
            "id": "himalayas:https://himalayas.app/y", "source": "himalayas", "title": "Data Analyst", "company": "C",
            "location": "Brazil", "modality": "remoto", "contract": "efetivo", "country": "BR",
            "url": "https://himalayas.app/y", "excerpt": "e", "description": "SQL e Python", "salary": "",
            "published_at": "", "subarea": "data"}], "tech", "BR")
    client.put("/api/cv", json=FICTICIO, headers=ORIGIN)
    r = client.get("/api/cv/analysis", params={"country": "BR", "area": "data"})
    assert r.status_code == 200 and r.json()["score"] == 100
    assert client.get("/api/cv/analysis", params={"area": "x;drop"}).status_code == 422


