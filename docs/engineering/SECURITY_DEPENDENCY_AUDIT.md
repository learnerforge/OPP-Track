# Dependency security audit

**Audit date:** 2026-12-23  
**Scope:** npm dependency tree in `package-lock.json` and the GitHub Actions verification log.  
**Status:** Findings confirmed; remediation not yet applied.

## 1. Verified CI finding

Verification run #714 reported **9 npm audit findings: 2 critical, 6 high and 1 moderate**. The workflow deliberately uses `continue-on-error: true` for the npm audit step, so this finding is visible but does not currently block the build.

The lockfile inspected on `master` resolves these affected package versions:

| Package | Locked version | Dependency role | Required action |
|---|---:|---|---|
| `vite` | 6.4.3 | Direct development dependency | Upgrade within the Vite 6 line to at least 6.4.6, then run both application builds and all tests. |
| `cross-spawn` | 7.0.6 | Transitive | Apply a compatible patched transitive update and verify the resolved tree. |
| `nanoid` | 3.3.16 | Transitive | Apply a compatible patched transitive update and verify consumers. |
| `semver` | 6.3.1 | Transitive | Apply a compatible patched transitive update and verify consumers. |
| `source-map-js` | 1.2.1 | Transitive | Apply a compatible patched transitive update and verify consumers. |
| `zod` | 4.1.11 | Transitive | Trace the Vercel Blob/OIDC/CLI-config dependency chain; do not force a major upgrade without API compatibility review. |

The count is advisory findings, not a count of unique vulnerable packages; one package can be affected by multiple advisories.

## 2. Vite-specific release blocker

The repository currently resolves Vite 6.4.3. The Vite maintainers' advisory for the critical network-exposed development-server RCE identifies versions through 6.4.5 as affected and 6.4.6 as patched. The impact condition includes explicitly exposing the Vite dev server to the network. OPP-Track must still upgrade because development tooling should not carry a known critical advisory, even if the production bundle does not run the dev server.

- Advisory: https://github.com/advisories/GHSA-p4f5-76q4-ffq7
- Vite advisory index: https://github.com/vitejs/vite/security/advisories

## 3. Safe remediation procedure

1. Reproduce the current report with `npm audit --json` and retain the JSON output as evidence.
2. Review `npm explain <package>` for each vulnerable transitive package.
3. Apply compatible updates first; do not use `npm audit fix --force` as a blanket operation.
4. Explicitly move Vite to a patched 6.x release (minimum 6.4.6 at the time of this audit) and regenerate the lockfile using npm, not hand-edited lockfile fields.
5. Investigate the Zod chain. The previous audit output indicated that a forced fix would move `@vercel/blob` to major version 3, which is a breaking change. Review the Blob API usage and Vercel OIDC compatibility before considering that upgrade.
6. Run `npm ci`, `npm audit --json`, root/app/API typechecks, both builds, tests and the data validators.
7. Make the npm audit step blocking only after the findings are remediated or each remaining exception has a documented owner, scope and expiry date.

## 4. Security controls that must remain

- Do not commit credentials or tokens.
- Do not re-enable browser-side admin tokens or localStorage-based privileged authentication.
- Keep admin writes fail-closed until server-side authentication, authorization and CSRF protection are implemented.
- Keep CI permissions least-privilege.
- Treat development-server exposure as a security boundary; do not bind it to public interfaces by default.

## 5. Verification status

This document records the findings and remediation plan only. No dependency upgrade is claimed. The latest inspected CI run still has failing publication-integrity and sanity gates; dependency remediation is a separate workstream and must not be used to bypass those data gates.
