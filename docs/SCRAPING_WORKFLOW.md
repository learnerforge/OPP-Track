# Scraping workflow

**Status:** Current operator guide. The pipeline is candidate-first and deliberately guarded.
**Authority:** [Master engineering plan](engineering/MASTER_PLAN.md) and [verified progress](engineering/PROGRESS.md).

## Runtime paths

- Source adapters and orchestration: `scripts/scrapers/`
- Approved canonical dataset: `data/scraped_opportunities.json`
- Approved source-health report: `data/scraper_health.json`
- Candidate dataset: `data/candidates/scraped_opportunities.json`
- Candidate source health: `data/candidates/scraper_health.json`
- Approved baseline pointer: `data/manifest.json`
- Immutable public snapshots: `public/data/`
- Promotion journal/backups: `data/promotion-journal.json` and `data/backups/promotions/`

The active application reads the published JSON catalogue. Root `src/` and `frontend/` are legacy paths; do not merge scraper output into either frontend.

## Candidate-first process

The approved canonical dataset is read-only to scraper and enrichment commands. A scrape run must not change it.

1. Install Python 3.13 dependencies and the Node version pinned by `.nvmrc`.
2. Inspect the current publication report and source-quality audit.
3. Run the candidate pipeline:

   ```bash
   python scripts/scrapers/run_all.py --multi --detailed \
     --output data/candidates/scraped_opportunities.json \
     --health-output data/candidates/scraper_health.json
   ```

   With no explicit output path, `run_all.py` uses those candidate paths by default. It merges new results against the checksum-verified immutable snapshot referenced by `data/manifest.json`, not against an unapproved canonical file.

4. Validate the candidate schema:

   ```bash
   node scripts/validate-data.mjs data/candidates/scraped_opportunities.json
   ```

5. Run the source-level sanity gate:

   ```bash
   python scripts/sanity_gate.py \
     --current data/candidates/scraped_opportunities.json \
     --previous data/manifest.json \
     --health data/candidates/scraper_health.json
   ```

6. Review the candidate, source health, source/type/URL/mode diagnostics, item deltas, duplicates, deadlines and suspicious source spikes/drops.
7. Promote only after both gates pass:

   ```bash
   python scripts/promote_candidate.py \
     --candidate data/candidates/scraped_opportunities.json \
     --health data/candidates/scraper_health.json
   ```

   Promotion re-runs both gates and verifies that the candidate health report's `dataset_sha256` and `total_items` match the exact candidate file. It uses a durable journal and backups to restore the prior dataset/health pair if a write fails or a later invocation discovers an interrupted promotion.

8. Publish:

   ```bash
   python scripts/publish_dataset.py
   ```

   The publisher independently runs validation and the sanity gate, then writes the manifest and immutable public snapshot. Do not pass `--with-seeds`: legacy `src/` seed generation is disabled.

9. Refresh the optional location sidecar after publication:

   ```bash
   python scripts/scrapers/geocode.py
   ```

   Nominatim failures are non-fatal to catalogue publication. The full workflow treats this derived sidecar as non-blocking.

10. Verify the private/public manifest pair and inspect the generated report and workflow run. API routes continue serving the last valid immutable public snapshot; they return HTTP 503 only when the public manifest pointer or its asset is invalid.

## Safe supporting commands

- `python scripts/scrapers/run_all.py --validate --output data/candidates/scraped_opportunities.json`: validate a candidate without scraping.
- `python scripts/scrapers/run_all.py --enrich --output data/candidates/scraped_opportunities.json`: enrich a candidate only.
- `python scripts/scrapers/enrich.py --dry-run`: preview enrichment against the candidate default.
- `python scripts/scrapers/health_check.py`: optional diagnostic; writes only `data/candidates/scraper_health.diagnostic.json`.
- `python scripts/scrapers/_check.py`: read-only counts from the approved published snapshot.
- `npm run audit:data`: read-only catalogue quality audit.

Direct writes to `data/scraped_opportunities.json` or `data/scraper_health.json` through `run_all.py` and standalone `enrich.py` are rejected. The legacy `_run_new.py` runner is disabled because it bypassed candidate gates. Legacy seed tools read the approved snapshot; writes to frozen `src/` are disabled.

## Failure handling

- Blocked, timeout, network, parse and schema errors are not successful empty results.
- A partial or unavailable source retains its last-known records.
- A verified-empty source is distinct from a blocked or parser-failed source.
- A failed quality, sanity or integrity gate must preserve the last-known-good public snapshot.
- If promotion is interrupted, the next promotion invocation restores the previous pair before proceeding.
- Never relax source regression limits without explaining the source-level delta and recording the decision.

## Workflow execution status

The full and quick GitHub Actions workflows are manual-dispatch workflows guarded by the `ENABLE_DATA_PIPELINE` repository variable. No scheduled live scrape is currently active. Do not enable the guard until source-level review and all release gates pass.

## Current release blockers

- The committed canonical file has 3,869 records, while the approved manifest/public snapshot has 2,887 records.
- The sanity gate rejects the +34% total delta and 13 source-level deltas outside ±50%.
- `npm audit` reports 9 vulnerabilities (1 moderate, 6 high, 2 critical).
- Private Blob migration and server-side admin authentication remain incomplete.
- No live scrape/publish run or production health smoke test has been verified.

See [engineering progress](engineering/PROGRESS.md) and the open GitHub issues for the exact current evidence.
