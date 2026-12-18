# Jobs Radar

**A private, local-first job radar for tech roles in Brazil and Europe.** It collects openings from the career pages of large tech companies and from job boards with public APIs, then shows what each role asks for and turns that into a study plan.

> 🇧🇷 **Resumo em português:** radar de vagas de Tecnologia (Brasil e Europa) que roda só no seu computador. Junta vagas das páginas de carreira das grandes empresas e de sites com API pública. Mostra o país de cada vaga e se ela oferece visto, e o que cada cargo pede. Monta um plano de estudos a partir disso. Nenhum dado seu sai da sua máquina. A interface está em português.

![Python](https://img.shields.io/badge/python-3.10%2B-blue) ![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688) ![License: MIT](https://img.shields.io/badge/license-MIT-green)

---

## Why

Job hunting across countries means checking dozens of career pages and job boards. Each one has its own filters, and many are full of duplicates. Jobs Radar brings the main sources into one place and keeps your data on your own computer. It does **not** scrape sites that forbid it. For sites without an official API (LinkedIn, Indeed, Glassdoor and others), it builds pre-filled search links instead.

## Features

- **Company openings:** about 60 large tech employers in Brazil and Europe, read from their official ATS APIs (Greenhouse, Lever, Ashby, SmartRecruiters).
- **Remote job boards:** Remotive, Himalayas and Jobicy, used through their public APIs and within their rate limits.
- **Brazil + Europe:** 10 European countries: Germany, Netherlands, France, Spain, Luxembourg, Switzerland, Ireland, UK, Portugal and Sweden. Every job shows its country.
- **Visa filter:** finds openings that mention visa sponsorship or relocation help. Jobs that say nothing about visas are still shown.
- **Areas and roles:** jobs are classified into areas (development, data & AI, cloud/DevOps, QA, support, security, product/UX) and roles (e.g. backend, data engineer, SRE).
- **Metrics & study plan:** the most requested skills per area and role, from real postings, plus a 12-week study plan with free or official learning resources.
- **Search shortcuts:** pre-filled links to LinkedIn, Indeed, Glassdoor, Catho, Gupy, EURES and local boards in each country.
- **Tracking:** mark jobs as applied, and see new jobs since your last visit.
- **CV builder:** a Brazilian (PT) or European (EN) CV model, compared against the skills the jobs ask for.
- **Tech news:** a few trusted RSS feeds.
- **Weekly alerts:** an optional scheduled search, with desktop notifications on macOS.

## How it works

```
Browser (localhost) ──> FastAPI app ──> public APIs (ATS, job boards, RSS)
                           │
                           └──> SQLite in ./data (stays on your machine)
```

- **Backend:** Python, FastAPI, httpx (async), SQLite with versioned migrations.
- **Frontend:** plain HTML/CSS/JavaScript, with no framework and no build step.
- **Classification:** regular expressions for roles, countries, skills and visa wording. No AI service is called, and no job or personal data is sent to third parties.
- Every job keeps a link to the **original posting** and names the source it came from.

## Privacy & security

- Runs on `127.0.0.1` only by default.
- Your data (jobs, CV, alerts, settings) lives in `./data`, with restricted permissions (folder `700`, files `600`, re-applied on every start), and is **git-ignored**.
- Strict Content Security Policy and security headers. Requests with a foreign `Host` or `Origin`, and cross-site calls to the API, are rejected (protects against DNS rebinding and CSRF).
- External content is rendered as text only, never as HTML. Links are accepted only over `https` and only on the source's own domain.
- SQL queries are parametrized, XML is parsed with `defusedxml`, and outgoing requests use strict timeouts and size limits.
- Optional LAN mode (`--rede`) lets you open the app on your phone over home Wi-Fi. It is protected by a generated password (stored only as a scrypt hash), a login attempt limit and 12-hour sessions. It listens only on the Wi-Fi interface. LAN mode uses plain HTTP, so **use it only on your own home network**, never on public Wi-Fi.
- Dependencies are pinned and checked with `pip-audit`.

Found a security issue? Please open a private security advisory on GitHub rather than a public issue.

## Getting started

Requirements: Python 3.10+ (developed on 3.14), macOS or Linux.

```bash
git clone https://github.com/phfs98/jobs-radar.git
cd jobs-radar
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python job-warn.py
```

Then open <http://localhost:8765>. Stop it with `Ctrl+C`.

| Command | What it does |
|---|---|
| `python3 job-warn.py` | Runs on this computer only (`127.0.0.1:8765`) |
| `python3 job-warn.py --rede` | Also lets other devices on the same Wi-Fi in, with a password |
| `python3 job-warn.py --nova-senha` | Creates a new password for LAN mode |
| `python3 job-warn.py --porta 9000` | Uses another port |

If a `.venv` exists in the project folder, `job-warn.py` automatically restarts itself with that environment's Python.

## Tests and audit

```bash
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q      # unit, API and security tests
.venv/bin/pip-audit                # known vulnerabilities in dependencies
```

## Project structure

```
app/
  main.py        API routes, security middleware, validation
  sources.py     remote job boards (Remotive, Himalayas, Jobicy)
  companies.py   company career pages via ATS APIs
  countries.py   Brazil / Europe regions and country detection
  visa.py        visa sponsorship / relocation detection
  roles.py       role catalog per area
  skills.py      skill dictionary and metrics
  learning.py    study plan and learning resources
  shortcuts.py   search links for sites without an API
  news.py        RSS news and safe image proxy
  cv.py          CV storage and comparison with jobs
  db.py          SQLite schema and migrations
  security.py    LAN-mode password and sessions
  scheduler.py   weekly alerts
static/          frontend (HTML, CSS, JS)
tests/           pytest suite
job-warn.py      launcher
```

## Data sources and terms

Jobs Radar uses only public, documented endpoints, and it attributes every job to its source.

- **ATS APIs:** Greenhouse Job Board API, Lever Postings API, Ashby Job Board API, SmartRecruiters Posting API.
- **Job boards:** [Remotive](https://remotive.com), [Himalayas](https://himalayas.app), [Jobicy](https://jobicy.com). Each has its own usage limits, and the app caches results to respect them.
- **Not included on purpose:** LinkedIn, Indeed, Glassdoor, Catho and similar sites. Their terms do not allow automated collection, so the app only opens their search pages in your browser.

Job listings belong to their publishers. This project is for personal use and is not affiliated with any of the companies or sites mentioned.

## License

[MIT](LICENSE)
