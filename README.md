# OPP-Track

OPP-Track is being evolved into a public technology-events and opportunities discovery platform inspired by the browsing experience of Techsnap Events. The target product combines a structured opportunity catalogue, accurate multi-dimensional classification, source-linked listings, location/date/topic filters and a compact JSON-backed API. The existing React/Vite app and scraper adapters are being retained where they are sound.

**Last committed published catalog: 2,887 opportunities from 70 sources** (497 hackathons, 937 competitions, 656 internships, 797 certifications; 1,685 rolling + 1,202 with dated deadlines). Its manifest timestamp is 2026-10-23; newer scrape results remain unpublished until the regression gate passes.

## Active architecture (verified repository configuration)

- **Deployed frontend:** the standalone React 18 + TypeScript + Vite application in `app/`. Vercel builds it with `npm run build:app` and publishes `app/dist`.
- **Legacy frontend trees:** root `src/` is frozen and is not the Vercel application; `frontend/` is a separate legacy/personal-tracker implementation and is not selected by `vercel.json`. Do not develop features in either tree unless a migration is explicitly planned.
- **Catalog source of truth:** `data/scraped_opportunities.json` is the canonical JSON dataset. The publisher creates a manifest and immutable, hash-named public snapshot under `public/data/`.
- **API:** Vercel serverless functions in `api/` read the canonical dataset and expose catalogue, health, stats, source and export endpoints.
- **Personal edits:** `POST /api/edits` stores an allow-listed edit overlay in Vercel Blob. It is separate from the scraper-owned canonical dataset.
- **Ingestion:** Python 3.13 scraper adapters → normalization/deduplication → merge with last-known records → stale filtering → quality scoring → validation → regression gate → guarded publication.
- **Database:** `db/migrations/0001_initial.sql` is a prepared schema only. The active application does not currently use Neon/PostgreSQL. Database integration is deferred; do not provision or cut over a database as part of the current JSON-backed release.
- **Storage discipline:** do not commit raw HTML, screenshots, browser traces or repeated full JSON snapshots. Keep the JSON publisher as the only writer of canonical/published data.

## Current deployed features

- **Public catalogue** — browse the last published snapshot of 2,887 opportunities from 70 source adapters. The snapshot is dated 2026-10-23 and is currently stale.
- **Search and filters** — title search, opportunity type, source, tags, participation mode, region, cost and deadline filters.
- **Sorting** — deadline, prize (within a currency), date added, title, source, location proximity and Bharat-first ordering.
- **Location helpers** — online/remote and physical listings are distinguished; browser geolocation is requested only when nearest-location sorting is selected.
- **Read API** — catalogue, health, manifest, statistics, source health, individual records and exports.
- **Edit overlay infrastructure** — existing Blob-backed edits remain readable, but all shared writes are disabled until server-side authentication is implemented.

The deployed app does **not** currently provide bookmarks, personal application tracking, browser reminders, a deadline calendar or a full admin dashboard. These are future product work, not completed features.

## Product and engineering plan

- [Techsnap Events implementation plan](docs/TECHSNAP_EVENTS_IMPLEMENTATION_PLAN.md)
- [Local development setup](docs/LOCAL_DEVELOPMENT_SETUP.md)
- [Deferred Neon migration notes](docs/VERCEL_NEON_DEPLOYMENT.md)
- [Database migration 0001](db/migrations/0001_initial.sql)

**Database status:** PostgreSQL integration is deferred. The JSON dataset and guarded publisher remain the active data path. The committed snapshot manifest is dated 2026-10-23 and must be treated as stale until a new candidate passes all validation, regression and integrity checks.

## Quick Start

```bash
npm ci
npm run dev:app    # deployed app at http://localhost:5173
```

```bash
npm run build:app
npm run preview:app
```

Node.js is pinned to **26.15.1 LTS** (`.nvmrc`; `engines` enforces ≥26 <27).

**If Vite fails with `You installed esbuild for another platform than the one you're currently using`:** the native esbuild binary is missing from `node_modules` (a partial/interrupted install). Fix with `npm install` at the repo root, or remove `node_modules/@esbuild/win32-x64` and install again.

## Data Pipeline

The catalog lives in `data/scraped_opportunities.json` (canonical, committed). The scheduled engine runs in an isolated CI checkout and only commits a candidate after the quality gates pass. Never hand-edit the canonical or generated publication files:

```bash
python scripts/scrapers/run_all.py --multi --quick --output data/_scratch.json  # safe scratch candidate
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

**Freshness:** the full scraper workflow is scheduled every 8 hours and still targets the JSON publication path. The latest scheduled run scraped successfully but its regression gate blocked publication: the scraper returned zero records for NPTEL, SWAYAM and Turing, and the gate also exposed a stale four-category enum while the active validator accepts seven categories. The existing published snapshot must remain untouched until these source failures and the gate are corrected. Do not describe the catalogue as freshly updated until a guarded publish succeeds.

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

The catalog endpoints are GET-only. `POST /api/edits` is a separate, allow-listed Blob-backed edit path and must be secured server-side before it is treated as an admin feature. See `docs/API.md` for parameters, cache policies, and error shapes.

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
