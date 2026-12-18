import pytest

from app.profiles import PROFILES
from app.roles import OTHER, ROLES, role_of


@pytest.mark.parametrize("profile,sub,title,expected", [
    # títulos reais do banco (Dados e IA)
    ("tech", "data", "Senior Data Engineer", "data_eng"),
    ("tech", "data", "Engenheiro(a) de Dados", "data_eng"),
    ("tech", "data", "Analista de Engenharia de Dados III", "data_eng"),
    ("tech", "data", "Senior Data Scientist", "data_sci"),
    ("tech", "data", "Machine Learning Engineer, CX Intelligence", "ml_eng"),
    ("tech", "data", "Senior Data Engineer, Machine Learning", "ml_eng"),  # bate em dois: o mais específico vence
    ("tech", "data", "Analytics Engineer Pleno - CRM", "analytics_eng"),
    ("tech", "data", "Analista de Dados", "data_analyst"),
    ("tech", "data", "Banco de Talentos | Business Intelligence", "data_analyst"),
    ("tech", "data", "Analista de Banco de Dados Jr - Remoto", "dba"),
    ("tech", "data", "Principal Data Architect", "data_architect"),
    ("tech", "data", "Especialista de Arquitetura de Dados - Vaga afirmativa para Mulheres", "data_architect"),
    ("tech", "data", "Analista de Governança de Dados SR", "data_governance"),
    ("tech", "data", "[Job - 31833] Data Manager (Data Governance), Brazil", "data_governance"),
    ("tech", "data", "Senior Software Engineer, Data Pipeline", "data_eng"),
    ("tech", "data", "Senior Software Engineer, Data Platform", "data_software"),
    ("tech", "data", "Especialista de Dados", "data_analyst"),
    # Segurança
    ("tech", "security", "Global Chief Information Security Officer (CISO)", "sec_manager"),
    ("tech", "security", "Head of Security Operations", "sec_manager"),
    ("tech", "security", "Information Security Specialist - IAM", "sec_eng"),
    # Desenvolvimento
    ("tech", "dev", "Senior Frontend developer", "frontend"),
    ("tech", "dev", "Desenvolvedor Full Stack/ Remoto - PJ", "fullstack"),
    ("tech", "dev", "Staff Android Engineer", "mobile"),
    ("tech", "dev", "Software Engineering Manager - Sustaining Engineering", "eng_manager"),
    ("tech", "dev", "Senior Software Engineer, Query Execution", "software_eng"),
    # Cloud e DevOps
    ("tech", "infra", "Senior Site Reliability Engineer", "sre"),
    # não se encaixa em nenhum cargo
    ("tech", "data", "AI QA Trainer – LLM Evaluation", "other"),
])
def test_role_of(profile, sub, title, expected):
    assert role_of(title, profile, sub)[0] == expected


def test_unknown_subarea_goes_to_other():
    assert role_of("Anything", "tech", "nova_area") == OTHER


def test_every_subarea_of_every_profile_has_a_catalog():
    for pid, p in PROFILES.items():
        for sub in p["subareas"]:
            assert ROLES[pid].get(sub), f"{pid}/{sub} sem cargos"


@pytest.mark.parametrize("title,not_expected", [
    ("Engenheiro de Software Java Senior | IT Offshore Platform", "devops"),
    ("Software Engineer .NET - Global Credit Platform", "devops"),
    ("Power Platform Developer", "devops"),
    ("Analista de Salesforce Marketing Cloud Sênior", "cloud"),
    ("Oracle Cloud Payroll Consultant", "cloud"),
])
def test_infra_keywords_do_not_catch_other_jobs(title, not_expected):
    assert role_of(title, "tech", "infra")[0] != not_expected


@pytest.mark.parametrize("title,expected", [
    ("Platform Engineer", "devops"),
    ("Engenheiro(a) de Plataforma Sênior", "devops"),
    ("DevOps Engineer", "devops"),
    ("Senior Cloud Engineer", "cloud"),
    ("Arquiteto Cloud AWS", "cloud"),
])
def test_infra_roles_still_match(title, expected):
    assert role_of(title, "tech", "infra")[0] == expected
