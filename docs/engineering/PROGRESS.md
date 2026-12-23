# Engineering progress

**Last audited:** 2026-12-23  
**Branch:** `master` only  
**Current phase:** Phase 1 — data pipeline integrity, with classification fixes in parallel  
**Current implementation commit:** `67aeb69bca3ebbbf36be23894097ebe0059a04e3` (fail-closed scraper validation); documentation update follows.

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

The latest inspected workflow run associated with the 2026-12-23 documentation refresh was **#717** (run ID `51246579910`). Its job summary still shows passing typechecks, tests, builds, Node validation, catalogue audit and Python unittest discovery, with failures at published-data integrity and the Python sanity gate. The npm audit step remains non-blocking by workflow configuration.

The fail-closed validation commits were pushed after that run. No workflow run has yet been returned for commit `67aeb69bca3ebbbf36be23894097ebe0059a04e3`; therefore the new regression tests and orchestrator integration are **not yet CI-verified**.

Security findings are recorded separately in `SECURITY_DEPENDENCY_AUDIT.md`. The inspected npm audit output reported 9 findings (2 critical, 6 high, 1 moderate), including Vite 6.4.3 and several vulnerable transitive dependencies. No dependency upgrade is claimed.


Verification run **#704**, run ID `50646673179`, commit `8ca850b7`: **failed only at the two data release gates**.

Passed:
- Root TypeScript check.
- Active app TypeScript check.
- API TypeScript check.
- npm tests.
- Root and active app builds.
- Node data validation.
- Python unittest discovery: **55 tests passed**.
- Read-only catalogue audit executed successfully (1,934 diagnostic signals).\n- Publication recovery regression test passed: a matching canonical hash with incomplete public artifacts now triggers repair instead of an idempotent early-return deadlock.\n- Verified-empty outcome contract is tested: evidence, parser version, page count and successful HTTP status are mandatory; only verified empty scans advance missing-record lifecycle.

Failed:
1. Published data integrity: `data/manifest.json` SHA-256 does not match the canonicalized dataset.
2. Python sanity gate: canonical candidate has 3,869 records against the published baseline of 2,887 (+34%), outside the configured ±20% threshold; multiple source deltas remain outside ±50%.

Run: https://github.com/learnerforge/OPP-Track/actions/runs/50646673179

The latest commit after that run changed documentation only. No production deployment or live production smoke test has been verified.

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
