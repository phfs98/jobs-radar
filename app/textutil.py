"""Limpeza de texto e validação de links vindos de fontes externas.

Segurança: nada que vem de fora é exibido como HTML. Tudo vira texto puro,
e links só são aceitos se forem https e do domínio esperado da fonte.
"""
import html
import re
from urllib.parse import urlparse

_TAG_RE = re.compile(r"<[^>]+>")
_SPACE_RE = re.compile(r"\s+")


def clean_text(value, max_len: int = 400) -> str:
    """Remove HTML, decodifica entidades e corta no tamanho máximo."""
    if not value:
        return ""
    text = str(value)
    text = _TAG_RE.sub(" ", text)
    text = html.unescape(text)
    text = _TAG_RE.sub(" ", text)  # entidades podem esconder tags (&lt;b&gt;)
    text = _SPACE_RE.sub(" ", text).strip()
    if len(text) > max_len:
        text = text[: max_len - 1].rstrip() + "…"
    return text


_BLOCK_RE = re.compile(r"(?i)<\s*(br|/p|/div|/h[1-6]|/li|/ul|/ol|/tr)\b[^>]*>")
_LI_RE = re.compile(r"(?i)<\s*li\b[^>]*>")
_DROP_RE = re.compile(r"(?is)<\s*(script|style)\b.*?<\s*/\s*\1\s*>")


def html_to_text(value, max_len: int = 20000) -> str:
    """Converte a descrição HTML da vaga em texto puro, mantendo parágrafos e tópicos.

    O resultado é exibido como TEXTO na interface (nunca como HTML).
    """
    if not value:
        return ""
    text = str(value)
    if "&lt;" in text and "<" not in text:  # Greenhouse manda o HTML "escapado"
        text = html.unescape(text)
    text = _DROP_RE.sub(" ", text)
    text = _LI_RE.sub("\n• ", text)
    text = _BLOCK_RE.sub("\n", text)
    text = _TAG_RE.sub(" ", text)
    text = html.unescape(text)
    text = _TAG_RE.sub(" ", text)
    lines = [re.sub(r"[ \t ]+", " ", ln).strip() for ln in text.split("\n")]
    text = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
    if len(text) > max_len:
        text = text[: max_len - 1].rstrip() + "…"
    return text


def safe_url(url, allowed_domains) -> str | None:
    """Devolve a URL se for https e pertencer a um dos domínios permitidos."""
    if not url or not isinstance(url, str):
        return None
    try:
        parsed = urlparse(url.strip())
    except ValueError:
        return None
    if parsed.scheme != "https" or not parsed.hostname:
        return None
    host = parsed.hostname.lower()
    for domain in allowed_domains:
        if host == domain or host.endswith("." + domain):
            return url.strip()
    return None


def matches_location(location_text: str, terms) -> bool:
    """True se algum termo aparece como palavra inteira no texto de localização."""
    if not location_text:
        return False
    text = location_text.lower()
    for term in terms:
        if re.search(r"(?<![a-z])" + re.escape(term) + r"(?![a-z])", text):
            return True
    return False
