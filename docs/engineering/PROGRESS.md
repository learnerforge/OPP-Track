# Engineering progress

**Last audited:** 2026-12-24  
**Branch:** `master` only  
**Current phase:** Phase 1 — data pipeline integrity, with classification fixes in parallel  
**Current implementation commit:** `77520bbd552b55c5b650870a073f357a6647ed46` (candidate-only orchestration, recoverable promotion, immutable public-snapshot API serving, source-health generation binding and legacy writer shutdown).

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

The latest completed verification run is **#837** (run ID `51589087739`), on commit `964ea47cb703f4d23e97957e7c5028b5786fe7f0`.

**Passed on this exact commit:**
- Root, deployed-app and API TypeScript checks.
- Root and deployed-app production builds.
- Node tests: **43 checks** across migrations, edit-storage failures, public dataset integrity and source-health parsing.
- Node data validation and read-only catalogue quality audit.
- Python syntax compilation for every file under `scripts/` and `tests/`.
- Python unittest discovery: **76 tests passed**.
- Source freeze check.

**Engineering changes now covered by tests:**
- Scraper and enrichment writes are candidate-only; direct canonical writes are refused by `run_all.py` and standalone `enrich.py`.
- Candidate runs merge against the verified immutable public snapshot. Both private and public manifests must agree before the baseline is trusted.
- Candidate health reports carry the exact candidate checksum and item count; promotion rejects a mismatched dataset/health pair.
- Candidate promotion has durable backups, a recovery journal, rollback on second-file failure and interrupted-run recovery.
- Full and quick scrape workflows validate candidates, promote only after gates and remain guarded by `ENABLE_DATA_PIPELINE`.
- API catalogue routes serve the same verified immutable public snapshot as the static application, never the mutable canonical candidate. An invalid public pointer or corrupt/missing asset returns HTTP 503.
- Source-health data is exposed only when its count/checksum matches the published generation. The currently stale health report is suppressed rather than attached to the wrong catalogue.
- Edit-store outages fail closed with HTTP 503 rather than being converted into empty overlays.
- Legacy scripts that could bypass candidate gates or write frozen `src/` seed data are disabled or redirected to the verified published snapshot.
- Link/validation reports now inspect the published snapshot and the nine-category taxonomy.
- Operator docs and the landing page state that automated refresh is paused.

**Still failed / release blockers:**
1. Published-data integrity: canonical data has 3,869 records, while the approved manifest and public snapshot describe 2,887. Canonical SHA-256: `9b71ed53c553a52e22b759100794d3f6c25885b210229aed0a9d919a809c7a99`; manifest SHA-256: `34630a5447421e27e90c963b0d48c4e8157592814d19e323c9c0b80974450533`.
2. Python sanity gate: total growth is +34%, outside the configured ±20% threshold, with 13 source-level deltas outside ±50%. Limits have not been weakened.
3. npm audit: **9 vulnerabilities (1 moderate, 6 high, 2 critical)**. The audit step is `continue-on-error`; a successful build does not mean dependencies are clean. See issue #8.
4. Edit storage still uses public Blob access and admin writes are disabled. Private Blob migration and server-side authorization remain in issue #7.
5. The full/quick live scrape-and-publish workflows have not been executed end-to-end; they remain guarded. No production URL or production smoke test has been verified.

Issues #4, #5 and #6 were closed after regression tests passed. Open release work remains in #1, #7 and #8. Existing PR #3 was not merged; its stale branch remains separate from current `master`.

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
