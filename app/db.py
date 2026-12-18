"""Banco de dados local (SQLite), guardado em jobs-warns/data/.

Segurança: todas as consultas usam parâmetros (?), nunca texto concatenado
com dados do usuário, o que impede injeção de SQL. O arquivo é criado com
permissão só para o seu usuário do Mac (600).
"""
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from .countries import places_in
from .visa import visa_status

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DB_PATH = DATA_DIR / "jobs.db"
SCHEMA_VERSION = 6

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY,
    source TEXT NOT NULL,
    origin TEXT NOT NULL DEFAULT 'site',
    title TEXT NOT NULL,
    company TEXT,
    location TEXT,
    modality TEXT NOT NULL,
    contract TEXT NOT NULL DEFAULT 'nao_informado',
    country TEXT NOT NULL,
    url TEXT NOT NULL,
    excerpt TEXT,
    description TEXT,
    salary TEXT,
    published_at TEXT,
    first_seen_at TEXT NOT NULL
);
-- Liga cada vaga a um perfil de busca e a uma região (BR ou EU).
-- "nova" e "já apliquei" ficam aqui, separados por perfil.
CREATE TABLE IF NOT EXISTS matches (
    profile TEXT NOT NULL,
    country TEXT NOT NULL,
    job_id TEXT NOT NULL,
    subarea TEXT NOT NULL,
    is_new INTEGER NOT NULL DEFAULT 1,
    applied_at TEXT,
    hidden INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (profile, country, job_id)
);
-- um alerta semanal por perfil + país
CREATE TABLE IF NOT EXISTS alerts (
    profile TEXT NOT NULL,
    country TEXT NOT NULL,
    weekly INTEGER NOT NULL DEFAULT 0,
    weekday INTEGER NOT NULL DEFAULT 0,
    hour INTEGER NOT NULL DEFAULT 9,
    last_run_at TEXT,
    last_result TEXT,
    created_at TEXT NOT NULL,
    PRIMARY KEY (profile, country)
);
-- "Meu currículo": um registro por perfil, em JSON já validado (app/cv.py)
CREATE TABLE IF NOT EXISTS cv (
    profile TEXT PRIMARY KEY,
    data TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
"""


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def init(path: Path = DB_PATH):
    path.parent.mkdir(mode=0o700, exist_ok=True)
    os.chmod(path.parent, 0o700)       # aperta também uma pasta que já existia
    conn = sqlite3.connect(path)
    version = conn.execute("PRAGMA user_version").fetchone()[0]
    has_jobs = conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'jobs'").fetchone()
    if has_jobs and version == 4:
        # v4 -> v5: só adiciona a coluna "origin" (empresa ou site). Mantém vagas e "já apliquei".
        conn.execute("ALTER TABLE jobs ADD COLUMN origin TEXT NOT NULL DEFAULT 'site'")
        version = 5
    if has_jobs and version == 5:
        # v5 -> v6: Tecnologia passa de Irlanda para Europa (17/12/2026). Backup antes, permissão 600.
        conn.commit()
        backup = path.with_name(f"{path.stem}.backup-v5.db")
        if not backup.exists():
            dest = sqlite3.connect(backup)
            conn.backup(dest)
            dest.close()
            os.chmod(backup, 0o600)
        for table in ("matches", "alerts"):
            conn.execute(f"UPDATE OR IGNORE {table} SET country = 'EU' WHERE profile = 'tech' AND country = 'IE'")
            conn.execute(f"DELETE FROM {table} WHERE profile = 'tech' AND country = 'IE'")  # só sobra se já havia EU
    elif has_jobs and version < 4:
        # protótipos antigos (23/11/2026) tinham outro formato e só dados de teste
        conn.executescript("DROP TABLE IF EXISTS searches; DROP TABLE IF EXISTS matches; "
                           "DROP TABLE IF EXISTS jobs; DROP TABLE IF EXISTS alerts;")
    conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()
    os.chmod(path, 0o600)              # a cada início, não só quando o banco é novo


@contextmanager
def connect(path: Path = DB_PATH):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def save_jobs(conn, jobs: list[dict], profile: str, country: str) -> int:
    """Guarda vagas. Devolve quantas são novas PARA ESTE PERFIL (nunca vistas antes)."""
    new_count = 0
    for j in jobs:
        conn.execute(
            """INSERT INTO jobs (id, source, origin, title, company, location, modality, contract,
               country, url, excerpt, description, salary, published_at, first_seen_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
               ON CONFLICT(id) DO UPDATE SET
                 description = CASE WHEN excluded.description != '' THEN excluded.description
                                    ELSE jobs.description END,
                 modality = CASE WHEN excluded.modality != 'nao_informado' THEN excluded.modality
                                 ELSE jobs.modality END,
                 location = CASE WHEN excluded.location != '' THEN excluded.location ELSE jobs.location END""",
            (j["id"], j["source"], j.get("origin", "site"), j["title"], j["company"], j["location"], j["modality"], j["contract"],
             j["country"], j["url"], j["excerpt"], j.get("description", ""), j["salary"],
             j["published_at"], now_iso()),
        )
        cur = conn.execute(
            "INSERT OR IGNORE INTO matches (profile, country, job_id, subarea) VALUES (?,?,?,?)",
            (profile, country, j["id"], j["subarea"]))
        new_count += cur.rowcount
    return new_count


def list_jobs(conn, profile, country, limit=5000):  # Europa passa de 1000 vagas
    """Lista sem a descrição completa (ela é carregada só ao abrir a vaga)."""
    rows = conn.execute(
        """SELECT j.id, j.source, j.origin, j.title, j.company, j.location, j.modality, j.contract, m.country AS country,
                  j.url, j.excerpt, j.salary, j.published_at, j.first_seen_at, j.description,
                  m.subarea, m.is_new, m.applied_at, m.hidden
           FROM jobs j JOIN matches m ON m.job_id = j.id AND m.profile = ? AND m.country = ?
           ORDER BY COALESCE(NULLIF(j.published_at, ''), j.first_seen_at) DESC LIMIT ?""",
        (profile, country, limit),
    )
    out = []
    for r in rows:
        j = dict(r)
        text = j.pop("description") or j.get("excerpt") or ""   # a descrição não vai na lista
        j["places"] = places_in(j.get("location") or "", country)
        j["visa"] = visa_status(f"{j['title']}\n{text}")
        out.append(j)
    return out


def get_job(conn, profile, job_id):
    r = conn.execute(
        """SELECT j.*, m.subarea, m.is_new, m.applied_at, m.hidden FROM jobs j
           JOIN matches m ON m.job_id = j.id AND m.profile = ? WHERE j.id = ?""",
        (profile, job_id)).fetchone()
    return dict(r) if r else None


def missing_descriptions(conn, profile, country, source="smartrecruiters"):
    rows = conn.execute(
        """SELECT j.id FROM jobs j JOIN matches m ON m.job_id = j.id AND m.profile = ? AND m.country = ?
           WHERE j.source = ? AND (j.description IS NULL OR j.description = '') AND m.hidden = 0
           ORDER BY j.first_seen_at DESC""", (profile, country, source))
    return [r["id"] for r in rows]


def jobs_for_metrics(conn, profile, country=None):
    sql = """SELECT j.id, j.title, j.company, j.description, j.modality, j.contract, j.origin, m.subarea, m.country,
                    m.applied_at
             FROM jobs j JOIN matches m ON m.job_id = j.id AND m.profile = ? WHERE m.hidden = 0"""
    params = [profile]
    if country:
        sql += " AND m.country = ?"
        params.append(country)
    return [dict(r) for r in conn.execute(sql, params)]


def set_description(conn, job_id, text):
    conn.execute("UPDATE jobs SET description = ? WHERE id = ?", (text, job_id))


def mark_seen(conn, profile, country, job_id=None):
    if job_id:
        conn.execute("UPDATE matches SET is_new = 0 WHERE profile = ? AND country = ? AND job_id = ?",
                     (profile, country, job_id))
    else:
        conn.execute("UPDATE matches SET is_new = 0 WHERE profile = ? AND country = ?", (profile, country))


def set_status(conn, profile, country, job_id, applied=None, hidden=None):
    if applied is not None:
        conn.execute(
            "UPDATE matches SET applied_at = ?, is_new = 0 WHERE profile = ? AND country = ? AND job_id = ?",
            (now_iso() if applied else None, profile, country, job_id))
    if hidden is not None:
        conn.execute(
            "UPDATE matches SET hidden = ?, is_new = 0 WHERE profile = ? AND country = ? AND job_id = ?",
            (int(hidden), profile, country, job_id))


def new_counts(conn) -> dict:
    rows = conn.execute(
        "SELECT profile, country, COUNT(*) AS n FROM matches WHERE is_new = 1 AND hidden = 0 GROUP BY 1, 2")
    return {f"{r['profile']}|{r['country']}": r["n"] for r in rows}


def reclassify(conn, classify) -> dict:
    """Reaplica a regra de área nas vagas já guardadas (quando a regra melhora).
    Vagas que deixaram de ter relação saem do perfil, EXCETO as marcadas como 'já apliquei'."""
    changed = removed = 0
    rows = conn.execute("""SELECT m.profile, m.country, m.job_id, m.subarea, m.applied_at, j.title
                           FROM matches m JOIN jobs j ON j.id = m.job_id""").fetchall()
    for r in rows:
        sub = classify(r["title"], r["profile"])
        if sub is None and r["applied_at"] is None:
            conn.execute("DELETE FROM matches WHERE profile = ? AND country = ? AND job_id = ?",
                         (r["profile"], r["country"], r["job_id"]))
            removed += 1
        elif sub and sub != r["subarea"]:
            conn.execute("UPDATE matches SET subarea = ? WHERE profile = ? AND country = ? AND job_id = ?",
                         (sub, r["profile"], r["country"], r["job_id"]))
            changed += 1
    return {"changed": changed, "removed": removed}


def open_counts(conn) -> dict:
    rows = conn.execute(
        "SELECT profile, country, COUNT(*) AS n FROM matches WHERE applied_at IS NULL AND hidden = 0 GROUP BY 1, 2")
    return {f"{r['profile']}|{r['country']}": r["n"] for r in rows}


# ---------- alertas ----------

def _alert_row(r):
    d = dict(r)
    d["weekly"] = bool(d["weekly"])
    return d


def get_alert(conn, profile, country) -> dict:
    r = conn.execute("SELECT * FROM alerts WHERE profile = ? AND country = ?", (profile, country)).fetchone()
    if r:
        return _alert_row(r)
    return {"profile": profile, "country": country, "weekly": False, "weekday": 0, "hour": 9,
            "last_run_at": None, "last_result": None, "created_at": now_iso()}


def list_alerts(conn):
    return [_alert_row(r) for r in conn.execute("SELECT * FROM alerts")]


def set_alert(conn, profile, country, weekly, weekday, hour):
    conn.execute(
        """INSERT INTO alerts (profile, country, weekly, weekday, hour, created_at)
           VALUES (?,?,?,?,?,?)
           ON CONFLICT(profile, country) DO UPDATE SET
             weekly = excluded.weekly, weekday = excluded.weekday, hour = excluded.hour""",
        (profile, country, int(weekly), weekday, hour, now_iso()),
    )


def record_run(conn, profile, country, result_text):
    conn.execute(
        """INSERT INTO alerts (profile, country, created_at, last_run_at, last_result)
           VALUES (?,?,?,?,?)
           ON CONFLICT(profile, country) DO UPDATE SET
             last_run_at = excluded.last_run_at, last_result = excluded.last_result""",
        (profile, country, now_iso(), now_iso(), result_text),
    )
