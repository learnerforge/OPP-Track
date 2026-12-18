# OPP-Track Architecture

**Last reviewed:** 2026-12-18  
**Deployment:** Vercel static frontend + serverless API  
**Primary runtime:** Node.js 26 and Python 3.13

## 1. System overview

OPP-Track is a student opportunity catalogue and tracking application. It has four cooperating parts:

1. **Ingestion:** Python scrapers collect listings from configured platforms.
2. **Validation and publication:** Node and Python validation gates inspect the candidate dataset; a publisher generates a manifest and immutable public JSON snapshot.
3. **Serving:** a React/Vite application reads the public catalogue, while Vercel serverless API routes provide search, pagination, health, statistics, source health, exports, and optional edits.
4. **User interaction:** the deployed app supports catalogue discovery, filtering, sorting, location-aware ordering, and administrator edits stored separately from the scraped catalogue.

The repository also contains a legacy personal tracker and an experimental frontend. They are not interchangeable with the deployed application.

## 2. Runtime and deployment boundaries

### Deployed frontend

- Vercel builds `app/` using `npm run build:app`.
- Build output is `app/dist/`.
- Vite uses the repository-level `public/` directory for static data assets.
- Main routes are `/`, `/login`, and `/events`.
- The deployed app is read-only with respect to the scraped dataset.

### Serverless API

The `api/` directory contains Vercel-compatible serverless handlers. Important routes include:

- `GET /api/opportunities`: filtered and paginated catalogue.
- `GET /api/opportunities/:id`: one opportunity.
- `GET /api/manifest`: published dataset metadata.
- `GET /api/health`: deployment and data-integrity/freshness signal.
- `GET /api/stats`: catalogue aggregates.
- `GET /api/sources`: scraper health and source metadata.
- `GET /api/export`: filtered export.
- `GET /api/report/latest`: latest publication report.
- `GET /api/edits` and `POST /api/edits`: separate user-edit overlay.

The edit read/write routes require a server-verified signed session cookie. Auth credentials and the signing secret are server-only environment variables. Private Blob access uses Vercel OIDC where available or a server-only `BLOB_READ_WRITE_TOKEN`; neither is exposed to the browser.

### Python ingestion

- Scraper implementations live in `scripts/scrapers/`.
- `sources.json` is the registry for generic multi-source scraping.
- `run_all.py` orchestrates collection, deduplication, merge/history preservation, stale filtering, scoring, enrichment, validation, and candidate output.
- Source-level labels must be mapped to canonical record categories; a source's website or name is not itself proof of a record's category.

## 3. Data lifecycle

The intended pipeline is:

```text
Configured sources
      |
      v
Python scrapers
      |
      v
data/candidates/* (unpublished candidate + source health)
      |
      v
Merge published history + normalize + classify + deduplicate
      |
      v
Filter stale records + score + enrich
      |
      v
Node schema validation + Python regression gate
      |
      v
Promote candidate to data/scraped_opportunities.json only after both gates pass
      |
      v
Publisher revalidates canonical data + writes manifest + immutable public snapshot
      |
      v
Post-publish geocoding refreshes the location sidecar
      |
      v
Integrity verifier
      |
      v
Git commit / Vercel deployment / health poll
```

### Data files

| File | Responsibility |
|---|---|
| `data/candidates/` | Ignored, unpublished scrape candidates and per-run source health; uploaded as workflow artifacts |
| `data/scraped_opportunities.json` | Last approved canonical catalogue used by API and publisher |
| `data/manifest.json` | Canonical checksum, counts, source/type histograms, generation metadata |
| `data/scraper_health.json` | Per-source outcome and scrape health |
| `data/reports/` | Append-only publication and validation reports |
| `public/data/manifest.json` | Public pointer to the current immutable snapshot |
| `public/data/opportunities.<sha8>.json` | Immutable browser-facing catalogue snapshot |
| `public/data/locations.json` | Generated location/geocoding data |

The manifest and exact immutable snapshot must agree with the canonical catalogue. A failing checksum or mismatch is a publication blocker. Scrapers write to `data/candidates/`; failed candidates remain artifacts and never replace the last approved canonical catalogue. Promotion occurs only after candidate validation and regression gates pass. Do not manually edit one copy of the catalogue or its manifest in isolation.

## 4. Classification contract

The canonical primary categories currently supported by ingestion and API filtering are:

- `Hackathon`
- `Internship`
- `Certification`
- `Competition`
- `Scholarship`
- `Fellowship`

The source registry label and the opportunity's actual category are separate concepts. A broad source can contain several kinds of listings; where the scraper cannot confidently determine a record category, it must not silently default to `Hackathon` or another category.

Domains, delivery mode, location, eligibility, compensation, lifecycle, and verification timestamps are secondary attributes. They must not be overloaded into the primary category.

The detailed migration and expansion plan is in [FUTURE_CLASSIFICATION_AND_DATA_QUALITY_ROADMAP.md](FUTURE_CLASSIFICATION_AND_DATA_QUALITY_ROADMAP.md).

## 5. Security model and limitations

- The opportunity catalogue and static opportunity JSON are public by design.
- Login is verified by server-side API routes using a scrypt password verifier and a server-only HMAC signing key.
- Successful login sets a seven-day `HttpOnly; Secure; SameSite=Lax` session cookie. The browser stores only a non-authoritative navigation flag; the API independently validates the signed cookie.
- `POST /api/edits` and `GET /api/edits` require a valid session and same-origin request checks. Public opportunity API routes never merge private edit overlays into their responses.
- Edit documents are stored in a **private** Vercel Blob store and are read through the authenticated server. Public Blob URLs must not be used for edit documents.
- Required server-only auth settings: `OPP_TRACK_USERNAME`, `OPP_TRACK_PASSWORD_HASH`, `OPP_TRACK_PASSWORD_SALT`, and `OPP_TRACK_SESSION_SECRET`. Never use a `VITE_*` prefix for secrets.
- Private Blob storage requires a private store connected to the Vercel project (OIDC via `BLOB_STORE_ID` and `VERCEL_OIDC_TOKEN` is preferred; a server-only `BLOB_READ_WRITE_TOKEN` is supported).
- Existing public edit blobs cannot be made private by changing an SDK option. They must be migrated to a new private store, then the old public blob and old credentials must be deleted/revoked.
- Login rate limiting must be enabled at the Vercel Firewall/deployment edge before production exposure.
- Do not place personal or confidential information in the public catalogue.

## 6. Frontend boundaries and legacy code

- `app/` is the deployed public catalogue application.
- `src/` is the legacy personal tracker. It is covered by a freeze check and must not be changed casually as part of deployed-app work.
- `frontend/` is an experimental Supabase-oriented frontend and is not the Vercel build target.
- Root CI currently builds/types-checks multiple trees for regression protection. A future consolidation should first define which app is canonical, migrate needed features, and remove obsolete trees only after usage and deployment are verified.

## 7. Quality and release gates

A candidate release is not ready until:

- Python scraper tests pass.
- Node data validation passes.
- Python regression/sanity gate passes against a valid baseline.
- TypeScript checks pass for root, deployed app, and API.
- Unit/migration tests pass.
- Root and deployed-app production builds pass.
- Published manifest SHA-256, item count, filename, and public snapshot all match.
- Source-level growth anomalies are investigated, not bypassed.
- Stale/expired records are not presented as active.
- No critical security finding is ignored without a documented risk decision.

A green build alone does not prove that source listings are current or correctly classified. Data quality and runtime health must be evaluated separately.

## 8. Operational principle

**Never trade correctness for catalogue volume or a green status badge.** Preserve source provenance, avoid fabricated links/deadlines, do not guess categories, keep the published snapshot immutable, and block publication whenever the candidate cannot be trusted.
