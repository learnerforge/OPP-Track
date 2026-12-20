# Requirements matrix

| ID | Requirement | Evidence | Status | Verification / limitation |
|---|---|---|---|---|
| R1 | Publish a refreshed opportunity catalogue | `scripts/scrapers/`, `scripts/publish_dataset.py`, scheduled workflow | BLOCKED | Scheduled scrape ran, but the regression gate prevented publication; current public snapshot remains stale. |
| R2 | Serve catalogue and metadata via API | `api/`, `docs/API.md` | IMPLEMENTED | API typecheck passes; route-level integration and production smoke tests remain. |
| R3 | Browse/search/filter the catalogue | `app/src/pages/Events.tsx`, `app/src/data.ts` | PARTIAL | Core catalogue controls exist; complete behavior, mobile and API fallback require automated UI/API tests. |
| R4 | Correct opportunity taxonomy | `scripts/validate-data.mjs`, `scripts/scrapers/base.py`, `scripts/sanity_gate.py` | PARTIAL | Seven-category enum alignment committed; CI run #442 is the current verification. |
| R5 | Distinguish online/offline/hybrid/unknown | `scripts/scrapers/base.py`, `app/src/location.ts` | PARTIAL | Location helpers exist; source-level accuracy and unknown handling need a systematic audit. |
| R6 | Preserve records when a source fails | `scripts/scrapers/run_all.py`, `scripts/scrapers/base.py` | PARTIAL | Merge/missing-run logic exists; NPTEL, SWAYAM and Turing failures show that source-health and retention need stronger tests. |
| R7 | Prevent duplicate opportunities | `scripts/scrapers/base.py`, scraper adapters | PARTIAL | Fingerprint and normalized-link dedup exist; cross-source collisions and legitimate same-page records need regression coverage. |
| R8 | Keep publication data internally consistent | `scripts/publish_dataset.py`, `scripts/verify_published_data.py` | BLOCKED | Last scheduled candidate did not pass regression; manifest and published snapshot remain at the last accepted 2,887-item state. |
| R9 | Protect shared edits | `api/edits.ts`, `app/src/auth.ts`, `app/src/data.ts` | SAFE DISABLED | Browser credentials and Vite edit token removed; POST now fails closed with 503. Existing overlays remain readable. Server-side sessions and authorized writes remain future work. |
| R10 | Deploy one authoritative frontend | `vercel.json`, `app/`, `src/`, `frontend/` | PARTIAL | Vercel selects `app/`; legacy trees remain and need a documented consolidation decision. |
| R11 | Automated CI verification | `.github/workflows/verify.yml` | PARTIAL | Core typechecks/tests/builds have passed in prior runs; current run #442 is in progress and the baseline was red on data integrity. |
| R12 | Verified production deployment | `vercel.json`, deployment docs | NOT VERIFIED | No confirmed production URL or end-to-end smoke-test evidence in this work session. |

## Status meanings

- **IMPLEMENTED** — code exists and the relevant static/automated check has passed.
- **PARTIAL** — some functionality exists, but important behavior or verification remains.
- **BLOCKED** — a release gate prevents safe publication or use.
- **BROKEN** — current implementation cannot meet the requirement safely.
- **SAFE DISABLED** — the risky capability is disabled fail-closed; the intended feature is not yet available.
- **NOT VERIFIED** — no reliable evidence of real deployment/runtime behavior.
