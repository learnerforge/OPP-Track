# API reference

**Status:** Current route inventory; verify behavior against handlers before relying on it.  
**Runtime:** Vercel serverless functions under `api/`; active data is JSON-backed.  
**Authority:** [Master engineering plan](engineering/MASTER_PLAN.md).

## Routes

| Route | Method | Purpose |
|---|---|---|
| `/api/health` | GET | Dataset availability, checksum and freshness diagnostics |
| `/api/manifest` | GET | Published manifest or derived metadata fallback |
| `/api/opportunities` | GET | Filtered, sorted and paginated catalogue |
| `/api/opportunities/:id` | GET | One opportunity by stable record ID |
| `/api/sources` | GET | Source counts and available scraper health |
| `/api/stats` | GET | Type/source histograms and deadline statistics |
| `/api/export` | GET | JSON, CSV or ICS export of a filtered result set |
| `/api/report/latest` | GET | Most recent publication report |
| `/api/og` | GET | Open Graph image/metadata endpoint |
| `/api/edits` | GET, HEAD | Read previously stored edit overlays; response reports `configured: false` |
| `/api/edits` | POST | Disabled fail-closed until server-side authentication is implemented |

Most catalogue endpoints are GET-only. Unsupported methods return 405 with an `Allow` header. Errors use a structured envelope with a machine-readable code. Exact query parameter validation and cache behavior are implemented in `api/_lib/validate.ts` and `api/_lib/respond.ts`.

## Catalogue query behavior

The opportunities endpoint currently supports text query, type, source, tag, rolling-deadline filter, deadline window, sort and pagination. The export endpoint reuses the catalogue filters. Do not assume country, city, participation mode or eligibility filters exist until they are implemented and tested.

## Data consistency

API handlers currently load the canonical JSON dataset from `data/scraped_opportunities.json`. The static app uses the published manifest and immutable snapshot path. The current manifest/canonical checksum mismatch is a release blocker; do not interpret a successful API typecheck as proof of snapshot parity or production correctness.

## Security

- Public read endpoints do not authorize administrative writes.
- `POST /api/edits` is deliberately unavailable until server-side authentication and authorization exist.
- Never place credentials in Vite environment variables, browser storage or client bundles.
- Existing stored edit overlays may be readable; they do not imply write capability.

## Verification

Before release, test every route for success, malformed parameters, missing data, unsupported methods, caching and snapshot generation consistency. Production verification requires the actual deployed URL and is currently not recorded as complete.
