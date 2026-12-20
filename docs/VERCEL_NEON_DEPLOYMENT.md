# Deferred database migration: Neon + Vercel

> **Status: DEFERRED — NOT THE ACTIVE DEPLOYMENT RUNBOOK.**
>
> The current application is JSON-backed. Vercel builds `app/`, the catalogue API reads the canonical JSON dataset, and the guarded publisher creates the public manifest/snapshot. The PostgreSQL schema in `db/migrations/0001_initial.sql` is preparatory only; no active API route uses it.
>
> Do **not** provision Neon, add database credentials, run this migration against production, or cut the live catalogue over to PostgreSQL as part of the current release. The project prioritizes low operational cost and a small storage footprint. Revisit this only after measured limits of the JSON-backed catalogue justify a database.

## Why this document remains

This file preserves the earlier Neon migration notes for a future, separately approved migration. It is not an instruction to configure the current deployment.

## Preconditions for any future migration

A future database migration must not begin until all of the following exist:

1. A documented capacity or performance reason that the JSON-backed architecture cannot meet.
2. A tested server-only database client and connection pooling strategy.
3. A versioned migration runner and migration history table.
4. A staging importer that does not mutate the canonical JSON catalogue.
5. A full import reconciliation report covering counts, category histograms, source histograms, duplicate identities and record-level differences.
6. A tested transactional promotion and rollback procedure.
7. A Preview deployment that passes the full catalogue and API acceptance suite.
8. Explicit approval to provision and operate the database.

## Historical environment variable notes

The earlier design referred to `DATABASE_URL`, `OPP_TRACK_USERNAME`, `OPP_TRACK_PASSWORD_SALT`, `OPP_TRACK_PASSWORD_HASH` and `OPP_TRACK_SESSION_SECRET`. These variables are **not a requirement for the current JSON-backed public catalogue**. Never commit secrets or paste them into issues, logs or chat.

## Current deployment reference

Use the root [README](../README.md), `vercel.json` and [engineering implementation plan](engineering/IMPLEMENTATION_PLAN.md) for the active application architecture and deployment acceptance criteria.
