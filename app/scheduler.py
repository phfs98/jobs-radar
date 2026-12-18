"""Alertas semanais.

A cada minuto o app confere se algum alerta (perfil + país) passou do horário
programado (dia da semana + hora, no fuso do seu Mac). Se o Mac estava
desligado no horário, a busca roda assim que o app voltar a abrir.
"""
import asyncio
import logging
from datetime import datetime, timedelta

from . import db
from .countries import COUNTRIES
from .notify import notify
from .profiles import PROFILES
from .companies import enrich_descriptions, search_companies
from .sources import search_profile

log = logging.getLogger("jobs-warns")
_running: set[tuple] = set()


def last_slot(now: datetime, weekday: int, hour: int) -> datetime:
    """Último horário programado (<= now). weekday: 0 = segunda ... 6 = domingo."""
    days_back = (now.weekday() - weekday) % 7
    slot = (now - timedelta(days=days_back)).replace(hour=hour, minute=0, second=0, microsecond=0)
    if slot > now:
        slot -= timedelta(days=7)
    return slot


def _local(iso: str) -> datetime:
    return datetime.fromisoformat(iso).astimezone().replace(tzinfo=None)


def is_due(alert: dict, now: datetime) -> bool:
    if not alert["weekly"]:
        return False
    slot = last_slot(now, alert["weekday"], alert["hour"])
    reference = alert.get("last_run_at") or alert["created_at"]
    return _local(reference) < slot


async def run_search(profile: str, country: str) -> dict:
    """Busca nos sites de vagas E nas empresas, em paralelo, e guarda tudo."""
    key = (profile, country)
    if key in _running:  # evita duas buscas iguais ao mesmo tempo
        return {"total": 0, "new": 0, "errors": {"App": "essa busca já está rodando"}, "discarded": 0,
                "companies": {"total": 0, "new": 0}, "sites": {"total": 0, "new": 0}}
    _running.add(key)
    try:
        (site_jobs, site_err, site_disc), (comp_jobs, comp_err, comp_disc) = await asyncio.gather(
            search_profile(profile, country), search_companies(profile, country))
        with db.connect() as conn:
            new_sites = db.save_jobs(conn, site_jobs, profile, country)
            new_comp = db.save_jobs(conn, comp_jobs, profile, country)
            errors = {**site_err, **comp_err}
            summary = (f"{len(comp_jobs)} vagas de empresas ({new_comp} novas), "
                       f"{len(site_jobs)} de sites ({new_sites} novas)")
            if errors:
                summary += " · falhas: " + ", ".join(f"{k} ({v})" for k, v in errors.items())
            db.record_run(conn, profile, country, summary)
            missing = db.missing_descriptions(conn, profile, country)
        # completa descrições que faltam (usadas no painel e nas métricas), aos poucos
        if missing:
            texts = await enrich_descriptions(missing)
            with db.connect() as conn:
                for job_id, text in texts.items():
                    db.set_description(conn, job_id, text)
        return {"total": len(site_jobs) + len(comp_jobs), "new": new_sites + new_comp, "errors": errors,
                "discarded": site_disc + comp_disc,
                "companies": {"total": len(comp_jobs), "new": new_comp},
                "sites": {"total": len(site_jobs), "new": new_sites}}
    finally:
        _running.discard(key)


async def loop():
    while True:
        try:
            now = datetime.now()
            with db.connect() as conn:
                due = [a for a in db.list_alerts(conn) if is_due(a, now)]
            for a in due:
                r = await run_search(a["profile"], a["country"])
                if r["new"]:
                    p = PROFILES[a["profile"]]["name"]
                    c = COUNTRIES[a["country"]]["name"]
                    notify("Novas vagas", f"{r['new']} novas vagas de {p} ({c})")
        except Exception:  # o loop nunca pode morrer por um erro pontual
            log.exception("erro no agendador")
        await asyncio.sleep(60)
