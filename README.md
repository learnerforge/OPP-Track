# OPP-Track

OPP-Track is being evolved into a public technology-events and opportunities discovery platform inspired by the browsing experience of Techsnap Events. The target product combines a structured event catalogue, accurate multi-dimensional classification, source-linked listings, city/date/topic filters and a compact database-backed API. The existing React/Vite app and scraper adapters are being retained where they are sound.

**Last committed published catalog: 2,887 opportunities from 70 sources** (497 hackathons, 937 competitions, 656 internships, 797 certifications; 1,685 rolling + 1,202 with dated deadlines). Its manifest timestamp is 2026-10-23; newer scrape results remain unpublished until the regression gate passes.

## Target architecture

- **Frontend:** React 18, TypeScript, Vite 6 and Tailwind CSS v4.
- **Runtime:** Vercel static deployment plus serverless API functions.
- **Database:** Neon PostgreSQL through the Vercel Marketplace integration (schema prepared; production connection and cutover are still pending).
- **Ingestion:** Existing Python 3.13 scraper adapters → normalized candidate records → validation → transactional database promotion.
- **Search:** PostgreSQL full-text search and indexed filters; no Elasticsearch or Redis in the first release.
- **Storage discipline:** no raw HTML, screenshots, browser traces or repeated full JSON snapshots in Git.

## Features

- **Automatic catalog** — 2,887 published opportunities from 70 source adapters (Devpost, Devfolio, Unstop, HackerEarth, Internshala, and more), refreshed by the engine
- **Personal tracking layered on top** — status (Not Started → Applied → In Progress → Rejected/Completed), notes, manual add/edit/delete
- **Deadline dashboard** — urgency color-coding (🔴 ≤2d, 🟡 3–7d, 🟢 8+d, ⚪ rolling/completed), countdowns, weekly review of closing-soon items
- **Filters & search** — type, status, source, tag, title text; evergreen ("rolling") items handled as first-class
- **Reminders** — browser notifications for upcoming deadlines
- **Stats panel** — counts by status, type, and monthly progress
- **Export** — JSON/CSV download; the API also serves iCalendar (ICS)
- **Complete data, always** — every copy of the catalog is the full set; never truncated or sampled

## Product and engineering plan

- [Techsnap Events implementation plan](docs/TECHSNAP_EVENTS_IMPLEMENTATION_PLAN.md)
- [Local development setup](docs/LOCAL_DEVELOPMENT_SETUP.md)
- [Neon + Vercel deployment guide](docs/VERCEL_NEON_DEPLOYMENT.md)
- [Database migration 0001](db/migrations/0001_initial.sql)

**Migration status:** the initial relational schema is committed, but the live Neon database has not yet been provisioned/connected and the public API has not yet cut over. Until that happens, the legacy JSON catalogue remains the fallback source. The committed snapshot manifest is dated 2026-10-23 and must be treated as stale until a single approved ingestion run is completed.

## Quick Start

```bash
npm install
npm run dev        # http://localhost:5173
```

```bash
npm run build      # production build → dist/
npm run preview    # serve the build locally
```

Node.js is pinned to **26.15.1 LTS** (`.nvmrc`; `engines` enforces ≥26 <27).

**If Vite fails with `You installed esbuild for another platform than the one you're currently using`:** the native esbuild binary is missing from `node_modules` (a partial/interrupted install). Fix with `npm install` at the repo root, or remove `node_modules/@esbuild/win32-x64` and install again.

## Data Pipeline

The catalog lives in `data/scraped_opportunities.json` (canonical, committed). A scheduled engine refreshes it and the app redeploys — you never edit it by hand:

```bash
npm run scrape              # legacy scraper command; do not run before DB importer/candidate workflow is ready
npm run scrape:quick        # fast subset
npm run validate            # schema/contract validation (exit 1 on errors)
npm run validate:links      # additionally HTTP-checks every link (network)
npm run publish:data        # guarded publish: validate → sanity gate →
                            #   manifest+sha256 → public/data copy →
                            #   seed regeneration → backup rotation → report
npm run verify:all          # typecheck + tests + validate (CI gate)
python scripts/check_freeze.py   # src/ freeze enforcement (see below)
```

**Python version:** the scrapers require **Python 3.13** (`requirements.txt`). On a machine where bare `python` is older, Windows Application Control can block `scrapling`'s compiled `msgspec` dependency and the pipeline will stop with an explicit interpreter message. Run it with the 3.13 launcher instead:

```bash
py -3.13 scripts/scrapers/run_all.py            # Windows
python3.13 scripts/scrapers/run_all.py          # macOS / Linux
```

**Freshness:** the existing scheduled scraper workflow belongs to the legacy JSON publication path. It must be disabled or redirected to database staging before the relational database becomes the source of truth. Do not let scheduled jobs write to the production catalogue during migration.

**Integrity:** every publish records `sha256`, counts, and provenance in `data/manifest.json`, copies the byte-identical dataset to `public/data/opportunities.<sha8>.json` (immutable), and rotates backups into `data/backups/` (7 daily + 8 weekly). The sanity gate refuses to publish a dataset that collapsed >20% or lost >50% of any source.

## Read-Only API

Deployed as Vercel functions under `/api` (GET only, no writes):

| Route | Serves |
|---|---|
| `/api/health` | dataset freshness: item count, sha256, age |
| `/api/manifest` | current manifest (counts, provenance) |
| `/api/opportunities` | filtered + paginated catalog (`q`, `type`, `source`, `tag`, `status=rolling`, `deadline_within`, `sort`, `page`, `page_size`) |
| `/api/opportunities/:id` | single record |
| `/api/stats` | type/source histograms, closing-soon count |
| `/api/sources` | source registry + scraper health |
| `/api/report/latest` | latest publish report |
| `/api/og` | dynamic Open-Graph image |
| `/api/export` | full export as `csv` / `ics` / `json` |

See `docs/API.md` for parameters, cache policies, and error shapes.

## Project Structure

```
OPP-Track/
├── api/                        # Vercel serverless functions (read-only)
│   ├── _lib/                   #   shared loadDataset / respond / validate / types
│   └── *.ts                    #   health, manifest, opportunities, stats, sources,
│                               #   report/latest, og, export
├── data/
│   ├── scraped_opportunities.json  # CANONICAL dataset (2,887 items, 70 sources)
│   ├── manifest.json               # sha256 + counts + provenance (publish-written)
│   ├── scraper_health.json         # per-source health map
│   ├── reports/                    # one publish report per run
│   └── backups/                    # rotation: 7 daily + 8 weekly (gitignored)
├── public/data/                # legacy published immutable copies + manifest
├── db/migrations/              # normalized PostgreSQL schema migrations
├── .github/workflows/          # verify.yml, scrape-full.yml (0 */8 * * *), scrape-quick.yml
├── scripts/
│   ├── scrapers/               # 8 source scrapers + orchestrator (run_all.py)
│   ├── publish_dataset.py      # the guarded publish command
│   ├── sanity_gate.py          # regression gate (±20% total, ±50% per source)
│   ├── rotate_backups.py       # backup rotation
│   ├── regenerate_seeds.py     # sole writer of src/lib/storage.ts
│   ├── check_freeze.py         # src/ freeze enforcement
│   └── validate-data.mjs       # dataset contract validator
├── src/                        # React app (FROZEN — see freeze policy)
│   ├── components/ (+ ui/)     #   app + shadcn/ui components
│   ├── hooks/ lib/ utils/      #   state, storage, helpers
│   ├── types/ constants/       #   data model + options
│   └── lib/storage.ts          #   GENERATED seed bundle — never edit by hand
├── tests/                      # migration.test.mjs (npm test) + sanity-gate tests
├── docs/                       # ARCHITECTURE, API, DATA_CONTRACT, ENGINE, …
└── fullstack.md                # master build/deploy plan
```

## Data Contract (summary)

- Legacy v1 categories: `Hackathon | Internship | Certification | Competition`; target catalogue categories: `Hackathon | Internship | Competition | Certification | Scholarship | Fellowship | Event`
- `deadline: ""` means **rolling/evergreen** — dates are never fabricated
- `link` is a valid `http(s)` URL or empty — never fabricated
- Every file has exactly **one writer** (see `docs/DATA_CONTRACT.md`)
- `src/lib/storage.ts` is generated from the canonical dataset by `scripts/regenerate_seeds.py` — the only code allowed to write into `src/`

**Freeze policy:** `src/` is frozen; the only exception is the generator-written `src/lib/storage.ts`. `scripts/check_freeze.py` enforces this in CI (`docs/FREEZE_ALLOWLIST.md` lists deliberate exceptions).

## Documentation

| Doc | Contents |
|---|---|
| `fullstack.md` | master build/deploy plan (milestones, backlog, decisions) |
| `docs/ARCHITECTURE.md` | system map: engine → data → SPA |
| `docs/DATA_CONTRACT.md` | file inventory, field contracts, one-writer table |
| `docs/API.md` | API routes, parameters, cache policies |
| `docs/ENGINE.md` | scheduled-refresh runbook (ops: runs, restore, alerts) |
| `docs/FREEZE_ALLOWLIST.md` | freeze policy + exceptions |
| `docs/TECHSNAP_EVENTS_IMPLEMENTATION_PLAN.md` | product requirements, taxonomy and delivery plan |
| `docs/LOCAL_DEVELOPMENT_SETUP.md` | supported workstation software and setup |
| `docs/VERCEL_NEON_DEPLOYMENT.md` | database provisioning and Vercel deployment runbook |
| `db/migrations/0001_initial.sql` | initial normalized catalogue schema |

## License

MIT
