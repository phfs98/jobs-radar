"""Atalhos: links de busca já filtrados para sites que não oferecem API pública.

O app NÃO lê essas páginas (isso iria contra os termos de uso de vários
desses sites). Ele só monta o link, que você abre no seu navegador.

"tested": True  -> em 23/11/2026 o link abriu normalmente (HTTP 200).
"tested": False -> o site bloqueou nosso teste automático; o formato do link
                   segue o padrão público do site, mas não foi confirmado.
"""
import re
import unicodedata
from urllib.parse import quote, quote_plus, urlencode

from .countries import EUROPE, get_country

MODALITIES = {
    "remoto": {"label": "Remoto", "pt": "remoto", "en": "remote", "linkedin": "2"},
    "hibrido": {"label": "Híbrido", "pt": "híbrido", "en": "hybrid", "linkedin": "3"},
    "presencial": {"label": "Presencial", "pt": "presencial", "en": "on-site", "linkedin": "1"},
}


def slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return text or "vagas"


CONTRACTS = {
    "estagio": {"label": "Estágio", "pt": "estágio", "en": "internship", "linkedin": "I"},
    "efetivo": {"label": "Efetivo", "pt": "", "en": "", "linkedin": "F,P"},
    "contrato": {"label": "Contrato / Freelancer", "pt": "", "en": "contract", "linkedin": "C,T"},
}


# ---- Europa: sites de cada país (testados em 17/12/2026; Indeed e alguns outros bloqueiam o teste) ----
def _europe_sites(place: str, kw: str) -> list[dict]:
    q, s = quote_plus(kw), slugify(kw)
    site = lambda name, tested, url, note="": {"site": name, "tested": tested, "filters_modality": False,
                                                "url": url, "note": note}
    by_country = {
        "DE": [site("StepStone", True, f"https://www.stepstone.de/jobs/{s}", "Maior site de vagas da Alemanha.")],
        "NL": [site("Nationale Vacaturebank", False, "https://www.nationalevacaturebank.nl/vacatures?query=" + q,
                    "Pede para aceitar cookies antes de mostrar as vagas.")],
        "FR": [site("Welcome to the Jungle", True, "https://www.welcometothejungle.com/fr/jobs?query=" + quote(kw),
                    "Muito usado por startups e empresas de tecnologia na França.")],
        "ES": [site("InfoJobs Espanha", True, "https://www.infojobs.net/jobsearch/search-results/list.xhtml?keyword=" + q),
               site("Tecnoempleo", True, "https://www.tecnoempleo.com/ofertas-trabajo/?te=" + q,
                    "Site espanhol só de vagas de tecnologia.")],
        "LU": [site("jobs.lu", True, "https://en.jobs.lu/", "Abre a página inicial: a busca é feita lá."),
               site("Moovijob", False, "https://www.moovijob.com/", "Vagas em Luxemburgo e região. Abre a página inicial.")],
        "CH": [site("jobs.ch", True, "https://www.jobs.ch/en/vacancies/?term=" + quote(kw), "Maior site de vagas da Suíça.")],
        "GB": [site("Totaljobs", True, f"https://www.totaljobs.com/jobs/{s}"),
               site("CWJobs", False, f"https://www.cwjobs.co.uk/jobs/{s}", "Vagas de tecnologia no Reino Unido.")],
        "PT": [site("ITJobs.pt", True, "https://www.itjobs.pt/emprego?q=" + q, "Site português só de vagas de tecnologia."),
               site("Net-Empregos", False, "https://www.net-empregos.com/pesquisa-empregos.asp?chaves=" + q)],
        "SE": [site("Platsbanken", True, "https://arbetsformedlingen.se/platsbanken/annonser?q=" + quote(kw),
                    "Portal oficial de empregos do governo sueco.")],
    }
    indeed_host = {"GB": "uk"}.get(place, place.lower())
    out = [site(f"Indeed {EUROPE[place]['name']}", False, f"https://{indeed_host}.indeed.com/jobs?" + urlencode({"q": kw}))]
    out += by_country.get(place, [])
    out += [  # valem para a Europa toda
        site("EURES", True, "https://europa.eu/eures/portal/jv-se/search?" + urlencode({"keywordsEverywhere": kw}),
             "Portal oficial de empregos da União Europeia. Escolha o país dentro do site."),
        site("Relocate.me", True, "https://relocate.me/international-jobs?" + urlencode({"query": kw}),
             "Vagas na Europa com ajuda para mudar de país (relocation e visto)."),
        site("Arbeitnow", True, "https://www.arbeitnow.com/?" + urlencode({"search": kw}),
             "Vagas na Alemanha e Europa; o site tem filtro de patrocínio de visto."),
    ]
    return out


def build_shortcuts(keywords: str, country: str, modalities: list[str], contract: str | None = None,
                    profile: str | None = None, place: str | None = None) -> list[dict]:
    c = get_country(country)
    if country == "EU":  # Europa: atalhos do país escolhido
        c = EUROPE[place]
    mods = [m for m in modalities if m in MODALITIES]
    lang = "pt" if country == "BR" else "en"
    ct = CONTRACTS.get(contract or "")
    # para estágio, a palavra entra na busca dos sites que não têm filtro próprio
    kw = f"{keywords.strip()} {ct[lang]}".strip() if ct and ct[lang] else keywords.strip()
    mod_words = " ".join(MODALITIES[m][lang] for m in mods) if len(mods) == 1 else ""
    query_with_mod = f"{kw} {mod_words}".strip()

    links = []

    # LinkedIn: filtros próprios de modalidade (f_WT), tipo de vaga (f_JT) e
    # "última semana" (f_TPR=r604800). Aqui não precisamos pôr "estágio" no texto.
    li = {"keywords": keywords.strip(), "location": c["name_en"], "f_TPR": "r604800"}
    if mods:
        li["f_WT"] = ",".join(MODALITIES[m]["linkedin"] for m in mods)
    if ct:
        li["f_JT"] = ct["linkedin"]
    links.append({
        "site": "LinkedIn", "tested": True, "filters_modality": True,
        "url": "https://www.linkedin.com/jobs/search/?" + urlencode(li),
        "note": "Filtra por modalidade e tipo de vaga e mostra só a última semana.",
    })

    g_query = f"vagas {query_with_mod}" if lang == "pt" else f"{query_with_mod} jobs {c['name_en']}"
    links.append({
        "site": "Google Vagas", "tested": True, "filters_modality": bool(mod_words),
        "url": "https://www.google.com/search?" + urlencode({"q": g_query, "ibp": "htl;jobs"}),
        "note": "Painel de vagas do Google, que junta anúncios de vários sites.",
    })

    if country == "BR":
        links += [
            {"site": "Indeed Brasil", "tested": False, "filters_modality": bool(mod_words),
             "url": "https://br.indeed.com/jobs?" + urlencode({"q": query_with_mod}),
             "note": ""},
            {"site": "Catho", "tested": True, "filters_modality": False,
             "url": f"https://www.catho.com.br/vagas/{slugify(kw)}/", "note": ""},
            {"site": "InfoJobs", "tested": True, "filters_modality": False,
             "url": "https://www.infojobs.com.br/empregos.aspx?palabra=" + quote_plus(kw), "note": ""},
            {"site": "Vagas.com", "tested": True, "filters_modality": False,
             "url": f"https://www.vagas.com.br/vagas-de-{slugify(kw)}", "note": ""},
            {"site": "Gupy", "tested": True, "filters_modality": False,
             "url": "https://portal.gupy.io/job-search/term=" + quote(kw),
             "note": "Muitas empresas brasileiras publicam vagas aqui."},
            {"site": "Nube", "tested": True, "filters_modality": False,
             "url": "https://www.nube.com.br/",
             "note": "Estágio e aprendiz. Abre a página inicial: a busca é feita lá."},
        ]
    elif country == "EU" and place == "IE":
        links += [
            {"site": "Indeed Irlanda", "tested": False, "filters_modality": bool(mod_words),
             "url": "https://ie.indeed.com/jobs?" + urlencode({"q": query_with_mod, "l": "Ireland"}),
             "note": ""},
            {"site": "Jobs.ie", "tested": True, "filters_modality": False,
             "url": f"https://www.jobs.ie/jobs/{slugify(kw)}", "note": ""},
            {"site": "IrishJobs.ie", "tested": False, "filters_modality": False,
             "url": f"https://www.irishjobs.ie/jobs/{slugify(kw)}", "note": ""},
            {"site": "PublicJobs.ie", "tested": True, "filters_modality": False,
             "url": "https://www.publicjobs.ie/",
             "note": "Vagas do setor público irlandês. Abre a página inicial: a busca é feita lá."},
            # adicionados em 24/11/2026 (links testados no mesmo dia, salvo indicação)
            {"site": "JobsIreland.ie", "tested": True, "filters_modality": False,
             "url": "https://jobsireland.ie/en-US/Search?" + urlencode({"Keywords": kw}),
             "note": "Portal oficial de empregos do governo irlandês."},
            {"site": "Hays Irlanda", "tested": True, "filters_modality": False,
             "url": f"https://www.hays.ie/job-search/{slugify(kw)}-jobs", "note": "Recrutadora especializada."},
            {"site": "Morgan McKinley", "tested": True, "filters_modality": False,
             "url": "https://www.morganmckinley.com/ie/jobs?" + urlencode({"keywords": kw}),
             "note": "Recrutadora para vagas profissionais e de finanças."},
            {"site": "Recruit Ireland", "tested": True, "filters_modality": False,
             "url": "https://www.recruitireland.com/search/jobs", "note": "Abre a busca do site: digite o termo lá."},
            {"site": "Jooble Irlanda", "tested": False, "filters_modality": False,
             "url": f"https://ie.jooble.org/jobs-{slugify(kw)}", "note": "Agregador de vagas de vários sites."},
            {"site": "Glassdoor Irlanda", "tested": False, "filters_modality": False,
             "url": "https://www.glassdoor.ie/Job/jobs.htm?" + urlencode({"sc.keyword": kw}),
             "note": "Vagas com avaliações das empresas."},
        ]
        if profile == "tech":
            links.append({"site": "Wellfound", "tested": True, "filters_modality": False,
                          "url": "https://wellfound.com/location/ireland",
                          "note": "Vagas em startups de tecnologia na Irlanda. A busca por termo é feita lá."})
    if country == "EU":
        links += [l for l in _europe_sites(place, kw) if l["site"] != "Indeed Irlanda" or place != "IE"]
    return links
