# OPP-Track master engineering plan

**Status:** Active execution plan  
**Branch:** `master` only  
**Product objective:** A dependable, student-first opportunity discovery catalogue. Data correctness is the release criterion; UI polish is downstream of trustworthy data.

## 1. Product invariants

1. Never publish a partial or unverified scrape as a successful complete run.
2. Never interpret a blocked, timed-out, parser-broken, or empty-without-evidence source as proof that its opportunities disappeared.
3. Preserve source provenance, observed timestamps, original URLs, and enough raw evidence to explain every normalized record.
4. Classification must be explicit and testable: opportunity type, geography, participation mode, eligibility, dates, and confidence.
5. One validated canonical dataset produces every published artifact. The manifest and public snapshot must be generated from the same immutable build.
6. A failed quality gate must stop publication, preserve the last known-good snapshot, and report actionable diagnostics.
7. Keep storage and runtime costs low. Prefer compact JSON snapshots and incremental processing; introduce a database only when measured scale or write-concurrency needs justify it.
8. No secrets in browser bundles, repository history, logs, fixtures, or public artifacts.

## 2. Current baseline and known blockers

The current application is React/Vite under `app/`, serverless API handlers are under `api/`, scraper code is under `scripts/scrapers/`, and the canonical JSON data is under `data/`. Root `src/` and `frontend/` are legacy/frozen paths, not the active deployed application.

Latest inspected baseline at the beginning of the current tranche: `master` at `295a87d7ec0312f3511609f3826cbcd94d5bdc69`. Subsequent commits have added empty/partial source retention, parser relevance checks and location-mode safeguards; see `PROGRESS.md` for current HEAD and CI evidence. The release blockers remain the canonical/manifest checksum mismatch and unexplained source-level candidate deltas. Earlier evidence showed:
- Canonical dataset contained 3,869 records while published manifest/snapshot described 2,887; this is a 982-record publication mismatch.
- A prior source-health report showed 66 sources with results and 21 empty sources; several empty sources require adapter investigation rather than silent acceptance.
- 1,608 records had `missing_runs` of 1 or 2 in the inspected dataset; these are candidates for lifecycle review, not automatic deletion.
- Per-source growth/regression checks failed for some sources. Thresholds must not be relaxed until source-level deltas are explained.
- Browser-side admin authentication was disabled because the previous token mechanism was not secure. Admin writes remain unavailable until server-side authentication is implemented.

These are baseline observations, not permanent counts. Re-run audits before every data-changing release.

## 3. Delivery sequence

### Phase 0 — Repository and documentation control

**Purpose:** remove contradictory instructions before engineering changes.

Tasks:
- Inventory every Markdown document and classify it as active specification, operational runbook, research evidence, historical report, or obsolete duplicate.
- Keep one authoritative master plan and one docs index. Make other active docs link to these rather than maintain competing roadmaps.
- Correct stale architecture, runtime, source-count, branch, database, auth, and deployment statements.
- Preserve historical evidence and dated reports; mark them historical rather than silently rewriting history.
- Delete only documents whose content is fully superseded, has no unique evidence, and has no live inbound references. Record deletions in the docs index and commit message.
- Add a documentation consistency check to CI (links, required ownership/status metadata, and stale-path checks).

**Exit gate:** all Markdown files are inventoried; no active document contradicts the deployed architecture or the five-priority order; all deletions have a documented rationale.

### Phase 1 — Data pipeline integrity (P0)

**Objective:** source failures cannot corrupt the catalogue or masquerade as successful empty results.

#### 1.1 Source registry and contracts
- Create a machine-readable source registry with stable source ID, canonical domain, source type, adapter, allowed geography, expected content types, schedule, rate limits, parser version, and operational owner.
- Define source outcomes: `success_nonempty`, `success_empty_verified`, `blocked`, `timeout`, `network_error`, `parse_error`, `schema_error`, `disabled`.
- Require explicit evidence for `success_empty_verified` (successful fetch, expected page/API structure, valid parse, and confirmed zero relevant records).
- Track last attempt, last successful non-empty run, last verified empty run, parser version, response status, duration, item count, and error fingerprint.

#### 1.2 Fetch and parse isolation
- Separate transport, extraction, normalization, and validation.
- Use bounded retries with exponential backoff and jitter for transient failures only; do not retry deterministic parser/schema failures indefinitely.
- Apply per-host concurrency limits, request timeouts, robots/terms review, and caching/conditional requests where supported.
- Save small, sanitized fixtures for parser regression tests. Do not commit full HTML dumps, cookies, personal data, or large payloads.
- Ensure one source exception cannot terminate unrelated sources.

#### 1.3 Incremental merge and lifecycle
- Stable identity priority: source-native ID, canonicalized URL, then carefully defined fingerprint.
- Canonicalize URLs without deleting meaningful query parameters; preserve original source URL separately.
- Never overwrite a good record with a weaker partial parse. Merge only fields supported by fresh evidence.
- A failed/unavailable source does not increment disappearance counters.
- Missing-run counters advance only after a successful, complete source scan. Apply a conservative multi-run expiry policy and keep an audit trail.
- Detect duplicates within a source and across sources; retain provenance when merging.

#### 1.4 Data quality gates
- Validate required fields, URL scheme/host, date ordering, enum values, source provenance, and record identity.
- Detect implausible source count spikes/drops, sudden category shifts, identical-title floods, malformed URLs, and high null rates.
- Compare source-level deltas against a rolling baseline and emit a review report. Large deltas are quarantined pending explicit approval, not force-accepted.
- Build a quarantine file/report for rejected candidates. Never silently discard records.
- Add deterministic tests for empty, blocked, partial, malformed, duplicate, stale, and source-recovery scenarios.

**Exit gate:** fault-injection tests prove source outages cannot delete data; every source has an explicit outcome; quality gates block suspicious runs; last-known-good data remains intact.

### Phase 2 — Classification engine (P1)

**Objective:** every published opportunity has accurate and explainable category, location, and participation mode.

#### 2.1 Controlled taxonomy
- Primary type: `hackathon`, `competition`, `event`, `internship`, `job`, `scholarship`, `fellowship`, `course`, `certification`, `other`.
- Topic tags are multi-label and separate from primary type (AI/ML, data science, software, cybersecurity, cloud, robotics, space, design, business, etc.).
- Geography: `global`, `india_national`, `india_state`, `india_city`, `country_specific`, `unknown`; store normalized country/state/city separately.
- Participation mode: `online`, `offline`, `hybrid`, `unknown`. Online means remotely joinable from anywhere explicitly allowed by organiser; offline means physical attendance in Bharat for this product's India catalogue; hybrid requires both remote and physical paths to be evidenced.
- Eligibility is structured: degree/education, year, branch/discipline, location, age, experience, citizenship, and other constraints. Unknown is not equivalent to open eligibility.

#### 2.2 Evidence-first classification
- Extract explicit organiser statements before applying keyword rules.
- Use deterministic rules for high-precision signals; use an ML/LLM classifier only as a candidate suggestion layer, never as an unreviewed source of truth.
- Store per-field evidence, method, confidence, classifier/rule version, and review state.
- Use precedence: explicit source statement > structured source field > trusted source-specific rule > generic heuristic > unknown.
- Do not infer online from a virtual platform URL alone or India location from an Indian source domain alone.
- Resolve ambiguous multi-type records with primary type plus secondary tags, not category duplication.

#### 2.3 Evaluation
- Build a manually labelled gold set stratified by source, type, mode, and geography.
- Measure precision, recall, macro-F1, confusion matrix, and unknown/abstention rate per field.
- Add adversarial fixtures (e.g. event page mentioning a hackathon as an example; course with an in-person exam; India organiser offering global online access).
- Set minimum release thresholds only after baseline annotation and agreement review.
- Route low-confidence and conflicting evidence to a review queue.

**Exit gate:** gold-set metrics meet documented thresholds; no record with unknown evidence is falsely promoted to a confident location/mode; taxonomy validation is enforced in ingestion and publication.

### Phase 3 — Canonical publication system (P2)

**Objective:** canonical data, manifest, API and website snapshot are one atomic release.

- Define a single build artifact directory and a versioned publication schema.
- Pipeline: scrape candidates → normalize → deduplicate → classify → validate → lifecycle reconcile → build immutable snapshot → generate manifest/checksum/statistics → verify artifact parity → publish atomically.
- Generate all manifests and public snapshots from the exact same bytes/build ID. Never hand-edit generated manifests.
- Manifest includes schema version, build ID, generated-at timestamp, record count, byte size, checksum, source coverage, quality status, and minimum compatible client version.
- Verify checksum, count, schema, IDs, and data parity between canonical and public artifacts before commit/deploy.
- Use staged publication: upload/build candidate first; switch pointer only after all checks pass. Preserve previous known-good version and provide rollback.
- Add concurrency lock and idempotency so scheduled/manual runs cannot race.
- Keep a publication ledger with commit SHA, source run IDs, classifier version, data diff summary, and approval status.

**Exit gate:** a deliberate manifest mismatch, truncated artifact, stale build, and failed source run all block release; successful release is reproducible and rollback-tested.

### Phase 4 — Website and student usability (P3)

Only after Phase 1–3 gates are stable:
- Build public catalogue on the active `app/` path.
- Search title, organiser, description, tags, location, and skills with robust normalization.
- Filters: primary type, topic, online/offline/hybrid, country/state/city, eligibility, paid/free, deadline window, status, and source.
- Sorting: relevance, newest, deadline soonest, start date, recently updated, and popularity only if a reliable metric exists.
- Show clear deadline, timezone, eligibility, mode, location, fee/prize, organiser, source, last verified time, and application link.
- Distinguish expired, closing soon, upcoming, ongoing, and unknown-date records.
- Preserve filter state in URL; provide pagination or virtualized rendering; meet keyboard and mobile accessibility.
- Explain why a result matched and display source provenance. Provide report-correction action when safe backend workflow exists.
- Do not show fabricated or low-confidence fields as facts.

**Exit gate:** automated tests cover search/filter/sort combinations; accessibility and responsive checks pass; catalogue only consumes validated published snapshots.

### Phase 5 — Security, operations and production (P4)

- Implement server-side admin identity with a supported auth provider, secure session cookies, CSRF protection, role checks, rate limits, audit logs, and least-privilege tokens.
- Keep public read endpoints separate from privileged mutation endpoints.
- Add secret scanning, dependency review, lockfile policy, and supply-chain provenance.
- Define environment separation, deployment previews, production smoke tests, health checks, alerts, and rollback runbook.
- Verify actual Vercel project/root directory, environment variables, domain, API routes, caching headers, and scheduled workflow permissions.
- Run production checks against the real deployed URL only after it is confirmed; do not infer deployment from a successful build.
- Database adoption is conditional: first measure dataset size, write contention, query latency, and operational burden. JSON snapshots remain acceptable while they meet defined service targets.

**Exit gate:** security tests pass; admin mutations require authenticated server-side authorization; production smoke tests and rollback are demonstrated; no deployment claim is made without evidence.

## 4. CI/CD quality gates

Required checks:
1. Formatting, lint, TypeScript, unit tests, and build.
2. Source adapter fixture tests and source outcome contract tests.
3. Normalization/deduplication/lifecycle tests.
4. Classification taxonomy and gold-set evaluation.
5. Canonical dataset schema and quality validation.
6. Publication parity/checksum/manifest checks.
7. Frontend search/filter/sort and accessibility tests.
8. Security/dependency/secret checks.
9. Deployment smoke tests after deployment.

A failed data gate must fail the workflow and must not update the published snapshot. CI must report the exact source/record/rule that failed and attach a compact diagnostic artifact.

## 5. Execution protocol

- Work only on `master`; do not create branches.
- Before modifying a module, inspect its callers, tests, workflow dependencies, and current data contract.
- Make small, reviewable commits. Do not combine broad data rewrites with unrelated UI changes.
- Add tests with every behaviour change; run targeted tests, full local validation, then inspect GitHub Actions.
- Never loosen a gate solely to turn CI green. Change thresholds only with evidence and documented rationale.
- Do not manually edit canonical generated datasets, manifests, public snapshots, or health reports. Use the owning pipeline.
- Keep generated artifacts and storage footprint bounded; avoid adding large raw fixtures or duplicate datasets.
- Update `PROGRESS.md`, `REQUIREMENTS_MATRIX.md`, and relevant runbooks with actual evidence after each tranche.

## 6. Current first implementation tranche

1. Reproduce run #476 failure and capture exact failing job/logs.
2. Reconcile documentation contradictions and create the authoritative docs index.
3. Audit source-level delta report and source registry coverage.
4. Add a machine-readable source outcome contract and tests before changing adapters.
5. Fix the highest-impact broken adapters using saved fixtures and parser tests.
6. Implement guarded publication generation and parity checks.
7. Re-run full CI; publish only when every data gate passes.

## 7. Definition of done

OPP-Track is ready only when all five phases meet their exit gates, CI is green on the exact deployed commit, the published data is reproducible from validated inputs, the live catalogue is verified against that snapshot, and operational rollback/security controls are demonstrated. A green frontend build alone is not completion.
