# OPP-Track

OPP-Track is a student-first opportunity discovery catalogue for hackathons, competitions, events, internships, jobs, scholarships, fellowships, courses and certifications. It aims to collect opportunities from source platforms and organiser pages, classify them accurately, and present them with useful search and filters.

**Core engineering principle:** reliable data comes before interface polish. The delivery order is data pipeline → classification → publication → website → security/deployment.

## Current status

The project is under active reliability work. The current committed public snapshot is stale and must not be described as current live opportunity data.

- Canonical dataset: `data/scraped_opportunities.json`.
- Last committed published catalogue: 2,887 records; its manifest is dated 2026-10-23.
- The canonical dataset was audited at 3,869 records, but its manifest checksum does not match and the live regression gate rejects the current candidate.
- Latest verification run #879 passed root/app/API typechecks, both production builds, the complete Node regression suite (including API, export, frontend integrity and health checks), 76 Python tests, Python syntax compilation, and catalogue validation/audit. Published-data integrity and the Python sanity gate still fail on the known 3,869-versus-2,887 record mismatch; npm audit reports 9 vulnerabilities. See [engineering progress](docs/engineering/PROGRESS.md) for exact evidence.
- Admin writes are disabled until server-side authentication and authorization are implemented.
- PostgreSQL migration files are preparatory; the active runtime uses JSON snapshots.

## Active architecture

- **Frontend:** React/Vite application under `app/`.
- **API:** Vercel serverless functions under `api/`.
- **Scrapers:** Python adapters and orchestration under `scripts/scrapers/`.
- **Validation/publication:** scripts under `scripts/`.
- **Canonical data:** `data/`.
- **Published immutable artifacts:** `public/data/`.

Root `src/` and `frontend/` are legacy paths and are not the active deployed application. Do not add new product functionality there.

## Product classification

The nine primary opportunity types are Hackathon, Competition, Event, Internship, Job, Scholarship, Fellowship, Course and Certification. Topic tags are separate. Geography and participation mode are independent dimensions:
- Geography: global, India-national, India-state, India-city, country-specific, unknown.
- Participation: online, offline, hybrid, unknown.
- Online availability must be supported by organiser evidence; an Indian source domain does not prove an India-only restriction.
- Offline listings in the Bharat catalogue require a physical venue in India.
- Unknown is a valid classification state; do not invent location, mode, eligibility or deadlines.

The authoritative detailed requirements and phase gates are in [Master engineering plan](docs/engineering/MASTER_PLAN.md).

## Quick start

Requirements: Node version specified in `.nvmrc`; Python 3.13 for scraper development.

```bash
npm ci
npm run dev:app
npm run build:app
npm run audit:data
npm run preview:app
```

For local setup and safe scraper commands, see [Local development setup](docs/LOCAL_DEVELOPMENT_SETUP.md).

## Data safety

Never hand-edit generated canonical data, manifests, health reports or public snapshots to force validation. The owning pipeline must generate them. A failed scrape or publication gate must preserve the last known-good public snapshot. Source count changes must be investigated, not hidden by relaxing thresholds.

## Documentation

Start with [Documentation index](docs/INDEX.md). Key documents:
- [Master engineering plan](docs/engineering/MASTER_PLAN.md)
- [Current progress and CI evidence](docs/engineering/PROGRESS.md)
- [Requirements matrix](docs/engineering/REQUIREMENTS_MATRIX.md)
- [Repository map](docs/engineering/REPOSITORY_MAP.md)
- [Scraping system](docs/SCRAPING_SYSTEM.md)
- [Data contract](docs/DATA_CONTRACT.md)
- [API reference](docs/API.md)

## License

MIT
