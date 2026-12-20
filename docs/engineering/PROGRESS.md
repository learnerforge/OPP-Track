# Engineering progress

## Current phase

P0 — restore trustworthy publication, source recovery and safe public access.

## Work completed in this session

- Confirmed the Vercel-deployed frontend is app/; root src/ is frozen and frontend/ is legacy.
- Confirmed the active catalogue is JSON-backed; the Neon/PostgreSQL migration is not used by the active application and is now documented as deferred.
- Added explicit dev:app and preview:app commands so local development uses the same frontend root as Vercel.
- Corrected README and local-development instructions to reflect the active app, current feature scope, JSON storage and disabled admin writes.
- Expanded the engineering implementation plan and requirements matrix around authoritative paths, taxonomy, release gates and acceptance criteria.
- Aligned scripts/sanity_gate.py with the seven-category taxonomy already accepted by the Node validator.
- Added tests for all seven current categories and for unavailable-source regression handling.
- Changed the verification workflow so independent Python tests and the sanity gate still run after the published-data integrity step fails.
- Changed NPTEL, SWAYAM and Turing adapters to report transport/parser/sitemap failures as errors rather than silently claiming a valid empty result.
- Changed the merge stage so records from blocked/errored sources do not accumulate missing-run counts while those sources are unavailable.
- Added a small, dependency-free helper and tests for the missing-run policy.
- Removed the browser-side credential check and Vite edit-token mechanism from the active app. POST /api/edits now returns HTTP 503 until server-side authentication exists; GET can still read existing edit overlays and reports editing as disabled.

## Latest data and pipeline evidence

- The committed canonical dataset contains 3,869 records from 70 sources. The committed manifest and public snapshot still describe 2,887 records.
- The canonical dataset has zero duplicate normalized links and zero duplicate fingerprints in the read-only audit.
- 1,608 records currently have missing_runs of 1 or 2; this is a meaningful stale-data signal that needs review before publication.
- The canonical dataset's health report is dated 2026-12-19. It reports 66 sources with results and 21 empty sources. NPTEL, SWAYAM and Turing are among the empty sources.
- A previous canonical dataset commit from 2026-12-10 contained 3,380 records. The current 3,869 records are +14.5% against that recent candidate baseline, but several individual source counts still exceed the current +/-50% source regression threshold.
- The published-data integrity check still fails because data/manifest.json and public/data/manifest.json do not identify the current canonical dataset. No generated data or published snapshot has been hand-edited to bypass this check.

## CI evidence

- The last completed run inspected after the frontend and API changes passed root TypeScript, deployed-app TypeScript, API TypeScript, npm tests, both production builds and Node data validation.
- The same run failed published-data integrity, the Python unit-test discovery step (the new test imported the scraper package and pulled in unavailable scraper dependencies), and the live-dataset sanity gate.
- The test import issue has been corrected by loading the base module directly from its file path. A newer run is required to verify that correction.
- Latest workflow runs: [GitHub Actions](https://github.com/learnerforge/OPP-Track/actions).

## Current blockers

1. The canonical dataset, manifest and immutable public snapshot are inconsistent.
2. The current source-count deltas need review; do not loosen thresholds just to force a green pipeline.
3. NPTEL's current page no longer matches the old course-card selector; SWAYAM's old explorer URL returns 404; Turing's old sitemap parser finds no job URLs. These adapters now fail visibly and retain their last-known records, but their new source contracts are not yet implemented.
4. Many source records are missing on consecutive runs. Their deadlines and freshness need an explicit stale/expired policy before a new publish.
5. Administrative writes are safely disabled. Server-side sessions, authorization, CSRF protection and rate limiting are not yet implemented.
6. No production URL or live deployment smoke-test has been verified.

## Next implementation actions

1. Verify the new source-recovery tests and all Python tests in CI.
2. Audit source deltas against the last committed candidate dataset and inspect high-growth sources for parser over-capture.
3. Implement and fixture-test current NPTEL and SWAYAM source contracts; decide whether Turing belongs in the student catalogue and classify it correctly.
4. Add freshness/stale badges and an explicit expired-record policy.
5. Reconcile canonical data, manifest and public snapshot through the guarded publisher only after all data gates pass.
6. Complete server-side admin authentication before re-enabling writes.
7. Run full app/API integration tests and verify a real production deployment.

## Protected data policy

Do not hand-edit data/scraped_opportunities.json, data/manifest.json, data/scraper_health.json, public/data/ or generated seed files to make CI green. The canonical dataset and publication artifacts are changed only by the guarded pipeline after validation and regression checks pass.
