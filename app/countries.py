"""Países e regiões suportados.

- BR (Brasil) e EU (Europa, 10 países), usados pelo perfil Tecnologia.
O país de cada vaga vem do texto de localização da própria vaga (places_in).
"""
import re

_I = re.I

# Os 10 países da região Europa. rx = nome do país (PT/EN/local) + cidades principais.
# Cuidados: "Porto Alegre" não é Portugal; "Cambridge"/"Birmingham" ficam de fora (existem nos EUA).
EUROPE = {
    "DE": {"name": "Alemanha", "name_en": "Germany", "flag": "🇩🇪", "rx": r"germany|deutschland|alemanha|berlin|munich|m[uü]nchen|hamburg|frankfurt|cologne|k[oö]ln|stuttgart|d[uü]sseldorf|leipzig|dresden|nuremberg|n[uü]rnberg"},
    "NL": {"name": "Holanda", "name_en": "Netherlands", "flag": "🇳🇱", "rx": r"netherlands|holland|nederland|holanda|amsterdam|rotterdam|utrecht|eindhoven|the hague|den haag"},
    "FR": {"name": "França", "name_en": "France", "flag": "🇫🇷", "rx": r"france|fran[cç]a|paris|lyon|marseille|toulouse|lille|nantes|bordeaux"},
    "ES": {"name": "Espanha", "name_en": "Spain", "flag": "🇪🇸", "rx": r"spain|espa[nñ]a|espanha|madrid|barcelona|valencia|sevill[ae]|m[aá]laga|bilbao"},
    "LU": {"name": "Luxemburgo", "name_en": "Luxembourg", "flag": "🇱🇺", "rx": r"luxembourg|luxemburgo|luxemburg"},
    "CH": {"name": "Suíça", "name_en": "Switzerland", "flag": "🇨🇭", "rx": r"switzerland|su[ií][cç]a|suisse|schweiz|z[uü]rich|geneva|gen[eè]ve|genebra|basel|lausanne|bern"},
    "IE": {"name": "Irlanda", "name_en": "Ireland", "flag": "🇮🇪", "rx": r"ireland|irlanda|dublin|cork|galway|limerick|waterford"},
    "GB": {"name": "Reino Unido", "name_en": "United Kingdom", "flag": "🇬🇧", "rx": r"united kingdom|reino unido|uk|england|scotland|wales|london|londres|manchester|edinburgh|glasgow|bristol|leeds"},
    "PT": {"name": "Portugal", "name_en": "Portugal", "flag": "🇵🇹", "rx": r"portugal|lisbon|lisboa|porto(?!\s*alegre)|braga|coimbra"},
    "SE": {"name": "Suécia", "name_en": "Sweden", "flag": "🇸🇪", "rx": r"sweden|su[eé]cia|sverige|stockholm|estocolmo|gothenburg|g[oö]teborg|malm[oö]"},
}
for _c in EUROPE.values():
    _c["rx"] = re.compile(r"(?<![\w])(?:" + _c["rx"] + r")(?![\w])", _I)
EU_ANY = re.compile(r"(?<![\w])(?:europe|europa|emea|eu|european union)(?![\w])", _I)
_WORLD = re.compile(r"(?<![\w])(?:worldwide|anywhere|global)(?![\w])", _I)
_BR_ANY = re.compile(r"(?<![\w])(?:brazil|brasil|latam|latin america|south america|s[aã]o paulo|rio de janeiro|"
                     r"belo horizonte|curitiba|porto alegre|florian[oó]polis|recife|campinas|bras[ií]lia)(?![\w])", _I)

COUNTRIES = {
    "BR": {
        "code": "BR",
        "name": "Brasil",
        "name_en": "Brazil",
        "jobicy_geo": "brazil",  # confirmado na lista de locations da API Jobicy
        # Termos que, no campo de localização de vagas remotas, indicam que
        # alguém morando no Brasil pode se candidatar.
        "location_terms": [
            "brazil", "brasil", "latam", "latin america", "south america",
            "americas", "worldwide", "anywhere", "global",
        ],
    },
}


COUNTRIES["EU"] = {
    "code": "EU",
    "name": "Europa",
    "name_en": "Europe",
    "members": list(EUROPE),
    # Jobicy: lista de geos conferida em https://jobicy.com/api/jobs?get=locations (17/12/2026).
    # Luxemburgo não existe lá: entra por "europe".
    "jobicy_geo": "europe,germany,netherlands,france,spain,switzerland,uk,portugal,sweden,ireland",
    "location_terms": ["europe", "emea", "eu", "european union", "worldwide", "anywhere", "global"]
                      + [c["name_en"].lower() for c in EUROPE.values()] + ["uk", "england"],
}


def places_in(text: str, region: str) -> list[str]:
    """Países (códigos) citados no texto de localização da vaga, na ordem em que aparecem.
    Europa: os países encontrados; só "Europe/EMEA" -> ["EU"] (remoto na Europa);
    lista enorme de países ou "worldwide" -> ["WW"] (remoto, vários países)."""
    text = text or ""
    if region == "EU":
        # lista enorme de países (vaga remota aberta a meio mundo, muitas vezes cortada) ou "worldwide":
        # não dá para dizer que é de um país só -> "WW" (remoto, vários países)
        if text.count(",") >= 7 or _WORLD.search(text):
            return ["WW"]
        found = sorted((m.start(), code) for code, c in EUROPE.items() for m in [c["rx"].search(text)] if m)
        if found:
            return [code for _, code in found]
        return ["EU"] if EU_ANY.search(text) else []
    if region == "BR":
        return ["BR"] if _BR_ANY.search(text) else []
    return []


def get_country(code: str) -> dict:
    if code not in COUNTRIES:
        raise ValueError(f"País não suportado: {code}")
    return COUNTRIES[code]
