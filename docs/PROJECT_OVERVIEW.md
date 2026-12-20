# Project overview

**Status:** Current public-catalogue direction  
**Authority:** [Master engineering plan](engineering/MASTER_PLAN.md)

## Product

OPP-Track is a student-first discovery catalogue for opportunities including hackathons, competitions, events, internships, jobs, scholarships, fellowships, courses and certifications. It aggregates source-linked listings and aims to make eligibility, deadlines, location and participation mode easy to evaluate.

## Product invariants

- Data correctness is more important than listing volume or visual polish.
- Every opportunity must retain organiser/source provenance.
- Category, geography and participation mode are separate classification dimensions.
- Unknown values remain unknown; do not invent deadlines, eligibility or location.
- Failed source runs cannot erase previously verified records.
- The public snapshot must be generated from a validated canonical dataset.

## Active implementation

- Frontend: `app/`
- API: `api/`
- Scrapers: `scripts/scrapers/`
- Validation and publication: `scripts/`
- Canonical dataset: `data/scraped_opportunities.json`
- Published immutable artifacts: `public/data/`

Root `src/` and `frontend/` are legacy paths. PostgreSQL migration files are deferred and are not used by the active runtime.

## Delivery order

1. Data pipeline integrity.
2. Classification engine.
3. Atomic publication and manifest consistency.
4. Search, filters, sorting and student-focused usability.
5. Server-side administration, security and production verification.

See [documentation index](INDEX.md), [master plan](engineering/MASTER_PLAN.md), [progress](engineering/PROGRESS.md) and [requirements matrix](engineering/REQUIREMENTS_MATRIX.md).
