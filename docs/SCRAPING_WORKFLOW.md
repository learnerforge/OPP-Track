# Scraping workflow

**Status:** Current operator guide; verify commands against `package.json` and `.github/workflows/`.  
**Authority:** [Master engineering plan](engineering/MASTER_PLAN.md).

## Runtime paths

- Source adapters and orchestration: `scripts/scrapers/`
- Canonical committed dataset: `data/scraped_opportunities.json`
- Source health output: `data/scraper_health.json`
- Publication metadata: `data/manifest.json`
- Immutable public artifacts: `public/data/`

The active application reads the published JSON catalogue. Root `src/` and `frontend/` are legacy paths; do not manually merge scraper results into either frontend.

## Local setup

Use Python 3.13 for scraper development and the Node version pinned by `.nvmrc`. Follow [local development setup](LOCAL_DEVELOPMENT_SETUP.md) for installation.

## Safe workflow

1. Inspect source health and recent reports before running a scrape.
2. Run the scraper against a scratch output path during development; do not overwrite canonical data during parser debugging.
3. Validate the candidate schema and required fields.
4. Review source-level item counts, new records, changed records, duplicates and suspicious spikes/drops.
5. Confirm source outcomes distinguish verified-empty from unavailable or parser-failed.
6. Run Python unit tests, Node validation and the read-only `npm run audit:data` quality report; review source/type/URL/mode signals.\n7. Run the sanity gate and publication integrity checks.
8. Publish only through the guarded publisher after all gates pass.
9. Verify manifest checksum, record count and exact parity with the public immutable snapshot.
10. Inspect the generated report and CI run before considering the publication successful.

## Failure handling

- Blocked, timeout, network, parse and schema errors are not successful empty results.
- A failed source must retain its last-known records.
- A partial scrape must not replace a complete source snapshot.
- A failed quality or integrity gate must preserve the last-known-good public snapshot.
- Never relax source regression limits without explaining the source-level delta and recording the decision.

## Scheduled execution

The full scrape workflow is scheduled every eight hours and can also be dispatched manually. Scheduled execution is not equivalent to successful publication: inspect the workflow conclusion and publication report.

## Current known limitation

The canonical dataset and manifest checksum were inconsistent in verification run #656. The live regression gate also rejected the 3,869-record candidate against the 2,887-record manifest baseline. Publication remains blocked until the cause is investigated and a guarded candidate passes.
