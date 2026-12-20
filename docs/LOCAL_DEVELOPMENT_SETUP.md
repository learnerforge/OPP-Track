# OPP-Track local development setup

This is the single supported development environment for the Techsnap Events-style rebuild. Keep the current npm/Vite/React toolchain; do not add a second package manager or duplicate frontend.

## 1. Install once

| Software | Required version | Purpose |
|---|---:|---|
| Git | Current stable | Repository and version control |
| Visual Studio Code | Current stable | Editor |
| Node.js | 26.x (repo `.nvmrc`) | React, Vite, TypeScript, Vercel functions |
| npm | Bundled with Node 26 | Dependency management; use the committed lockfile |
| Python | 3.13.x | Existing opportunity scrapers |
| PostgreSQL | Hosted Neon PostgreSQL | Persistent catalogue database |
| Vercel CLI | Current stable | Local Vercel runtime and deployment |
| Browser | Current Chrome/Edge/Firefox | UI verification |

Do not install Docker, Redis, Elasticsearch, a separate database server, or a local browser automation stack for the first release. They add maintenance without solving a current requirement.

## 2. Windows setup

Install Git, VS Code, Node.js 26.x and Python 3.13.x. Restart the terminal after installation.

Check the environment:

```powershell
git --version
node --version
npm --version
py -3.13 --version
```

The Node version must satisfy the repository engine range (26.x). Use the Python launcher explicitly for scraper commands so Windows does not select another Python installation.

## 3. Clone and install

```powershell
git clone https://github.com/learnerforge/OPP-Track.git
cd OPP-Track
git switch master
npm ci
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
py -3.13 -m pip install --upgrade pip
py -3.13 -m pip install -r requirements.txt
```

If PowerShell blocks virtual-environment activation, either use the documented execution-policy procedure for your machine or invoke `.venv\Scripts\python.exe` directly. Do not bypass organisation security policy.

## 4. Environment variables

Copy `.env.example` to `.env.local`. Never commit `.env.local`, database credentials, session secrets, or scraper tokens.

Local frontend/API development:

```powershell
npm run dev
```

Run the app using the repository's Vite/Vercel development configuration. If an API route is not available under plain Vite, use `vercel dev` after installing the Vercel CLI and linking the local project.

## 5. Normal development commands

```powershell
npm run typecheck
npm run typecheck:app
npm run typecheck:api
npm test
npm run build:app
```

Run these once after a coherent change set, not repeatedly after every small edit.

## 6. Scraper policy

Do not run scrapers while setting up the workstation. First finish the database schema, credentials, importer, classification rules and publication gate.

When ready for data ingestion, run the agreed full scrape once, write results to a candidate/staging area, inspect the run summary, validate, then promote in one transaction. Do not let a scraper overwrite the production catalogue directly. A failed or incomplete run must leave the currently published catalogue untouched.

## 7. Vercel deployment

The production project uses the repository root, `vercel.json`, build command `npm run build:app`, and output directory `app/dist`. Configure database and authentication secrets in Vercel Project Settings → Environment Variables; never in source code.

Use Preview deployments for schema/API work. Promote to Production only after the single planned ingestion and the acceptance checklist pass.
