"""Proteções do app.

1. Host permitido: só aceita requisições endereçadas a localhost / IP do Mac
   na rede de casa. Isso bloqueia o ataque "DNS rebinding", em que um site
   malicioso tenta falar com apps locais pelo seu navegador.
2. Origem: pedidos que mudam dados (POST/PATCH/DELETE) precisam vir da
   própria página do app. Bloqueia CSRF (outro site agindo em seu nome).
3. Senha (modo rede/iPhone): gerada aleatoriamente, guardada só como hash
   scrypt, com limite de tentativas. Sessão em cookie HttpOnly + SameSite.
4. Cabeçalhos: CSP rígida (sem scripts externos, sem imagens externas),
   anti-iframe, sem envio de "referrer" para os sites das vagas.
"""
import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from pathlib import Path

from .db import DATA_DIR

CONFIG_PATH = DATA_DIR / "config.json"
SESSION_COOKIE = "jw_session"
SESSION_SECONDS = 12 * 3600  # modo rede usa HTTP: sessão curta limita um cookie capturado
MAX_FAILS = 5
LOCK_SECONDS = 300

SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
        "connect-src 'self'; manifest-src 'self'; base-uri 'none'; form-action 'self'; "
        "frame-ancestors 'none'"
    ),
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=()",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cache-Control": "no-store",
}


# ---------- senha ----------

def _hash(password: str, salt: bytes) -> str:
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32).hex()


def _load_config() -> dict:
    if CONFIG_PATH.exists():
        return json.loads(CONFIG_PATH.read_text())
    return {}


def _save_config(cfg: dict):
    DATA_DIR.mkdir(mode=0o700, exist_ok=True)
    tmp = CONFIG_PATH.with_suffix(".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(cfg, f)
    os.replace(tmp, CONFIG_PATH)


def has_password() -> bool:
    return "password_hash" in _load_config()


def set_new_password() -> str:
    """Gera uma senha aleatória forte, guarda só o hash e devolve a senha."""
    password = "-".join(secrets.token_hex(3) for _ in range(4))  # ex.: a1b2c3-d4e5f6-...
    salt = secrets.token_bytes(16)
    cfg = _load_config()
    cfg["password_hash"] = _hash(password, salt)
    cfg["password_salt"] = salt.hex()
    _save_config(cfg)
    return password


def check_password(password: str) -> bool:
    cfg = _load_config()
    if "password_hash" not in cfg or not isinstance(password, str) or len(password) > 200:
        return False
    candidate = _hash(password, bytes.fromhex(cfg["password_salt"]))
    return hmac.compare_digest(candidate, cfg["password_hash"])


# ---------- sessões e limite de tentativas ----------

_sessions: dict[str, float] = {}
_fails: dict[str, tuple[int, float]] = {}
_fails_lock = threading.Lock()


def new_session() -> str:
    token = secrets.token_urlsafe(32)
    _sessions[token] = time.time() + SESSION_SECONDS
    return token


def valid_session(token) -> bool:
    if not token:
        return False
    exp = _sessions.get(token)
    if not exp or exp < time.time():
        _sessions.pop(token, None)
        return False
    return True


def end_session(token):
    _sessions.pop(token, None)


def try_attempt(ip: str) -> bool:
    """Reserva uma tentativa de login antes de conferir a senha (atômico).

    Assim, pedidos em paralelo não passam do limite de MAX_FAILS por LOCK_SECONDS.
    Um login certo zera o contador (clear_fails)."""
    with _fails_lock:
        now = time.time()
        count, since = _fails.get(ip, (0, now))
        if now - since >= LOCK_SECONDS:
            count, since = 0, now
        if count >= MAX_FAILS:
            return False
        _fails[ip] = (count + 1, since)
        return True


def clear_fails(ip: str):
    _fails.pop(ip, None)


# ---------- host / origem ----------

def host_allowed(host_header: str | None, allowed_hosts: set[str]) -> bool:
    if not host_header:
        return False
    host = host_header.rsplit(":", 1)[0] if not host_header.startswith("[") else host_header
    return host.lower() in allowed_hosts


def origin_allowed(origin: str | None, host_header: str | None) -> bool:
    """Para pedidos que alteram dados: Origin tem que ser exatamente a própria página."""
    if not origin or not host_header:
        return False
    return hmac.compare_digest(origin, f"http://{host_header}")
