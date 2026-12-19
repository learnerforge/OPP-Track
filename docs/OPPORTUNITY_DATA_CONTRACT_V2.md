# Opportunity Data Contract v2

**Status:** target contract for the discovery-platform migration.  
**Compatibility:** v1 records must be migrated explicitly; do not silently reinterpret old fields.

## 1. Design rules

1. One record represents one opportunity or event occurrence.
2. Category, event format, topic, delivery mode, cost and registration state are independent dimensions.
3. Event occurrence dates are distinct from application deadlines.
4. Unknown values are represented as `null` or an explicit `Unknown` enum, never guessed.
5. Every public record has stable identity and source provenance.
6. Derived values such as days remaining, urgency and display labels are computed by the client/API and are not stored.

## 2. Canonical record

```json
{
  "schema_version": 2,
  "id": "stable-source-independent-id",
  "title": "Example AI workshop",
  "summary": null,
  "category": "Event",
  "format": "Workshop",
  "topics": ["AI", "DataScience"],
  "organizer": "Example organiser",
  "source": {
    "name": "Official organiser",
    "url": "https://example.org/events/ai-workshop",
    "record_id": null
  },
  "urls": {
    "canonical": "https://example.org/events/ai-workshop",
    "registration": "https://example.org/register/ai-workshop",
    "organizer": "https://example.org"
  },
  "dates": {
    "start_at": "2027-01-15T09:00:00+05:30",
    "end_at": "2027-01-15T17:00:00+05:30",
    "registration_opens_at": null,
    "application_deadline": "2027-01-10T23:59:00+05:30",
    "deadline_type": "Fixed",
    "timezone": "Asia/Kolkata"
  },
  "location": {
    "mode": "InPerson",
    "venue": "Example campus",
    "city": "Hyderabad",
    "state": "Telangana",
    "country": "India",
    "latitude": null,
    "longitude": null
  },
  "cost": {
    "type": "Free",
    "amount": null,
    "currency": null,
    "note": null
  },
  "eligibility": {
    "student_only": null,
    "education_levels": [],
    "regions": [],
    "description": null
  },
  "registration_status": "Open",
  "verification": {
    "status": "Verified",
    "first_seen_at": "2026-12-19T10:00:00Z",
    "last_seen_at": "2026-12-19T10:00:00Z",
    "last_verified_at": "2026-12-19T10:00:00Z",
    "method": "official_page",
    "confidence": 1.0,
    "notes": []
  },
  "tags": []
}
```

## 3. Enums

- `category`: `Hackathon | Internship | Certification | Competition | Scholarship | Fellowship | Event`
- `format`: `Meetup | Conference | Workshop | Webinar | Bootcamp | Summit | Networking | CareerFair | DemoDay | Other`
- `location.mode`: `InPerson | Online | Hybrid | Unknown`
- `cost.type`: `Free | Paid | FreeWithOptionalCost | Unknown`
- `registration_status`: `Open | OpensSoon | Closed | Waitlist | Unknown`
- `dates.deadline_type`: `Fixed | Rolling | NotAnnounced | NotApplicable`
- `verification.status`: `Verified | PartiallyVerified | Unverified | NeedsReview`

## 4. Required fields

- `schema_version`, `id`, `title`, `category`, `topics`
- `source.name`, `source.url`
- `urls.canonical`
- `dates.deadline_type`
- `location.mode`
- `cost.type`
- `registration_status`
- `verification.status`, `verification.first_seen_at`, `verification.last_seen_at`

A nullable value is still a present field. Missing keys are schema errors unless explicitly optional.

## 5. Identity and deduplication

- Canonical URL is normalized by removing known tracking parameters, normalizing host casing and trailing slash, and resolving redirects only during ingestion.
- Stable ID is generated from the canonical identity, not array index or current timestamp.
- Exact canonical URL duplicates are merged.
- Same title with different canonical URLs is a review warning, not an automatic duplicate.
- Multiple source records may contribute evidence to one canonical opportunity; retain source references in a compact `sources[]` evidence array if multi-source corroboration is needed.
- Never merge two distinct event occurrences solely because title and organiser match; dates and registration instance are part of occurrence identity.

## 6. Date rules

- RFC 3339 timestamps with explicit offset are preferred.
- Date-only values are allowed only where source provides a date without time; preserve them as date-only values during migration.
- `application_deadline = null` means unknown/not stated, not rolling.
- `deadline_type = Rolling` requires explicit source evidence.
- `start_at = null` means the event date is not announced.
- `end_at` cannot be earlier than `start_at`.
- Closed registration must not be represented as Open merely because a registration URL exists.

## 7. Migration from v1

| v1 field | v2 destination | Migration rule |
|---|---|---|
| `type` | `category` | Alias map; unknown labels go to NeedsReview |
| `deadline` | `dates.application_deadline` | Parse only if valid; do not infer event date |
| `link` | `urls.registration` and/or `urls.canonical` | Preserve source URL; do not assume registration URL if ambiguous |
| `source` | `source.name` | Preserve literal source |
| `location` | `location` object | Parse only when reliable; otherwise preserve as venue/location text |
| `tags` | `topics` + `tags` | Normalize known topic aliases; retain non-topic tags separately |
| `date_added` | `verification.first_seen_at` | Convert only when valid; otherwise null + migration warning |
| `status`, `notes` | user state store | Do not publish private user state in public catalogue |

## 8. Public/private separation

Public catalogue fields must not contain personal notes, application status, user identity, login data, session tokens or private edits. User tracking is stored separately and joined at request time only for the authenticated owner. Public APIs never return private overlays.

## 9. Storage policy

- Public list payload excludes raw HTML, full source response, duplicated description blobs and private state.
- Keep only fields used for discovery and detail.
- If descriptions become large, move them to a detail endpoint keyed by stable ID.
- Candidate artefacts and raw evidence are short-retention workflow artefacts.
- Manifest stores counts, schema version, checksum, source freshness summary and generation time; it does not duplicate the full dataset.
