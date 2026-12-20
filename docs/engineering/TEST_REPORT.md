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
