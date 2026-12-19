# Scraping Workflow

This is the operational guide for the current scraper pipeline. For publication safety and verification commands, see [ENGINE.md](ENGINE.md). For canonical fields and enums, see [DATA_CONTRACT.md](DATA_CONTRACT.md).

## Prerequisites

- Node.js 26.15.1
- Python 3.13
- Node dependencies: `npm ci`
- Python dependencies: `python -m pip install -r requirements.txt`
- Browser dependencies installed by the full GitHub Actions workflow (Playwright/Patchright/Chromium).

## Pipeline model

```
configured sources + dedicated scrapers
              |
              v
scripts/scrapers/run_all.py
              |
              v
data/candidates/scraped_opportunities.json
data/candidates/scraper_health.json
              |
              v
Node data validation + Python sanity/regression gate
              |
              v
scripts/promote_candidate.py (rechecks gates; atomic replace)
              |
              v
data/scraped_opportunities.json (last approved catalogue)
              |
              v
scripts/publish_dataset.py
              |
              v
manifest + immutable public snapshot + report
```

Scrapers are candidate producers only. The orchestrator defaults to the ignored candidate path, preserves history from the last approved catalogue, and refuses direct writes to `data/scraped_opportunities.json`. Failed candidates are uploaded as workflow artifacts and never replace the published catalogue.

## Run a candidate locally

Full scrape with enrichment:

```bash
npm run scrape
```

Quick scrape without enrichment:

```bash
npm run scrape:quick
```

The default candidate is `data/candidates/scraped_opportunities.json`; the per-run source-health report is `data/candidates/scraper_health.json`.

## Validate and promote

Run the two independent gates against the candidate:

```bash
node scripts/validate-data.mjs data/candidates/scraped_opportunities.json
python scripts/sanity_gate.py \
  --current data/candidates/scraped_opportunities.json \
  --previous data/manifest.json \
  --health data/candidates/scraper_health.json
```

Only if both gates pass, promote and publish:

```bash
npm run promote:data -- --candidate data/candidates/scraped_opportunities.json --health data/candidates/scraper_health.json
npm run publish:data
npm run geocode:published
npm run verify:all
```

The promotion helper repeats validation and regression checks and uses an atomic file replacement. Do not copy a candidate into the canonical path manually.

## Run one source

`run_all.py` defaults to the same candidate path and preserves history. Examples:

```bash
python scripts/scrapers/run_all.py --source devfolio
python scripts/scrapers/run_all.py --source fastweb
python scripts/scrapers/run_all.py --devfolio
```

Use `--no-preserve-history` only for a deliberately isolated scratch run. Direct canonical writes are refused.

## Classification

The canonical primary categories are Hackathon, Internship, Certification, Competition, Scholarship, and Fellowship. A source's configured type is a mapping hint; record classification must reflect the actual opportunity. Domains such as AI/ML, Data Science, Robotics, and Space remain secondary tags, not primary categories.

Dedicated scraper category mappings and generic source mappings are covered by Python regression tests. New or ambiguous source types must be reviewed before adding them to the canonical taxonomy.

## Source quality and freshness

- Explicit closed/expired markers are not treated as rolling deadlines.
- Empty deadlines remain valid only for genuinely rolling/undated opportunities.
- Expired dated records and missing `last_verified` values are surfaced as validation warnings.
- The source-growth gate is intentionally strict. Do not relax it to make a run publish.
- A blocked or failed source must be represented in the candidate health report; it must not silently refresh `last_verified`.

## Scheduled workflows

- `scrape-full.yml`: every 8 hours; detailed enrichment; post-publish geocoding.
- `scrape-quick.yml`: manual; quick scrape without enrichment/geocoding.
- Both workflows upload candidate data and reports as artifacts and commit only after gates and publication succeed.
