# OPP-Track data engine

**Status:** Current operational summary (2026-12-20)  
**Authority:** [Master engineering plan](engineering/MASTER_PLAN.md), [scraping workflow](SCRAPING_WORKFLOW.md), [progress](engineering/PROGRESS.md).

## Active runtime

- Scrapers and merge lifecycle: `scripts/scrapers/run_all.py`
- Source adapters: `scripts/scrapers/`
- Canonical candidate: `data/scraped_opportunities.json`
- Health report: `data/scraper_health.json`
- Validation: `scripts/validate-data.mjs`, `scripts/sanity_gate.py`
- Read-only quality report: `scripts/audit_catalogue.py` (`npm run audit:data`)
- Publication: `scripts/publish_dataset.py`
- Manifest/snapshot verifier: `scripts/verify_published_data.py`

## Verification workflow

The `.github/workflows/verify.yml` workflow checks freeze policy, root/app/API TypeScript, npm tests, both builds, Node data validation, the read-only catalogue audit, published-data integrity, Python unit tests and the Python sanity gate.

The read-only audit reports source/type mismatches, non-detail URLs, duplicates, and location/mode contradictions. It does not mutate data and is diagnostic; the publication integrity and sanity gates remain blocking.

## Scheduled scraper workflow

**Temporarily paused:** `.github/workflows/scrape-full.yml` has no schedule and its job is guarded by the repository variable `ENABLE_DATA_PIPELINE == 'true'`. Scraping and publication cannot run until that variable is deliberately enabled. The verification workflow remains active. Resume only after source-level data review and publication gates are ready.

Empty legacy adapter results are `empty_unverified`; capped scans are `partial`. Both preserve unseen last-known records. A zero selector match or an HTTP 200 response does not prove a source is genuinely empty. Synthetic generic fallback listings have been removed from the audited adapters.

## Current release state

- Latest fully inspected code verification: run #677, commit `9f837af6`; 50 Python tests and compilation/build checks passed.
- Published data integrity still fails because the canonical dataset checksum does not match `data/manifest.json`.
- The live sanity gate still rejects the 3,869-record candidate against the 2,887-record published baseline and flags source-level deltas.
- The publisher now repairs incomplete artifact sets on a retry and replaces the public manifest last. No generated dataset, manifest or public snapshot has been hand-edited.
- Production deployment and end-to-end production smoke tests are not verified.

See [source delta audit](engineering/SOURCE_DELTA_AUDIT.md) for measured catalogue defects and [requirements matrix](engineering/REQUIREMENTS_MATRIX.md) for release acceptance.
