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
- The active API refuses to serve unless the canonical dataset, private manifest and public manifest pointer agree; it must not serve a different generation from the static frontend dataset.
- Source adapters own extraction. Shared base/normalization code owns common field and identity rules. Publisher owns all manifest/snapshot writes.
- Never edit generated data files manually; scraper and enrichment commands write candidates only.
- Full and quick live scrape workflows are guarded by `ENABLE_DATA_PIPELINE` until release gates pass.
- Admin writes remain disabled until private Blob storage and server-side authentication/authorization are implemented.

## Documentation

Start at [docs index](../INDEX.md). The authoritative sequence and acceptance gates are in [master engineering plan](MASTER_PLAN.md).
