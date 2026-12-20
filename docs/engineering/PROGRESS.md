# Engineering progress

**Last audited:** 2026-12-20  
**Branch:** `master`  
**Current phase:** Phase 0 documentation control, then Phase 1 data pipeline integrity.

## Repository baseline

- Audited head at start of this tranche: `295a87d7ec0312f3511609f3826cbcd94d5bdc69`.
- Active frontend: `app/`; Vercel functions: `api/`; scraper pipeline: `scripts/scrapers/`.
- Canonical data: `data/scraped_opportunities.json`; publication metadata: `data/manifest.json`; static artifacts: `public/data/`.
- Root `src/` and `frontend/` are legacy paths. PostgreSQL migration files are preparatory; active runtime is JSON-backed.
- Shared admin writes are fail-closed and disabled pending server-side authentication.

## Work already completed

- Public catalogue access no longer requires the disabled login flow.
- Scheduled full scraper workflow is configured every eight hours.
- Blocked/error sources no longer count as verified disappearance events.
- Added source-recovery/missing-run policy tests.
- Disabled browser-visible edit-token authentication; edit POST fails closed.
- Updated local development and README guidance to match the active application and JSON-backed architecture.
- Python test suite previously passed 19 tests; TypeScript checks, application builds and Node validation passed in run #472.

## Latest verified CI evidence

GitHub Actions verification run **#476**, run ID `50641238276`, commit `295a87d7ec0312f3511609f3826cbcd94d5bdc69`: **failed**.

- Published data integrity failed because `data/manifest.json` SHA-256 does not match the canonicalized dataset.
- Python test suite passed: 19 tests.
- Sanity-gate unit fixtures passed their expected pass/fail scenarios.
- Live sanity gate failed: canonical dataset 3,869 records vs manifest baseline 2,887 (+34%), outside the configured ±20% total threshold.
- Fourteen source-level growth deltas exceeded the ±50% threshold, including Buddy4Study, Console.dev, Coursera, Devfolio, Fastweb, Google Careers, HackerOne, Himalayas, Internshala, LinkedIn Jobs, Meta Careers, Microsoft Careers, Remotive and edX.
- These deltas are investigation targets, not proof of bad data. Do not relax thresholds or publish until source-level evidence explains them.

Run: https://github.com/learnerforge/OPP-Track/actions/runs/50641238276

## Data observations from the previous read-only audit

- Canonical file: 3,869 records from 70 sources; published manifest/snapshot: 2,887 records.
- Zero duplicate normalized links and zero duplicate fingerprints were found in that audit.
- 1,608 records had `missing_runs` equal to 1 or 2; this requires a lifecycle review, not automatic deletion.
- Health report dated 2026-12-19 showed 66 sources with results and 21 empty sources. NPTEL, SWAYAM and Turing require adapter investigation.
- These counts are point-in-time observations and must be recomputed before data-changing work.

## Current blockers

1. Canonical dataset checksum and manifest are inconsistent.
2. Total and per-source candidate growth is outside regression thresholds.
3. Several source adapters need current-page/API fixtures and parser repairs.
4. Classification evidence and accuracy are not yet measured against a labelled gold set.
5. Publication parity must be demonstrated from a single generated build artifact.
6. Admin writes remain disabled until server-side authentication and authorization are implemented.
7. No verified production URL or end-to-end production smoke-test evidence is recorded.

## Next actions

1. Inspect source-level deltas and representative records for every outlier.
2. Define explicit source outcomes and distinguish verified empty from transport/parser failure.
3. Add source fixtures and adapter contract tests before parser changes.
4. Define classification taxonomy/evidence schema and build a stratified labelled set.
5. Implement atomic publication from one validated artifact and prove rollback.
6. Test deployed catalogue search/filter/sort against the published snapshot.
7. Implement server-side admin security and verify production only after a real URL/configuration is established.

## Protected data policy

Do not hand-edit `data/scraped_opportunities.json`, `data/manifest.json`, `data/scraper_health.json`, `public/data/`, or generated seed files to make CI green. Change them only through their owning, guarded pipeline. Preserve dated reports as historical evidence.


## Additional work completed after the baseline audit

- Completed the Markdown inventory and added `docs/INDEX.md` plus the authoritative `docs/engineering/MASTER_PLAN.md`.
- Removed four superseded personal-tracker documents: `docs/ARCHITECTURE.md`, `docs/TASKS.md`, `docs/KNOWN_ISSUES_AND_DECISIONS.md`, and the expired `docs/act-this-week.md`.
- Rewrote stale project overview, coding rules and scraping workflow guidance; marked research and legacy prototype notes as historical/non-authoritative.
- Added [source delta audit](SOURCE_DELTA_AUDIT.md), comparing the 2,887-item published snapshot with the 3,869-item canonical candidate and recording item-level examples.
- Fixed a destructive source-outcome ambiguity: empty adapter results are now `empty_unverified`, not healthy empty scans. These sources are treated as unavailable by merge and sanity-gate logic, preserving last-known records and missing-run counters.
- Tightened Microsoft internship slug matching so “international” is not treated as “intern”.
- Restricted Indeed extraction to individual job-detail URLs with a job key; generic anchors and the synthetic search-page fallback were removed.
- Himalayas and Remotive adapters now accept only explicit internship records rather than labelling every general remote job as an internship; accepted records are marked Online with remote region restrictions retained in notes.
- Added adapter regression tests for Microsoft slug matching, Indeed job URLs and job-board internship type checks.

**Verification note:** these newest adapter/pipeline commits have been pushed to `master`, but their GitHub Actions run has not yet been confirmed green. Do not treat these changes as verified until the workflow completes.

- Added a shared dependency-free parser contract in `scripts/scrapers/base.py` for Microsoft internship slugs, Indeed individual-job URLs, and explicit internship evidence. Adapter tests now exercise these helpers without importing optional scraping dependencies.
- Added `ScrapePartial` handling for capped/incomplete scans. Himalayas and Remotive no longer allow their page/item limits to masquerade as complete source scans; partial records may be merged while unseen prior records are retained and missing-run counters do not advance.
- Added tests for partial source outcomes and updated the data contract/runbooks to document the distinction between complete, partial and unverified-empty scans.

- Verification run #562 (commit `c2f08606`) passed all compile/build/npm checks and Python unittest discovery (31 tests). It still failed published-data integrity and the live sanity gate; exact reasons are recorded in [TEST_REPORT.md](TEST_REPORT.md).
- Later Indeed/LinkedIn and partial-scan edits are awaiting their own final CI result.

- Verification run #565 passed all compile/build/npm checks and all 31 Python tests, including the adapter false-positive and partial-source retention tests. Publication integrity and live source-regression gates still fail. Later documentation-only commits do not alter the tested code.
