# OPP-Track

A student opportunity discovery and tracking platform. OPP-Track ingests listings from configured sources, validates and publishes a checksummed JSON catalogue, and provides search, filters, deadline sorting, location-aware discovery, and opportunity tracking. The canonical ingestion taxonomy now supports hackathons, internships, competitions, certifications, scholarships, and fellowships; the existing published snapshot remains on its previous four-category schema until the next audited, integrity-verified publication.

**Last committed published catalog: 2,887 opportunities from 70 sources** (497 hackathons, 937 competitions, 656 internships, 797 certifications; 1,685 rolling + 1,202 with dated deadlines). Its manifest timestamp is 2026-10-23; newer scrape results remain unpublished until the regression gate passes.

## Tech Stack

- **React 18** + **TypeScript** (strict), bundled with **Vite 6**
- **Tailwind CSS v4** + **shadcn/ui** components
- **No database** — JSON files are the single source of truth; the app is a self-contained SPA on Vercel
- **Scheduled data engine** — GitHub Actions re-scrapes every 8 hours and publishes a fresh catalog
- **Read-only API** — Vercel serverless functions serve the full dataset as JSON/CSV/ICS

## Features

- **Automatic catalog** — 2,887 published opportunities from 70 source adapters (Devpost, Devfolio, Unstop, HackerEarth, Internshala, and more), refreshed by the engine
- **Personal tracking layered on top** — status (Not Started → Applied → In Progress → Rejected/Completed), notes, manual add/edit/delete
- **Deadline dashboard** — urgency color-coding (🔴 ≤2d, 🟡 3–7d, 🟢 8+d, ⚪ rolling/completed), countdowns, weekly review of closing-soon items
- **Filters & search** — type, status, source, tag, title text; evergreen ("rolling") items handled as first-class
- **Reminders** — browser notifications for upcoming deadlines
- **Stats panel** — counts by status, type, and monthly progress
- **Export** — JSON/CSV download; the API also serves iCalendar (ICS)
- **Complete data, always** — every copy of the catalog is the full set; never truncated or sampled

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

The last approved catalogue is `data/scraped_opportunities.json`. Scrapers write to an ignored candidate file under `data/candidates/` by default; they never write directly to the canonical published file. A candidate is promoted only after validation and the source-growth regression gate pass.

```bash
npm run scrape              # full candidate scrape (multi-source + enrichment)
npm run scrape:quick        # fast candidate scrape
node scripts/validate-data.mjs data/candidates/scraped_opportunities.json
python scripts/sanity_gate.py \
  --current data/candidates/scraped_opportunities.json \
  --previous data/manifest.json \
  --health data/candidates/scraper_health.json

# Only after both gates pass:
npm run promote:data -- --candidate data/candidates/scraped_opportunities.json --health data/candidates/scraper_health.json
npm run publish:data
npm run geocode:published
npm run verify:all
```

**Never copy a candidate into the canonical path when either gate fails.** Failed candidates remain workflow artifacts; the last approved catalogue remains available.

**Python version:** scrapers require Python 3.13 (`requirements.txt`). On Windows, use the 3.13 launcher if the system Python is older:

```bash
py -3.13 scripts/scrapers/run_all.py
python3.13 scripts/scrapers/run_all.py
```

**Scheduled refresh:** `.github/workflows/scrape-full.yml` runs every 8 hours (00:00/08:00/16:00 UTC). `scrape-quick.yml` is manual-only. Both workflows validate and gate candidates before promotion, publish a manifest and immutable snapshot, and upload candidate artifacts on failure.

**Integrity:** every publish records SHA-256, counts, and provenance in `data/manifest.json`; `verify:data-integrity` checks that the canonical dataset, both manifests, and the immutable public snapshot all match.

## API

Public catalogue routes are read-only. Authentication and private edit routes are separate server-side endpoints:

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
| `/api/export` | full public catalogue export as `csv` / `ics` / `json` |
| `/api/auth/login` | server-side credential verification; issues an HttpOnly session cookie |
| `/api/auth/session` | validates the current session |
| `/api/auth/logout` | clears the session cookie |
| `/api/edits` | authenticated read/write access to the private edit overlay |

See `docs/API.md` for parameters, cache policies, and error shapes.

## Project Structure

```
OPP-Track/
├── api/                        # Vercel serverless functions
│   ├── _lib/                   #   shared dataset, validation, session, and edit helpers
│   ├── auth/                   #   server-side login, session, and logout
│   └── *.ts                    #   public catalogue reads + authenticated edit writes
├── data/
│   ├── scraped_opportunities.json  # CANONICAL dataset (2,887 items, 70 sources)
│   ├── manifest.json               # sha256 + counts + provenance (publish-written)
│   ├── scraper_health.json         # per-source health map
│   ├── reports/                    # one publish report per run
│   └── backups/                    # rotation: 7 daily + 8 weekly (gitignored)
├── public/data/                # published immutable copies + manifest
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

- Types: `Hackathon | Internship | Certification | Competition`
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
| `docs/ENGINE.md` | operational runbook, CI, candidate-first publishing and failure handling |
| `docs/SECURITY.md` | server-side auth, private Blob setup, credential rotation and migration |
| `docs/FUTURE_CLASSIFICATION_AND_DATA_QUALITY_ROADMAP.md` | staged taxonomy, data-quality, and publication roadmap |
| `docs/ENGINE.md` | scheduled-refresh runbook (ops: runs, restore, alerts) |
| `docs/FREEZE_ALLOWLIST.md` | freeze policy + exceptions |

## License

MIT
