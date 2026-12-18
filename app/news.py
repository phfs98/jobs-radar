"""Notícias de Tecnologia, via feeds RSS/Atom públicos.

Feeds RSS são publicados pelos próprios veículos justamente para distribuir
manchetes. Mostramos título, data, um resumo curto e a imagem de capa, sempre
com link para a matéria original (o crédito fica com o veículo). Todos os
feeds abaixo foram testados em 24/11/2026.

Segurança:
- XML lido com defusedxml (bloqueia XML malicioso); texto limpo de HTML;
  links só https do domínio do veículo.
- IMAGENS: a página nunca carrega imagens de fora (a CSP proíbe). O servidor
  busca a imagem e a entrega com um código interno (token). Só aceita imagens
  cujo endereço veio do próprio feed, de domínios da lista, https, até 4 MB,
  e que sejam JPEG/PNG/WEBP/GIF/AVIF de verdade (conferido pelos primeiros
  bytes). SVG nunca é aceito (pode conter código). Assim o seu IP não vai para
  os sites de notícias e ninguém consegue usar o app para buscar outros endereços.
"""
import asyncio
import hashlib
import re
import time
from collections import OrderedDict
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urljoin

import httpx
from defusedxml import ElementTree as ET

from .textutil import clean_text, safe_url

# (id, nome, url do feed, domínios dos links, região, domínios das imagens)
FEEDS = {
    "tech": [
        ("arstechnica", "Ars Technica", "https://feeds.arstechnica.com/arstechnica/index", ["arstechnica.com"], "Mundo",
         ["arstechnica.net", "arstechnica.com"]),
        ("theverge", "The Verge", "https://www.theverge.com/rss/index.xml", ["theverge.com"], "Mundo", ["theverge.com"]),
        ("techcrunch", "TechCrunch", "https://techcrunch.com/feed/", ["techcrunch.com"], "Mundo", ["techcrunch.com"]),
        ("wired", "Wired", "https://www.wired.com/feed/rss", ["wired.com"], "Mundo", ["wired.com"]),
        ("siliconrepublic", "Silicon Republic", "https://www.siliconrepublic.com/feed", ["siliconrepublic.com"], "Irlanda",
         ["siliconrepublic.com"]),
        ("tecnoblog", "Tecnoblog", "https://tecnoblog.net/feed/", ["tecnoblog.net"], "Brasil", ["tecnoblog.net"]),
        ("canaltech", "Canaltech", "https://canaltech.com.br/rss/", ["canaltech.com.br"], "Brasil", ["ctcdn.com.br"]),
    ],
}
# Hacker News: os links apontam para qualquer site, então não dá para limitar o domínio; ficou de fora.



USER_AGENT = "jobs-warns/1.0 (app pessoal, uso local)"
TIMEOUT = httpx.Timeout(20.0, connect=10.0)
MAX_BYTES = 5 * 1024 * 1024
CACHE_SECONDS = 3600
PER_FEED = 15
_cache: dict[str, tuple[float, list]] = {}

ATOM = "{http://www.w3.org/2005/Atom}"
RSS1 = "{http://purl.org/rss/1.0/}"          # RSS 1.0 / RDF (usado pelo gov.br)
DC = "{http://purl.org/dc/elements/1.1/}"
MEDIA = "{http://search.yahoo.com/mrss/}"
_IMG_IN_HTML = re.compile(r"""<img[^>]+src=["'](https://[^"'\s>]+)""", re.I)


# ---------------------------------------------------------------- imagens
IMG_MAX_BYTES = 4 * 1024 * 1024
IMG_CACHE_MAX_BYTES = 80 * 1024 * 1024
_img_urls: dict[str, tuple[str, list]] = {}            # token -> (url, domínios aceitos)
_img_cache: "OrderedDict[str, tuple[str, bytes]]" = OrderedDict()
_img_cache_bytes = 0


def _token(url: str) -> str:
    return hashlib.sha256(url.encode()).hexdigest()[:24]


def register_image(url, domains) -> str | None:
    """Guarda o endereço da imagem do feed e devolve o caminho local seguro."""
    url = safe_url(url, domains)
    if not url:
        return None
    t = _token(url)
    _img_urls[t] = (url, domains)
    return f"/api/news/img/{t}"


def sniff_image(data: bytes) -> str | None:
    """Confere pelos primeiros bytes que é mesmo uma imagem raster (não confia no cabeçalho do servidor)."""
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    if data[4:12] in (b"ftypavif", b"ftypavis"):
        return "image/avif"
    return None


async def fetch_image(token: str) -> tuple[str, bytes] | None:
    global _img_cache_bytes
    if token in _img_cache:
        _img_cache.move_to_end(token)
        return _img_cache[token]
    entry = _img_urls.get(token)
    if not entry:
        return None  # só imagens que vieram de um feed; nada de endereço arbitrário
    url, domains = entry
    async with httpx.AsyncClient(timeout=TIMEOUT, headers={"User-Agent": USER_AGENT},
                                 follow_redirects=False, verify=True) as client:
        for _hop in range(3):  # segue no máximo 2 redirecionamentos, sempre dentro dos domínios aceitos
            async with client.stream("GET", url) as resp:
                if resp.status_code in (301, 302, 303, 307, 308):
                    nxt = safe_url(urljoin(url, resp.headers.get("location", "")), domains)
                    if not nxt:
                        return None
                    url = nxt
                    continue
                if resp.status_code != 200:
                    return None
                chunks, size = [], 0
                async for chunk in resp.aiter_bytes():
                    size += len(chunk)
                    if size > IMG_MAX_BYTES:
                        return None
                    chunks.append(chunk)
                data = b"".join(chunks)
                break
        else:
            return None
    kind = sniff_image(data)
    if not kind:
        return None
    _img_cache[token] = (kind, data)
    _img_cache_bytes += len(data)
    while _img_cache_bytes > IMG_CACHE_MAX_BYTES and _img_cache:
        _, (_, old) = _img_cache.popitem(last=False)
        _img_cache_bytes -= len(old)
    return kind, data


# ---------------------------------------------------------------- feeds
def _date(text) -> str:
    if not text:
        return ""
    text = text.strip()
    try:
        dt = parsedate_to_datetime(text)  # RSS 2.0 (RFC 822)
    except (TypeError, ValueError, IndexError):
        try:
            dt = datetime.fromisoformat(text.replace("Z", "+00:00"))  # Atom / RSS 1.0 (ISO 8601)
        except ValueError:
            return ""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat()


def _image_of(it, html_texts) -> str | None:
    for tag in (f"{MEDIA}content", f"{MEDIA}thumbnail"):
        for e in it.iter(tag):
            if e.get("url") and (e.get("medium") in (None, "image") or (e.get("type") or "").startswith("image")):
                return e.get("url")
    for e in it.iter("enclosure"):
        if e.get("url") and (e.get("type") or "").startswith("image"):
            return e.get("url")
    for text in html_texts:
        m = _IMG_IN_HTML.search(text or "")
        if m:
            return m.group(1)
    return None


def parse_feed(xml_bytes: bytes, feed) -> list[dict]:
    fid, name, _url, domains, region = feed[:5]
    img_domains = feed[5] if len(feed) > 5 else domains
    root = ET.fromstring(xml_bytes)
    out = []
    items = root.findall(".//item") or root.findall(f".//{RSS1}item") or root.findall(f".//{ATOM}entry")
    for it in items[:PER_FEED]:
        if it.tag in ("item", f"{RSS1}item"):
            ns = "" if it.tag == "item" else RSS1
            title = it.findtext(f"{ns}title")
            link = it.findtext(f"{ns}link")
            summary = it.findtext(f"{ns}description")
            content = it.findtext("{http://purl.org/rss/1.0/modules/content/}encoded")
            date = it.findtext("pubDate") or it.findtext(f"{DC}date")
        else:
            title = it.findtext(f"{ATOM}title")
            link_el = it.find(f"{ATOM}link[@rel='alternate']")
            if link_el is None:
                link_el = it.find(f"{ATOM}link")
            link = link_el.get("href") if link_el is not None else None
            summary = it.findtext(f"{ATOM}summary")
            content = it.findtext(f"{ATOM}content")
            date = it.findtext(f"{ATOM}updated") or it.findtext(f"{ATOM}published")
        url = safe_url((link or "").strip(), domains)
        title = clean_text(title, 220)
        if not url or not title:
            continue
        image = _image_of(it, [summary, content])
        out.append({"title": title, "url": url, "summary": clean_text(summary or content, 280),
                    "published_at": _date(date), "source": name, "source_id": fid, "region": region,
                    "image": register_image(image, img_domains) if image else None})
    return out


async def _fetch(client, feed):
    fid = feed[0]
    cached = _cache.get(fid)
    if cached and time.time() - cached[0] < CACHE_SECONDS:
        return cached[1]
    async with client.stream("GET", feed[2]) as resp:
        if resp.status_code != 200:
            raise ValueError(f"HTTP {resp.status_code}")
        chunks, size = [], 0
        async for chunk in resp.aiter_bytes():
            size += len(chunk)
            if size > MAX_BYTES:
                raise ValueError("feed grande demais")
            chunks.append(chunk)
    items = parse_feed(b"".join(chunks), feed)
    _cache[fid] = (time.time(), items)
    return items


async def get_news(profile: str):
    feeds = FEEDS[profile]
    async with httpx.AsyncClient(timeout=TIMEOUT, headers={"User-Agent": USER_AGENT},
                                 follow_redirects=True, max_redirects=3, verify=True) as client:
        results = await asyncio.gather(*(_fetch(client, f) for f in feeds), return_exceptions=True)
    items, errors = [], {}
    for feed, res in zip(feeds, results):
        if isinstance(res, Exception):
            errors[feed[1]] = type(res).__name__ if not isinstance(res, ValueError) else str(res)
        else:
            items += res
    items.sort(key=lambda x: x["published_at"] or "", reverse=True)
    return {"items": items, "errors": errors,
            "sources": [{"id": f[0], "name": f[1], "region": f[4]} for f in feeds]}
