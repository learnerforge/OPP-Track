# Catalogue storage and payload budget

## Current baseline

The approved v1 catalogue was restored from the immutable published snapshot on 2026-12-19:

- Records: 2,887
- Raw snapshot: 1,744,106 bytes (about 1.74 MB); gzip payload: 215,633 bytes (about 216 KB).
- Unique IDs: 2,887; duplicate IDs: 0; valid canonical links: 2,869; repeated canonical-link occurrences: 18; missing/invalid links: 0.
- The 18 repeated-link occurrences were inspected separately; see `docs/DATA_QUALITY_FINDINGS.md`. They are not all duplicate opportunities.
- Raw HTML, browser captures and scrape candidates are not part of the published catalogue.
- Candidate files live under `data/candidates/` and are git-ignored.

This is a measured snapshot size, not a guarantee about future runs. Run `npm run storage:report` to calculate current raw and gzip bytes, category counts, unique IDs, canonical URLs and duplicate counts.

## Rules

1. Keep one normalized public catalogue. Do not store raw HTML or duplicate source payloads in Git.
2. Keep scrape candidates and health reports in ignored temporary storage; CI artefacts have bounded retention.
3. Keep the manifest small: checksum, schema version, record count, category/source histograms and generated timestamp.
4. Keep user-specific edits in a separate private store, never in the public JSON.
5. Prefer stable IDs and canonical URL deduplication over repeated copies of the same listing.
6. Use minified JSON for published snapshots and gzip/Brotli at the hosting edge.
7. Keep only a bounded number of rollback snapshots; use immutable content-hash names.
8. Do not store derived countdowns, urgency labels or repeated display strings.

## Initial guardrails

The storage report currently uses conservative caps:

- Raw JSON: 5 MiB.
- Gzip-compressed JSON: 2 MiB.

These are ceilings, not targets. Tighten them only after measuring a representative dataset and reviewing whether descriptions or required metadata were lost. The report must not silently truncate records to fit a budget.

## Future v2 optimization

- Keep list-card fields in the paginated feed.
- Move long descriptions and evidence history to a detail endpoint only if the payload measurement justifies it.
- Keep source evidence compact and structured.
- Retain source-specific raw responses only as short-lived CI artefacts when debugging is necessary.
- Measure transfer size, first-page latency and cache hit rate before introducing a database or a second storage service.
