# API Reference

The Vercel API has two clear boundaries:

- **Public catalogue reads** expose the published opportunity dataset and never include private user edits.
- **Authenticated account/edit routes** use a server-verified session cookie and private Blob storage.

All JSON errors use `{ "error": "<message>", "code": "<machine_code>" }`. The API is implemented as Vercel serverless handlers in `api/`.

## Public catalogue routes

These routes are read-only. `POST`, `PATCH`, and `DELETE` are rejected.

| Route | Purpose | Cache-Control |
|---|---|---|
| `GET /api/health` | Dataset freshness, item count, checksum, publication timestamp | `no-store` |
| `GET /api/manifest` | Published manifest; CORS-enabled for public clients | `public, s-maxage=300, stale-while-revalidate=86400` |
| `GET /api/opportunities` | Filtered and paginated public catalogue | `public, s-maxage=3600, stale-while-revalidate=86400` |
| `GET /api/opportunities/:id` | One public opportunity by stable ID | `public, s-maxage=60` |
| `GET /api/stats` | Public catalogue counts and histograms | `public, s-maxage=3600, stale-while-revalidate=86400` |
| `GET /api/sources` | Source registry and scraper health | `public, s-maxage=3600, stale-while-revalidate=86400` |
| `GET /api/report/latest` | Latest publication report | `public, s-maxage=300` |
| `GET /api/og` | Dynamic Open Graph SVG image | `public, s-maxage=86400` |
| `GET /api/export` | Full filtered export as CSV, ICS, or JSON | `public, s-maxage=3600, stale-while-revalidate=86400` |

Public opportunity routes **do not merge private edit documents** into their responses. The authenticated frontend loads the private overlay separately from `GET /api/edits`.

## Authentication and private edit routes

| Route | Method | Access | Purpose |
|---|---|---|---|
| `/api/auth/login` | POST | Same-origin | Verify username/password server-side and issue a signed session cookie |
| `/api/auth/session` | GET | Cookie optional | Return whether the current session is valid |
| `/api/auth/logout` | POST | Same-origin | Clear the session cookie |
| `/api/edits` | GET/HEAD | Valid session | Read the private edit document |
| `/api/edits` | POST | Valid session + same-origin | Save an allow-listed edit |

### Session contract

- Login uses `OPP_TRACK_USERNAME`, `OPP_TRACK_PASSWORD_SALT`, `OPP_TRACK_PASSWORD_HASH`, and `OPP_TRACK_SESSION_SECRET`.
- Password verification uses scrypt on the server. No password digest or write secret is embedded in the frontend.
- Successful login sets a seven-day `HttpOnly; Secure; SameSite=Lax` cookie.
- The browser's localStorage flag is only for navigation; the API validates the signed cookie independently.
- Login, logout, and edit writes reject missing or mismatched Origin/Host information.
- Missing server auth configuration fails closed with `503 auth_not_configured`.
- Unauthenticated edit reads/writes return `401 unauthorized`.
- A stale concurrent edit returns `409 edit_conflict`; refresh the edit document and retry.
- Login rate limiting is expected to be enforced by the Vercel Firewall/deployment edge.

### Edit write contract

Request body:

```json
{
  "id": "stable-opportunity-id",
  "fields": {
    "deadline": "2027-01-31",
    "notes": "Private review note"
  },
  "updated_by": "admin"
}
```

Editable fields: `title`, `type`, `link`, `deadline`, `location`, `prize_pool`, `eligibility`, and `notes`.

Validation:
- `id` must resolve to an existing opportunity.
- Only allow-listed fields are accepted.
- `type` must be one of Hackathon, Internship, Certification, Competition, Scholarship, Fellowship, or Event.
- `deadline` must be a valid `YYYY-MM-DD` date or empty for a rolling/undated opportunity.
- `link` must be an HTTP(S) URL or empty.
- `title` cannot be empty.
- Field values are length-limited.

Edits are stored separately from the scraped catalogue and do not mutate the published dataset. The edit document must live in a **private Vercel Blob store**. See [SECURITY.md](SECURITY.md) for environment setup and the required migration from the previous public Blob store.

## Shared list parameters

Used by `GET /api/opportunities` and `GET /api/export`.

| Param | Values | Default |
|---|---|---|
| `q` | Free text, max 200 characters; matches title, source, eligibility, and tags | — |
| `type` | `Hackathon`, `Internship`, `Certification`, `Competition`, `Scholarship`, `Fellowship` | — |
| `source` | Case-insensitive exact source name | — |
| `tag` | Case-insensitive exact tag | — |
| `status` | `rolling` — only empty-deadline items | — |
| `deadline_within` | 1–365 days; dated items due within N days, excluding past deadlines | — |
| `sort` | `deadline_asc`, `deadline_desc`, `relevance` | `deadline_asc` |
| `page` | Integer ≥ 1 | `1` |
| `page_size` | Integer 1–100 | `50` |

Example:

```text
GET /api/opportunities?status=rolling&type=Hackathon&page_size=2
```

Response shape:

```json
{
  "items": [],
  "page": 1,
  "page_size": 2,
  "total": 0,
  "total_pages": 1
}
```

## Export behavior

- `format=json` (default): complete filtered result, not paginated.
- `format=csv`: RFC-4180-style quoting with stable columns.
- `format=ics`: RFC 5545 calendar containing dated opportunities only; rolling opportunities have no calendar date and are excluded.

## Operational notes

- `/api/og` currently returns SVG; some social crawlers require PNG for rich previews.
- Public catalogue API reads are cached according to the table above.
- Private edit reads and auth responses use `no-store`.
- The private edit store uses Vercel Blob private access through Vercel OIDC where configured, with a server-only read-write token as an alternative.
- Vercel Firewall rate limiting is required for production login protection.
- Run `npm run typecheck:api` to type-check the API handlers.
