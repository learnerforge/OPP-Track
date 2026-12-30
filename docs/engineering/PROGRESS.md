# Engineering progress

**Last audited:** 2026-12-25  
**Branch:** `master` only  
**Current phase:** Phase 1 — data pipeline integrity, with classification fixes in parallel  
**Current implementation commit:** `8c3f1f751efb5b313976d646819193db1556bb28` (candidate-only orchestration, publication-generation cache refresh, frontend snapshot verification, safer exports, health smoke validation and expanded issue/test coverage).

## 1. Active architecture

- Frontend: `app/`
- Serverless API: `api/`
- Scraper adapters/orchestration: `scripts/scrapers/`
- Validation and quality audit: `scripts/`
- Canonical candidate: `data/scraped_opportunities.json`
- Publication metadata: `data/manifest.json`
- Published immutable assets: `public/data/`

Root `src/` and `frontend/` are legacy paths. PostgreSQL migration files are preparatory; the active runtime is JSON-backed. Admin writes remain fail-closed and disabled until server-side authentication is implemented.

## 2. Implemented in the current engineering tranche

### Documentation and repository control
- Inventoried the Markdown documentation and added `docs/INDEX.md`, `docs/engineering/MASTER_PLAN.md`, and the source-level audit.
- Removed four obsolete personal-tracker/expired documents: `docs/ARCHITECTURE.md`, `docs/TASKS.md`, `docs/KNOWN_ISSUES_AND_DECISIONS.md`, and `docs/act-this-week.md`.
- Reconciled active data, API, research, risk, scraping and implementation guidance; marked prototype and old research documents as historical/non-authoritative.

### Data pipeline safety
- **2026-12-23:** scraper output validation now fails closed. Invalid candidates are written to an atomic `<output>.validation-errors.json` sidecar, and the orchestrator exits before replacing the target dataset. This prevents invalid records from being silently dropped while a valid-only subset is saved.
- Added `tests/test_dataset_validation.py` for the valid-output path and the invalid-candidate preservation/report path. The new tests are committed; CI verification for this change is pending.
- Added `scripts/scrapers/validation.py` as a standard-library-only validation boundary so the fail-closed behaviour can be tested without importing browser scraper dependencies.
- Legacy empty adapter results are classified as `empty_unverified`, not successful empty scans.
- Incomplete/capped scans use `partial`; both states preserve unseen last-known records and do not advance missing-run counters.
- Added `success_empty_verified`, which requires evidence, parser version, successful HTTP status and at least one page checked; only this explicit outcome advances the normal missing-record lifecycle.
- Blocked/error/network/parse/schema failures are treated as unavailable, not evidence of source disappearance.
- Removed generic synthetic fallback opportunities from 22 scraper adapters.
- Added an AST regression test that scans scraper modules and rejects `if not items` branches that append generic `ScrapeItem` placeholders.
- Added `scripts/audit_catalogue.py` and `npm run audit:data`; CI reports source/type, URL, duplicate and location/mode quality signals without mutating data.

### Classification and adapter quality
- Expanded the primary taxonomy from seven to nine categories: Hackathon, Competition, Event, Internship, Job, Scholarship, Fellowship, Course and Certification.
- Added Job/Course to the scraper model, Node data validator and Python sanity gate. The active app's type filter is data-driven.
- Himalayas and Remotive now distinguish structured/title-evidenced internships from regular jobs.
- Coursera maps professional certificates to Certification and courses/specializations/guided projects to Course; degree products are excluded.
- edX, NPTEL and SWAYAM course records are typed as Course.
- Microsoft internship slug matching no longer treats “international” as “intern”.
- Indeed and LinkedIn now require individual job-detail URLs; generic anchors and synthetic catalogue placeholders are removed.
- Fastweb now requires an individual scholarship detail URL.
- Buddy4Study now accepts only scholarship/fellowship/grant detail URL patterns and distinguishes Scholarship from Fellowship.
- Console.dev has been removed from the active opportunity scraper registry because developer tools are not opportunities.
- Location inference no longer treats city/country or student-audience mentions as proof of offline attendance; explicit Offline, venue, in-person and on-site evidence is required.\n- Matched-record merge now preserves prior non-empty fields when a new parse omits them, merges tags additively, and still allows corrected primary types/current values to replace stale values.

These changes are forward-ingestion safeguards. They do not rewrite the current generated dataset.

## 3. Latest verified CI evidence

The latest completed verification run is **#879** (run ID `51731551144`), on commit `8c3f1f751efb5b313976d646819193db1556bb28`.

**Passed on this exact commit:**
- Root, deployed-app and API TypeScript checks.
- Root and deployed-app production builds.
- Complete Node regression suite, including migration, edit-storage, API publication/cache, source-health generation binding, nine-category filters, CSV injection, RFC 5545 Unicode folding, production health response, frontend static-asset checksum and package-script contract tests.
- Node data validation and read-only catalogue quality audit.
- Python syntax compilation for all `scripts/` and `tests/`.
- Python unittest discovery: **76 tests passed**.
- Source freeze check.

**Still failed / release blockers:**
1. Published-data integrity: canonical data has 3,869 records, while the approved manifest and public snapshot describe 2,887. Canonical SHA-256: `9b71ed53c553a52e22b759100794d3f6c25885b210229aed0a9d919a809c7a99`; manifest SHA-256: `34630a5447421e27e90c963b0d48c4e8157592814d19e323c9c0b80974450533`.
2. Python sanity gate: total growth is +34%, outside the configured ±20% threshold, with 13 source-level deltas outside ±50%. Limits have not been weakened.
3. npm audit: **9 vulnerabilities (1 moderate, 6 high, 2 critical)**. The audit step remains `continue-on-error`; a successful build does not mean dependencies are clean. See issue #8.
4. Edit storage still uses public Blob access and admin writes are disabled. Private Blob migration and server-side authorization remain in issue #7.
5. Full/quick live scrape-and-publish workflows have not been executed end-to-end; they remain guarded. No production URL or production smoke test has been verified.

**Newly completed fixes (issues #9–#17):**
- Removed the disabled legacy seed flag from `npm run publish:data`.
- Aligned API filters to the nine-category taxonomy and corrected combined rolling/type filtering.
- Refreshes the API's in-process dataset cache when the public manifest changes.
- Requires complete generation metadata before exposing source-health data.
- Neutralizes spreadsheet formulas in CSV exports.
- Validates post-publish health JSON rather than trusting HTTP 200 alone.
- Verifies static frontend asset filename, item count and SHA-256 before rendering.
- Folds ICS lines by UTF-8 octets without splitting Unicode code points.
- Added regression suites for each of these behaviors; all passed in run #879.

**New open engineering issues:**
- #18 paginated API fallback must pin all pages to one publication generation.
- #19 reconcile source-level catalogue regressions before promotion.
- #20 separate participation mode from geography and eligibility in the data model.
- #21 define evidence-backed verified-empty outcomes across active scraper adapters.

Issues #4–#6 and #9–#17 are closed after implementation and regression verification. Open release work remains in #1, #7, #8 and #18–#21. Existing PR #3 remains unmerged; no new branches were created.

## 4. Current data audit evidence

The candidate and published snapshot remain unchanged by this tranche:

| Measure | Published snapshot | Canonical candidate |
|---|---:|---:|
| Records | 2,887 | 3,869 |
| Sources | 70 | 70 |
| Checksum | Manifest value | Mismatch |

The automated audit in run #656 reported **1,934 quality signals across eight rules**. Signals can overlap and are not a count of unique invalid records.

| Audit rule | Flags |
|---|---:|
| Source/type mismatch | 1,105 |
| Location label/mode conflict | 499 |
| Job-board Internship without title evidence | 106 |
| Non-detail listing URL | 131 |
| Remote tag with Offline mode | 55 |
| Disabled Console.dev records | 26 |
| Microsoft Internship without title evidence | 6 |
| Coursera course URL labelled Certification | 6 |

The candidate still contains only four primary types (Certification, Competition, Hackathon and Internship); Job and Course will appear only after corrected scraper output is generated and accepted.

Other previously observed signals:
- 1,608 records had `missing_runs` equal to 1 or 2; these require lifecycle review, not automatic deletion.
- The 2026-12-19 source health report showed 66 sources with results and 21 empty sources. NPTEL, SWAYAM and Turing require parser/source verification.
- The previous source comparison identified 14 source-count deltas outside configured thresholds. Do not relax the thresholds to make CI green.

## 5. Remaining blockers and next work

1. Execute corrected adapters against a scratch candidate and inspect actual outputs before any canonical update.
2. Re-run the automated audit on that candidate; review each source/type/URL/mode anomaly and explain source-level count deltas.
3. Reconcile old records using the guarded merge/lifecycle process. Do not hand-edit the canonical JSON.
4. Convert individual adapters to `success_empty_verified` only when complete pagination and parser structure are positively verified; an HTTP 200 with zero selector matches is not sufficient.
5. Add source fixtures for remaining adapters, especially Devfolio, Unstop, Internshala, HackerOne, Google Careers and source-specific course providers.
6. Build a labelled classification evaluation set and measure precision/recall for type, geography and participation mode.
7. Make publication atomic from one validated build directory and prove manifest/public snapshot checksum and record-count parity.
8. Complete website query/filter/sort tests against the accepted snapshot.
9. Implement server-side admin sessions, authorization and CSRF protections.
10. Verify the actual production deployment URL with health, catalogue and error-path smoke tests.

## 6. Protected data policy

Do not hand-edit `data/scraped_opportunities.json`, `data/manifest.json`, `data/scraper_health.json`, `public/data/`, or generated seed files to make CI green. Change them only through their owning, guarded pipeline. Preserve dated reports as historical evidence. Never weaken source regression thresholds without item-level evidence and an explicit review record.


## 7. 2026-12-30 live repository audit and implementation update

**Audit date:** 2026-12-30  
**Current branch:** `master` only  
**Latest code verification:** run #1013 on `29cc0df542565593f158f3bd97aaefab877ddff3`  
**Latest documentation update:** `0911e13efa53de2e3caba0e8b64decff73a2ce80`

### CI result for run #1013

Passed: npm install, source freeze check, root/app/API typechecks, Node regression tests, root/app builds, Node data validation, read-only catalogue audit, Python syntax compilation, scraper AST audit and Python unittest discovery (**125 tests passed**).

Failed (release blockers):
- Published-data integrity: canonical dataset has 3,869 records and SHA-256 `9b71ed53c553a52e22b759100794d3f6c25885b210229aed0a9d919a809c7a99`; manifest has 2,887 records and SHA-256 `34630a5447421e27e90c963b0d48c4e8157592814d19e323c9c0b80974450533`.
- Sanity/regression gate: +34% total growth and 13 source-level deltas outside ±50%; thresholds unchanged.
- npm audit still reports 9 vulnerabilities (1 moderate, 6 high, 2 critical); the audit is non-blocking in this workflow but remains a security release blocker.

### Scraper fleet audit and targeted migrations

The static AST audit now reports 103 Python scraper modules, 89 adapter entrypoints, 14 evidence-aware adapters, 23 legacy adapters, 52 high-risk adapters and 60 silent-empty return sites. The exact module inventory is in `docs/engineering/audits/scraper-adapter-static-audit-2026-12-30.json`.

Targeted changes on master:
- Google Careers now distinguishes explicitly titled internships from ordinary jobs/new-grad roles, reports transport/parser failures instead of silently returning empty lists, and emits partial/unverified evidence because one rendered search page is not proof of complete pagination.
- LinkedIn Jobs now reports HTTP blocks separately, rejects non-success HTTP responses, and marks one-page scans partial or empty-unverified. Its HTTP dependency is lazy-loaded so standard-library verification tests do not require the browser/scraper environment.
- SIH is disabled in the multi-source registry, its expired 2026 records are retired from future candidates, and the registry metadata count is corrected. Issue #25 is closed.
- The catalogue audit flags generic FAQ, policy, navigation, search and repository-index URLs, and uses the production URL normalizer for duplicate detection.

### Source and catalogue findings

- Current active source set: 83 unique IDs; compliance register approvals: 1/83. Both scrape workflows and `promote_candidate.py` enforce strict compliance. Publication must remain blocked until source-by-source evidence is reviewed; no source has been marked approved without evidence.
- The record-level comparison of the approved snapshot and candidate found 49 sources with changed counts. Detailed source deltas and up to five candidate-only record samples per source are in `docs/engineering/audits/source-delta-samples-2026-12-30.json`.
- Candidate samples confirm old-data defects for Indeed, Fastweb, Buddy4Study, Microsoft Careers, Himalayas and Remotive. Several parser/type fixes already exist in current adapters, but those changes have not yet been reflected in a regenerated, accepted candidate.
- USAJOBS is wired to the official API and fails closed without `USAJOBS_API_KEY` and `USAJOBS_USER_AGENT`; credentials and a live authenticated run remain operator tasks.

### Current issue and PR state

- Closed this pass: #25 (SIH pause/retirement). Previously closed: #18 and #9–#17.
- Open issues: #1, #7, #8, #19, #20, #21, #22, #23 and #24.
- PR #3 is draft and not mergeable; it is 586 commits behind `master` and one commit ahead. Do not merge it wholesale. Port only still-needed changes after review.
- No live full-source scrape, production URL smoke test, private Blob migration or authenticated USAJOBS run was performed in this audit.

### Next execution order

1. Finish item-level source reconciliation and create a new candidate only from sources with approved redistribution status.
2. Continue converting the highest-volume legacy/high-risk adapters to evidence-aware contracts, starting with Buddy4Study, Fastweb, Microsoft Careers, Himalayas, Internshala and Coursera.
3. Build labelled test fixtures for category, deadline, location, eligibility, URL identity and pagination; require source-level regression tests before enabling each adapter.
4. Reconcile the schema-v2 participation/geography/eligibility fields against a labelled evaluation set.
5. Upgrade dependencies and complete private Blob/auth deployment validation.
6. Re-run full verification, candidate promotion and production smoke tests only after all gates pass.


### Follow-up verification and complete repository inventory

Verification run #1020 on `51641d78fdf74f89188bb060dca2a2bec06531e8` passed all code-quality checks, including the new strict URL gate tests, Node tests, Python tests, typechecks and builds. It still failed only the known published-data integrity and source-regression gates. The Python suite passed (125 tests). The strict URL gate is now invoked by `promote_candidate.py` before any candidate can replace the approved dataset.

The repository tree inventory now records all 354 tracked files in `docs/engineering/audits/repository-file-inventory-2026-12-30.json`; the ownership and review sequence are documented in `docs/engineering/REPOSITORY_MAP.md`. This is a complete file inventory, not a claim of completed manual semantic review of all files.


### Evidence-backed source compliance update

USAJOBS is now the first active source with an approved compliance entry. OPM's official API terms state that Public Data may be copied, stored, reformatted, adapted, analyzed, published and redistributed for lawful commercial or noncommercial use; the review is scoped to public job-announcement data and excludes content separately identified as third-party/IP-restricted. Attribution, official announcement links, retrieval date and clear non-endorsement disclosure are required. The adapter still needs API credentials for a live run. Evidence: [USAJOBS API terms and access request](https://developer.usajobs.gov/apirequest/), [authentication](https://developer.usajobs.gov/guides/authentication), [rate limits](https://developer.usajobs.gov/guides/rate-limiting).

Current source compliance: 1/83 active sources approved; 82 remain unapproved. Strict publication gate remains active.
