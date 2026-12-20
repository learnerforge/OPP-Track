# Neon PostgreSQL + Vercel deployment

## Current status

The repository contains the initial PostgreSQL schema at `db/migrations/0001_initial.sql`. A live database cannot be created from a Git commit: the repository owner must authorize the Vercel Marketplace connection and choose the database project/region. Do not paste database credentials into GitHub issues, chat, source files or commits.

## 1. Create and connect the database

1. Open the existing OPP-Track project in Vercel.
2. Open **Storage / Marketplace** and choose **Neon Postgres**.
3. Install the Neon integration and create a database in a region close to the Vercel function region and the primary audience.
4. Connect the resource to the OPP-Track Vercel project.
5. Enable the connection for Development, Preview and Production only where appropriate.
6. If the integration offers Preview database branches, use a non-production branch for Preview deployments. Do not point Preview deployments at the production catalogue.
7. Confirm that the integration provides a server-side `DATABASE_URL` environment variable.

Vercel's current Postgres guidance uses Marketplace providers; the old standalone Vercel Postgres product is no longer available. See [Vercel Postgres documentation](https://vercel.com/docs/postgres) and [Neon Marketplace integration](https://vercel.com/marketplace/neon/neon).

## 2. Pull local credentials safely

Install the Vercel CLI, link the local checkout to the existing Vercel project, then pull Development variables:

```bash
npm install --global vercel
vercel login
vercel link
vercel env pull .env.local
```

Keep `.env.local` out of Git. Confirm only that `DATABASE_URL` exists; never print its value in terminal logs or CI output.

## 3. Apply the schema

Use the Neon SQL Editor for the first migration:

1. Open the database connected to the Vercel project.
2. Open `db/migrations/0001_initial.sql` from this repository.
3. Review the SQL and run it once against the Development database.
4. Confirm the tables exist: `sources`, `opportunities`, `opportunity_sources`, `topics`, `opportunity_topics`, `ingestion_runs`, `opportunity_staging`.
5. Confirm the seeded topic labels exist.

Do not run the migration against Production until the importer and rollback procedure have been reviewed. Migrations are forward-only; add a new numbered migration for later changes rather than editing an already-applied migration.

## 4. Vercel project settings

The repository's current `vercel.json` defines:
- Framework: Vite
- Build command: `npm run build:app`
- Output directory: `app/dist`
- API functions under `/api`

Keep the Production branch set to `master` unless the repository owner deliberately changes it. Connect GitHub to the existing Vercel project rather than creating a second production project.

Add/confirm the following server-only variables in Vercel Project Settings → Environment Variables:
- `DATABASE_URL` (provided by Neon integration)
- `OPP_TRACK_USERNAME`
- `OPP_TRACK_PASSWORD_SALT`
- `OPP_TRACK_PASSWORD_HASH`
- `OPP_TRACK_SESSION_SECRET`

Keep any Blob token server-only. Never use a `VITE_` prefix for database credentials, admin credentials, session secrets or Blob tokens. Vercel environment variable changes apply to new deployments, so redeploy after changing them. See [Vercel environment variables](https://vercel.com/docs/environment-variables/managing-environment-variables).

## 5. Application connection work still required

The migration creates the database schema, but application integration is a separate code step. The next implementation change must:

1. Add the Neon serverless driver and update both `package.json` and `package-lock.json` together.
2. Add a server-only database client; do not import it into React/browser code.
3. Add a health query and database-backed event API.
4. Add migration-version tracking before applying future migrations.
5. Implement staging, validation and transactional promotion.
6. Keep the legacy JSON read path available until the database catalogue is populated and accepted.

Use the official [Neon Vercel integration guide](https://vercel.com/marketplace/neon/neon) for the current connection method. Vercel Marketplace integrations inject database credentials into project environments.

## 6. One-time ingestion and cutover

Do not run a scrape during workstation setup. After the database client, importer and quality gate are implemented:

1. Start one ingestion run.
2. Run the full source set once (or the orchestrator's supported parallel mode once).
3. Record source-level fetched, accepted, rejected and duplicate counts.
4. Validate required fields, taxonomy, dates, URLs and duplicates.
5. Promote the accepted batch in a single transaction.
6. Compare database totals and category/source histograms with the run report.
7. Deploy a Preview build and inspect `/events`.
8. Switch the public API to PostgreSQL only after the Preview acceptance pass.
9. Retain the previous JSON snapshot as rollback material; do not delete it until the production database has been verified.

## 7. Low-storage operating rules

- Persist normalized records and source references, not raw HTML.
- Do not store screenshots or browser traces.
- Store one canonical opportunity even when multiple sources list it.
- Keep source URLs and fingerprints in `opportunity_sources`.
- Delete staging rows after successful publication.
- Keep Git free of daily catalogue snapshots after database cutover.
- Use indexes for supported filters and PostgreSQL full-text search before adding a separate search service.
