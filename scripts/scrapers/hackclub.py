"""
Hack Club scraper.
Hack Club's community hackathon calendar (https://hackathons.hackclub.com) lists
upcoming high-school hackathons worldwide. It is a Next.js app: the default
"Upcoming" view renders client-side, but the full event list is embedded server-side
in the __NEXT_DATA__ script as props.pageProps.events. Each event carries structured
fields (name, website, start/end ISO timestamps, city/state/country, virtual/hybrid
flags). We parse that JSON and keep events that have not ended yet.

Sources: hackathons.hackclub.com (maintained by Hack Club staff)
"""

from __future__ import annotations

import json
import logging
import re
from datetime import datetime, date, timezone

from scripts.scrapers.base import ScrapeBlocked, ScrapeItem, ScrapePartial, ScrapeResult, clean_text, deduplicate_by_link

logger = logging.getLogger(__name__)

HACKCLUB_URL = "https://hackathons.hackclub.com"

NEXT_DATA_RE = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S)

DEFAULT_ELIGIBILITY = "High school students (Hack Club community)"


def _parse_iso_date(ts: str) -> str:
    """Convert an ISO-8601 timestamp to a YYYY-MM-DD date string."""
    if not ts:
        return ""
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00")).strftime("%Y-%m-%d")
    except ValueError:
        try:
            return datetime.strptime(ts[:10], "%Y-%m-%d").strftime("%Y-%m-%d")
        except ValueError:
            return ""


def _location_for(event: dict) -> str:
    """Return geography only; participation mode is represented separately."""
    parts = [str(p).strip() for p in (event.get("city"), event.get("state"), event.get("country")) if p and str(p).strip()]
    return ", ".join(parts) if parts else "Not specified"


def _location_mode_for(event: dict) -> str:
    if event.get("virtual"):
        return "online"
    if event.get("hybrid"):
        return "hybrid"
    if any(event.get(key) for key in ("city", "state", "country")):
        return "offline"
    return "unknown"


def _location_details(event: dict) -> str:
    if event.get("virtual"):
        return "Virtual event"
    parts = [p for p in (event.get("city"), event.get("state"), event.get("country")) if p]
    if event.get("hybrid") and parts:
        return f"Hybrid — {', '.join(parts)}"
    if parts:
        return ", ".join(parts)
    return ""


def _map_event(event: dict) -> ScrapeItem | None:
    title = clean_text(event.get("name"))
    website = clean_text(event.get("website"))
    if not title or not website:
        return None
    if not website.startswith(("http://", "https://")):
        return None

    start = clean_text(event.get("start"))
    end = clean_text(event.get("end"))
    deadline_raw = clean_text(
        event.get("submissionDeadline")
        or event.get("registrationDeadline")
        or event.get("applicationDeadline")
        or event.get("deadline")
    )
    deadline = _parse_iso_date(deadline_raw) if deadline_raw else ""

    location = _location_for(event)
    tags = ["hackathon", "high school", "hack club"]
    if event.get("mlhAssociated"):
        tags.append("mlh")
    if event.get("hack_club_event"):
        tags.append("Hack Club affiliated")

    notes_parts = ["Source: Hack Club community calendar."]
    details = _location_details(event)
    if details:
        notes_parts.append(details)
    if start and end:
        notes_parts.append(f"Runs {_parse_iso_date(start)} to {_parse_iso_date(end)} (UTC).")
    if event.get("hybrid"):
        notes_parts.append("Hybrid event.")

    item = ScrapeItem(
        title=title,
        type="Hackathon",
        source="Hack Club",
        link=website,
        deadline=deadline,
        eligibility=DEFAULT_ELIGIBILITY,
        tags=tags,
        notes=" ".join(notes_parts),
        location=location,
        location_mode=_location_mode_for(event),
        country=clean_text(event.get("country", "")),
        state=clean_text(event.get("state", "")),
        city=clean_text(event.get("city", "")),
        venue=clean_text(event.get("venue") or event.get("locationName") or ""),
        eligibility_regions=[
            clean_text(value)
            for value in (event.get("eligibleCountries") or event.get("eligibilityRegions") or [])
            if clean_text(value)
        ] if isinstance(event.get("eligibleCountries") or event.get("eligibilityRegions") or [], list) else [],
    )
    errors = item.validate()
    if errors:
        logger.debug(f"Hack Club: skipping invalid item {title}: {errors}")
        return None
    return item


def _parse_next_data(html: str) -> tuple[list[ScrapeItem], int]:
    """Extract the event array; schema drift and empty arrays are unverified."""
    match = NEXT_DATA_RE.search(html)
    if not match:
        raise ScrapePartial(
            [],
            "Hack Club __NEXT_DATA__ script missing; page structure may have changed",
            pages_checked=1,
            parser_version="hackclub-nextdata-v2",
            selector_evidence="Expected __NEXT_DATA__ script was not found",
        )
    try:
        data = json.loads(match.group(1))
    except json.JSONDecodeError as exc:
        raise ScrapePartial(
            [],
            f"Hack Club __NEXT_DATA__ JSON invalid: {exc}",
            pages_checked=1,
            parser_version="hackclub-nextdata-v2",
            selector_evidence="__NEXT_DATA__ JSON could not be decoded",
        ) from exc
    events = data.get("props", {}).get("pageProps", {}).get("events")
    if not isinstance(events, list):
        raise ScrapePartial(
            [],
            "Hack Club pageProps.events missing or not an array",
            pages_checked=1,
            parser_version="hackclub-nextdata-v2",
            selector_evidence="Expected props.pageProps.events array was not found",
        )
    if not events:
        raise ScrapePartial(
            [],
            "Hack Club event array is empty without explicit source pagination metadata",
            pages_checked=1,
            parser_version="hackclub-nextdata-v2",
            selector_evidence="pageProps.events length=0",
        )

    today = date.today()
    items: list[ScrapeItem] = []
    for event in events:
        if not isinstance(event, dict):
            continue
        end = _parse_iso_date(clean_text(event.get("end")))
        try:
            end_date = datetime.strptime(end, "%Y-%m-%d").date() if end else None
        except ValueError:
            end_date = None
        if end_date is not None and end_date < today:
            continue
        item = _map_event(event)
        if item:
            items.append(item)
    return items, len(events)


def scrape_hackclub() -> list[ScrapeItem] | ScrapeResult:
    """Scrape upcoming Hack Club high-school hackathons."""
    logger.info("Fetching Hack Club hackathons: %s", HACKCLUB_URL)
    from scrapling.fetchers import StealthyFetcher
    try:
        page = StealthyFetcher.fetch(
            HACKCLUB_URL,
            headless=True,
            disable_resources=True,
            network_idle=True,
            timeout=30000,
        )
    except Exception as exc:
        raise RuntimeError(f"Hack Club fetch failed: {type(exc).__name__}") from exc

    status_code = int(getattr(page, "status", 0) or 0)
    if status_code in {403, 429, 503}:
        raise ScrapeBlocked(f"Hack Club blocked request (HTTP {status_code})", source="Hack Club", status=status_code)
    if status_code != 200:
        raise RuntimeError(f"Hack Club returned HTTP {status_code}")

    body = page.body
    html = body.decode("utf-8", "replace") if isinstance(body, bytes) else str(body or "")
    parsed, event_count = _parse_next_data(html)
    items = deduplicate_by_link(parsed)
    if not items:
        raise ScrapePartial(
            [],
            "Hack Club event calendar parsed but contained no upcoming actionable events",
            status_code=status_code,
            pages_checked=1,
            parser_version="hackclub-nextdata-v2",
            selector_evidence=f"Event objects={event_count}; upcoming valid records=0",
        )
    return ScrapeResult(
        items=items,
        outcome="ok",
        http_status=status_code,
        pages_checked=1,
        pagination_complete=False,
        parser_version="hackclub-nextdata-v2",
        selector_evidence=f"__NEXT_DATA__ event objects={event_count}; valid upcoming events={len(items)}",
        evidence="Embedded event calendar JSON parsed; source pagination/end-of-calendar was not independently proven",
        result_count=event_count,
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    results = scrape_hackclub()
    print(f"Hack Club: {len(results)} items")
    for item in results:
        print(f"  {item.title[:60]} | deadline {item.deadline} | {item.location} | {item.link}")