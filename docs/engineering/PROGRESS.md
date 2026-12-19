# Engineering progress

## Current phase

P0 integrity remediation complete; P1 persistence and deployed-app correctness in progress.

## Completed

- Audited the deployment, API, data pipeline, legacy frontend trees, workflows,
  and current test commands.
- Recorded verified risks in `issues_working.txt`.
- Added an engineering map, requirements matrix, implementation plan, and test
  report to avoid repeated repository-wide discovery.
- Added a read-only published-data integrity verifier, wired it into the
  guarded publisher and CI, and republished the verified 2,887-item snapshot.
- Made edit saves preserve earlier overridden fields and refuse to write when
  the existing Blob document cannot be read reliably.
- Fixed the API fallback so it retrieves every paginated catalog page.

## Important findings

- Vercel deploys `app/`, while root CI targets legacy `src/`.
- The manifest SHA did not match the canonical/published bytes at audit time.
- Editing is not securely authenticated and can lose prior field overrides.

## Files changed in this batch

- `issues_working.txt`
- `docs/engineering/REPOSITORY_MAP.md`
- `docs/engineering/REQUIREMENTS_MATRIX.md`
- `docs/engineering/IMPLEMENTATION_PLAN.md`
- `docs/engineering/TEST_REPORT.md`
- `docs/engineering/PROGRESS.md`

## Tests run

- `npm run typecheck`, `npm run typecheck:app`, and `npm run typecheck:api`: pass.
- `npm run validate` and `npm run verify:data-integrity`: pass.
- `npm test`: 23/23 pass.
- `npm run build:app`: pass.
- `python -m pytest tests -q`: 13/13 pass.

## Known blockers

- Secure server-side authentication needs a deployment-owned identity/session
  decision and environment configuration; the existing browser-only gate is
  deliberately not claimed as security.

## Next three priorities

1. Replace browser-shipped edit authentication with server-side sessions.
2. Add edit/API regression tests and align CI/package scripts with `app/` and `api/`.
3. Consolidate legacy frontend trees and reconcile product documentation.



## Classification and ingestion hardening — 2026-12-18

### Implemented on `feat/classification-integrity-hardening`

- Added a canonical Python opportunity taxonomy for the six categories currently supported by ingestion and API filtering: Hackathon, Internship, Certification, Competition, Scholarship, and Fellowship.
- Corrected generic source mappings so Scholarship and Fellowship sources no longer become Hackathon and Internship records.
- Corrected dedicated scrapers: Buddy4Study, Fastweb, and ScholarshipOwl now emit Scholarship; MLH Fellowship, GSoC, and NSF REU emit Fellowship; DAAD RISE and Mitacs remain Internship. The source registry labels for NSF REU, DAAD RISE, and Mitacs now match those dedicated scraper outputs.
- Removed the generic fallback to Hackathon for unknown source labels. Unsupported source types now fail closed for that source instead of creating misleading category data.
- Aligned the Python scraper model, Python regression gate, Node dataset validator, API record type, API filter enum, and edit validation with the six supported categories.
- Corrected `sources.json` metadata from 58 to the actual 60 configured entries.
- Distinguished explicit closed/expired deadline markers from genuinely rolling or unknown deadlines. The stale filter drops the internal closed marker before persistence.
- Added warnings for expired dated listings and missing `last_verified` metadata.
- Added regression tests for source mappings, category consistency, registry counts, and deadline-marker handling.
- Moved independent Python tests and the sanity gate ahead of the published-data integrity check so a stale manifest does not mask test failures.
- Updated architecture, data-contract, API, README, landing-page, and classification-roadmap documentation.
- Updated the experimental `frontend/` type union and deadline validation to support the same taxonomy and the contract's empty rolling deadline.

### Not yet complete

- The existing published JSON has **not** been bulk-reclassified. Existing Scholarship/Fellowship listings may still carry legacy categories until a record-level audit and migration are approved.
- The latest published manifest and static snapshot still need a clean integrity repair. No dataset or public snapshot was rewritten in this change set.
- The full scraper candidate must pass the source-growth regression gate. The gate has not been relaxed.
- Job and Event remain roadmap categories, not accepted production categories. Broad job boards and mixed event/competition platforms need record-level classification before they can be added safely.
- Server-side member authentication, dependency vulnerability remediation, and frontend-tree consolidation remain separate engineering work.

### Validation state

The repository's CI runs on each branch commit. TypeScript checks, both production builds, and Node data validation passed on the earlier classification commits. Python regression tests initially exposed two stale expectations and an optional-dependency import side effect; those have been corrected in the branch. The CI run verified Python syntax compilation and the Python unit suite; the latest expanded taxonomy suite is being rerun after the dedicated-scraper fixes. The full candidate sanity gate still fails on 10 source-level growth violations (3,380 candidate items vs 2,887 baseline, +17.1%). Published-data integrity remains a known independent blocker until the manifest and public snapshot are reconciled.


## Server-side authentication and private edit storage — 2026-12-18

### Implemented in the feature branch

- Removed the client-bundled `VITE_EDITS_TOKEN` and the browser-shipped password digest.
- Added server-side credential verification using scrypt and signed HMAC session cookies.
- Added login, session-check, and logout API routes.
- Added `HttpOnly`, `Secure`, `SameSite=Lax` session cookies with a seven-day expiry.
- Added same-origin checks for login, logout, and edit writes.
- Required a valid server session for both `GET /api/edits` and `POST /api/edits`.
- Removed private edit overlays from public opportunity list/detail API responses.
- Switched the edit adapter to private Vercel Blob `get()`/`put()` operations and added Vercel OIDC configuration detection.
- Added `docs/SECURITY.md` with required environment variables and the mandatory migration procedure.
- Added automated checks for cookie signing, expiry, tampering, same-origin enforcement, and absence of browser-shipped secrets.

### Deployment requirements still outstanding

- The current public Blob store cannot be converted to private through code. A new private store must be created and the existing edit document migrated.
- The old public edit blob must be deleted and its old token revoked after migration.
- Vercel auth environment variables must be configured; without them login and edit access fail closed.
- Edge rate limiting for `POST /api/auth/login` must be enabled.
- The branch must pass API/app type checks, the new session tests, and the remaining data-quality gates before merge.


## Candidate-first publication and edit concurrency — 2026-12-18

- Restored `data/scraped_opportunities.json` to the last approved 2,887-record immutable snapshot so the canonical manifest/public integrity check is consistent again.
- Changed `run_all.py` to default to an ignored candidate path, preserve history from the canonical dataset, and refuse direct writes to the canonical file.
- Changed standalone enrichment to default to the candidate path and to accept an explicit target path.
- Updated full and quick scraper workflows to validate candidate data and candidate source health before promotion; failed candidates are retained as workflow artifacts.
- Added `promote_candidate.py`, which re-runs both gates and atomically replaces the canonical dataset and promoted source-health report only after success.
- Added post-publish geocoding to the full workflow so a rejected candidate cannot change the public location sidecar.
- Updated README, API/data contracts, architecture, operations runbook, scraper workflow, and historical audit docs.
- Added candidate isolation and atomic promotion tests.
- Added ETag compare-and-swap for edit saves; stale concurrent writes return HTTP 409 rather than silently overwriting another save.
- CI passed on the code-equivalent PR head `34cf7ef`: root/app/API type checks, both builds, migration and session tests, Node validation, Python syntax/unit tests, canonical sanity gate, and published-data integrity. The final documentation-only corrections are being reverified on the final squashed head. Run: https://github.com/learnerforge/OPP-Track/actions/runs/50350562202


## Discovery-platform conversion — 2026-12-19

- Started the Techsnap-inspired public discovery surface directly on `master`; `/events` is now public and paginated, while the legacy management board is moved to `/manage`.
- Added a public discovery feed with server-side search, category, city and explicit delivery-mode filters, 24-record pages, source links, application-deadline labels and a stale-snapshot warning.
- Added v2 contract/schema files separating primary category, event format, topics, event dates, application deadline, delivery mode, cost, registration state and verification metadata.
- Added shared taxonomy modules and strict Python validation tests. Unknown source categories are rejected instead of silently defaulting to Hackathon.
- Corrected source classification: Buddy4Study/Fastweb/ScholarshipOwl → Scholarship; MLH Fellowship/GSoC/NSF REU → Fellowship; DAAD RISE/Mitacs → Internship.
- Tightened Handshake, NASA, Mitacs and SimplifyJobs scrapers to reject navigation, FAQ, inactive-role and information-page artefacts.
- Added a promotion compatibility gate: Scholarship, Fellowship and Event records remain unpublished until the frozen legacy seed model is replaced by the v2 contract. This avoids corrupting the existing build during migration.
- Ported server-side session authentication and private edit storage from the previous draft implementation. Public opportunity APIs no longer merge private user edits.
- Restored the canonical catalogue from the approved immutable snapshot: 2,887 records, SHA-256 prefix `34630a54`.
- Added a storage report and CI budget: 1,744,106 raw bytes; 215,633 gzip bytes; 2,887 unique IDs; 0 missing/invalid links; 18 repeated canonical-link occurrences. Five repeated-link groups are documented in `docs/DATA_QUALITY_FINDINGS.md`.
- Added a v2 product plan, data contract, storage policy, data-quality findings report and updated API/operations documentation.

### Remaining release blockers

- The published catalogue is still the approved 2026-10-23 snapshot. A fresh candidate scrape and review are required; the catalogue must not be described as current until that completes.
- The v2 data migration and frontend/API adoption are not complete. The legacy seed compatibility gate must stay in place until the v2 app is the only production data consumer.
- Vercel server-side auth environment variables and a new private Blob store still need configuration; the old public edit blob must be deleted and its old token revoked.
- Vercel Firewall rate limiting for `POST /api/auth/login` remains a deployment task.
- The latest CI run after the taxonomy and scraper-quality changes is being rechecked; do not treat this work as release-ready until the final run is green.
