**Current implementation note (2026-12-20):** Active frontend is `app/`; active data runtime is JSON-backed. Use this guide with the current scripts and package lockfile. Database migration is deferred and admin writes remain disabled.

# OPP-Track local development setup

This guide targets the application selected by the current Vercel configuration. Develop the public app in **app/**; do not accidentally run or modify the frozen root frontend.

## 1. Required tools

| Software | Version | Purpose |
|---|---:|---|
| Git | Current stable | Repository and version control |
| VS Code | Current stable | Editor |
| Node.js | 26.x (.nvmrc) | React, Vite, TypeScript and API tooling |
| npm | Bundled with Node 26 | Dependency management |
| Python | 3.13.x | Existing scraper pipeline |
| Browser | Current Chrome, Edge or Firefox | UI verification |
| Vercel CLI | Current stable, optional | Local serverless API emulation |

PostgreSQL, Docker, Redis and Elasticsearch are not required for the active JSON-backed application. The Neon migration is deferred.

## 2. Windows environment check

~~~powershell
git --version
node --version
npm --version
py -3.13 --version
~~~

Use Node 26.x and Python 3.13.x. On Windows, invoke the Python launcher explicitly so a different installed interpreter is not selected accidentally.

## 3. Clone and install

~~~powershell
git clone https://github.com/learnerforge/OPP-Track.git
cd OPP-Track
git switch master
npm ci
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
py -3.13 -m pip install --upgrade pip
py -3.13 -m pip install -r requirements.txt
~~~

If PowerShell blocks virtual-environment activation, invoke .venv\Scripts\python.exe directly. Do not bypass organisation security policy.

## 4. Run the deployed frontend locally

~~~powershell
npm run dev:app
~~~

This uses app/vite.config.ts, the same frontend root selected by Vercel. The root npm run dev command belongs to the legacy root app and is not the deployed application.

For the serverless API, install/link the Vercel CLI and run:

~~~powershell
vercel dev
~~~

Use the project-linked local Vercel configuration only when needed. The public catalogue should remain readable even if optional edit storage is unavailable.

## 5. Quality commands

~~~powershell
npm run typecheck
npm run typecheck:app
npm run typecheck:api
npm test
npm run build:app
npm run audit:data
npm run validate
npm run verify:data-integrity
npm run preview:app
~~~

Run the complete check set after a coherent change set. CI remains the authoritative shared verification.

## 6. Scraper safety

Do not run a full scraper directly against the canonical dataset while developing. Generate a scratch candidate:

~~~powershell
py -3.13 scripts/scrapers/run_all.py --multi --quick --output data/_scratch.json
~~~

Review the console source-outcome summary and generated scratch candidate. Scratch runs do not rewrite the tracked source-health report. Validate the candidate separately before any promotion. Do not hand-edit data/scraped_opportunities.json, data/manifest.json, public/data/ or generated seed files.

A blocked, errored or structurally changed source must not erase its last-known-good records. A zero-result scrape is not automatically a successful scrape.

## 7. Active deployment architecture

- Vercel project root: repository root.
- Build command: npm run build:app.
- Output directory: app/dist.
- Public catalogue: canonical JSON plus hash-named published snapshot.
- API: Vercel serverless functions in api/.
- Database: none in the active release.
- Admin writes: disabled until server-side authentication and authorization exist.

Do not add database credentials or browser-exposed admin tokens to the current deployment. Preview deployments must pass CI and the production smoke-test checklist before promotion.
