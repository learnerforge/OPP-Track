# Engineering operations runbook

**Last reviewed:** 2026-12-18  
**Runtimes:** Node.js 26.15.1, Python 3.13  
**Canonical publisher:** `scripts/publish_dataset.py`

## 1. GitHub Actions workflows

| Workflow | Trigger | Purpose |
|---|---|---|
| `verify.yml` | push, pull request, manual | Freeze check, root/app/API type checks, tests, builds, data validation, Python syntax/tests, sanity gate, published-data integrity |
| `scrape-full.yml` | every 8 hours at 00:00/08:00/16:00 UTC + manual | Full scrape, candidate enrichment, validation, regression gate, guarded publish, post-publish geocoding |
| `scrape-quick.yml` | manual only | Faster scrape without enrichment/geocoding, using the same candidate and publish gates |

Both scrape workflows share the `data-publish` concurrency group with `cancel-in-progress: false`. They cannot publish concurrently. Their GitHub token has only the permissions required to commit published files and update the single data-pipeline alert issue.

## 2. Candidate-first publication — critical invariant

**A scrape must never replace the last approved catalogue until every gate passes.**

The workflows use this sequence:

1. Scrape into ignored `data/candidates/scraped_opportunities.json`.
2. Merge history from the last approved `data/scraped_opportunities.json` using `--preserve-history`.
3. Write per-run source health to `data/candidates/scraper_health.json`.
4. Run Node validation against the candidate.
5. Run the Python sanity/regression gate against the candidate and its candidate health report.
6. Only after both gates pass, copy the candidate to `data/scraped_opportunities.json` and promote its health report.
7. Run `scripts/publish_dataset.py --with-seeds`, which independently revalidates and reruns the regression gate before writing the manifest and public immutable snapshot.
8. On the full workflow, refresh the public location sidecar only after publication succeeds.
9. Commit only the approved canonical dataset, manifest, reports, health, public snapshots, location cache, and generated seed file.
10. Upload the candidate and reports as workflow artifacts (90-day retention).

If scraping, validation, the regression gate, publishing, or post-publish work fails, the bot commit step does not run. The last approved catalogue remains unchanged. Failed candidate data is available as a workflow artifact and is not committed.

The `data/candidates/` directory is git-ignored by design. Do not add it to the bot commit allow-list.

## 3. Running a candidate locally

Install dependencies first:

```bash
npm ci
python -m pip install -r requirements.txt
```

Run a full candidate pass without touching the canonical dataset:

```bash
python scripts/scrapers/run_all.py --multi --detailed \
  --preserve-history \
  --output data/candidates/scraped_opportunities.json \
  --health-output data/candidates/scraper_health.json
```

Validate and compare it to the last published manifest:

```bash
node scripts/validate-data.mjs data/candidates/scraped_opportunities.json
python scripts/sanity_gate.py \
  --current data/candidates/scraped_opportunities.json \
  --previous data/manifest.json \
  --health data/candidates/scraper_health.json
```

Only if both commands pass, promote and publish:

```bash
npm run promote:data -- --candidate data/candidates/scraped_opportunities.json --health data/candidates/scraper_health.json
python scripts/publish_dataset.py --with-seeds
python scripts/geocode_published.py
```

Do not use `--skip-validator` or `--skip-gate` in CI or for a production publish. Do not manually edit a manifest or public snapshot to force the integrity check green.

## 4. Verification workflow

The verification workflow runs independent checks before the publication integrity check so one failure does not hide another:

1. Install dependencies.
2. Check the frozen legacy `src/` tree.
3. Type-check root, deployed app, and API.
4. Run migration and server-session security tests.
5. Build root and deployed app.
6. Run Node data validation.
7. Compile Python sources and run Python unittest discovery.
8. Run the Python sanity/regression gate.
9. Run published-data integrity even if an earlier data gate failed.

`npm run verify:all` is the local aggregate command. It includes all three type checks, tests, both builds, Node validation, Python compile/tests, the sanity gate, and published-data integrity.

## 5. Regression gate policy

The sanity gate is intentionally strict:

- Total item count: within ±20% of the previous manifest.
- Per-source counts: within ±50%, with small-source noise handled separately.
- Absolute checks: non-empty array, valid dates/types/links, unique IDs, and non-degenerate type distribution.

Do not relax thresholds just to publish. A large source-level increase must be explained by a source-specific diff, valid official listings, correct classification, no duplicate records, and acceptable freshness. A blocked source is a transport problem, not permission to accept arbitrary growth.

## 6. Published-data integrity

The following must all describe the same parsed dataset:

- `data/scraped_opportunities.json`
- `data/manifest.json`
- `public/data/manifest.json`
- The immutable file named by `published_file`

The verifier checks canonical SHA-256, short hash, filename, item count, public manifest equality, and canonical equality with the immutable public snapshot. A mismatch is a release blocker.

## 7. Failure handling

- The scrape workflow uploads the candidate and reports even when a gate fails.
- The failure rail creates or comments on one `data-pipeline-alert` issue.
- The alert uses the candidate's own source-health report, not the previous published health report.
- Investigate source-specific failures and candidate diffs before retrying.
- Do not push a failed candidate to the canonical data path.

## 8. Authentication and private edit storage

See [SECURITY.md](SECURITY.md) before deploying server-side authentication. The app requires server-side scrypt credential configuration and a private Vercel Blob store. The previous public edit blob must be migrated, deleted, and its old token revoked before the new private-store code is deployed. Enable Vercel Firewall rate limiting for `POST /api/auth/login`.

## 9. Operational commands

| Command | Purpose |
|---|---|
| `npm run verify:all` | Complete local verification suite |
| `npm run test:python` | Python unittest suite |
| `npm run check:python` | Compile all Python scripts/tests |
| `npm run validate` | Validate canonical JSON |
| `npm run verify:data-integrity` | Verify canonical/manifest/public snapshot agreement |
| `npm run scrape:sources` | List configured multi-source scrapers |
| `npm run geocode:published` | Refresh location sidecar after a successful publish |
