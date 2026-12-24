**Evidence policy:** This file is a dated record of test observations, not a live CI dashboard. Append new run evidence with commit SHA and workflow URL; do not overwrite prior historical results. Current status is tracked in [PROGRESS.md](PROGRESS.md).

# Test report

## Baseline (2026-10-22)

| Command | Result | Notes |
|---|---|---|
| `npm run typecheck` | PASS | Root legacy `src/` |
| `npm run typecheck:app` | PASS | Deployed app |
| `npm run typecheck:api` | PASS | Vercel functions |
| `npm run validate` | PASS | 2,887 records, 70 sources; three allowed duplicate-title warnings |
| `npm run verify:data-integrity` | PASS | Canonical file and served snapshot hash to `0072aef6…` |
| `npm test` | PASS | 23 legacy migration tests |
| `npm run build:app` | PASS | Production Vite build completed |
| `pytest tests -q` | PASS | 13 sanity-gate tests |

The initial sandbox blocked `esbuild` and temp-directory operations; the final
test/build commands were rerun with approved local execution and passed.



## 2026-12-20 — reliability tranche verification

- Workflow run #562, commit `c2f08606b7b75bd54fbcb918b9a2fbb5b8195019`: [GitHub Actions](https://github.com/learnerforge/OPP-Track/actions/runs/50643169697).
- Passed: npm security audit, freeze check, root/app/API TypeScript, npm tests, root/app builds, Node data validation, and Python unittest discovery (31 tests).
- Failed: published data integrity (manifest SHA-256 does not match canonicalized dataset) and live Python sanity gate (3,869 canonical records vs 2,887 manifest baseline; source-level deltas remain unexplained).
- Adapter changes after this commit require a later workflow run before they can be considered verified.


## 2026-12-20 — adapter relevance and partial-scan verification

- Workflow run #565, commit `5feecda545584b1b3dd9431f18d375af92811c51`: [GitHub Actions](https://github.com/learnerforge/OPP-Track/actions/runs/50643226886).
- Passed: npm security audit, freeze check, root/app/API TypeScript, npm tests, both builds, Node data validation and Python unittest discovery (31 tests).
- Failed: published data integrity because the manifest SHA-256 does not match the canonicalized dataset; live sanity gate because the canonical candidate is 3,869 vs 2,887 baseline (+34%) and 14 source deltas exceed the configured threshold.
- This run includes the source-outcome guard, partial-scan retention and Microsoft/Indeed/Himalayas/Remotive/LinkedIn parser safeguards. No canonical or public data was changed.


## 2026-12-20 — data audit and taxonomy tranche

- Workflow run #656, commit `49db7337`: [GitHub Actions](https://github.com/learnerforge/OPP-Track/actions/runs/50645287797).
- Passed: freeze check, root/app/API TypeScript, npm tests, root/app builds, Node validation, read-only catalogue audit and Python unittest discovery (**48 tests**).
- Failed: published-data integrity (canonical/manifest SHA-256 mismatch) and live sanity gate (3,869 candidate records vs 2,887 published baseline; source-level regressions unexplained).
- Read-only catalogue audit: 1,934 quality signals across eight rules, including 1,105 source/type mismatches, 499 location/mode conflicts, 131 non-detail URLs and 55 remote/offline contradictions. Signals overlap and are not unique-record counts.
- This run includes Job/Course taxonomy validation, source-specific parser safeguards, strict Fastweb/Buddy4Study URL rules, synthetic fallback guard, and diagnostic audit. It does not mean the existing canonical dataset was corrected or published.


## 2026-12-20 — publication recovery verification

- Workflow run #677, commit `9f837af6`: [GitHub Actions](https://github.com/learnerforge/OPP-Track/actions/runs/50645898918).
- Passed: root/app/API TypeScript, npm tests, both builds, Node validation, read-only catalogue audit and Python unittest discovery (**50 tests**).
- Failed: published-data integrity (canonical/manifest checksum mismatch) and live sanity gate (3,869 vs 2,887 baseline; source deltas unresolved).
- Added and passed a regression test proving that a matching canonical hash with incomplete public artifacts triggers repair rather than an idempotent early-return failure.
- Publisher now writes the immutable snapshot first, updates the private manifest, and atomically replaces the public manifest last as the serving pointer. This improves recovery but does not resolve the current legacy manifest mismatch.


## 2026-12-20 — matched-record preservation verification

- Workflow run #691, commit `bab025ba`: [GitHub Actions](https://github.com/learnerforge/OPP-Track/actions/runs/50646267496).
- Passed: root/app/API TypeScript, npm tests, both builds, Node validation, read-only catalogue audit and Python unittest discovery (**51 tests**).
- Failed: published-data integrity and Python sanity gate; the same canonical/manifest checksum mismatch and unexplained source-level deltas remain.
- Added and passed a regression test showing that empty/unknown values from a new parse no longer erase previously populated deadline, eligibility, location/mode, organiser, prize, participant, duration or notes fields; corrected type and new non-empty values still win.


## 2026-12-20 — verified-empty lifecycle contract

- Workflow run #704, commit `8ca850b7`: [GitHub Actions](https://github.com/learnerforge/OPP-Track/actions/runs/50646673179).
- Passed: TypeScript checks, npm tests, builds, Node validation, catalogue audit and Python unittest discovery (**55 tests**).
- Failed: published-data integrity and Python sanity gate; canonical/manifest checksum mismatch and source-level candidate deltas remain.
- Added `ScrapeEmptyVerified`, requiring evidence, parser version, a successful HTTP status and at least one page checked. Both scraper runners persist this evidence; the sanity gate treats verified-empty as a completed scan rather than an unavailable source.
- No adapter currently emits verified-empty; legacy empty lists remain `empty_unverified`.


## 2026-12-24 — candidate-first pipeline and published-snapshot API verification

- Workflow run #833, commit `77520bbd552b55c5b650870a073f357a6647ed46`: [GitHub Actions](https://github.com/learnerforge/OPP-Track/actions/runs/51588749243).
- Passed: root/app/API TypeScript, root and app builds, Node test suite (**43 checks**), Node data validation, read-only catalogue audit, Python syntax compilation for all `scripts/` and `tests/`, Python unittest discovery (**76 tests**) and source-freeze check.
- Failed: published-data integrity and Python sanity gate. Canonical data remains 3,869 records while the approved public snapshot remains 2,887 (+34%); 13 source-level deltas remain outside the configured ±50% threshold. No thresholds were weakened.
- Candidate pipeline: scraper and enrichment writes now target `data/candidates/`; merge baseline must pass private/public manifest parity and checksum validation; candidate health is bound to the exact candidate SHA-256 and item count; promotion has a durable recovery journal and rollback tests.
- API: handlers serve the verified immutable public snapshot referenced by `public/data/manifest.json`, not the mutable canonical candidate. Source-health data is suppressed if its checksum/count does not match the served generation.
- Legacy direct-write utilities were disabled or redirected to the published snapshot. The full/quick scrape workflows remain guarded and were not executed against live sources.
- npm audit still reports **9 vulnerabilities (1 moderate, 6 high, 2 critical)**; the audit step is non-blocking pending issue #8. Private Blob/admin authorization remains a release blocker under issue #7.
