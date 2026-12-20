# Risks and edge cases

**Status:** Active engineering risk register  
**Authority:** [Master engineering plan](engineering/MASTER_PLAN.md)  
**Review cadence:** Every release candidate and after any material scraper/schema change.

| ID | Risk | Failure mode | Mitigation | Current status |
|---|---|---|---|---|
| R1 | Source outage mistaken for empty | Valid records age out after timeout, block or parser failure | Explicit source outcomes; preserve last-known records for unavailable and partial runs | Partially mitigated; legacy empty lists remain unverified |
| R2 | Parser drift | A page redesign yields zero or irrelevant results | Fixtures, expected-structure checks, parser version and source health alerts | In progress |
| R3 | Generic URL capture | Search, salary, category, login or navigation pages enter the catalogue | Validate canonical detail URL patterns and stable identifiers | Microsoft/Indeed/LinkedIn fixes in progress; audit remaining adapters |
| R4 | Incorrect opportunity type | Regular jobs become internships; courses or tools become certifications | Controlled taxonomy, structured evidence, unknown/quarantine state and labelled evaluation set | Open |
| R5 | Geography/mode conflation | City or eligibility mention is interpreted as physical attendance | Separate geography and participation mode; require explicit evidence | In progress; schema still transitional |
| R6 | Eligibility overclaim | Remote job is shown as worldwide despite country restrictions | Preserve source region restrictions; never default to global eligibility | Open |
| R7 | Duplicate identity | Same opportunity appears through multiple sources or URL variants | Stable URL normalization, fingerprint and cross-source collision tests | Partially mitigated |
| R8 | Stale opportunity | Expired/closed items remain prominent or are removed prematurely | Track source status, last verified, deadline and missing-run lifecycle separately | Open |
| R9 | Publication mismatch | Manifest points to a different dataset than public snapshot | Single guarded publisher, checksum/count/parity tests, last-known-good rollback | BLOCKED: current manifest mismatch |
| R10 | Unsafe admin mutation | Public browser token enables unauthorized edits | Server-side identity/session, CSRF and role checks; keep writes disabled until implemented | SAFE DISABLED |
| R11 | Build passes but deployment fails | Wrong Vercel root, environment or routes | Verify exact production URL, smoke tests, health monitoring and rollback | NOT VERIFIED |
| R12 | Cost/storage growth | Large raw payloads, duplicate snapshots or excessive logs | Compact fixtures, bounded immutable snapshots, retention and measured DB decision | Monitor |

## Required edge-case tests

- HTTP 200 with a changed page structure and zero matching selectors.
- Empty verified source versus empty unverified parser output.
- Partial pagination with some observed records and unseen prior records.
- Duplicate detail URLs with tracking parameters and meaningful query parameters.
- International job titles containing the token `intern`.
- Job board records with structured `Full-time`, `Contract` and `Internship` types.
- City/country mention without in-person evidence.
- Remote opportunity restricted to a country or time zone.
- Conflicting online and physical-presence evidence.
- Missing/unknown deadline and expired opportunity.
- Manifest checksum mismatch, truncated public snapshot and concurrent publish attempts.

Do not mark a risk mitigated solely because code exists; attach passing tests or production evidence.
