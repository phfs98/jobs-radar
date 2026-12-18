import pytest

from app import learning, news
from app.learning import RESOURCES, GENERAL, build_plan
from app.skills import build_metrics, skills_in


# ---------- plano de estudos ----------

def _items(*triples):
    return [{"skill": s, "group": g, "pct": p, "count": p} for s, g, p in triples]


def test_plan_phases_order_and_country():
    skills = _items(("Python", "Linguagens", 60), ("Docker", "Cloud e DevOps", 40), ("SQL", "Linguagens", 50),
                    ("Machine Learning", "Dados e IA", 20))
    langs = [{"skill": "Inglês", "group": "Idiomas", "pct": 70, "count": 7}, {"skill": "Português", "group": "Idiomas", "pct": 10, "count": 1}]
    plan = build_plan("tech", skills, langs, "EU")
    phase = lambda pid: [i["skill"] for i in next(p for p in plan["phases"] if p["id"] == pid)["items"]]
    assert phase("fundamentos") == ["Python", "SQL"]                  # em ordem de demanda
    assert phase("tecnico") == ["Docker"]
    assert phase("diferenciais") == ["Machine Learning"]
    assert phase("continuo") == ["Inglês"]                           # português não entra como "estudar idioma"


def test_plan_skips_zero_and_tech_grouping():
    tech = [{"skill": "Python", "group": "Linguagens", "pct": 50, "count": 5},
            {"skill": "AWS", "group": "Cloud e DevOps", "pct": 40, "count": 4},
            {"skill": "Machine Learning", "group": "Dados e IA", "pct": 20, "count": 2},
            {"skill": "Rust", "group": "Linguagens", "pct": 0, "count": 0}]
    plan = build_plan("tech", tech, [], "ALL")
    got = {p["id"]: [i["skill"] for i in p["items"]] for p in plan["phases"]}
    assert got["fundamentos"] == ["Python"] and got["tecnico"] == ["AWS"] and got["diferenciais"] == ["Machine Learning"]


def test_all_resources_are_https():
    all_res = [x for lst in RESOURCES.values() for x in lst] + [x for lst in GENERAL.values() for x in lst]
    assert all_res and all(x["url"].startswith("https://") for x in all_res)


# ---------- notícias ----------

FEED = ("x", "Fonte X", "https://example.org/feed", ["example.org"], "Mundo")

RSS = b"""<?xml version="1.0"?><rss><channel>
<item><title>Nova tarifa &lt;b&gt;importante&lt;/b&gt;</title><link>https://example.org/a</link>
<description>&lt;p&gt;Resumo &lt;script&gt;alert(1)&lt;/script&gt;&lt;/p&gt;</description><pubDate>Mon, 24 Nov 2026 10:00:00 GMT</pubDate></item>
<item><title>Link malicioso</title><link>javascript:alert(1)</link></item>
<item><title>Outro dominio</title><link>https://evil.example/x</link></item>
</channel></rss>"""

ATOM = b"""<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom">
<entry><title>Atom item</title><link rel="alternate" href="https://example.org/b"/><updated>2026-11-24T09:00:00Z</updated>
<summary>texto</summary></entry></feed>"""


def test_parse_rss_and_atom_safely():
    items = news.parse_feed(RSS, FEED)
    assert [i["title"] for i in items] == ["Nova tarifa importante"]     # links inseguros descartados
    assert "<" not in items[0]["summary"] and items[0]["published_at"].startswith("2026-11-24")
    atom = news.parse_feed(ATOM, FEED)
    assert atom[0]["url"] == "https://example.org/b"


def test_malicious_xml_is_rejected():
    bomb = b"""<?xml version="1.0"?><!DOCTYPE lolz [<!ENTITY lol "lol"><!ENTITY lol2 "&lol;&lol;&lol;&lol;">]>
<rss><channel><item><title>&lol2;</title><link>https://example.org/a</link></item></channel></rss>"""
    with pytest.raises(Exception):
        news.parse_feed(bomb, FEED)






# ---------- formato RSS 1.0 (gov.br) e imagens ----------

RSS1_GOV = """<?xml version="1.0" encoding="utf-8" ?>
<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns="http://purl.org/rss/1.0/">
<channel rdf:about="https://www.gov.br/siscomex/pt-br/noticias/RSS"><title>Notícias</title></channel>
<item rdf:about="https://www.gov.br/siscomex/pt-br/noticias/a"><title>Nova versão da DUIMP</title>
<link>https://www.gov.br/siscomex/pt-br/noticias/a</link><description>Resumo</description><dc:date>2026-11-24T10:00:00-03:00</dc:date></item>
</rdf:RDF>""".encode()


def test_parse_rss1_gov_br():
    feed = ("siscomex", "Siscomex", "https://www.gov.br/x", ["gov.br"], "Brasil", ["gov.br"])
    items = news.parse_feed(RSS1_GOV, feed)
    assert [i["title"] for i in items] == ["Nova versão da DUIMP"]
    assert items[0]["published_at"].startswith("2026-11-24T13:00")


def test_feed_images_become_local_tokens_only_from_allowed_domains():
    feed = ("x", "X", "https://example.org/feed", ["example.org"], "Mundo", ["cdn.example.org"])
    xml = b"""<rss xmlns:media="http://search.yahoo.com/mrss/"><channel>
<item><title>A</title><link>https://example.org/a</link><media:content url="https://cdn.example.org/a.jpg" medium="image"/></item>
<item><title>B</title><link>https://example.org/b</link><media:content url="https://evil.example/b.jpg" medium="image"/></item>
<item><title>C</title><link>https://example.org/c</link><description>&lt;img src="https://cdn.example.org/c.png"&gt;</description></item>
</channel></rss>"""
    a, b, c = news.parse_feed(xml, feed)
    assert a["image"].startswith("/api/news/img/") and "cdn.example.org" not in a["image"]   # a página não recebe a URL real
    assert b["image"] is None                                                                 # domínio fora da lista
    assert c["image"].startswith("/api/news/img/")


@pytest.mark.parametrize("data,kind", [
    (b"\xff\xd8\xff\xe0rest", "image/jpeg"),
    (b"\x89PNG\r\n\x1a\nrest", "image/png"),
    (b"GIF89arest", "image/gif"),
    (b"RIFF\x00\x00\x00\x00WEBPrest", "image/webp"),
    (b"<svg xmlns='http://www.w3.org/2000/svg'><script>alert(1)</script></svg>", None),   # SVG nunca
    (b"<html><script>alert(1)</script>", None),
])
def test_sniff_image_only_real_raster_images(data, kind):
    assert news.sniff_image(data) == kind


def test_fetch_image_unknown_token_never_hits_network():
    import asyncio
    assert asyncio.run(news.fetch_image("0" * 24)) is None
