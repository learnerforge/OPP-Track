# Implementation plan

**Authority:** [Master engineering plan](MASTER_PLAN.md). This file is a concise execution index, not a second roadmap.

## Delivery order

1. Data pipeline integrity: source contracts, failure isolation, safe merge, freshness and regression gates.
2. Classification engine: controlled type taxonomy, geography, participation mode, eligibility, evidence and confidence.
3. Publication: one validated build produces canonical snapshot, manifest and public artifact atomically.
4. Website: search, filters, sorting, provenance, deadline clarity, accessibility and mobile usability.
5. Security and deployment: server-side admin auth, production verification, monitoring and rollback.

## Immediate work queue

- [x] Reproduce the original verification failure: canonical/manifest checksum mismatch and unexplained source-level deltas.
- [~] Add conservative `empty_unverified` and `partial` source outcomes; preserve last-known records on incomplete scans.
- [~] Remove synthetic fallback listings and generic URL capture from the audited source adapters; expand the AST guard to all scraper modules.
- [~] Add distinct `Job` and `Course` primary types and correct the Himalayas, Remotive, Coursera, edX, NPTEL and SWAYAM adapters.
- [~] Tighten Fastweb and Buddy4Study detail URL/category extraction; retire Console.dev from the opportunity catalogue.
- [x] Add read-only `audit:data` reporting for source/type, detail URL, duplicate and location/mode anomalies.
- [x] Verify parser, taxonomy and audit code paths with typechecks, builds, 43 Node checks, 76 Python tests and full Python syntax compilation; live data gates remain blocked by the existing canonical/manifest mismatch.
- [x] Make scraping and enrichment candidate-only; resolve merge baselines from a checksum-verified immutable public snapshot.
- [x] Add recoverable two-file promotion with dataset/health checksum binding and failure-injection tests.
- [x] Serve the verified immutable public snapshot through API routes so API and static frontend use the same catalogue generation.
- [x] Bind source-health display to the published dataset checksum and item count; suppress stale health reports.
- [ ] Execute the full candidate scrape and source-level review after the guarded pipeline is explicitly enabled.
- [ ] Re-run the full candidate audit after corrected scrapers execute; reconcile legacy records through the guarded lifecycle, not hand edits.
- [x] Fix API type filtering for Job/Course and intersect rolling + type predicates.
- [x] Refresh API's warm dataset cache when the immutable public manifest changes.
- [x] Bind API source-health display to exact count/checksum; suppress unbound legacy reports.
- [x] Validate active frontend static catalogue filename, count and SHA-256 before rendering.
- [x] Neutralize spreadsheet formula injection in CSV export and fold ICS by UTF-8 octets.
- [x] Validate post-publish health JSON body in both scrape workflows.
- [ ] Pin paginated API fallback requests to one publication generation (issue #18).
- [ ] Reconcile source-level data regressions before promotion (issue #19).
- [ ] Separate participation mode, geography and eligibility fields (issue #20).
- [ ] Implement evidence-backed verified-empty outcomes across adapters (issue #21).
- [ ] Explain every source-level count delta before accepting or rejecting the candidate.
- [ ] Complete a structured source registry with parser version, access method, allowed types/geographies and last-success metadata.
- [ ] Build a labelled classification evaluation set and measure precision/recall by category and participation mode.
- [ ] Enforce artifact parity and checksum verification from one build directory.
- [~] Expand deployed-app/API integration tests; API publication, edit-store and source-health contracts have regression coverage, but end-to-end deployed smoke tests remain.
- [ ] Implement private Blob storage and secure server-side admin sessions (issue #7); remediate npm audit findings (issue #8); then run production smoke tests.

## Execution constraints

Work on `master` only. Do not hand-edit generated data, manifests or public snapshots. Do not weaken quality thresholds without evidence. Update [Progress](PROGRESS.md) and [Requirements matrix](REQUIREMENTS_MATRIX.md) only with verified results. See the master plan for detailed architecture, gates and definition of done.
