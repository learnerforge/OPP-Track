"""
Base scraper infrastructure — output schema and utilities.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field, asdict
from datetime import datetime, date, timedelta
from typing import Optional
from urllib.parse import parse_qs, urljoin, urlparse


@dataclass
class ScrapeItem:
    """Normalized scraped opportunity — matches the Opportunity TypeScript type."""

    title: str
    type: str  # one of the canonical opportunity categories
    source: str
    link: str
    deadline: str  # YYYY-MM-DD
    eligibility: str
    tags: list[str] = field(default_factory=list)
    notes: str = ""
    date_added: str = field(default_factory=lambda: date.today().isoformat())
    location: str = ""  # Transitional free-text geography; do not store mode labels here
    location_mode: str = ""  # Legacy alias for participation_mode
    prize_pool: str = ""
    participants: str = ""
    organizer: str = ""
    duration: str = ""
    first_seen: str = ""
    last_seen: str = ""
    last_verified: str = ""
    missing_runs: int = 0
    # Schema v2: geography, participation mode and eligibility regions are independent.
    participation_mode: str = ""
    country: str = ""
    state: str = ""
    city: str = ""
    venue: str = ""
    eligibility_regions: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        allowed_modes = {"online", "offline", "hybrid", "unknown"}
        raw_mode = str(self.participation_mode or self.location_mode or "").strip().lower()
        if raw_mode not in allowed_modes:
            raw_mode = infer_location_mode(raw_mode or self.location or "")
        if raw_mode not in allowed_modes:
            raw_mode = "unknown"
        self.participation_mode = raw_mode
        # Backward-compatible alias. New code should write participation_mode.
        self.location_mode = raw_mode
        if not isinstance(self.eligibility_regions, list):
            self.eligibility_regions = []
        self.eligibility_regions = list(dict.fromkeys(
            str(region).strip() for region in self.eligibility_regions if str(region).strip()
        ))

    @property
    def fingerprint(self) -> str:
        """Deterministic hash for deduplication across runs."""
        raw = f"{self.title.lower().strip()}|{self.source.lower().strip()}|{self.type.lower().strip()}"
        return hashlib.sha256(raw.encode()).hexdigest()[:12]

    def to_dict(self) -> dict:
        d = asdict(self)
        d["fingerprint"] = self.fingerprint
        return d

    def validate(self) -> list[str]:
        """Return list of validation errors (empty = valid)."""
        errors = []
        if not self.title.strip():
            errors.append("title is empty")
        if self.type not in ("Hackathon", "Internship", "Job", "Course", "Certification", "Competition", "Scholarship", "Fellowship", "Event"):
            errors.append(f"invalid type: {self.type}")
        if not self.source.strip():
            errors.append("source is empty")
        if self.participation_mode not in {"online", "offline", "hybrid", "unknown"}:
            errors.append(f"invalid participation_mode: {self.participation_mode}")
        for field_name in ("country", "state", "city", "venue"):
            if not isinstance(getattr(self, field_name), str):
                errors.append(f"{field_name} must be a string")
        if not isinstance(self.eligibility_regions, list) or any(not isinstance(region, str) for region in self.eligibility_regions):
            errors.append("eligibility_regions must be an array of strings")
        if self.deadline:
            try:
                datetime.strptime(self.deadline, "%Y-%m-%d")
            except ValueError:
                errors.append(f"invalid deadline format: {self.deadline} (expected YYYY-MM-DD)")
        if self.link and not self.link.startswith(("http://", "https://")):
            errors.append(f"invalid link: {self.link}")
        return errors


def parse_deadline(raw: str) -> str:
    """Try to parse a deadline string into YYYY-MM-DD format.

    Handles common formats found on hackathon/internship sites:
    - "2026-08-15"
    - "Aug 15, 2026"
    - "15 Aug 2026"
    - "2026/08/15"
    - "15-08-2026"
    - "Ended" / "Past" / empty → returns empty string
    """
    if not raw or raw.strip().lower() in ("ended", "past", "expired", "closed", "n/a", "tba", "tbh", "tbd"):
        return ""

    raw = raw.strip()

    # Normalize abbreviated month names that differ from the standard 3-letter
    # ``%b`` tokens so that strptime can parse them (e.g. "Sept" -> "Sep").
    _MONTH_ALIASES = {
        "jan": "Jan", "january": "January",
        "feb": "Feb", "february": "February",
        "mar": "Mar", "march": "March",
        "apr": "Apr", "april": "April",
        "may": "May",
        "jun": "Jun", "june": "June",
        "jul": "Jul", "july": "July",
        "aug": "Aug", "august": "August",
        "sept": "Sep", "sep": "Sep", "september": "September",
        "oct": "Oct", "october": "October",
        "nov": "Nov", "november": "November",
        "dec": "Dec", "december": "December",
    }
    def _map_month(match: "re.Match") -> str:
        word = match.group(1)
        return _MONTH_ALIASES.get(word.lower(), word)
    raw = re.sub(r'\b([A-Za-z]+)\.?', _map_month, raw)

    formats = [
        "%Y-%m-%d",
        "%Y/%m/%d",
        "%d-%m-%Y",
        "%d/%m/%Y",
        "%b %d, %Y",
        "%B %d, %Y",
        "%d %b %Y",
        "%d %B %Y",
        "%m/%d/%Y",
        "%m-%d-%Y",
    ]

    for fmt in formats:
        try:
            dt_parsed = datetime.strptime(raw, fmt)
            return dt_parsed.strftime("%Y-%m-%d")
        except ValueError:
            continue

    # Try month-day patterns without year. Assume the current year, but if that
    # lands in the past, roll forward one year: a page that says "Jan 5" seen in
    # December almost certainly means the *next* Jan 5, not one eleven months
    # ago. Without this, year-less deadlines are silently dropped as stale.
    today = date.today()
    for fmt in ("%b %d", "%B %d", "%d %b", "%d %B"):
        try:
            dt = datetime.strptime(raw, fmt).replace(year=today.year)
        except ValueError:
            continue
        if dt.date() < today:
            try:
                dt = dt.replace(year=today.year + 1)
            except ValueError:
                # 29 Feb on a non-leap year — keep the original parse.
                pass
        return dt.strftime("%Y-%m-%d")

    # Try to extract a date pattern from free text
    match = re.search(r'(\w+ \d{1,2},?\s*\d{4})', raw)
    if match and match.group(1) != raw:
        return parse_deadline(match.group(1))

    return ""


@dataclass
class ScrapeResult:
    """Common adapter return contract with explicit extraction evidence.

    Legacy adapters may still return list[ScrapeItem]; run_scraper wraps
    those with an explicitly uninstrumented evidence record. New adapters
    should return ScrapeResult so transport, pagination and parser evidence is
    never discarded by the orchestrator.
    """

    items: list["ScrapeItem"]
    outcome: str = "ok"
    http_status: int | None = None
    pages_checked: int = 0
    pagination_complete: bool = False
    parser_version: str = "unversioned"
    selector_evidence: str = ""
    evidence: str = ""
    detail: str = ""
    result_count: int | None = None

    def __post_init__(self) -> None:
        allowed = {
            "ok", "success_empty_verified", "empty_unverified",
            "partial", "blocked", "error",
        }
        if self.outcome not in allowed:
            raise ValueError(f"unsupported scrape outcome: {self.outcome}")
        if not isinstance(self.items, list):
            raise TypeError("ScrapeResult.items must be a list")
        if self.pages_checked < 0:
            raise ValueError("pages_checked cannot be negative")
        if self.outcome == "success_empty_verified":
            if self.items:
                raise ValueError("verified-empty result cannot contain items")
            if self.result_count != 0:
                raise ValueError("verified-empty result requires result_count == 0")
            if self.pagination_complete is not True:
                raise ValueError("verified-empty result requires complete pagination")
            if self.pages_checked < 1:
                raise ValueError("verified-empty result requires at least one page checked")
            if self.http_status is None or not 200 <= self.http_status < 300:
                raise ValueError("verified-empty result requires a successful HTTP status")
            if not self.parser_version.strip() or not self.selector_evidence.strip() or not self.evidence.strip():
                raise ValueError("verified-empty result requires parser, selector and source evidence")
        elif self.outcome == "ok" and not self.items:
            raise ValueError("an empty result must be empty_unverified or success_empty_verified")


class ScrapeEmptyVerified(Exception):
    """A complete, auditable source scan proved that zero eligible records exist.

    This outcome is intentionally difficult to construct. A successful HTTP
    response or zero CSS matches alone is not evidence of an empty catalogue.
    """

    def __init__(
        self,
        *,
        evidence: str,
        pages_checked: int,
        status_code: int,
        parser_version: str,
        pagination_complete: bool,
        result_count: int,
        selector_evidence: str,
    ):
        if not isinstance(evidence, str) or not evidence.strip():
            raise ValueError("verified-empty outcome requires evidence")
        if not isinstance(parser_version, str) or not parser_version.strip():
            raise ValueError("verified-empty outcome requires parser_version")
        if not isinstance(pages_checked, int) or pages_checked < 1:
            raise ValueError("verified-empty outcome requires pages_checked >= 1")
        if not isinstance(status_code, int) or not 200 <= status_code < 300:
            raise ValueError("verified-empty outcome requires a successful HTTP status")
        if pagination_complete is not True:
            raise ValueError("verified-empty outcome requires proven pagination completion")
        if result_count != 0:
            raise ValueError("verified-empty outcome requires result_count == 0")
        if not isinstance(selector_evidence, str) or not selector_evidence.strip():
            raise ValueError("verified-empty outcome requires selector/API evidence")
        super().__init__(evidence)
        self.evidence = evidence.strip()
        self.pages_checked = pages_checked
        self.status_code = status_code
        self.parser_version = parser_version.strip()
        self.pagination_complete = True
        self.result_count = 0
        self.selector_evidence = selector_evidence.strip()


class ScrapePartial(Exception):
    """An incomplete source scan; prior unseen records must be retained."""

    def __init__(
        self,
        items: list["ScrapeItem"],
        detail: str = "incomplete source scan",
        *,
        status_code: int | None = None,
        pages_checked: int = 0,
        pagination_complete: bool = False,
        parser_version: str = "unversioned",
        selector_evidence: str = "",
    ):
        super().__init__(detail)
        self.items = items
        self.status_code = status_code
        self.pages_checked = max(0, int(pages_checked))
        self.pagination_complete = bool(pagination_complete)
        self.parser_version = parser_version
        self.selector_evidence = selector_evidence




def classify_job_type(title: str, employment_type: str = "") -> str:
    """Classify a general job-board record as Internship or Job using explicit evidence."""
    if is_explicit_internship(title, employment_type):
        return "Internship"
    return "Job"


def coursera_primary_type(product_type: str) -> str | None:
    """Map structured Coursera product types without calling every course a certification."""
    normalized = re.sub(r"[\s-]+", "_", (product_type or "").strip()).upper()
    if normalized in {"PROFESSIONAL_CERTIFICATE", "PROFESSIONAL_CERTIFICATION"}:
        return "Certification"
    if normalized in {"COURSE", "SPECIALIZATION", "GUIDED_PROJECT"}:
        return "Course"
    return None


def is_internship_slug(slug: str) -> bool:
    """Match explicit internship tokens without matching 'international'."""
    return bool(re.search(r"(?:^|[-_])intern(?:ship)?s?(?:$|[-_])", slug, re.I))


def is_explicit_internship(title: str, employment_type: str = "") -> bool:
    """Accept internship only when structured type or title explicitly says so."""
    title_text = title if isinstance(title, str) else ""
    type_text = employment_type if isinstance(employment_type, str) else ""
    if type_text.strip():
        return bool(re.search(r"\bintern(?:ship)?\b", type_text, re.I))
    return bool(re.search(r"(?<![a-z])intern(?:ship)?(?![a-z])", title_text, re.I))


def is_fastweb_scholarship_detail_url(raw_url: str) -> bool:
    """Accept only individual Fastweb scholarship detail pages."""
    url = urlparse(urljoin("https://www.fastweb.com", raw_url or ""))
    host = (url.hostname or "").lower()
    return (host == "fastweb.com" or host.endswith(".fastweb.com")) and bool(
        re.fullmatch(r"/college-scholarships/scholarships/\d+-[^/]+", url.path, re.I)
    )


def buddy4study_primary_type(raw_url: str) -> str | None:
    """Infer scholarship/fellowship category only from explicit detail URL path."""
    url = urlparse(urljoin("https://www.buddy4study.com", raw_url or ""))
    host = (url.hostname or "").lower()
    if host != "buddy4study.com" and not host.endswith(".buddy4study.com"):
        return None
    path = url.path.casefold()
    if path.startswith("/fellowship/") or (path.startswith("/page/") and "fellowship" in path):
        return "Fellowship"
    if path.startswith("/scholarship/") or (path.startswith("/page/") and "scholarship" in path):
        return "Scholarship"
    if path.startswith("/grant/"):
        return "Scholarship"
    return None


def is_linkedin_job_detail_url(raw_url: str) -> bool:
    """Accept only LinkedIn individual job detail URLs, not generic navigation."""
    url = urlparse(urljoin("https://www.linkedin.com", raw_url or ""))
    host = (url.hostname or "").lower()
    if host != "linkedin.com" and not host.endswith(".linkedin.com"):
        return False
    return bool(re.fullmatch(r"/jobs/view/[^/]+/?", url.path, re.I))


def is_indeed_job_detail_url(raw_url: str) -> bool:
    """Accept only Indeed individual job-detail URLs with a stable job key."""
    url = urlparse(urljoin("https://www.indeed.com", raw_url or ""))
    host = (url.hostname or "").lower()
    if host != "indeed.com" and not host.endswith(".indeed.com"):
        return False
    if url.path.rstrip("/").lower() not in {"/viewjob", "/rc/clk"}:
        return False
    return bool(parse_qs(url.query).get("jk", [""])[0].strip())


def preserve_last_known_fields(new: ScrapeItem, old: ScrapeItem) -> ScrapeItem:
    """Keep stronger prior field values when the latest parse omits them.

    Source adapters do not yet express explicit field-clearing evidence. Empty
    strings and generic placeholders therefore mean "not observed", not
    "erase the last known value". Primary type and non-empty current values are
    allowed to change so corrected classification and source updates win.
    """
    placeholders = {"", "unknown", "n/a", "not specified", "various"}
    fields = (
        "deadline",
        "eligibility",
        "location",
        "location_mode",
        "country",
        "state",
        "city",
        "venue",
        "prize_pool",
        "participants",
        "organizer",
        "duration",
        "notes",
        "title",
        "link",
        "source",
    )
    for name in fields:
        current = getattr(new, name, "")
        previous = getattr(old, name, "")
        is_missing = current is None or (
            isinstance(current, str) and current.strip().casefold() in placeholders
        )
        if is_missing and previous:
            setattr(new, name, previous)

    if new.participation_mode == "unknown" and old.participation_mode != "unknown":
        new.participation_mode = old.participation_mode
        new.location_mode = old.participation_mode

    # Eligibility regions are additive evidence; retain old values until a
    # source adapter can explicitly report that a region was removed.
    merged_regions: list[str] = []
    seen_regions: set[str] = set()
    for region in [*(old.eligibility_regions or []), *(new.eligibility_regions or [])]:
        value = str(region).strip()
        key = value.casefold()
        if value and key not in seen_regions:
            seen_regions.add(key)
            merged_regions.append(value)
    new.eligibility_regions = merged_regions

    # Tags are additive facets. Preserve old evidence when a parser returns no
    # tags and union values when both generations provide tags.
    merged_tags: list[str] = []
    seen_tags: set[str] = set()
    for tag in [*(old.tags or []), *(new.tags or [])]:
        value = str(tag).strip()
        key = value.casefold()
        if value and key not in seen_tags:
            seen_tags.add(key)
            merged_tags.append(value)
    new.tags = merged_tags
    return new


def classify_scrape_result(items: list[object]) -> str:
    """Classify a legacy adapter result without claiming empty means healthy.

    Adapters currently return plain lists and do not provide evidence that a
    successful fetch/parse yielded zero relevant records. Therefore an empty
    list is unverified and must preserve last-known records.
    """
    return "ok" if items else "empty_unverified"


def next_missing_run_count(
    source: str,
    current_missing_runs: int | None,
    unavailable_sources: set[str] | None = None,
) -> int:
    """Advance a record's missing-run counter only after a healthy source run.

    A transport/parser failure does not prove that a previously published
    opportunity disappeared. Preserve its counter until the source recovers.
    Source labels are compared case-insensitively.
    """
    current = max(0, int(current_missing_runs or 0))
    unavailable = {str(name).strip().casefold() for name in (unavailable_sources or set())}
    if source.strip().casefold() in unavailable:
        return current
    return current + 1


def clean_text(text) -> str:
    """Collapse whitespace and strip. Handles Selector/TextHandler objects."""
    if text is None:
        return ""
    text_str = str(text)
    if not text_str:
        return ""
    return re.sub(r'\s+', ' ', text_str).strip()


_OLD_YEAR_RE = re.compile(r'(?<!\d)20(?:0\d|1\d|2[0-3])(?!\d)')


def filter_stale(items: list[ScrapeItem], missing_runs_threshold: int = 3, grace_days: int = 0) -> list[ScrapeItem]:
    """Drop items that are expired or reference pre-2024 years.

    - Items whose deadline has already passed are dropped (with grace period).
    - Items with no deadline (rolling/evergreen) are kept.
    - Items whose URL or title contains a standalone 2000-2023 year
      (e.g. dead 2021-2023 challenge pages) are dropped.
    - For items being tracked across runs, don't delete just because missing;
      track missing_runs; delete only if missing_runs >= missing_runs_threshold
      OR deadline truly passed and grace expired.
    """
    today = date.today()
    kept: list[ScrapeItem] = []
    dropped = 0
    for item in items:
        if item.deadline:
            try:
                deadline_date = datetime.strptime(item.deadline, "%Y-%m-%d").date()
            except ValueError:
                deadline_date = None
            if deadline_date and deadline_date < today:
                # Apply grace period if needed
                if grace_days > 0 and (today - deadline_date).days <= grace_days:
                    kept.append(item)
                    continue
                dropped += 1
                continue
        # Check missing_runs if set (for items carried over)
        try:
            missing_runs = getattr(item, 'missing_runs', 0) or 0
            if missing_runs >= missing_runs_threshold and not item.deadline:
                # Only drop if no deadline and missing too long
                dropped += 1
                continue
        except Exception:
            pass
        if _OLD_YEAR_RE.search(f"{item.link} {item.title}"):
            dropped += 1
            continue
        kept.append(item)
    return kept


class ScrapeBlocked(Exception):
    """Raised when a source refuses to serve us (403/429/Cloudflare/etc).

    This is deliberately distinct from "the source returned no items". A blocked
    source is a *transport* failure: the site is up, we are not allowed to read
    it. Conflating the two (the previous behaviour — every scraper just
    ``return []``) makes a block indistinguishable from a genuinely empty
    listing, so the daily pipeline reported "source regressed -100%" instead of
    "we were blocked", and the real cause was invisible in the logs.

    ``run_all.run_scraper`` catches this separately and records the source as
    ``blocked`` rather than ``error`` or ``empty``.

    Attributes:
        source: human-readable source label, when known.
        status: the HTTP status code that triggered the block, if any.
    """

    def __init__(self, message: str = "", *, source: str = "", status: int | None = None):
        super().__init__(message)
        self.source = source
        self.status = status


# Responses that mean "you may not read this", not "this is empty":
#   403 forbidden, 429 rate-limited, 503 with a challenge body.
_BLOCK_STATUS = frozenset({403, 429, 503})
# Cloudflare / Akamai / generic interstitial markers. Matched case-insensitively
# against the first few KB of the body only.
_INTERSTITIAL_MARKERS = (
    "just a moment",
    "attention required",
    "checking your browser",
    "enable javascript and cookies",
    "cf-browser-verification",
    "access denied",
    "captcha",
    "unusual traffic",
)


def is_blocked_response(resp) -> bool:
    """True when an httpx-like response is a bot block rather than content.

    Shared so scrapers stop re-implementing this: ``angelhack.py`` had its own
    ``_is_cloudflare_block`` whose result was then thrown away and reported as
    an empty list.

    Detect by status code first, then by interstitial markers in the body.
    Only the head of the body is inspected, so a page that merely *mentions*
    a captcha further down is not misclassified.
    """
    status = getattr(resp, "status_code", None)
    if status in _BLOCK_STATUS:
        return True
    try:
        head = (resp.text or "")[:4096].lower()
    except Exception:  # a streaming/errored response has no .text
        return False
    return any(marker in head for marker in _INTERSTITIAL_MARKERS)


def deduplicate(items: list[ScrapeItem]) -> list[ScrapeItem]:
    """Remove duplicates by fingerprint, keeping first occurrence."""
    seen: set[str] = set()
    result = []
    for item in items:
        fp = item.fingerprint
        if fp not in seen:
            seen.add(fp)
            result.append(item)
    return result


def deduplicate_by_link(items: list[ScrapeItem]) -> list[ScrapeItem]:
    """Remove duplicates by link URL, keeping the item with more data.

    Links are compared through ``normalize_link``, so scheme, ``www.``, query
    strings, fragments and trailing slashes do not disguise the same
    opportunity as two separate ones.
    """
    link_map: dict[str, ScrapeItem] = {}
    result: list[ScrapeItem] = []
    for item in items:
        link_key = normalize_link(item.link)
        if not link_key:
            result.append(item)
            continue
        if link_key in link_map:
            existing = link_map[link_key]
            existing_score = sum(1 for v in [existing.deadline, existing.eligibility, existing.location, existing.prize_pool, existing.organizer, existing.participants] if v)
            new_score = sum(1 for v in [item.deadline, item.eligibility, item.location, item.prize_pool, item.organizer, item.participants] if v)
            if new_score > existing_score:
                # Replace existing with richer item
                result = [x for x in result if normalize_link(x.link) != link_key]
                result.append(item)
                link_map[link_key] = item
        else:
            link_map[link_key] = item
            result.append(item)
    return result


# Query parameters that never identify a resource — tracking/campaign cruft.
# Everything else in a query string is preserved: for sites like SIGNATE every
# competition shares one path and is distinguished only by `?competition=<id>`.
_TRACKING_PARAM_RE = re.compile(
    r'^(utm_[a-z_]+|ref[a-z_]*|referrer|source|fbclid|gclid|mc_cid|mc_eid|igshid|si)$',
    re.I,
)


def normalize_link(url: str) -> str:
    """Reduce a URL to a canonical form for cross-source comparison.

    Strips the scheme, a leading ``www.``, any *tracking* query parameters, and
    a trailing slash, then lowercases. Tracking parameters (``?ref_feature=...``
    on Devpost, ``?utm_source=...`` elsewhere) otherwise make the same
    opportunity look like two different links.

    Meaningful parts of the URL are kept, because several sources encode the
    identity there: ``?competition=<id>`` distinguishes SIGNATE competitions
    that share one path, and ``#funding`` / ``#eligibility`` distinguish the
    sections of a single Mitacs page that are each listed as its own item.
    """
    if not url:
        return ""
    key = url.strip().lower()
    key = re.sub(r'^https?://', '', key)
    key = re.sub(r'^www\.', '', key)

    if '?' in key:
        path, _, query = key.partition('?')
        kept = [
            part for part in query.split('&')
            if part and not _TRACKING_PARAM_RE.match(part.split('=', 1)[0])
        ]
        key = f"{path}?{'&'.join(kept)}" if kept else path

    return key.rstrip('/')


_OFFLINE_KEYWORDS = re.compile(
    r'\b(offline|in[- ]?person|on[- ]?site|campus|onsite|physical|venue|address|auditorium|conference hall)\b', re.I
)
_ONLINE_KEYWORDS = re.compile(
    r'\b(virtual|remote|online|digital|anywhere|worldwide|global|webinar|zoom|meet|discord)\b', re.I
)

# Common city/country patterns that suggest offline presence even if not explicitly marked
_CITY_PATTERNS = re.compile(
    r'\b(mumbai|delhi|bangalore|bengaluru|hyderabad|chennai|kolkata|pune|ahmedabad|jaipur|lucknow|'
    r'gurgaon|gurugram|noida|goa|kochi|chandigarh|india|bharat|usa|uk|london|singapore|dubai|'
    r'new york|san francisco|boston|seattle|austin|toronto|sydney|berlin|paris|amsterdam|'
    r'tokyo|beijing|shanghai|seoul|bangkok|jakarta|manila|nairobi|cape town)\b', re.I
)

_HYBRID_KEYWORDS = re.compile(r'\bhybrid\b', re.I)

# India/Bharat signals. Deliberately does NOT match the bare word "in" (which
# would make "in person" and "in 2026" look Indian). Covers the country names,
# major cities, and state names that show up in this dataset.
_INDIA_PATTERNS = re.compile(
    r'\b(india|bharat|indian|delhi|new delhi|mumbai|bombay|bengaluru|bangalore|'
    r'hyderabad|chennai|madras|kolkata|calcutta|pune|ahmedabad|jaipur|lucknow|'
    r'gurgaon|gurugram|noida|greater noida|goa|kochi|cochin|chandigarh|'
    r'visakhapatnam|vizag|patna|bhopal|indore|nagpur|surat|vadodara|rajkot|'
    r'coimbatore|madurai|trivandrum|thiruvananthapuram|mysore|mysuru|'
    r'guwahati|bhubaneswar|ranchi|raipur|jodhpur|udaipur|agra|varanasi|'
    r'allahabad|prayagraj|kanpur|meerut|faridabad|ghaziabad|ludhiana|'
    r'amritsar|dehradun|shimla|srinagar|jammu|imphal|shillong|gangtok|'
    r'andhra pradesh|arunachal pradesh|assam|bihar|chhattisgarh|goa|gujarat|'
    r'haryana|himachal pradesh|jharkhand|karnataka|kerala|madhya pradesh|'
    r'maharashtra|manipur|meghalaya|mizoram|nagaland|odisha|orissa|punjab|'
    r'rajasthan|sikkim|tamil nadu|telangana|tripura|uttar pradesh|uttarakhand|'
    r'west bengal|andaman|nicobar|chandigarh|dadra|daman|diu|lakshadweep|'
    r'puducherry|pondicherry|ladakh)\b',
    re.I,
)



def is_india(text: str) -> bool:
    """True when text names India/Bharat or an Indian city or state."""
    if not text:
        return False
    return bool(_INDIA_PATTERNS.search(text))


def is_bharat(text: str) -> bool:
    """Alias for is_india."""
    return is_india(text)


def infer_location_mode(text: str) -> str:
    """Infer 'online' | 'hybrid' | 'offline' | 'unknown' from free text.

    Unlike the old behaviour, an unrecognised string is *unknown*, not online.
    Treating every unrecognised label (including a bare city name) as online is
    what made physical events sort and filter as remote.
    """
    if not text or not text.strip():
        return "unknown"
    text_lower = text.lower()
    if _HYBRID_KEYWORDS.search(text_lower):
        return "hybrid"
    has_online = bool(_ONLINE_KEYWORDS.search(text_lower))
    # A city/country mention is geography or eligibility evidence, not proof
    # of physical attendance. Only explicit physical-presence language counts.
    has_offline = bool(_OFFLINE_KEYWORDS.search(text_lower))
    if has_online and has_offline:
        return "hybrid"
    if has_offline:
        return "offline"
    if has_online:
        return "online"
    return "unknown"


def classify_location(text: str) -> str:
    """Map free-text to one of Online / Hybrid / Offline / Unknown."""
    if not text or not text.strip():
        return "Unknown"
    mode = infer_location_mode(text)
    if mode == "hybrid":
        return "Hybrid"
    if mode == "offline":
        return "Offline"
    if mode == "online":
        return "Online"
    if re.search(
        r"\b(venue|address|hall|auditorium)\b",
        text.lower(),
    ):
        return "Offline"
    return "Unknown"


def quality_score(item: ScrapeItem) -> int:
    """Rate completeness of a ScrapeItem on a 0–100 scale.

    Scoring breakdown (100 points total):
      title        20
      type         10
      link         15
      deadline     15
      eligibility  10
      tags          5
      location     10
      prize_pool    5
      participants  5
      organizer     5
    """
    score = 0
    if item.title.strip():
        score += 20
    if item.type.strip():
        score += 10
    if item.link.strip():
        score += 15
    if item.deadline.strip():
        score += 15
    if item.eligibility.strip():
        score += 10
    if item.tags:
        score += 5
    if item.location.strip():
        score += 10
    if item.prize_pool.strip():
        score += 5
    if item.participants.strip():
        score += 5
    if item.organizer.strip():
        score += 5
    return score
