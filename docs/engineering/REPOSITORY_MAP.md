# Repository map

## Deployed path

`vercel.json` deploys the Vite application rooted at `app/` and the Vercel
functions in `api/`. The deployed application reads the published static
catalog from `public/data/` and falls back to `/api/opportunities`.

```
scrapers -> data/candidates/* -> validate + regression gate
         -> promote_candidate.py -> data/scraped_opportunities.json
         -> publish_dataset.py -> manifest + immutable public/data/* -> app/ and api/
```

## Important directories

| Path | Purpose | Status |
|---|---|---|
| `app/` | Deployed React/Vite application (`/`, `/login`, `/events`) | Current deployment target |
| `api/` | Vercel public reads plus server-authenticated edit/session functions | Current deployment target |
| `data/` | Approved canonical catalog, candidate artifacts, manifest, health, publish reports | Pipeline source of truth |
| `public/data/` | Static published catalog and manifest | Deployment artifact |
| `scripts/` | Data validation, publication, backup, and scraper pipeline | Operational code |
| `tests/` | Legacy storage migration and Python sanity-gate tests | Does not cover deployed UI/API |
| `src/` | Earlier React/local-storage application | Legacy; frozen by policy |
| `frontend/` | Another earlier frontend copy | Legacy/unconfirmed |

## Current architectural risks

- The root scripts and CI primarily test `src/`, not `app/` or `api/`.
- The three frontend trees have divergent product assumptions.
- Server-side scrypt authentication and signed HttpOnly sessions are implemented in the feature branch; deployment still requires auth environment variables and migration to a private Blob store. See docs/SECURITY.md.

