"""Cargos dentro de cada área, reconhecidos só pelo TÍTULO da vaga.

- Lista fixa por subárea, em português e inglês. A ORDEM importa: o primeiro
  cargo que bater vence, por isso os mais específicos vêm antes
  (ex.: "Data Engineer, Machine Learning" conta como ML, não como Dados).
- Título que não bate em nenhum cargo vai para "Outros títulos" (nada some).
- Para ajustar, edite as listas abaixo; os testes estão em tests/test_roles.py.
"""
import re

_I = re.I
OTHER = ("other", "Outros títulos")


def _r(role_id: str, name: str, pattern: str):
    return (role_id, name, re.compile(pattern, _I))


_ENG = r"engenh\w*(?:\(a\))?"  # engenheiro, engenheira, engenheiro(a), engenharia

ROLES = {
    "tech": {
        "dev": [
            _r("eng_manager", "Gestão de engenharia",
               r"engineering manager|engineer(?:ing)? manager|manager,? (?:software )?engineering|head of engineering|"
               r"director of engineering|\bcto\b|gerente de (?:engenharia|desenvolvimento)|"
               r"coordenador\w*(?:\(a\))? de (?:desenvolvimento|engenharia)|tech lead|l[ií]der t[eé]cnic"),
            _r("mobile", "Mobile", r"\bmobile\b|\bandroid\b|\bios\b|flutter|react native|kotlin|\bswift\b"),
            _r("fullstack", "Full Stack", r"full[\s-]?stack"),
            _r("frontend", "Front-end", r"front[\s-]?end|\bui (?:developer|engineer)|web developer|desenvolvedor\w*(?:\(a\))? web"),
            _r("backend", "Back-end", r"back[\s-]?end|server[\s-]?side|\bapi\b"),
            _r("software_eng", "Engenheiro(a) de software (geral)",
               r"software|developer|desenvolvedor|desenvolvimento|programador|engineer|" + _ENG),
        ],
        "data": [
            _r("ml_eng", "Engenheiro(a) de ML / IA",
               r"machine learning|\bml\b|mlops|\bai engineer|\bai/ml\b|deep learning|computer vision|\bnlp\b|"
               + _ENG + r" de (?:ia|ml|intelig[eê]ncia artificial)"),
            _r("analytics_eng", "Analytics Engineer", r"analytics engineer|" + _ENG + r" de analytics"),
            _r("data_eng", "Engenheiro(a) de Dados",
               r"data engineer|" + _ENG + r" de dados|\betl\b|data pipeline"),
            _r("data_sci", "Cientista de Dados", r"data scien|cientista de dados|ci[eê]ncia de dados"),
            _r("data_architect", "Arquiteto(a) de dados", r"architect|arquitet"),
            _r("data_governance", "Governança / gestão de dados",
               r"governan|data manage|data management|curadoria|cataloga"),
            _r("dba", "Banco de dados (DBA)", r"\bdba\b|banco de dados|\bdatabase\b|administrador\w*(?:\(a\))? de dados"),
            _r("data_analyst", "Analista de Dados / BI",
               r"data analy|analista de dados|business intelligence|\bbi\b|analytics|anal[ií]tic|\bmis\b|data visuali|"
               r"especialista de dados|projetos em dados|insights"),
            _r("data_software", "Engenheiro(a) de software (dados / IA)",
               r"software|developer|desenvolvedor|engineer|" + _ENG),
        ],
        "infra": [
            _r("sre", "SRE", r"site reliability|\bsre\b|reliability engineer"),
            # "platform" sozinho pega times de produto ("Global Credit Platform", "Power Platform"):
            # só conta como cargo de plataforma quando vem junto de engineer/engenheiro.
            _r("devops", "DevOps / Plataforma",
               r"devops|dev ops|devsecops|platform engineer|" + _ENG + r" de plataforma|release engineer|build engineer"),
            # Salesforce Marketing Cloud e Oracle Cloud (ERP/folha) são consultoria de software, não cloud de infra.
            _r("cloud", "Cloud",
               r"^(?!.*(?:marketing cloud|salesforce|oracle\b.*cloud|cloud\b.*(?:payroll|hcm|erp|fusion))).*"
               r"(?:cloud|\baws\b|azure|\bgcp\b|nuvem)"),
            _r("network", "Redes / Infra",
               r"network|redes|infra|sysadmin|system administrator|administrador de sistemas|\bnoc\b|linux|windows"),
        ],
        "qa": [
            _r("qa_automation", "Automação de testes / SDET",
               r"sdet|automa|test engineer|quality engineer|" + _ENG + r" de (?:testes|qualidade|software em teste)"),
            _r("qa_analyst", "Analista de QA", r"\bqa\b|quality assurance|tester|testes|\btest|qualidade"),
        ],
        "support": [
            _r("helpdesk", "Suporte técnico / Help desk", r"support|suporte|help ?desk|service desk|field|t[eé]cnic"),
            _r("it_analyst", "Analista de TI / Sistemas", r"\bit\b|\bti\b|sistemas|systems|infraestrutura|administrator|analista|analyst"),
        ],
        "security": [
            _r("grc", "GRC / Compliance",
               r"\bgrc\b|governance|governan[cç]a|\brisk|risco|compliance|audit|iso 27001|privacy|privacidade|lgpd|gdpr"),
            _r("pentest", "Pentest / Ofensiva", r"pentest|penetration|offensive|ofensiv|red team|ethical hack|vulnerab"),
            _r("sec_manager", "Gestão de segurança",
               r"\bhead\b|manager|gerente|director|diretor|\bciso\b|chief|officer|coordenador"),
            _r("sec_eng", "Engenheiro(a) de segurança / Cloud security",
               r"engineer|" + _ENG + r"|architect|arquitet|appsec|application security|product security|devsecops|"
               r"specialist|especialista|administrador|strategist"),
            _r("soc", "Analista de segurança / SOC",
               r"\bsoc\b|incident|incidente|threat|amea[cç]a|blue team|detection|forens|analyst|analista"),
        ],
        "product": [
            _r("designer", "Designer (UX / UI / Produto)", r"design|\bux\b|\bui\b|user research|pesquisa\w* de usu"),
            _r("po", "Product Owner", r"product owner|\bpo\b"),
            _r("pm", "Product Manager", r"product manag|gerente de produto|\bpm\b|product lead|head of product|produto|product"),
        ],
    },
}


def role_of(title: str, profile: str, subarea: str) -> tuple[str, str]:
    """(id, nome) do primeiro cargo da subárea cujo padrão aparece no título; senão OTHER."""
    for role_id, name, rx in ROLES.get(profile, {}).get(subarea, []):
        if rx.search(title or ""):
            return role_id, name
    return OTHER
