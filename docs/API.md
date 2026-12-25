# API reference

**Status:** Current route inventory; verify behavior against handlers before relying on it.  
**Runtime:** Vercel serverless functions under `api/`; active data is JSON-backed.  
**Authority:** [Master engineering plan](engineering/MASTER_PLAN.md).

## Routes

| Route | Method | Purpose |
|---|---|---|
| `/api/health` | GET | Dataset availability, checksum and freshness diagnostics |
| `/api/manifest` | GET | Verified immutable public snapshot manifest |
| `/api/opportunities` | GET | Filtered, sorted and paginated catalogue |
| `/api/opportunities/:id` | GET | One opportunity by stable record ID |
| `/api/sources` | GET | Source counts and generation-bound source-health status |
| `/api/stats` | GET | Type/source histograms and deadline statistics |
| `/api/export` | GET | JSON, CSV or ICS export of a filtered result set |
| `/api/report/latest` | GET | Most recent publication report |
| `/api/og` | GET | Open Graph image/metadata endpoint |
| `/api/edits` | GET, HEAD | Read stored edit overlays; storage failures return HTTP 503 rather than an empty overlay |
| `/api/edits` | POST | Disabled fail-closed until server-side authentication is implemented |

Most catalogue endpoints are GET-only. Unsupported methods return 405 with an `Allow` header. Errors use a structured envelope with a machine-readable code. Exact query parameter validation and cache behavior are implemented in `api/_lib/validate.ts` and `api/_lib/respond.ts`.

## Catalogue query behavior

The opportunities endpoint currently supports text query, the nine contract types (Hackathon, Competition, Event, Internship, Job, Scholarship, Fellowship, Course and Certification), source, tag, rolling-deadline filter, deadline window, sort and pagination. Type and rolling filters are intersected when both are supplied. The export endpoint reuses the catalogue filters. Do not assume country, city, participation mode or eligibility filters exist until they are implemented and tested.

## Data consistency

API handlers load the same immutable public snapshot as the static application, using `public/data/manifest.json` and its `published_file` pointer. They verify the asset checksum and item count before serving it. The mutable `data/scraped_opportunities.json` file is a publisher input, never the API serving source. During candidate promotion or an incomplete publish, API routes continue serving the last published snapshot; an invalid public pointer or corrupt/missing asset returns HTTP 503.

`/api/sources` parses the current object-based health report (`sources`, `total_items`, and `dataset_sha256`). The API suppresses any report that lacks exact item-count and checksum metadata, including legacy array reports, because they cannot prove which published generation they describe. The parser retains legacy-array support only for unbound compatibility callers.

The active browser app verifies the immutable asset filename, record count and SHA-256 before rendering it. If static verification fails, it falls back to the API rather than trusting an unverified JSON array. The API refreshes its in-process snapshot cache whenever the public manifest content changes. Paginated fallback generation pinning remains tracked in issue #18.

`/api/health` can return HTTP 200 with `ok: false` when the service is reachable but catalogue integrity is not healthy. Post-publish workflows must validate the JSON body, not only the HTTP status.

## Security

- Public read endpoints do not authorize administrative writes.
- `POST /api/edits` is deliberately unavailable until private Blob storage, server-side authentication and authorization exist.
- Edit-store read failures (401/403, 5xx, network or malformed JSON) return a typed HTTP 503 response; they are not converted to an empty edit map.
- The current edit Blob write path still uses public access. Keep writes disabled until issue #7 is resolved.
- Never place credentials in Vite environment variables, browser storage or client bundles.
- Existing stored edit overlays may be readable; they do not imply write capability.

## Verification

Before release, test every route for success, malformed parameters, missing data, unsupported methods, caching and snapshot generation consistency. Production verification requires the actual deployed URL and is currently not recorded as complete.
