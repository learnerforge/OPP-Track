# OPP-Track Discovery Platform — Product and Engineering Plan

**Status:** implementation baseline  
**Reference:** https://techsnap.in/events  
**Principle:** reproduce useful discovery workflows, not third-party branding, copy, or source code.

## 1. Product objective

Turn OPP-Track into a dependable India-focused opportunity and technology-event discovery platform. It should help a student answer:

- What is happening or accepting applications?
- What is relevant to my interests, eligibility, location and budget?
- When does the event happen, and when does registration close?
- Is it online, hybrid or in person?
- Is the information verified, current and directly actionable?

The product must not optimize for catalogue size at the expense of correctness. A smaller verified catalogue is better than a large catalogue full of expired, duplicated, misclassified or fabricated listings.

## 2. Reference experience to adopt

The Techsnap Events page demonstrates these useful patterns:

- A date-first upcoming feed.
- A concise event card with date, title, location/format and registration action.
- Filter dimensions for city, month, format, topic, online and free.
- Summary counts for upcoming, free and online listings.
- Calendar/date navigation and a complete chronological list.
- A clear distinction between event details and registration action.

OPP-Track should implement these as original components and data contracts. Do not scrape Techsnap as a source unless its terms and permission explicitly allow it; use organisers and first-party registration pages as the evidence hierarchy.

## 3. Product information architecture

### Public discovery
1. **Discover** — date-sorted opportunity feed, search, filters, summary counts.
2. **Calendar** — month/week/list views, event date and application deadline displayed separately.
3. **Categories** — Hackathons, Internships, Competitions, Scholarships, Fellowships, Certifications and general Events.
4. **Topics** — AI/ML, Data Science, Web, Cloud, Cybersecurity, IoT, Robotics, Space, Startups, Open Source and other controlled tags.
5. **Locations** — India, state, city, venue; online/hybrid/in-person.
6. **Opportunity detail** — full description, eligibility, cost, organiser, source evidence, dates, verification status and registration link.
7. **Saved items** — user-local saved list and optional reminders; never mixed into public catalogue data.

### Admin / operations
- Source health dashboard.
- Candidate review queue.
- Duplicate review queue.
- Expiry and freshness queue.
- Manual corrections with audit history.
- Publish preview and explicit promotion gate.

## 4. Canonical classification model

Do not overload one `type` field with unrelated concepts.

### Primary category
`Hackathon | Internship | Certification | Competition | Scholarship | Fellowship | Event`

### Event format
`Meetup | Conference | Workshop | Webinar | Bootcamp | Summit | Networking | CareerFair | DemoDay | Other`

The event format is meaningful mainly when `type = Event`; hackathons remain a primary category and can also have an event format if needed.

### Topic
A controlled, multi-value list, for example `AI`, `GenAI`, `DataScience`, `Cloud`, `Cybersecurity`, `IoT`, `Robotics`, `Space`, `Startups`, `OpenSource`.

### Separate dimensions
- `delivery_mode`: `InPerson | Online | Hybrid | Unknown`
- `cost_type`: `Free | Paid | FreeWithOptionalCost | Unknown`
- `registration_status`: `Open | OpensSoon | Closed | Waitlist | Unknown`
- `verification_status`: `Verified | PartiallyVerified | Unverified | NeedsReview`

No classifier may infer Free, Open, student eligibility or physical location from absence of information.

## 5. Event date and deadline semantics

These are different fields and must never be merged:

- `start_at` / `end_at`: when the event or programme takes place.
- `application_deadline`: last date/time to apply or register.
- `registration_opens_at`: when registration begins.
- `timezone`: explicit IANA timezone where known; use `Asia/Kolkata` only when the organiser's Indian-local time is confirmed.
- `deadline_type`: `Fixed | Rolling | NotAnnounced | NotApplicable`.

An empty date is not a rolling deadline unless the source explicitly says rolling. Unknown dates stay null and are not fabricated.

## 6. Source-of-truth and evidence hierarchy

1. Official organiser event page or official organiser announcement.
2. Official registration page linked by the organiser.
3. Recognised registration platform event page.
4. Trusted community/event partner page.
5. Aggregator listing (discovery lead only until corroborated).

Every record should preserve:
- original source URL;
- canonical event URL;
- registration URL;
- source name and source record identifier where available;
- `first_seen_at`, `last_seen_at`, `last_verified_at`;
- verification method and evidence notes;
- source-specific raw fields only in temporary candidate artefacts, not public records.

Never invent URLs, dates, fees, venue, prizes, eligibility or organiser names.

## 7. Ingestion and publication lifecycle

`discover → fetch → parse → normalize → classify → resolve identity → deduplicate → enrich → validate → review → promote → publish`

- Scrapers write only to candidate storage.
- Every candidate carries source provenance.
- Hard validation rejects malformed records.
- Quality checks flag suspicious but structurally valid records.
- Classification confidence below threshold goes to review, not a guessed category.
- Growth anomalies require source-level review.
- Only a reviewed candidate can replace the published snapshot.
- Publication is atomic and updates the manifest last.
- Rollback restores the previous immutable snapshot.

## 8. Quality gates

### Hard failures
- Invalid JSON or schema.
- Missing title or stable identity.
- Invalid or non-HTTP(S) URLs.
- Invalid dates or impossible date ranges.
- Unknown enum values.
- Duplicate stable IDs.
- Same canonical URL duplicated without a documented exception.
- Registration URL that points to a search page or unrelated page.
- Candidate/published checksum mismatch.
- Unexpected empty or catastrophic source drop.

### Review warnings
- Event date is in the past but record is still marked upcoming.
- Registration is closed or deadline passed.
- Missing last verification timestamp.
- Unusual source growth or sudden source disappearance.
- Unusually short/long title or generic placeholder text.
- Location conflicts with delivery mode.
- Price/cost or eligibility inferred rather than evidenced.
- Registration URL redirects to an unrelated destination.

## 9. Storage and performance design

Keep the existing no-database architecture unless measurements prove it insufficient.

- One canonical normalized catalogue.
- One compact manifest with schema version, checksum, counts and generation metadata.
- One immutable published snapshot per release; retain a small bounded number of previous snapshots.
- Candidate JSON and raw source payloads are temporary CI artefacts with short retention, not Git-tracked history.
- Do not commit browser caches, HTML captures, screenshots or raw scrape payloads.
- Deduplicate by canonical URL and stable content fingerprint.
- Store normalized fields once; do not store duplicate derived values.
- Keep large descriptions and raw HTML out of the list payload; fetch detail data lazily only if required.
- Serve the feed through pagination and filters; do not download the entire catalogue for every initial page.
- Enable gzip/Brotli at the hosting layer and long-lived immutable caching for content-hashed assets.
- Measure actual raw and compressed sizes before selecting hard size budgets.

## 10. Frontend behaviour

### Initial screen
- Summary strip: total upcoming, free, online/hybrid and closing soon.
- Search input.
- Date range/month selector.
- Filter chips for category, format, topic, city, delivery mode and cost.
- Sort by event date, application deadline, recently verified and title.
- Result count and clear-filters action.

### Event card
- Date/time with timezone.
- Title and organiser.
- Primary category and format.
- City/venue or Online/Hybrid.
- Cost indicator only when verified.
- Registration state and deadline.
- Last verified indicator.
- One primary registration link; details link when separate.

### Accessibility and responsiveness
- Keyboard-operable filters and dialogs.
- Semantic headings and buttons.
- Visible focus states and sufficient contrast.
- Mobile-first layout; no horizontal overflow.
- Empty, loading, partial-data and error states.

## 11. Implementation phases

| Phase | Deliverable | Exit criteria |
|---|---|---|
| 0 | Product/data contract and branch baseline | Docs approved; default branch and working tree state recorded |
| 1 | Canonical schema and taxonomy | Python, Node, API and frontend use the same enum definitions |
| 2 | Ingestion/classification/deduplication | Unit fixtures cover aliases, ambiguous types, duplicate and date cases |
| 3 | Candidate-first pipeline | No scraper can overwrite published data directly |
| 4 | Data quality and review | Every hard gate blocks; warnings are reviewable |
| 5 | API/query layer | Pagination, filters, stable sort, ETag/cache and typed errors |
| 6 | Discovery frontend | Search/filter/calendar/cards work on desktop and mobile |
| 7 | User features and admin | Saved items, reminders, protected edits and audit trail |
| 8 | Storage/performance | Measured bundle/data sizes, compressed transfer and bounded history |
| 9 | Release | CI green, migration rehearsed, rollback tested, deployment config verified |

## 12. Non-goals

- No blind copying of Techsnap page markup or branding.
- No fabricated or AI-invented event listings.
- No AI-only automatic publication.
- No mandatory paid database.
- No giant raw HTML archive in Git.
- No relaxation of data-quality gates to inflate listing counts.

## 13. Transitional compatibility gate\n\nThe legacy seed model under frozen `src/` still declares only the original four v1 categories. The ingestion layer can correctly identify Scholarship, Fellowship and Event records, but `scripts/promote_candidate.py` intentionally refuses to promote those categories until the v2 app and seed migration replace the legacy type contract. This prevents a valid new classification from breaking the old build or silently being coerced into a wrong category. Do not remove this gate until the v2 catalogue is the sole production source and the legacy seed path is retired.\n\n## 14. Release acceptance checklist

- [ ] One canonical schema and taxonomy across all runtimes.
- [ ] Event date and application deadline are separate.
- [ ] Every public record has provenance and verification metadata.
- [ ] Unknown/ambiguous classification is reviewable.
- [ ] Duplicate records are collapsed without losing source evidence.
- [ ] Expired and closed opportunities are archived, not deleted silently.
- [ ] Candidate data cannot overwrite the published snapshot before all gates pass.
- [ ] API supports pagination and deterministic filtering/sorting.
- [ ] UI exposes the Techsnap-inspired discovery workflow with original design.
- [ ] Raw and compressed storage sizes are measured.
- [ ] CI, migration, security and rollback tests pass.
