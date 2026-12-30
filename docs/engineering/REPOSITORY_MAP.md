# Repository map

## Active runtime paths

`vercel.json` selects the Vite application in `app/`; serverless endpoints are in `api/`. The active application is JSON-backed.

```text
scripts/scrapers/run_all.py -> data/candidates/
                              -> verified published baseline
                              -> validation + sanity gate
                              -> scripts/promote_candidate.py
                              -> data/scraped_opportunities.json + data/scraper_health.json
                              -> scripts/publish_dataset.py
                              -> data/manifest.json + public/data/
                              -> app/ and api/
```

## Path ownership

| Path | Responsibility | Status |
|---|---|---|
| `app/` | Active React/Vite public catalogue | Active |
| `api/` | Vercel read/export/health/edit endpoints | Active |
| `scripts/scrapers/` | Source adapters, normalization, merge and scrape orchestration | Active |
| `scripts/` | Validation, sanity checks, publication and maintenance | Active |
| `data/candidates/` | Unapproved scrape and source-health candidates; ignored by Git and uploaded as workflow artifacts | Ephemeral/generated |
| `data/scraped_opportunities.json` | Approved canonical dataset; only candidate promotion may replace it | Generated/guarded |
| `data/scraper_health.json` | Approved source-health report promoted with the canonical dataset | Generated/guarded |
| `data/manifest.json` | Canonical publication metadata | Generated/guarded |
| `public/data/` | Immutable published snapshot and public manifest pointer | Generated/guarded |
| `scripts/promote_candidate.py` | Gated, recoverable two-file promotion | Active |
| `scripts/published_snapshot.py` | Resolves and verifies the last published baseline | Active |
| `tests/` | Python and Node test suites | Active; expand coverage |
| `docs/` | Product, architecture and operational documentation | Active |
| `db/migrations/` | Prepared relational schema | Deferred; not used by runtime |
| root `src/` | Earlier React application and generated seed path | Legacy/frozen |
| `frontend/` | Earlier Supabase prototype | Legacy; not deployed |

## Architecture and data rules

- The canonical dataset is not the public immutable snapshot; publication must verify exact content/checksum parity.
- The active API reads and verifies the immutable public snapshot, matching the static frontend generation; it never serves an unapproved mutable canonical candidate.
- Source adapters own extraction. Shared base/normalization code owns common field and identity rules. Publisher owns all manifest/snapshot writes.
- Never edit generated data files manually; scraper and enrichment commands write candidates only.
- Full and quick live scrape workflows are guarded by `ENABLE_DATA_PIPELINE` until release gates pass.
- Admin writes remain disabled until private Blob storage and server-side authentication/authorization are implemented.

## Documentation

Start at [docs index](../INDEX.md). The authoritative sequence and acceptance gates are in [master engineering plan](MASTER_PLAN.md).


## File-level review baseline — 2026-12-30

The recursive Git tree at commit `fa4354407c916d54fac5b5eb41e6cfb3350237cb` contained **355 tracked files**. The complete path/blob-SHA/size inventory is preserved in [repository-file-inventory-2026-12-30.json](audits/repository-file-inventory-2026-12-30.json). The inventory labels each file by subsystem; `review_status: inventory-only` deliberately does not claim semantic review.

| Subsystem | Files | Review focus |
|---|---:|---|
| Scraper adapters and scraper support | 106 | Source contract, parser fixtures, rate limits, URL/actionability, pagination and typed outcomes |
| Pipeline, validation and operations | 17 | Candidate isolation, compliance, regression gates, atomic promotion and publication integrity |
| API | 17 | Dataset generation, validation, authorization, caching and exports |
| Deployed frontend | 15 | Data loading, filters, generation consistency, error states and accessibility |
| Legacy frontend (`src/` + `frontend/`) | 94 | Freeze boundary, dead code and accidental deployment/import paths |
| Tests | 31 | Coverage gaps and deterministic fixtures |
| Documentation | 32 | Authority, freshness and consistency with code |
| CI workflows | 4 | Guard conditions, secrets, artifact flow and failure semantics |
| Data/published assets/database/root files | 70 | Generated-file ownership, schemas, manifests, runtime configuration and research docs |

The scraper-specific static AST review is tracked separately in [SCRAPER_ADAPTER_AUDIT.md](SCRAPER_ADAPTER_AUDIT.md) and its JSON inventory. The next semantic review should follow dependency order: shared scraper base and orchestration, then source adapters, candidate validation/promotion, API, deployed app, workflows, tests and finally legacy paths. The repository inventory is the baseline for this review; it is not evidence that all 354 files have already been manually reviewed.
