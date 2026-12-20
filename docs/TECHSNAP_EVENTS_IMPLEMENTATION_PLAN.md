**Status note (2026-12-20):** Product-reference document only. It does not override the current reliability-first delivery sequence. The [Master engineering plan](engineering/MASTER_PLAN.md) is authoritative; do not begin frontend expansion until data, classification and publication gates are met.

# OPP-Track → Techsnap Events implementation plan

## Product target

Build an opportunity and technology-events discovery website inspired by the information architecture and browsing behaviour of [Techsnap Events](https://techsnap.in/events). This is a functional reference, not a request to copy its branding, text, or proprietary assets.

The reference experience contains:
- A national upcoming-events index with event counts and freshness.
- Quick metrics such as free events, events in the next seven days, and online events.
- Filters for city, month/date, format, topic, delivery mode and price.
- A calendar/date grouping and a chronological event list.
- Each result links to the organiser's registration or source page.
- A separate event/opportunity detail view can be added after the index works.

## Two implementation strategies

### Plan A — Incremental retrofit
Keep the current React/Vite app, Vercel functions, scraper adapters and existing catalogue. Add the event fields, a database, new API queries and the public discovery UI in stages.

Advantages: lowest migration risk, reuses existing source adapters and deployment setup.
Disadvantages: legacy data contracts and duplicated frontend/data paths need gradual retirement.

### Plan B — Clean core rebuild
Keep only proven source adapters and replace the data model, ingestion pipeline, API and UI around a relational database.

Advantages: coherent architecture and clean event taxonomy.
Disadvantages: larger migration, more opportunities for regressions, and a longer path to a usable deployment.

### Selected direction — Hybrid
Use Plan A's incremental migration discipline with Plan B's clean database contract. Keep the existing React/Vite and Vercel deployment. Introduce a new normalized PostgreSQL model, migrate validated catalogue records, and make the public `/events` route query the database. Keep the old JSON catalogue as a read-only migration/rollback snapshot until the database cutover is verified.

## Architecture

```
Existing source adapters
       |
       v
Candidate normalizer + strict taxonomy
       |
       v
PostgreSQL staging tables
       |
       +--> validation + duplicate checks + source freshness checks
       |
       v
Transactional promotion
       |
       v
PostgreSQL published catalogue
       |
       +--> Vercel API: filters, facets, counts, pagination
       |
       v
React /events page
```

PostgreSQL is the source of truth after cutover. Git stores code, SQL migrations, taxonomy definitions and small fixtures—not daily scraped catalogues, HTML pages, screenshots, or duplicate JSON exports.

## Product taxonomy

Keep independent dimensions independent:

- **Primary category:** Hackathon, Competition, Event, Internship, Job, Scholarship, Fellowship, Course, Certification.
- **Event format:** Meetup, Conference, Workshop, Webinar, Bootcamp, Summit, Challenge, Course, Other.
- **Topic:** AI, GenAI, Machine Learning, Data Science, Web Development, Cloud, Cybersecurity, Open Source, Startups, Founders, Robotics, Design, Other.
- **Delivery:** Online, In-person, Hybrid, Unknown.
- **Cost:** Free, Paid, Free/Paid options, Unknown.
- **Lifecycle:** Upcoming, Ongoing, Completed, Cancelled, Postponed, Unknown.
- **Verification:** Verified, Needs review, Unverified, Closed/Expired.

A hackathon can also be a competition; an event can also be a workshop. Do not force format/topic into the primary category. Never map an unknown source type to Hackathon or another guessed category.

## Database

Use Neon PostgreSQL through the Vercel Marketplace integration. The initial schema is in `db/migrations/0001_initial.sql`.

Core entities:
- `opportunities`: canonical listing and searchable/filterable fields.
- `sources`: scraper/source registry.
- `opportunity_sources`: source URLs, source IDs and fingerprints for each canonical listing.
- `topics` and `opportunity_topics`: many-to-many topic classification.
- `ingestion_runs`: one record per scrape/import/promotion.
- `opportunity_staging`: compact candidate payloads, deleted after promotion.

Do not store raw HTML, screenshots, full browser traces, duplicated descriptions, or local copies of organiser images. Store source URLs and remote image URLs only when supplied by the source. Use PostgreSQL full-text search and B-tree/GIN indexes instead of adding Elasticsearch or Redis.

## Delivery sequence

### Phase 0 — Workstation and repository baseline
1. Set up the exact software in `docs/LOCAL_DEVELOPMENT_SETUP.md`.
2. Keep npm as the only Node package manager.
3. Confirm Node 26.x and Python 3.13.x.
4. Keep changes on `master` while implementing; use the already-existing `openai` branch only as the final handoff branch. Do not create more branches.

### Phase 1 — Database and Vercel foundation
1. Create a Neon PostgreSQL project through Vercel Marketplace.
2. Connect it to the existing Vercel project.
3. Set `DATABASE_URL` for Development, Preview and Production.
4. Apply `0001_initial.sql` once.
5. Add a database health endpoint that checks connectivity without exposing credentials.
6. Keep the current JSON catalogue as rollback data.

### Phase 2 — Data contract and import
1. Convert every source adapter result to the normalized contract.
2. Normalize dates/timezones, URLs, organiser names, city, format, topics, cost and delivery.
3. Deduplicate by canonical URL first, then stable source identity/fingerprint.
4. Stage one complete scrape run.
5. Validate required fields, enum values, date consistency, source URLs, duplicate collisions and category mapping.
6. Promote the validated run transactionally.
7. Remove staging rows after successful promotion and retain only a compact ingestion summary.

### Phase 3 — API
Implement:
- `GET /api/events`: search, date range, city, format, topic, delivery, cost and pagination.
- `GET /api/events/facets`: counts for cities, formats, topics, online and free.
- `GET /api/events/:id`: canonical listing details.
- `GET /api/health/database`: minimal database availability and migration version.

All public API responses must exclude admin notes, private edits, secrets and raw scraper payloads.

### Phase 4 — Frontend
Build `/events` as the primary public page:
1. Heading, national event count and last-updated date.
2. Free / next-7-days / online metrics.
3. Search bar and filter controls.
4. City/month/date browsing.
5. Event format and topic filters.
6. Chronological event cards with date, title, city/online, format, topic, price and organiser.
7. External registration/source link.
8. Pagination or cursor-based loading.
9. Empty, loading, stale-data and error states.
10. Mobile-first responsive layout and accessible controls.

### Phase 5 — One ingestion and deployment
1. Run the full scraper once after the importer is ready. Do not run repeated scrape cycles for testing.
2. Save a run summary: source count, fetched count, valid count, rejected count, duplicates, expired records and promoted count.
3. Promote only if global and per-source quality thresholds pass.
4. Deploy a Vercel Preview and inspect the public `/events` route.
5. Run one acceptance pass for search, each filter dimension, date sorting, pagination, registration links and admin isolation.
6. Promote to Production after acceptance.

## Release gates

- Unknown category is rejected or sent to review, never guessed.
- Every public record has a title, stable ID, canonical source URL, category, verification status and lifecycle status.
- Events with a start date in the past are not shown as upcoming unless their end date is still in the future.
- A missing deadline is not treated as an expired deadline.
- Duplicate records from multiple sources resolve to one canonical listing while retaining all source references.
- Failed ingestion never damages the currently published dataset.
- Public APIs never expose private edits or credentials.
- No full scraped catalogue is committed to Git after database cutover.
- Database storage and query indexes are monitored; raw scrape payloads are not retained.

## Out of scope for first release

- User accounts, bookmarks and personalised reminders.
- AI-generated event descriptions or guessed classifications.
- Paid event submissions or payment processing.
- Complex recommendation models.
- Elasticsearch, Redis, queues or a separate microservice fleet.

These can be added after the core catalogue is accurate and stable.
