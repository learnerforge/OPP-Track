# Engineering progress

**Last audited:** 2026-12-24  
**Branch:** `master` only  
**Current phase:** Phase 1 — data pipeline integrity, with classification fixes in parallel  
**Current implementation commit:** `b2296a41b04dc44726e5cd21b92cd24bb0d42be4` (API edit-store failure handling, regression tests, enrichment write fixes and truthful refresh-state UI).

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

The latest verification run is **#742** (run ID `51583226400`), on commit `b2296a41b04dc44726e5cd21b92cd24bb0d42be4`.

**Passed on this exact commit:**
- Root, deployed-app and API TypeScript checks.
- Root and deployed-app production builds.
- Node migration tests and API edit-storage regression tests.
- Node data validation.
- Read-only catalogue quality audit.
- Python unittest discovery: **59 tests passed**.
- Source freeze check.

The new API regression suite adds 10 checks: a missing blob is treated as empty; valid empty and populated documents are preserved; HTTP 401/403/500/503 and network failures surface as typed errors; malformed document roots and edit maps are rejected. The API routes now return HTTP 503 rather than masking edit-storage failures as an empty overlay. Issue #5 was closed after this test evidence.

The enrichment path also now builds quality-scoring models with schema defaults for older rows and writes valid newline settings in both the enrichment writer and orchestrator writer. The existing candidate-path regression confirms that explicit candidate enrichment does not mutate the approved canonical file. The landing page now accurately states that automated refresh is paused.

**Still failed:**
1. Published-data integrity: the canonical dataset has 3,869 records, but `data/manifest.json` and the immutable public snapshot describe 2,887 records. The canonical SHA-256 is `9b71ed53c553a52e22b759100794d3f6c25885b210229aed0a9d919a809c7a99`; the manifest SHA-256 is `34630a5447421e27e90c963b0d48c4e8157592814d19e323c9c0b80974450533`.
2. Python sanity gate: total catalogue growth is +34%, outside the configured ±20% threshold, with 13 source-level deltas outside ±50%. Do not relax thresholds to obtain a green run.

The npm audit step is configured with `continue-on-error: true`; its green step is not evidence that dependencies are vulnerability-free. The dependency audit remains separately tracked.

The full scrape/publish workflow is intentionally paused and guarded by the `ENABLE_DATA_PIPELINE` repository variable. Do not enable it until candidate isolation, source-level data review and publication gates are complete. No production deployment URL or live production smoke test has been verified.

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
