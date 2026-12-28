# Source compliance register

**Last reviewed:** 2026-12-28  
**Policy:** Publicly reachable pages, public APIs and public GitHub repositories do not automatically grant permission to republish their data. Every active source needs a documented downstream-use basis, attribution requirements, caching/request limits and review date.

## Current gate state

- Built-in scraper adapters: 80.
- Enabled registry adapters: 57.
- Unique active source IDs: 84.
- Approved for production redistribution: 0.
- Active sources awaiting terms review: 84.
- Disabled/paused source IDs: Remotive, SimplifyJobs, NASA Internships, Mitacs, Handshake and SIH.

The machine-readable register is [source_compliance.json](../../data/source_compliance.json). Every active source is currently marked `unreviewed`. This is deliberate: no source has been marked approved merely because it is accessible.

The scrape workflows now run `python scripts/audit_source_compliance.py --strict` before candidate promotion. Scraping/candidate generation may be used for research, but production promotion remains blocked until all active sources are reviewed and explicitly approved. The promotion command itself repeats this strict check, so invoking `scripts/promote_candidate.py` manually cannot bypass the policy.

The explicit retirement policy in [retired_sources.json](../../data/retired_sources.json) removes the 81 current candidate records from Remotive, SimplifyJobs, NASA Internships, Mitacs and Handshake during the next candidate-generation run. The currently published snapshot has not been rewritten: it still contains last-approved records from these sources until a new candidate clears all data-quality and compliance gates. This is deliberate; no generated dataset was hand-edited.

## Reviewed source findings

| Source | Status | Evidence / required action |
|---|---|---|
| Remotive | Blocked | Its public API terms say not to submit its jobs to third-party websites, require source attribution and canonical links, and recommend no more than four API requests daily. OPP-Track is a third-party aggregator. Adapter removed from active registry pending written permission. [Official API terms](https://remotive.com/remote-jobs/api). |
| SimplifyJobs Summer2027-Internships | Blocked | The upstream repository exposes a structured listings JSON feed, but its default-branch tree has no LICENSE file. Public visibility is not redistribution permission. The old OPP-Track README parser also reads a stale Summer2025 path and can emit index links. Adapter removed from active registry pending explicit permission/license review. [Upstream repository](https://github.com/SimplifyJobs/Summer2027-Internships). |
| NASA Internships | Paused for data quality | The current page is a programme overview with FAQ content, not a feed of individual postings. The adapter was removed from the active registry until it can consume the official STEM Gateway's actionable opportunities. [NASA internship programmes](https://www.nasa.gov/learning-resources/internship-programs/). |
| Mitacs | Paused for data quality | The current Globalink page describes a programme and its Summer 2027 application call is closed; it is not a current list of individual open projects. [Official programme page](https://www.mitacs.ca/our-programs/globalink-research-internship-students/). |
| Handshake | Paused for data quality | The configured URL is an employer/marketing landing page, not a public opportunity listing endpoint. A public listing source and applicable terms must be identified before reactivation. |
| USAJOBS | Unreviewed; API implementation available | The official Search API is designed for public job-opportunity consumption by commercial job boards and apps, requires an API key and registered User-Agent email, supports pagination up to 500 results/page and has a 10,000-row query cap. The adapter now uses the API and records pagination/deadline evidence. Repository secrets still need configuration and terms must be reviewed. [Search API](https://developer.usajobs.gov/api-reference/get-api-search), [authentication](https://developer.usajobs.gov/guides/authentication), [rate limits](https://developer.usajobs.gov/guides/rate-limiting). |

## Preferred source integration patterns

Prefer official, structured feeds over browser automation when the provider exposes them:

- **USAJOBS Search API:** official authenticated API with explicit page count and application-close date.
- **Greenhouse Job Board API:** public board-token endpoints expose published job postings. [Official documentation](https://docs.greenhouse.io/job-board).
- **Lever Postings API:** public postings endpoints are scoped to a company site and support pagination. [Official documentation](https://hire.lever.co/developer/documentation).
- **Ashby Job Postings API:** public company-board endpoint returns published postings. [Official documentation](https://developers.ashbyhq.com/docs/public-job-posting-api).

Greenhouse, Lever and Ashby are not universal cross-company search APIs. OPP-Track must maintain a curated set of employer board tokens/slugs and verify each provider's terms and each employer's public board configuration. Do not discover tokens by bypassing access controls.

## Required evidence for approval

For each source, the reviewer must record:

1. Official terms or API documentation URL and date checked.
2. Whether downstream display/redistribution to a third-party aggregator is permitted.
3. Required source attribution and canonical destination link.
4. Rate limits, caching/retention requirements and credential handling.
5. Robots/automation restrictions and whether authentication is required.
6. Data fields that may be stored, including any restrictions on descriptions or images.
7. Reviewer, review date and an explicit `approved`, `blocked` or `unreviewed` status.

A source is not approved if terms are missing, ambiguous or prohibit the intended downstream use. Do not circumvent CAPTCHA, bot protection, authentication, paywalls or rate limits.
