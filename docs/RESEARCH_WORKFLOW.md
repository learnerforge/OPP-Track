# Source research and verification workflow

**Status:** Active research procedure  
**Authority:** [Master engineering plan](engineering/MASTER_PLAN.md)  
**Implementation:** `scripts/scrapers/`, `scripts/scrapers/sources.json`, `tests/`

## Purpose

Research supports the scraper source registry and fixture-backed parser tests. A platform appearing in a directory or search result does not mean its listings are accessible, current, relevant or permitted to scrape.

## Source onboarding

For every proposed source, record:
- canonical source name and domain;
- source class (aggregator, official organiser, employer, course provider, scholarship/fellowship provider);
- opportunity types it can legitimately publish;
- geographic scope and explicit remote eligibility restrictions;
- official listing/API URLs and access method;
- terms, robots and rate-limit considerations;
- expected pagination, detail URL pattern and update cadence;
- adapter owner, parser version and last verified date.

Do not treat broad job boards, software directories, generic search pages or resource catalogues as opportunity sources unless individual eligible opportunity records can be extracted.

## Evidence capture

1. Open the official source and identify the actual listing/detail structure.
2. Save a small representative fixture that is safe to commit and contains no credentials or personal data.
3. Include positive, negative, expired, malformed and empty-state cases.
4. Record which source fields support title, type, location, mode, eligibility and deadline.
5. Record the exact detail URL pattern and reject category, search, salary, login and navigation URLs.
6. Confirm whether remote listings are worldwide or restricted to specified countries.
7. Add parser tests before enabling or changing the adapter.

## Source outcome validation

A request returning HTTP 200 does not prove that parsing succeeded. The adapter must confirm expected structure and parse validity. Until adapters return explicit evidence, empty lists are `empty_unverified` and preserve last-known records. Capped or incomplete scans are `partial`, not complete.

## Revalidation

Recheck sources when:
- selector match count drops sharply;
- result count changes beyond configured thresholds;
- a source becomes empty, blocked or erroring;
- parser output changes type or location distributions;
- a source changes API, page structure, URL patterns or terms.

Add a dated entry to [research log](RESEARCH_LOG.md) for material discoveries. Use [source delta audit](engineering/SOURCE_DELTA_AUDIT.md) for catalogue-wide anomalies. Do not store live availability claims in static research documents without a checked date.
