# Requirements matrix

| ID | Requirement | Evidence / owner | Status | Acceptance evidence still required |
|---|---|---|---|---|
| R1 | Ingest sources without treating failures as empty | `scripts/scrapers/run_all.py`, source outcome contract, 22 removed placeholder fallbacks | PARTIAL | Explicit verified-empty evidence, source registry, per-adapter fixtures and outage fault-injection tests |
| R2 | Preserve valid records across failed or partial runs | `scripts/scrapers/run_all.py`, `base.py`, `ScrapePartial` | PARTIAL | Prove partial parses cannot overwrite stronger fields; verify lifecycle against a scratch candidate |
| R3 | Detect duplicates and suspicious source deltas | `scripts/audit_catalogue.py`, `scripts/sanity_gate.py` | PARTIAL | Explain every source outlier, add cross-source collision tests and review the 1,934 diagnostic signals |
| R4 | Classify opportunity type accurately | Nine-category validators and source-specific adapters | PARTIAL | Labelled gold set, source-by-source reconciliation and per-class precision/recall/F1 |
| R5 | Classify geography and participation mode accurately | `scripts/scrapers/base.py`, `app/src/location.ts` | PARTIAL | Separate geography from mode in a versioned schema; evaluate online/offline/hybrid/unknown on a labelled set |
| R6 | Preserve eligibility, dates and provenance | Canonical schema and source adapters | PARTIAL | Structured eligibility/date validation, source evidence coverage and expiry tests |
| R7 | Publish consistent canonical data, manifest and public snapshot | `scripts/publish_dataset.py`, `scripts/verify_published_data.py` | BLOCKED | Resolve current checksum/count mismatch and prove atomic publication/rollback |
| R8 | Provide student catalogue search, filters and sorting | `app/src/pages/Events.tsx`, `app/src/data.ts` | PARTIAL | Automated interaction coverage, accessibility, mobile and URL-state tests against an accepted snapshot |
| R9 | Serve read APIs consistently from the published version | `api/` and static `public/data/` | BLOCKED | API/static snapshot parity, shared immutable version pointer and API contract tests |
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
