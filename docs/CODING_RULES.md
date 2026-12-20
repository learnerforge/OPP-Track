# Coding rules

These rules apply to the active OPP-Track implementation. The [master engineering plan](engineering/MASTER_PLAN.md) defines architecture and delivery order.

## 1. Correctness and scope

1. Prefer explicit, testable logic over clever abstractions.
2. Inspect callers, data contracts, workflows and tests before changing a module.
3. Do not introduce a new runtime, database or service without measured need and an approved migration plan.
4. Do not weaken validation or regression thresholds just to make CI green.
5. Never claim deployment or runtime verification without recorded evidence.

## 2. Data pipeline rules

- Source adapters must distinguish verified empty results from blocked, timeout, network, parse and schema failures.
- A source failure must not delete or age out records.
- Preserve provenance and original URLs; normalize URLs without dropping meaningful parameters.
- Do not overwrite a verified field with a weaker or missing parse.
- Use stable identity and deterministic deduplication; test cross-source collisions.
- Every parser behavior change needs fixtures and regression tests.
- Never hand-edit canonical data, manifests, health reports, immutable public snapshots or generated seed files.

## 3. Classification rules

- Keep primary opportunity type separate from topic tags.
- Geography and participation mode are independent dimensions.
- Use explicit organiser evidence before heuristic inference.
- Unknown is a valid value and must not be silently converted to online, offline, global or India-specific.
- Store evidence/confidence/version for inferred fields where the schema supports it.
- Add labelled evaluation cases for every material rule change.

## 4. TypeScript and frontend

- Keep strict TypeScript types; validate untrusted API and JSON input at boundaries.
- Keep UI components focused; put reusable query/filter logic in tested helpers.
- Preserve URL state for shareable search/filter views.
- Handle loading, empty, stale, error and partial-data states distinctly.
- Ensure keyboard access, semantic labels, responsive layouts and accessible focus states.
- Do not put secrets in Vite environment variables or browser storage.

## 5. Python and automation

- Keep scraper transport, extraction, normalization and persistence concerns separated.
- Apply bounded retries only to transient failures.
- Use per-host concurrency limits and explicit timeouts.
- Make jobs idempotent and safe to rerun.
- Emit actionable structured diagnostics without secrets or excessive raw payloads.

## 6. Testing and review

- Add tests with every behavior change.
- Run targeted tests first, then the complete test/build/validation suite.
- Include negative tests for malformed input, source outage, empty data and publication mismatch.
- Record commit SHA and CI run URL in progress documentation.
- Keep changes small enough to review and roll back.

## 7. Documentation

- Keep one authoritative roadmap: `docs/engineering/MASTER_PLAN.md`.
- Update the requirements matrix and progress log only with verified evidence.
- Preserve dated reports as immutable history.
- Update [documentation index](INDEX.md) when files are added, archived or removed.
