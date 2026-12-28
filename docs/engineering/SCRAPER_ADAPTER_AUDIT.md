# Scraper adapter audit — 2026-12-28

## Inventory

- Built-in adapters registered in `run_all.py`: **80**.
- Registry adapters in `scripts/scrapers/sources.json`: **60 total, 57 enabled, 3 paused**.
- Unique active source IDs across both mechanisms: **84**.
- Registry execution methods among enabled entries: **37 Scrapling, 18 HTTPX, 2 API**.
- Scraper execution is currently paused by repository variable `ENABLE_DATA_PIPELINE`; do not infer that the full live source fleet was exercised by CI.

Paused adapters:
- SIH: hard-coded 2026 deadline has passed; awaiting a verified 2027 source.
- NASA Internships: broad page selectors returned FAQ/program pages rather than actionable internship postings.
- Mitacs: broad page selectors returned programme information sections; current Summer 2027 call is closed.
- Handshake: configured employer landing page is not a public opportunity feed.
- Remotive and SimplifyJobs are not in the active registry: provider redistribution terms / license status are unresolved. See [source compliance register](SOURCE_COMPLIANCE_REGISTER.md). The [retired source policy](../../data/retired_sources.json) removes their existing records (along with the paused NASA, Mitacs and Handshake records) from the next generated candidate, without hand-editing generated JSON.

## Current adapter contract

New adapters should return `ScrapeResult` with:

- `outcome`: `ok`, `success_empty_verified`, `empty_unverified`, `partial`, `blocked` or `error`.
- `http_status`, `pages_checked`, `pagination_complete`.
- `parser_version`, `selector_evidence`, `evidence`, `detail` and `result_count`.

A `success_empty_verified` result is rejected unless it proves all of the following: a successful HTTP response, at least one page checked, pagination completion, parser version, selector/API evidence and a zero result count. Legacy list-returning adapters are still supported, but the orchestrator labels them `legacy-uninstrumented`; empty legacy lists remain `empty_unverified`.

The registry framework now:
- Raises typed blocked outcomes for 403/429/503 and explicit transport/parser errors instead of returning an empty list.
- Treats zero CSS matches, unrecognized JSON shapes and empty API collections without end-of-pagination evidence as partial/unverified.
- Detects explicit API next-page signals and HTML next-page links; incomplete one-page scans do not silently become complete.
- Uses the same orchestrator and health-report shape for built-in and registry adapters.
- Supports all nine canonical opportunity categories.

This is a migration foundation, not a claim that all 81 built-in adapters have been converted. Most dedicated adapters still return ordinary lists and need per-source migration.

## Confirmed code defects and high-risk patterns

A GitHub code-search pass found these remaining patterns in dedicated adapters:

| Adapter / files | Observed pattern | Risk | Required remediation |
|---|---|---|---|
| `codabench.py` | Broad exception handler returns `[]`; HTTP failures return `[]` in detail fetch | Parser/transport failure can look like empty scan | Raise typed blocked/error/partial outcomes; preserve already parsed records |
| `edx.py`, `turing.py`, `ibm_skills.py` | Sitemap helper returns `[]` on HTTP and parser exceptions | Missing sitemap can be mistaken for a complete empty result | Return typed partial/error and include status/page evidence |
| `codechef.py` | API helper catches broad exceptions then returns `[]` | Invalid JSON/schema or API outage hidden | Raise error/partial and validate response schema |
| `hackclub.py` | Fetch exceptions and non-200 status return `[]` | Blocked source appears as no events | Raise typed outcomes and record status |
| `himalayas.py` | Page fetch exception and non-200 status return `[]` | Incomplete multi-page job scan | Preserve accumulated items in `ScrapePartial`; record page number and total |
| `fastweb.py`, `nsf_reu.py`, `sih.py` | Request failures return empty lists | Empty/unavailable ambiguity | Migrate to ScrapeResult/typed exceptions |
| Legacy dedicated adapters generally | List-only return values do not carry parser or pagination evidence | Health reports cannot prove a successful complete scan | Migrate each adapter and add fixture-backed tests |

This is a static/code-search finding list, not a claim that every one of these adapters was executed against its live source. Full adapter-by-adapter migration is still open under issue #21.

## Candidate-data evidence

The machine-readable, source-by-source reconciliation is [source-delta-2026-12-28.json](audits/source-delta-2026-12-28.json). It uses the production `normalize_link` semantics: tracking parameters are removed, but identity-bearing query parameters and fragments are preserved.

- Published baseline: 2,887 records.
- Candidate: 3,869 records (+982 / +34.0%).
- Unique record IDs added: 2,060.
- Unique record IDs removed: 1,078.
- Existing record IDs with field changes: 1,809.
- `location_mode` changed on 1,809 matched records; this requires source-by-source verification rather than bulk acceptance.
- The catalogue audit reports 1,934 quality signals across 8 rule families, including 1,105 source/type mismatches, 499 location/mode conflicts, 131 non-detail listing URLs, 106 internship-title evidence gaps and 55 remote-tag/offline-mode conflicts.

The candidate remains unpublished. Do not weaken the ±20% total-count or ±50% source-level gates and do not hand-edit generated dataset/manifest files.

## Next adapter migration order

1. Sources with known public structured APIs or machine-readable feeds.
2. High-volume sources contributing the largest candidate deltas.
3. Sources with known generic/detail URL contamination.
4. Remaining dedicated adapters with silent exception/empty fallbacks.
5. Browser-rendered sources only where no stable public API/feed exists and the provider permits automation.

Every adapter migration must include offline fixtures for transport status, schema drift, pagination, empty outcomes, malformed records, canonical URLs and category/eligibility classification. Live source checks are separate and must respect rate limits and access controls.
