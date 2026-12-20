# Repository map

## Active runtime paths

`vercel.json` selects the Vite application in `app/`; serverless endpoints are in `api/`. The active application is JSON-backed.

```text
scripts/scrapers/ -> data/scraped_opportunities.json
                   -> guarded publisher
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
| `data/scraped_opportunities.json` | Canonical committed dataset | Generated/guarded |
| `data/manifest.json` | Canonical publication metadata | Generated/guarded |
| `data/scraper_health.json` | Source health output | Generated |
| `public/data/` | Immutable published snapshot and manifest | Generated/guarded |
| `tests/` | Python and Node test suites | Active; expand coverage |
| `docs/` | Product, architecture and operational documentation | Active |
| `db/migrations/` | Prepared relational schema | Deferred; not used by runtime |
| root `src/` | Earlier React application and generated seed path | Legacy/frozen |
| `frontend/` | Earlier Supabase prototype | Legacy; not deployed |

## Architecture and data rules

- The canonical dataset is not the public immutable snapshot; publication must verify exact content/checksum parity.
- The active API must not silently serve a different generation from the static frontend dataset.
- Source adapters own extraction. Shared base/normalization code owns common field and identity rules. Publisher owns all manifest/snapshot writes.
- Never edit generated data files manually.
- Admin writes are disabled until server-side authentication is implemented.

## Documentation

Start at [docs index](../INDEX.md). The authoritative sequence and acceptance gates are in [master engineering plan](MASTER_PLAN.md).
