# Source delta and ingestion defect audit

**Audit date:** 2026-12-20  
**Baseline:** published snapshot `opportunities.34630a54.json` (2,887 records)  
**Candidate:** `data/scraped_opportunities.json` (3,869 records)  
**Scope:** read-only comparison of the current canonical dataset against the last published snapshot, plus source adapter inspection. No dataset records were changed.

## 1. Count reconciliation

| Measure | Published baseline | Current canonical | Delta |
|---|---:|---:|---:|
| Records | 2,887 | 3,869 | +982 (+34.0%) |
| Sources | 70 | 70 | 0 |
| Manifest checksum | 34630a54… | Does not match canonical | Integrity failure |

Largest source changes:

| Source | Baseline | Candidate | Change | Initial assessment |
|---|---:|---:|---:|---|
| Unstop | 611 | 866 | +255 (+42%) | Under threshold; still sample for duplicates and event eligibility |
| Fastweb | 130 | 277 | +147 (+113%) | Scholarship source; candidate records incorrectly show Internship |
| Microsoft Careers | 81 | 170 | +89 (+110%) | Adapter substring filter captures `international` as `intern` |
| LinkedIn Jobs | 57 | 145 | +88 (+154%) | Listing-card expansion; audit job detail URLs and relevance |
| Heap Heap Hurray | 317 | 253 | -64 (-20%) | Below configured source threshold; inspect source health |
| Indeed | 1 | 64 | +63 | Candidate contains search, resume-upload and salary pages, not only individual jobs |
| Buddy4Study | 75 | 136 | +61 (+81%) | Candidate records show Certification despite scholarship/fellowship URLs |
| Himalayas | 30 | 90 | +60 (+200%) | Adapter hardcodes every record as Internship, including senior jobs |
| Internshala | 63 | 115 | +52 (+83%) | Inspect individual listing relevance, expired listings and location evidence |
| edX | 50 | 100 | +50 (+100%) | Courses are labelled Certification; course vs credential semantics need review |
| Console.dev | 7 | 26 | +19 (+271%) | Developer tools/beta products are not opportunities under current taxonomy |
| Devfolio | 19 | 35 | +16 (+84%) | Inspect source query and listing status |
| Google Careers | 17 | 31 | +14 (+82%) | Sample locations and role eligibility |
| HackerOne | 15 | 27 | +12 (+80%) | Bug bounty programs are classified as Competition; validate taxonomy fit |
| Coursera | 9 | 20 | +11 (+122%) | Course/specialization/professional-certificate distinction needed |
| Remotive | 10 | 17 | +7 (+70%) | Remote-only job source records contain Internship type and Offline mode in candidate |

These are source-count deltas, not proof that every additional record is invalid. Source-level acceptance must be based on item-level evidence.

## 2. Confirmed candidate-record defects

Representative new records were inspected from the candidate dataset:

| Source | Candidate record example | Observed defect |
|---|---|---|
| Fastweb | USTA Foundation College Success Scholarship | Type is `Internship`; URL and source indicate scholarship |
| Buddy4Study | IndiaAI Research Fellowships for PhD Students 2026 | Type is `Certification`; URL and title indicate fellowship |
| Microsoft Careers | Finance Director, Consumer Sales Finance…International Emerging Markets | Type is `Internship`; role is a director position |
| Indeed | Upload your resume | Not an individual opportunity |
| Indeed | Alpharetta jobs / Veeam Software jobs in Alpharetta | Search/category page rather than a specific job detail |
| Indeed | Customer Experience Intern salaries… | Salary page rather than an opportunity |
| Himalayas | Principal ASIC Physical Design Engineer | Senior role labelled `Internship` |
| Remotive | Payments Operations Specialist | Regular job labelled `Internship`; source is a remote-job board |
| Remotive | Customer Service Representative | Candidate mode is `Offline` despite source being a remote-job board |

The candidate also contains global and US-only opportunities. The product must explicitly distinguish global online eligibility from country-restricted remote work; “remote” does not mean “available worldwide”.

## 2.2 Location and participation-mode consistency

The candidate has 1,317 `online`, 1,145 `offline`, 544 `hybrid` and 863 `unknown` values in `location_mode`. The `location` field is overloaded: common values include `Online` (1,740 records), `Offline` (734), `US` (278), `Various` (228), `India` (144), and actual cities/states. It therefore mixes participation mode, country, city and placeholder text.

A targeted audit found:
- 55 records tagged `remote` but classified `offline`, including Remotive and Himalayas jobs.
- 483 records with `location="Online"` but `location_mode="hybrid"`.
- 54 records with `location="Unknown"` but `location_mode="offline"`.

These are inconsistency signals requiring item-level evidence, not automatic proof that every record is wrong. The next schema/classification work must separate `participation_mode` from `country`, `state`, `city`, `venue` and source-provided candidate-region restrictions. Do not overload `location` with mode labels.

## 3. Adapter-level findings

### 3.1 Microsoft Careers — confirmed parser filter defect

`scripts/scrapers/microsoft_careers.py` selects sitemap slugs with:

```python
if "intern" not in slug.lower():
    continue
```

This substring test matches the word `international`. The candidate includes a director role whose slug contains “International Emerging Markets”, demonstrating a false positive. **Implemented:** the adapter now uses the shared token-aware `is_internship_slug()` helper and has regression fixtures for:
- `research-intern` — accepted;
- `internship-opportunities` — accepted;
- `international-emerging-markets` — rejected;
- `finance-director` — rejected;
- `senior-engineer` — rejected.

Do not infer student eligibility solely from a matching slug.

### 3.2 Indeed — confirmed permissive link extraction

`scripts/scrapers/indeed.py` falls back from job-specific selectors to the first generic anchor in a card. This can capture resume, salary and search/category pages. **Implemented:** the generic-anchor fallback and synthetic search-page fallback were removed. The adapter now accepts only `/viewjob` or `/rc/clk` URLs with a `jk` identifier and requires an explicit internship title. Shared URL validation has dependency-free regression tests.

### 3.3 Himalayas — confirmed type overgeneralization

`scripts/scrapers/himalayas.py` reads a general remote-jobs API but sets `type="Internship"` for every returned role. **Implemented:** the adapter now classifies explicit internships as `Internship` and other individual remote job records as `Job`, using structured `employmentType` first and title evidence second. Its 30-item/page cap raises `ScrapePartial`, allowing observed records to merge while retaining unseen prior records. Shared type predicates are covered by tests.

### 3.4 Remotive — confirmed type overgeneralization

`scripts/scrapers/remotive.py` reads a general remote-jobs API but sets `type="Internship"` for every job. **Implemented:** the adapter now classifies explicit internships as `Internship` and other individual remote job records as `Job`, using structured `job_type` first and title evidence second. Remote opportunities are marked Online and candidate-region restrictions remain in notes. API/item caps raise `ScrapePartial`.

### 3.5 LinkedIn Jobs — token-aware internship filtering

The LinkedIn adapter previously used a substring check for `intern`, which could accept unrelated titles containing “international”. **Implemented:** it now uses the shared explicit internship-title predicate. Apprenticeship-only and generic job titles are not silently mapped to Internship.

### 3.6 Fastweb and Buddy4Study — data/code mismatch

Current adapter code assigns `Scholarship` for Fastweb and Buddy4Study. The current canonical candidate contains records from these sources with Internship and Certification types respectively. This suggests stale or legacy-normalized records in the canonical dataset, or that the candidate was produced by older adapter code. Before reclassification, trace record provenance and compare the latest source-run output. Do not bulk-rewrite records based on source name alone.

### 3.7 Console.dev — source/product mismatch

The adapter extracted developer tools and beta releases and labelled them Certification. These are software products/resources, not learning opportunities or credentials. **Implemented:** `Console.dev` has been removed from the active `SCRAPERS` registry. Existing records will age out through the normal three-complete-run lifecycle; they have not been hand-deleted from canonical data.

### 3.8 Empty results — confirmed pipeline lifecycle risk

Legacy adapters commonly catch HTTP, status and parser errors and return `[]`. The orchestrator previously treated every `[]` as a healthy empty scan, allowing missing-run counters to advance and the regression gate to interpret parser failure as source disappearance.

A conservative fix now classifies all empty lists as `empty_unverified`, and capped/incomplete scans as `partial`. Both preserve unseen last-known records and do not advance missing-run counters. No adapter is yet permitted to claim `success_empty_verified` without explicit evidence.

## 4. Implemented guard change in this tranche

- `run_scraper` and `run_multi_source_scraper` classify empty lists as `empty_unverified`.
- `merge_with_previous` receives these sources as unavailable, so their missing-run counters do not advance.
- The sanity gate treats `empty_unverified`, timeout, network, parse and schema outcomes as unavailable rather than regressions.
- Added regression tests for empty-unverified source retention and sanity-gate handling.

This guard prevents destructive false absence. It does not repair individual parsers or prove that any empty source was successfully checked.

## 5. Required next work

1. Confirm the latest CI run passes all new parser, taxonomy and no-placeholder regression tests.
2. Reconcile Fastweb and Buddy4Study candidate records against corrected adapter output and source evidence.
3. Decide whether Console.dev should be retired from the opportunity catalogue or moved to a separate resource catalogue.
4. Audit remaining adapters for generic fallback records, hardcoded types, capped scans and silent `[]` returns.
5. Add explicit verified-empty criteria; do not classify a 200 response with zero selector matches as verified empty.
6. Re-run source-level deltas and full CI before publication.

## 6. Non-actions

- No source-count threshold was loosened.
- No canonical data, manifest or public snapshot was edited.
- No candidate records were deleted or bulk reclassified.
- No production deployment was attempted.


## 7. Additional adapter hardening (2026-12-20)

### 7.1 Synthetic fallback records removed

A repository-wide adapter review found generic category-page placeholders being appended whenever a scrape returned no records. These records were indistinguishable from real opportunities and converted parser outages or selector drift into apparently successful listings. The fallback records have been removed from these adapters:

- AIESEC, Forage, Mitacs, USAJobs, YC Jobs, NSF REU
- Flipkart, JPMorgan, DAAD RISE, Wellfound, Goldman Sachs, Handshake
- Apple Jobs, Amazon Jobs, Meta Careers, Google Careers
- NASA Internships, CERN Internships, Virtual Internships, ScholarshipOwl
- Microsoft Careers and Fastweb

Non-200 responses in Apple and Amazon now return an empty result rather than a synthetic opportunity. Under the source outcome contract, an empty result is `empty_unverified`; previous records are retained and missing-run counters do not advance. This is intentionally conservative: it prevents a placeholder from being presented as a real opening, but it does not yet prove that these adapters can distinguish a healthy zero-result page from a parser failure.

A new AST-based test scans every Python scraper module and fails if an `if not items` branch appends a generic `ScrapeItem`. This is a regression guard, not a complete semantic proof of adapter quality.

### 7.2 LinkedIn generic URL fallback removed

LinkedIn now accepts only individual `/jobs/view/<id>` URLs, rejects generic search/company/navigation links, and no longer manufactures a generic “LinkedIn Internships” listing when parsing returns no cards. Dependency-free tests cover accepted and rejected URL patterns.

### 7.3 Location inference tightened

- City/country mentions and “university students” eligibility are no longer treated as evidence of physical attendance.
- Only explicit offline indicators (including the literal Offline label), on-site/in-person wording, or venue evidence infer offline mode.
- Explicit Online and Hybrid indicators remain supported.
- Unknown remains the result when the source does not provide enough evidence.

This is a rule-level improvement, not a full correction of the existing 3,869-record candidate. The current dataset still contains mixed and conflicting values and requires a labelled evaluation set and versioned location schema.


### 7.4 Course-provider classification tightened

The taxonomy now distinguishes `Course` from `Certification` and `Job` from `Internship`.

- Coursera maps structured professional-certificate products to `Certification`, and courses, specializations and guided projects to `Course`; degree products are excluded.
- edX, NPTEL and SWAYAM course listings are now `Course` records.
- Himalayas and Remotive now use `Internship` only when structured employment type or title explicitly supports it; otherwise their individual job-board listings are `Job`.
- The nine-category enum is enforced in the scraper model, Node validator and Python sanity gate. The app's type filter is data-driven and will surface the new categories automatically.
- Dependency-free tests cover the new Job/Course mappings.

These are forward-ingestion fixes. Existing canonical records have not been bulk edited. Source-level reconciliation must run through the guarded pipeline and be reviewed before publication.


## 8. Automated catalogue audit evidence

The read-only `scripts/audit_catalogue.py` is now run in the verification workflow through `npm run audit:data`. It does not edit canonical or published files and does not make CI fail by itself; it reports evidence for the blocking gates and subsequent remediation.

Verification run **#704** (commit `8ca850b7`) audited the unchanged 3,869-record candidate and reported:

| Signal | Records flagged |
|---|---:|
| Source/type mismatch | 1,105 |
| Location label/mode conflict | 499 |
| Job-board Internship without title evidence | 106 |
| Non-detail listing URL | 131 |
| Remote tag with Offline mode | 55 |
| Disabled Console.dev source | 26 |
| Microsoft Internship without title evidence | 6 |
| Coursera course URL labelled Certification | 6 |
| **Total quality signals** | **1,934** |

Signals can overlap; 1,896 is not a count of unique bad records. These are diagnostic flags requiring review, not permission to delete or bulk-reclassify records. The current dataset still has only four observed primary types (Certification, Competition, Hackathon and Internship); the new Job and Course categories will appear only after corrected scraper output is generated and accepted.


### 7.5 Matched-record field preservation

The merge stage previously preserved lifecycle timestamps and location mode but replaced the rest of a matched record with the latest parse. A parser that returned an empty deadline, eligibility, location, organizer, prize pool or duration could therefore erase a previously populated value.

**Implemented:** `preserve_last_known_fields()` now retains prior non-empty values when the new parse contains empty/unknown placeholders, merges tags additively, and still allows current non-empty fields and corrected primary types to replace old values. A regression test covers deadline, eligibility, location/mode, organiser, prize pool, participants, duration, notes, tags and a corrected type.

This is a conservative interim policy. Adapters do not yet provide field-level explicit-clear evidence; a future schema should distinguish “not observed”, “verified absent” and “explicitly cleared”.


### 7.6 Explicit verified-empty outcome

The source contract now has a distinct `success_empty_verified` outcome, represented by `ScrapeEmptyVerified`. It requires non-empty evidence, a parser version, at least one page checked and a successful HTTP status. Both built-in and multi-source runners capture those fields in the health report.

Unlike `empty_unverified`, `success_empty_verified` is not treated as unavailable: prior unseen records may advance through the normal three-complete-run retirement lifecycle. No current adapter has been converted to emit this status yet; all legacy empty lists remain `empty_unverified`. This avoids turning an unverified zero into destructive deletion.


---

## 8. Reconciliation refresh — 2026-12-28

A second read-only comparison was generated using the production `normalize_link()` identity semantics from `scripts/scrapers/base.py`. Unlike naive URL normalization, this preserves identity-bearing query parameters (for example, SIGNATE's `competition=<id>`) and fragments, while stripping only known tracking parameters.

Machine-readable report: [source-delta-2026-12-28.json](audits/source-delta-2026-12-28.json).

| Measure | Published snapshot | Candidate | Delta |
|---|---:|---:|---:|
| Records | 2,887 | 3,869 | +982 (+34.0%) |
| Added stable source/link IDs | — | 2,060 | +2,060 |
| Removed stable source/link IDs | 1,078 | — | -1,078 |
| Existing IDs with changed substantive fields | — | 1,809 | 1,809 changed |
| Candidate duplicate URL groups under production normalization | — | 0 | 0 |

The 1,809 changed records include `location_mode` changes on all 1,809 matched records, plus changes in location, deadline, title, eligibility, notes, tags, participants, prize pool, duration and organizer. This is a major source-data/classification delta and must not be treated as harmless metadata churn.

The candidate catalogue audit currently reports 1,934 quality signals across eight rule families:
- 1,105 source/type mismatches.
- 499 location/mode label conflicts.
- 131 non-detail listing URLs.
- 106 job-board internships without explicit internship-title evidence.
- 55 records with remote tags but Offline mode.
- Additional Microsoft/Coursera-specific classification mismatches.

The corrected normalization produces **zero duplicate URL groups**. An earlier exploratory check stripped all query parameters and incorrectly grouped SIGNATE records whose competition IDs are encoded in the query string. That method was discarded; the machine-readable report uses the same identity semantics as production.

Containment actions:
- Remotive and SimplifyJobs ingestion were removed from the active registry pending redistribution permission/license review.
- NASA Internships, Mitacs and Handshake were paused because their current adapters produced non-actionable programme, FAQ or navigation pages.
- No generated catalogue or manifest was edited by hand.
- The candidate remains blocked by the unchanged regression thresholds.


### 2026-12-28 source retirement policy

The candidate currently contains 81 records from sources now blocked or paused: Remotive (17), SimplifyJobs (16), NASA Internships (8), Mitacs (9) and Handshake (31). The approved baseline contains 73 records from those same sources. These five source labels are explicitly listed in `data/retired_sources.json`.

The next candidate-generation run will exclude those records through `merge_with_previous()`; the generated catalogue JSON itself is not hand-edited. The source-level regression gate now exempts only explicitly retired sources from their per-source comparison and reports the retirement as a warning. The overall total-count tolerance remains unchanged. With no other data changes, the candidate would be approximately 3,788 records (+31.2% over the 2,887 baseline), so the total-count gate will still block promotion.

The last-approved public snapshot still contains its previously approved records from these sources until a new candidate clears the unchanged data-quality gate and the source-compliance gate. The strict compliance check is enforced both in the scrape workflows and inside `scripts/promote_candidate.py`.


## 2026-12-30 record-level comparison refresh

A second read-only comparison was run against the exact approved immutable asset `public/data/opportunities.34630a54.json` and the current canonical candidate. It compared source plus canonical opportunity URL, removing tracking parameters while preserving identity-bearing query parameters. The comparison found 49 sources with changed counts. The detailed candidate-only samples (up to five per changed source) are preserved in [source-delta-samples-2026-12-30.json](audits/source-delta-samples-2026-12-30.json).

The candidate remains 3,869 records vs 2,887 approved (+34.0%); its manifest still does not match its canonical checksum. The 13 source-level threshold violations and the total-count violation remain blocking. Samples confirm that the existing candidate contains stale defects: Indeed resume/search/salary pages labelled Internship; Fastweb scholarships labelled Internship; Buddy4Study fellowships/scholarships labelled Certification; a Microsoft Finance Director labelled Internship; full-time Himalayas roles labelled Internship; and Remotive remote jobs labelled Internship with Offline/Hybrid modes. These records predate some current adapter fixes; do not assume the latest code still emits them, and do not hand-edit the candidate to remove them. A new candidate must be generated only after source compliance, and then reviewed against these fixtures and source deltas.
