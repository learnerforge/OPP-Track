# Requirements matrix — discovery platform v2

| ID | Requirement | Evidence | Status | Verification / limitation |
|---|---|---|---|---|
| P1 | Techsnap-inspired date-first discovery workflow | `app/src/pages/Discover.tsx`, `docs/TECHSNAP_PARITY_PLAN.md` | PARTIAL | Public `/events` feed, cards, pagination and stale-data warning exist; calendar and event-date support await v2 data |
| P2 | Canonical taxonomy across runtimes | `scripts/opportunity_taxonomy.py`, `app/src/domain/taxonomy.ts`, `contracts/opportunity.schema.json` | PARTIAL | Python and frontend taxonomy modules exist; old scraper/API/frontend paths still need migration |
| P3 | Versioned normalized data contract | `docs/OPPORTUNITY_DATA_CONTRACT_V2.md`, `contracts/opportunity.schema.json` | PARTIAL | Contract and schema exist; v1 migration and production adoption remain |
| P4 | Separate event date and application deadline | v2 contract | PLANNED | Must be carried through ingestion, API, filters and UI |
| P5 | Source provenance and verification metadata | v2 contract | PLANNED | Required source evidence and timestamps need scraper integration |
| P6 | Conservative classification | `scripts/opportunity_taxonomy.py` | PARTIAL | Unknown category is routed to review; existing scraper adapters are not yet all migrated |
| P7 | Strict v2 record validation | `scripts/validate_v2_catalog.py`, `tests/test_v2_catalog_validator.py` | IMPLEMENTED — INITIAL | Unit tests added; CI execution and fixture expansion still required |
| P8 | Candidate-first publication | Existing pipeline and roadmap | PARTIAL | Existing master pipeline needs a complete audit; previous PR work remains unmerged |
| P9 | Storage minimization | `docs/TECHSNAP_PARITY_PLAN.md` | PLANNED | Need measured raw/compressed sizes and retention implementation |
| P10 | API pagination and deterministic filtering | `api/_lib/validate.ts`, `api/opportunities.ts` | PARTIAL | Pagination, search, category, city and explicit delivery-mode filters exist; v2 format/topic/cost/date filters remain |
| P11 | Responsive discovery UI | `app/src/pages/Discover.tsx`, `app/src/index.css` | PARTIAL | Public discovery feed and responsive cards exist; calendar, format/topic/cost controls and v2 details remain |
| P12 | Private user state and edit security | `docs/SECURITY.md` on prior draft branch | BLOCKED | Production config and private Blob migration remain; do not assume master is secured |
| P13 | Automated verification | `.github/workflows/verify.yml` | PARTIAL | Existing workflow discovers Python unittest files; new tests must pass on CI |
| P14 | Safe release and rollback | `docs/ENGINE.md` and v2 plan | PARTIAL | V2 migration/rollback rehearsal remains |

## Branch and implementation policy

- Default branch: `master`.
- The v2 foundation is being committed directly to `master` as requested.
- The single additional branch requested by the owner is `openai`; it is a synchronized checkpoint, not an invitation to create further feature branches.
- Do not delete a branch that contains the only copy of unmerged work until that work is either deliberately discarded or safely preserved.
