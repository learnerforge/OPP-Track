# Data contract

**Status:** Active transitional contract (2026-12-20)  
**Owners:** Scraper pipeline and publication pipeline  
**Authority:** [Master engineering plan](engineering/MASTER_PLAN.md)  
**Runtime references:** `scripts/scrapers/base.py`, `scripts/validate-data.mjs`, `scripts/sanity_gate.py`, `app/src/data.ts`, `api/_lib/types.ts`

## 1. Data flow and ownership

```text
source adapters
  -> normalized ScrapeItem records
  -> deduplication and merge/lifecycle
  -> data/scraped_opportunities.json (canonical candidate)
  -> guarded publisher
  -> data/manifest.json + public/data/immutable snapshot
  -> app/ and read-only API
```

| Artifact | Role | Writer | Rule |
|---|---|---|---|
| `data/scraped_opportunities.json` | Canonical candidate dataset | `scripts/scrapers/run_all.py` | Never hand-edit |
| `data/scraper_health.json` | Per-source outcome report | Scraper orchestrator | Failure must be distinguishable from absence |
| `data/manifest.json` | Canonical publication metadata | `scripts/publish_dataset.py` | Never hand-edit |
| `public/data/manifest.json` | Public snapshot pointer | Publisher | Generated only |
| `public/data/opportunities.<sha8>.json` | Immutable public dataset | Publisher | Generated only; checksum and record parity required |
| `data/reports/publish-*.md` | Historical publication report | Publisher | Append-only evidence |

The application is currently JSON-backed. Database migration files are preparatory and are not used by the active runtime.

## 2. Current opportunity type taxonomy

The active Python validator and sanity gate accept exactly these nine values:

- `Hackathon`
- `Internship`
- `Job`
- `Course`
- `Certification`
- `Competition`
- `Scholarship`
- `Fellowship`
- `Event`

The taxonomy separates regular `Job` listings from `Internship`, and learning `Course` listings from `Certification`. Do not map a regular job to Internship, a course to Certification, or a developer tool to Certification. Grant and Resource are not primary types; quarantine records that cannot honestly fit an approved category. Any future taxonomy change requires migration, frontend/API compatibility, validation, tests and data reclassification evidence.

Topic tags are not primary types. Examples: `AI`, `ML`, `Robotics`, `Cybersecurity`, `Web3`, `Space`.

## 3. Record fields

The scraper's `ScrapeItem` currently serializes:

| Field | Meaning | Contract |
|---|---|---|
| `title` | Human-readable opportunity name | Required, non-empty |
| `type` | Primary opportunity category | Required; one of nine values above |
| `source` | Source/platform label | Required, non-empty |
| `link` | Original opportunity/application URL | HTTP(S) URL or empty; never fabricate |
| `deadline` | Application/registration deadline | Empty for unknown/rolling; otherwise valid `YYYY-MM-DD` |
| `eligibility` | Audience/region/education requirements | Preserve source evidence; do not claim global eligibility by default |
| `tags` | Topic and useful facets | Array of strings |
| `notes` | Provenance, restrictions and context | Do not replace structured fields with guesses |
| `date_added` | First catalogue date | Preserve through merge |
| `location` | Transitional free-text location/mode field | Currently overloaded; do not assume it is a city |
| `location_mode` | Participation mode | `online`, `offline`, `hybrid` or `unknown`; not yet fully surfaced by app/API |
| `organizer` | Organiser/company | Optional |
| `prize_pool` | Prize/benefit | Optional |
| `participants` | Participant information | Optional |
| `duration` | Opportunity duration | Optional |
| `first_seen`, `last_seen`, `last_verified` | Lifecycle timestamps | Preserve and update only on evidence |
| `missing_runs` | Consecutive complete healthy misses | Never advance for unavailable/partial sources |

Fingerprint identity is currently derived from normalized title, source and type. URL normalization is used as a secondary merge key. Identity strategy needs cross-source collision tests before schema expansion.

## 4. Geography and participation mode

Geography and participation mode are independent dimensions.

- A city or country mention is not proof of physical attendance.
- “Remote” does not mean worldwide; preserve candidate-region restrictions.
- “Open to students in India” is eligibility/geography evidence, not proof of offline mode.
- Explicit in-person/on-site/venue evidence supports offline.
- Explicit remote/online/virtual evidence supports online.
- Explicit hybrid evidence supports hybrid.
- If evidence is insufficient or contradictory, use `unknown` and route it for review.

The current `location` field mixes mode labels, countries, cities and placeholders. A future versioned schema should separate `participation_mode`, `country`, `state`, `city`, `venue`, `remote_eligible_regions`, and evidence/confidence. Do not bulk-convert existing values without item-level evidence.

## 5. Source outcome and lifecycle contract

| Outcome | Meaning | Merge behavior |
|---|---|---|
| `ok` | Non-empty adapter result | Merge observed records; missing counters may advance only for a complete source scan |
| `partial` | Explicit capped/incomplete scan | Merge observed records; preserve unseen prior records; do not advance missing counters |
| `empty_unverified` | Empty list without proof of a complete successful parse | Treat as unavailable; preserve prior records |
| `blocked` | Access denied/challenge/rate limit | Treat as unavailable; preserve prior records |
| `error` | Unexpected adapter failure | Treat as unavailable; preserve prior records |
| `timeout`, `network_error`, `parse_error`, `schema_error` | Fine-grained future outcomes | Treat as unavailable; preserve prior records |
| `success_empty_verified` | Reserved for a future adapter with explicit proof of complete successful zero-result scan | Only then may absence advance lifecycle |

A successful HTTP status with zero selector matches is not sufficient evidence of a verified empty result. Legacy list-returning adapters cannot currently prove `success_empty_verified`; empty means `empty_unverified`.

## 6. Publication invariants

- The canonical candidate, manifest and public immutable snapshot must describe the same dataset generation.
- SHA-256 is calculated from canonical JSON (compact separators, UTF-8, trailing LF) by the publisher/verifier.
- Manifest record count, filename digest, `published_sha8`, full checksum and public manifest must match.
- Publication must fail closed on a checksum/count/schema/source-regression mismatch.
- The publisher writes the immutable payload first, updates the private manifest, then atomically replaces the public manifest as the serving pointer.
- If an interrupted publish leaves the private manifest updated but public artifacts incomplete, the next publish attempt must verify and repair rather than take an idempotent early return.
- A failed publish must preserve the last-known-good public snapshot.
- No generated data file may be edited manually to bypass a gate.

## 7. Current known integrity blocker

The published baseline manifest is dated 2026-10-23 and describes 2,887 records with digest prefix `34630a54`. The current canonical candidate was observed at 3,869 records, and its canonicalized SHA-256 does not match the manifest. This is an unresolved integrity and regression blocker, not permission to regenerate the manifest over an unreviewed candidate. See [source delta audit](engineering/SOURCE_DELTA_AUDIT.md) and [progress](engineering/PROGRESS.md).

## 8. Acceptance tests

Before a candidate can publish, CI must prove:
1. Required fields and seven-category taxonomy validate.
2. Dates and URLs are valid or explicitly unknown.
3. Duplicate identity and URL collisions are detected.
4. Blocked, error, empty-unverified and partial sources preserve prior records.
5. Location mode does not infer offline from city, country or student-audience mentions.
6. Classification changes have fixture/gold-set evidence.
7. Manifest checksum/count/filename and public snapshot content are identical.
8. Regression thresholds pass or every approved exception is explicitly documented with source-level evidence.


## Schema version 2 — participation and geography separation (2026-12-28)

New candidate records use manifest `schema_version: 2`. The migration is backward-compatible: legacy records without these fields remain readable and are not assigned invented geographic values.

| Field | Meaning | Allowed / format |
|---|---|---|
| `participation_mode` | Canonical mode in which the opportunity is undertaken | `online`, `offline`, `hybrid`, `unknown` |
| `location_mode` | Legacy alias retained for older clients | Must equal `participation_mode` on schema-v2 records |
| `country` | Physical/organizing country, where explicitly stated | String; empty when unknown |
| `state` | State/province/region of physical location | String; empty when unknown |
| `city` | City of physical location | String; empty when unknown |
| `venue` | Named physical venue or institution | String; empty when unknown |
| `eligibility_regions` | Countries/regions whose residents or applicants are eligible | Array of strings; independent of venue |

The legacy `location` string is retained for display and compatibility. New adapters should populate structured geography fields only when the source explicitly provides them. Do not infer an offline venue from a city mention, infer worldwide eligibility from the word “remote”, or treat `Online`/ `Offline` as geographic values.

`ScrapeItem` normalizes legacy `location_mode` values into the canonical `participation_mode`, mirrors the value back to the legacy alias, and defaults missing evidence to `unknown` rather than `offline`. Candidate merging preserves previously verified geography/mode when a new scrape does not provide a value and unions eligibility-region evidence conservatively.

The publisher now emits manifest `schema_version: 2`; the current last-approved public snapshot remains version 1 until a fully validated candidate is promoted. No public manifest or generated dataset was manually edited for this schema change. The Node validator accepts legacy records and enforces complete, consistent schema-v2 fields whenever `participation_mode` is present.

This is the storage-contract foundation for issue #20, not completion of the classification migration. Remaining work includes source-by-source field mapping, a labelled evaluation set, location/eligibility conflict adjudication and frontend filter design.
