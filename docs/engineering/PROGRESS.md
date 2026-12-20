# Engineering progress

## Current phase

P0 — restore trustworthy data gates and source reliability.

## Work completed in this session

- Reconfirmed that `app/` is the Vercel-deployed frontend, root `src/` is frozen, and `frontend/` is a legacy tracker tree.
- Confirmed the active catalogue path is JSON-backed; the PostgreSQL migration is not connected to the active application.
- Updated the repository README to describe the actual deployed architecture and the current stale-publication condition.
- Expanded the implementation plan with authoritative paths, taxonomy, phased delivery and release acceptance criteria.
- Aligned `scripts/sanity_gate.py` with the seven categories already accepted by `scripts/validate-data.mjs`.
- Expanded sanity-gate tests to accept all seven canonical categories while still rejecting unknown categories.

## Latest CI evidence

- Verification run #442 is testing commit `b065da5f1477bdc3fb5e6407f44d4a5141c3338f`: [GitHub Actions](https://github.com/learnerforge/OPP-Track/actions/runs/50640379440).
- Typecheck, deployed-app typecheck, API typecheck, npm test, npm audit and the frozen-`src/` check passed in the observed run. Build and later gates were still running at the last inspection.
- The previous scheduled run #142 completed the scrape stage and produced 3,025 candidate records, but the regression gate blocked publication.
- That run exposed the old four-category sanity-gate enum, plus source regressions: NPTEL and SWAYAM returned zero records; Turing's sitemap parser found zero job URLs; several other sources changed sharply.
- The scheduled run did not publish or overwrite the committed 2,887-record catalogue. The last published manifest remains dated 2026-10-23.

## Current risks / blockers

1. NPTEL's adapter found no course cards despite HTTP 200; its page selectors likely no longer match the live page.
2. SWAYAM's configured `/explorer` URL returned HTTP 404.
3. Turing's sitemap parser found no matching job URLs.
4. The remaining source-count shifts require investigation before any regression threshold is changed.
5. The shared edit flow still lacks enforceable server-side authentication; a browser gate or Vite-exposed token is not security.
6. Production deployment and live API health have not been verified.

## Next implementation actions

1. Inspect the current markup/API contracts for NPTEL, SWAYAM and Turing; add fixture-based parser tests before changing selectors.
2. Make source health distinguish transport failures, parser failures, genuine empty results and successful non-empty results.
3. Add tests proving a failed source cannot erase its last-known-good records.
4. Re-run all data gates on a candidate; publish only after the regression and integrity checks pass.
5. Add API and deployed-app regression tests, then harden or disable shared editing.
6. Verify the live deployment and scheduled publication path.

## Protected data policy

Do not hand-edit `data/scraped_opportunities.json`, `data/manifest.json`, `public/data/` or generated seed files to make CI green. These files are changed only by the guarded publication process after the candidate passes validation and regression checks.
