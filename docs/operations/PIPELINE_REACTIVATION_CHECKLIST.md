# Data-pipeline reactivation checklist

**Status:** Operational guardrail; reactivation is not approved  
**Last reviewed:** 2027-01-02  
**Related issue:** [#109 — define and verify the safe reactivation gate](https://github.com/learnerforge/OPP-Track/issues/109)  
**Authoritative workflows:** `.github/workflows/scrape-full.yml` and `.github/workflows/scrape-quick.yml`

This checklist defines the evidence and approvals required before restoring automated scraping or publication. It does not enable workflows, change repository variables, or authorize publication.

## 1. Current safety posture

The inspected full and quick workflows are manual-dispatch only. Both jobs have the guard:

```yaml
if: ${{ vars.ENABLE_DATA_PIPELINE == 'true' }}
```

Both workflows use the shared `data-publish` concurrency group with `cancel-in-progress: false`. The full workflow comments state that scheduled operation is paused during data-engineering work. Do not infer that the repository variable is false from workflow source alone; verify its effective value in repository settings before any operational test.

The 2026-12-31 audit recorded that verification run #1034 failed published-data integrity and the Python sanity/regression gate. The reported manifest and canonical hashes differed, and the candidate catalogue growth exceeded the configured threshold. These are release blockers, not warnings to bypass.

**Default decision: KEEP DISABLED.** A manual dispatch is not evidence that scraping or publication is safe.

## 2. Pre-reactivation evidence checklist

Every item below must be evidenced against the exact commit proposed for reactivation.

### A. Source health and compliance

- [ ] Every enabled source has an explicit outcome: non-empty success, verified empty, blocked, timeout, network error, parse error, schema error, or disabled.
- [ ] HTTP status, parser version, pages/cursors attempted, pagination completion, record count and duration are captured.
- [ ] CAPTCHA, 403/429, DNS, timeout and parser failures are never reported as successful empty results.
- [ ] Source terms, robots policy, API terms and redistribution permissions have been reviewed and recorded.
- [ ] Credentials are stored only as repository secrets and are scoped to the step that needs them.
- [ ] Sanitized fixtures cover representative success, empty, blocked, partial and schema-drift responses.

### B. Candidate validation and data quality

- [ ] Scraping writes to a candidate location; it does not overwrite the approved canonical/public snapshot before validation.
- [ ] Schema, required fields, URL safety, source provenance, identity and classification checks pass.
- [ ] Pagination completion is proven; truncated or capped runs are marked partial.
- [ ] Per-source and total count deltas are explained against a known baseline.
- [ ] Duplicate, stale-record and lifecycle changes have auditable evidence.
- [ ] No quality threshold has been weakened merely to obtain a green run.

### C. Publication integrity

- [ ] The canonical dataset, manifest, API health metadata and public snapshot are generated from the same candidate/build.
- [ ] SHA-256 values, record counts, schema version and build identity agree.
- [ ] Deliberately stale manifests, truncated artifacts and mismatched counts fail validation.
- [ ] The last-known-good published snapshot is retained until the candidate passes every gate.
- [ ] Publication is atomic or otherwise protected against partial promotion.
- [ ] A rollback procedure has been tested and restored artifacts are re-verified by hash and count.

### D. Workflow and operational controls

- [ ] Full and quick workflows share a publication lock and cannot publish concurrently.
- [ ] Cancellation cannot leave partially published artifacts.
- [ ] A disabled manual dispatch produces an unambiguous skipped/disabled summary; it must not scrape, commit or publish.
- [ ] A diagnostic/dry-run path validates adapters and candidate output without write permissions or publication side effects.
- [ ] The effective `ENABLE_DATA_PIPELINE` value is verified by an authorized operator immediately before testing.
- [ ] Failure alerts contain run links and sanitized diagnostics, not credentials or personal data.
- [ ] Production health checks and rollback readiness are verified before publication is enabled.

## 3. Required staged verification

Proceed in order. A failure at any stage stops progression.

1. **Static review:** inspect workflow diffs, permissions, concurrency, secret scope, candidate paths and publication commands.
2. **Disabled-state check:** confirm the repository variable is disabled; dispatching either workflow must not execute scraper or publication steps.
3. **Offline fixture validation:** run deterministic adapter and candidate-validation tests without network access or production writes.
4. **Dry-run validation:** use a non-publishing diagnostic mode. Confirm it cannot commit, upload, promote or modify canonical/public data.
5. **Candidate-only run:** run against controlled inputs and inspect source outcomes, counts, compliance and candidate diff.
6. **Publication rehearsal:** exercise promotion and rollback in a non-production target; verify hashes and record counts after both operations.
7. **Approval:** obtain explicit repository-owner approval referencing the exact commit, test evidence, candidate digest and rollback evidence.
8. **Limited activation:** enable only the specifically approved workflow scope. Do not restore schedules as part of an unrelated fix.
9. **Post-run verification:** inspect the Actions run, published manifest, API health and public snapshot. Disable the pipeline again if any invariant fails.

## 4. Explicit approval record

Before activation, record:

- Approved commit SHA:
- Workflow(s) and scope approved:
- Candidate/build identifier and SHA-256:
- Source compliance evidence:
- Validation and regression run links:
- Publication parity evidence:
- Rollback rehearsal link:
- Approving repository owner:
- Approval timestamp (UTC):
- Planned review/expiry time:

An approval for one commit or one workflow does not authorize a different commit, workflow, schedule, or publication scope.

## 5. Stop conditions

Keep the pipeline disabled and preserve the last-known-good snapshot if any of the following occurs:

- Manifest, canonical data, API health or public snapshot hashes/counts disagree.
- A source is blocked, partial, malformed or unverified-empty but represented as a complete successful scan.
- Source-level or total catalogue deltas are unexplained.
- Source redistribution/compliance checks fail.
- A candidate is published before all validation gates pass.
- Rollback cannot be demonstrated.
- Required approval or evidence is missing.

Do not bypass a failing gate, edit generated catalogue artifacts by hand, or restore schedules to make the system appear active.

## 6. Implementation gaps tracked by issue #109

This document supplies the operational checklist portion of #109. It does **not** claim that the full acceptance criteria are implemented. The following engineering work remains open:

- Verify and document the effective repository variable state.
- Add a clear disabled/manual-dispatch summary.
- Implement a diagnostic mode that cannot publish or commit.
- Demonstrate shared publication locking and recovery behaviour with tests.
- Require explicit approval before enabling publication.
- Restore schedules only after all gates pass and the repository owner approves.

Until those items are implemented and evidenced, the reactivation decision remains **NO-GO**.
