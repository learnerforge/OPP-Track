# Future Classification and Data Quality Roadmap

**Status:** Planning document — proposed work, not yet implemented  
**Scope:** Opportunity taxonomy, source mapping, record classification, freshness, validation, discovery filters, and publication safety  
**Target:** Incremental implementation on a dedicated feature branch, with reviewed migrations and CI gates

## 1. Purpose

This document defines the work required to make OPP-Track's opportunity classifications consistent, useful to students, and safe to maintain as the source catalogue grows.

The goal is not simply to add more labels. The data model must distinguish what an opportunity *is* from its subject area, delivery mode, eligibility, and lifecycle state. Scrapers, API types, validators, stored data, filters, counts, and documentation must all use the same contract.

This is a roadmap. The findings below describe issues identified during an initial repository review; they are not a claim that every published record has already been audited.

## 2. Current-state findings to resolve

The initial review identified the following confirmed inconsistencies or risks:

1. **Taxonomy mismatch:** `docs/DATA_CONTRACT.md` and `scripts/validate-data.mjs` accept `Hackathon`, `Internship`, `Certification`, and `Competition`. The source registry also declares `scholarship` and `fellowship` source groups. The scraper pipeline must be traced to establish whether and how those source-level labels are mapped before concluding that records are rejected or misclassified.
2. **Jobs and internships are not clearly separated:** broad career sites and job boards are configured under internship sources. A source-level label is not sufficient evidence that every scraped record is an internship.
3. **Events are not a first-class category:** the current source registry does not provide a dedicated event category for conferences, workshops, seminars, meetups, webinars, or student tech fests.
4. **Competition is broad:** the category does not consistently express whether an item is a coding contest, research challenge, innovation challenge, quiz, or another competition format.
5. **API typing is weak:** `api/_lib/types.ts` currently represents the record type as a generic string rather than a shared constrained type.
6. **Freshness metadata is incomplete:** `last_verified` is absent from the required-field list in the data contract and validator, although it is important for determining whether an opportunity is still valid.
7. **Expired records can pass validation:** expiry is not currently a universal hard failure. This needs lifecycle-aware handling rather than indiscriminately deleting records.
8. **Documentation and data counts can drift:** the data contract contains an older validated-record count than the later published catalogue count.
9. **Quality scoring needs review:** a missing deadline can be legitimate for rolling opportunities, but the current scoring approach may penalize those records even when the contract allows an empty deadline.
10. **Location classification is heuristic:** inferred Online, Hybrid, Offline, or Unknown values need provenance and should not be presented as verified facts without evidence.

### Important distinction

The above are schema, pipeline, and quality-control findings. A complete semantic audit of every published record has not yet been performed. Do not bulk-change existing records based only on their source's configured type.

## 3. Proposed canonical taxonomy

Use a controlled primary category for the opportunity's actual purpose. Keep subject/domain and delivery mode in separate fields.

### 3.1 Primary categories

Proposed canonical values:

| Canonical category | Definition | Examples |
|---|---|---|
| `Job` | Paid or unpaid employment role that is not explicitly a structured internship | Full-time, part-time, contract, graduate role |
| `Internship` | Time-bounded practical work experience explicitly described as an internship | Summer internship, research internship |
| `Hackathon` | Time-bounded collaborative build event, usually involving a submission or demo | Campus hackathon, online hackathon |
| `Competition` | Competitive challenge that is not primarily a hackathon | Coding contest, data challenge, quiz, innovation contest |
| `Event` | Learning, networking, or community gathering without a required competitive submission | Conference, workshop, meetup, seminar, webinar, tech fest |
| `Scholarship` | Financial support for education, study, or training | Merit scholarship, need-based scholarship |
| `Fellowship` | Selective cohort, placement, or funded development programme | Research fellowship, leadership fellowship |
| `Research` | Research opportunity, programme, or call that is not better represented as an internship or fellowship | Research assistant opportunity, funded research call |
| `Certification` | Assessment or credential leading to a recognised certificate or credential | Professional certification exam |
| `Course` | Structured learning programme that does not primarily award a formal certification | Course, bootcamp, training programme |
| `Entrepreneurship` | Startup support, grants, incubators, accelerators, or founder programmes | Incubation call, startup grant |
| `Volunteering` | Volunteer, ambassador, or community contribution opportunity | Student ambassador, open-source volunteer programme |

**Classification rule:** choose the category based on the opportunity's actual terms, not the source website, URL, or scraper module. If evidence is insufficient, assign a review state rather than guessing.

### 3.2 Secondary dimensions

Do not create a separate primary category for every technology or student branch. Use independent fields:

- **Domains:** AI/ML, Data Science, Computer Science, Software Engineering, Web Development, Cybersecurity, Cloud/DevOps, Robotics, Space, Electronics, Design, Business, Finance, Research, General, and other controlled values as needed.
- **Format:** online, offline, hybrid, or unknown.
- **Work mode:** remote, on-site, hybrid, or not applicable. Keep this distinct from event format.
- **Compensation:** paid, unpaid, stipend, prize, scholarship/funding, or unknown; include amount and currency only when explicitly sourced.
- **Eligibility:** education level, year/semester, discipline, institution/geography, age limits, experience, and other explicit requirements.
- **Timing:** application deadline, start date, end date, duration, event dates, and timezone where relevant.
- **Lifecycle:** open, upcoming, ongoing, closed, expired, cancelled, or unknown.
- **Verification:** last verified timestamp, verification method, source URL, and confidence/review state.

### 3.3 Avoid category proliferation

- A machine-learning hackathon is `Hackathon` with domain `AI/ML`.
- A data-science coding contest is `Competition` with domain `Data Science`.
- A machine-learning workshop is `Event` with domain `AI/ML`.
- A paid software engineering internship is `Internship`, not `Job`.
- A full-time software engineer vacancy is `Job`, not `Internship`.
- A funded research cohort may be `Fellowship`; an advertised research assistant role may be `Research` or `Job`, depending on its terms.

## 4. Data contract and implementation design

### 4.1 One source of truth

Create a shared taxonomy definition that can be consumed by the application, API, scraper validation, and data validation. Avoid maintaining separate, manually duplicated category lists.

Implementation options should be evaluated against the current project architecture:

- A JSON taxonomy file with generated or imported TypeScript types; or
- A shared TypeScript module plus a generated/consumed representation for Python scrapers.

The chosen approach must prevent silent drift between TypeScript and Python. If code generation is used, CI must verify generated files are up to date.

### 4.2 Record schema additions

Proposed fields, subject to compatibility review:

| Field | Purpose | Requirement |
|---|---|---|
| `type` | Canonical primary category | Required; controlled enum |
| `domains` | Subject areas | Optional initially; controlled list |
| `format` | Online/offline/hybrid event format | Optional; controlled enum |
| `work_mode` | Remote/on-site/hybrid role mode | Optional; controlled enum |
| `lifecycle_status` | Current opportunity state | Required after migration |
| `last_verified` | Last successful verification timestamp | Required for active/upcoming records |
| `verification_status` | Verified, stale, needs_review, unavailable | Required after migration |
| `classification_confidence` | High, medium, low, or manual_review | Optional but recommended |
| `classification_reason` | Short explanation for non-obvious/manual classifications | Recommended for reviewed records |
| `source_type` | Original source registry label | Preserve for traceability |
| `source_url` | Original listing/source page when different from canonical link | Recommended |

Do not make every proposed field mandatory in one breaking release. Introduce fields in stages, backfill existing data, then tighten validation.

### 4.3 Source mapping versus record classification

Maintain two distinct concepts:

1. **Source configuration:** what kinds of records a source is expected to provide.
2. **Record classification:** what a specific opportunity actually is.

A source may provide multiple categories. Source configuration should therefore support an allowed category set or an explicit mapping, not assume one source equals one category.

For each scraper:
- Preserve the raw source label and source identifier.
- Normalize known aliases through a central mapping.
- Inspect title, description, eligibility, programme details, and canonical source page before assigning the record category.
- Mark ambiguous items for review.
- Never convert every record from a broad job board to `Internship` automatically.

## 5. Record audit and migration plan

### Phase 0 — Baseline and inventory

- Capture the current published dataset, manifest, counts, and checksums.
- Record the current branch and commit used for the audit.
- Produce a histogram by primary category, source, lifecycle state, missing metadata, and domain.
- Trace every scraper's source type through parsing, normalization, deduplication, and serialization.
- Identify whether scholarship/fellowship records are mapped, rejected, or emitted with unsupported values.
- Sample records from every source and every category before defining automated migration rules.

**Deliverable:** reproducible baseline report and source-to-record mapping table.

### Phase 1 — Approve taxonomy and contract

- Review the proposed categories and definitions.
- Add canonical enum values and controlled secondary dimensions.
- Update the data contract, API types, scraper models, validator, frontend filters, and documentation from the same definition.
- Define a versioned migration strategy.
- Add explicit handling for unknown and needs-review classifications.

**Exit criteria:** all components agree on the same category values; invalid categories fail tests; unknown values are not silently coerced.

### Phase 2 — Build a classification audit

For every existing record, evaluate:
- Primary category against title, description, eligibility, deliverables, and official source page.
- Domain tags against the actual subject.
- Whether an internship is actually a job, course, fellowship, or research programme.
- Whether a competition is actually a hackathon or non-competitive event.
- Whether an event is still upcoming, ongoing, cancelled, or finished.
- Whether the official URL resolves to the intended opportunity.

Use deterministic rules only where evidence is strong. Route ambiguous records to a review queue.

**Deliverable:** record-level audit output containing record ID, old category, proposed category, evidence/reason, confidence, and review decision.

### Phase 3 — Migrate existing records safely

- Preserve stable record IDs and canonical links.
- Do not delete records merely because their category is unsupported.
- Apply reviewed mappings in a versioned migration script, not an undocumented one-off edit.
- Keep a migration log with old and new values.
- Retain source metadata for traceability.
- Recompute category counts, filters, search facets, and any cached summaries.
- Make migration idempotent and testable on a copy of the dataset.
- Provide a rollback path to the pre-migration snapshot.

**Exit criteria:** no unreviewed bulk reclassification; no lost records; migration is repeatable; counts reconcile before and after.

### Phase 4 — Expand source coverage

Prioritise sources by student value, reliability, officialness, and ability to verify listings.

Potential source groups to research and validate:
- **Events:** university event calendars, official conference/workshop pages, developer communities, technology associations, and verified event platforms.
- **Jobs:** company career pages and reputable job boards with filters that distinguish employment types.
- **Scholarships/fellowships:** official government, university, foundation, and programme pages.
- **Research:** university labs, research centres, funded programmes, and official research calls.
- **Entrepreneurship:** incubators, accelerators, grants, startup challenges, and government startup programmes.
- **Volunteering:** official student ambassador, community, and open-source programmes.

Do not add a source solely to increase record count. Each source needs ownership, expected categories, parsing rules, rate-limit awareness, terms/robots review, and a verification strategy.

### Phase 5 — Freshness and lifecycle management

- Define a per-source refresh interval based on how quickly its listings change.
- Set `last_verified` only after a successful check; do not treat scrape time as proof that the opportunity is still open.
- Distinguish HTTP reachability from actual opportunity validity.
- Detect expired deadlines, cancelled events, closed applications, and unavailable pages.
- Support rolling opportunities without deadlines explicitly.
- Preserve historical records only if the product has a clear archive policy; exclude them from active discovery by default.
- Add stale-record thresholds and a visible last-verified date where useful.

Suggested lifecycle logic:
- Deadline in the future and applications open: `open`.
- Event/programme start date in the future: `upcoming`.
- Within the active date range: `ongoing`.
- Deadline passed or official source says closed: `expired` or `closed`.
- Official cancellation notice: `cancelled`.
- Insufficient or contradictory evidence: `unknown` or `needs_review`.

A missing deadline must not automatically mean expired. A record with no deadline should be marked rolling only when the source supports that interpretation.

## 6. Validation and quality gates

Add automated tests for:

### Schema and taxonomy
- Every record has a supported canonical primary category.
- Secondary dimensions use approved values.
- Source labels are not accidentally emitted as canonical categories.
- Required timestamps use a consistent timezone-aware format.
- Unknown classifications are explicitly marked for review.

### Classification
- A job-board source can produce both `Job` and `Internship` records.
- Hackathon, competition, and event examples remain distinct.
- Scholarship and fellowship examples map to their correct categories.
- Ambiguous examples are flagged rather than guessed.
- Migration preserves record IDs and does not create duplicates.

### Freshness and lifecycle
- Expired deadlines are detected.
- Rolling opportunities are handled explicitly.
- Cancelled and closed records are not shown as open.
- Missing or stale `last_verified` values trigger warnings or review according to policy.
- A failed source request does not falsely refresh verification timestamps.

### Data integrity and publication
- Manifest checksums match the exact published data files.
- Record counts reconcile with category and lifecycle aggregates.
- Duplicate fingerprints and duplicate canonical URLs are reviewed.
- Required links use valid HTTP(S) URLs.
- Link checking is run as a separate network-dependent gate where appropriate.
- Large record-count changes require an explainable source-level diff.
- Candidate data is not published when integrity, classification, or critical freshness gates fail.

Do not weaken a failing gate merely to make CI green. Fix the underlying data or document an explicitly approved exception.

## 7. Application and discovery updates

After the data contract is stable:

- Add primary-category filters for all approved categories.
- Add domain and format filters as independent facets.
- Add role-specific filters such as compensation, work mode, duration, and experience for jobs/internships.
- Add event-specific filters such as event date, venue/location, format, and registration deadline.
- Add scholarship/fellowship filters for eligibility, funding, and programme duration.
- Display lifecycle status and last-verified date clearly.
- Ensure search terms, URL query parameters, result counts, and pagination use the same filter semantics.
- Update category cards, dashboard metrics, empty states, and mobile layouts.
- Avoid presenting inferred values as verified facts; indicate unknown values honestly.

## 8. Documentation to keep in sync

When implementation begins, update these areas together:

- `docs/DATA_CONTRACT.md` — canonical fields, enums, lifecycle, freshness, examples.
- `scripts/scrapers/sources.json` — source metadata and expected categories.
- Scraper model and normalization modules — mapping and record-level classification.
- `scripts/validate-data.mjs` and Python validation — shared rules and parity tests.
- `api/_lib/types.ts` — strict API types.
- Frontend filters and opportunity cards — new categories and facets.
- README and contributor documentation — how to add sources and test classifications.
- Data manifest and generated catalogue — regenerated only through the approved pipeline.

Remove hard-coded catalogue counts from documentation where possible. Generate counts from the current validated dataset or label them with a precise snapshot date.

## 9. Suggested delivery sequence

| Priority | Workstream | Reason |
|---|---|---|
| P0 | Trace scraper mappings and resolve taxonomy/validator contract | Prevent invalid or misleading category data |
| P0 | Repair published manifest integrity and establish a clean baseline | Publication cannot be trusted without integrity |
| P0 | Add lifecycle and freshness validation | Prevent stale opportunities being presented as open |
| P1 | Add shared taxonomy and strict API/scraper types | Prevent future schema drift |
| P1 | Audit and migrate existing records | Improve current catalogue correctness |
| P1 | Add Job, Event, Scholarship, Fellowship and other approved categories | Cover important student opportunity types |
| P2 | Add domain and role/event-specific facets | Improve discovery without category explosion |
| P2 | Expand and monitor official sources | Improve coverage and reliability |
| P3 | Add classification review tooling and source reliability metrics | Make ongoing maintenance scalable |

## 10. Release checklist

A taxonomy/data-quality release is ready for review only when:

- [ ] Taxonomy definitions and examples are approved.
- [ ] Scraper source mappings have been traced end to end.
- [ ] API, frontend, scraper, and validator use the same canonical categories.
- [ ] Existing records have an audit report; uncertain records are flagged.
- [ ] Migration is idempotent, tested, reversible, and preserves IDs.
- [ ] Expired, closed, cancelled, rolling, and unknown records are handled correctly.
- [ ] Active records have meaningful verification metadata.
- [ ] Category counts and lifecycle counts reconcile with the dataset.
- [ ] Duplicate, malformed-link, and source-growth checks pass or have documented exceptions.
- [ ] Manifest checksum and published data integrity checks pass.
- [ ] Frontend filters, search, counts, and mobile views are tested.
- [ ] Documentation and examples match the released implementation.
- [ ] CI passes on the exact candidate commit.
- [ ] A rollback snapshot is available.

## 11. Non-goals and safety rules

- Do not classify an opportunity based only on the source website's name.
- Do not assume every listing from an internship source is an internship.
- Do not silently map unsupported categories to `Competition` or another catch-all.
- Do not delete valid rolling opportunities because they lack a deadline.
- Do not mark a record verified merely because a scraper ran successfully.
- Do not publish a candidate dataset with a failing manifest checksum.
- Do not mass-reclassify records without record-level evidence and a migration log.
- Do not prioritise raw record volume over relevance, correctness, and freshness.

## 12. Definition of done

OPP-Track's classification and data-quality work is complete when every published opportunity has a valid canonical category, meaningful lifecycle state, traceable source, and appropriate verification metadata; ambiguous records are reviewable; the application exposes consistent filters; and the full ingestion-to-publication pipeline enforces the same contract with passing integrity and regression checks.

---

**Maintenance note:** Update this roadmap as decisions are approved and work is completed. Mark implemented items with links to the relevant PRs, tests, and migration reports. Do not change the status at the top to “implemented” until the corresponding code and data changes have shipped.
