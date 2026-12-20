# Requirements matrix

| ID | Requirement | Evidence / owner | Status | Acceptance evidence still required |
|---|---|---|---|---|
| R1 | Ingest sources without treating failures as empty | `scripts/scrapers/`, source outcome contract | PARTIAL | Explicit outcome enum/registry, per-adapter fixtures, outage fault-injection tests |
| R2 | Preserve valid records across failed or partial runs | `scripts/scrapers/run_all.py`, `base.py` | PARTIAL | Prove partial parses cannot overwrite good fields and failed scans do not increment missing counters |
| R3 | Detect duplicates and suspicious source deltas | scraper merge, `scripts/sanity_gate.py` | PARTIAL | Source-level review evidence, cross-source collision tests, explained outliers |
| R4 | Classify opportunity type accurately | validators and scraper normalization | PARTIAL | Controlled taxonomy, labelled gold set, per-class precision/recall/F1 |
| R5 | Classify geography and participation mode accurately | `app/src/location.ts`, scraper normalization | PARTIAL | Evidence-backed online/offline/hybrid/unknown rules and gold-set evaluation |
| R6 | Preserve eligibility, dates and provenance | canonical schema and adapters | PARTIAL | Structured eligibility/date validation and source evidence coverage |
| R7 | Publish consistent canonical data, manifest and public snapshot | `scripts/publish_dataset.py`, `scripts/verify_published_data.py` | BLOCKED | Current SHA/count parity and atomic publication/rollback test |
| R8 | Provide student catalogue search, filters and sorting | `app/src/pages/Events.tsx`, `app/src/data.ts` | PARTIAL | Automated interaction coverage, accessibility, mobile and URL-state tests |
| R9 | Serve read APIs consistently from the published version | `api/` | PARTIAL | API contract tests and snapshot/version parity tests |
| R10 | Protect admin mutations | `api/edits.ts`, `app/src/auth.ts` | SAFE DISABLED | Server-side identity, secure session, CSRF, role checks, audit and rate-limit tests |
| R11 | Keep CI quality gates meaningful | `.github/workflows/verify.yml` | BLOCKED | Data integrity and live sanity gate pass without threshold bypass |
| R12 | Verify production deployment and operations | Vercel configuration and runbooks | NOT VERIFIED | Confirmed production URL, smoke tests, monitoring and rollback evidence |

## Status meanings

- **IMPLEMENTED:** behavior exists and its required automated checks pass.
- **PARTIAL:** some implementation exists, but acceptance evidence is incomplete.
- **BLOCKED:** a required release gate currently fails or prevents safe use.
- **SAFE DISABLED:** risky capability is disabled fail-closed; intended capability is not available.
- **NOT VERIFIED:** no reliable runtime/production evidence has been captured.

The [master engineering plan](MASTER_PLAN.md) is authoritative for phase order and acceptance gates. Update this table only when evidence changes.
