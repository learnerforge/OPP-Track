"""
USAJOBS official Search API adapter.

Requires USAJOBS_API_KEY and USAJOBS_USER_AGENT (the email address used
when requesting the key). The adapter requests student-path internships,
follows API pagination, uses ApplicationCloseDate as the deadline, and never
substitutes a generic USAJOBS homepage for a missing posting URL.
"""

from __future__ import annotations

import logging
import os
from typing import Any
from urllib.parse import urlparse

from scripts.scrapers.base import (
    ScrapeBlocked,
    ScrapeItem,
    ScrapeResult,
    deduplicate_by_link,
)

logger = logging.getLogger(__name__)

USAJOBS_API = "https://data.usajobs.gov/api/search"
PAGE_SIZE = 500
MAX_PAGES = 20
PARSER_VERSION = "usajobs-search-api-v2"


def _httpx_get(url: str, **kwargs):
    """Load the HTTP dependency only when the live adapter is invoked."""
    try:
        import httpx
    except ImportError as exc:
        raise RuntimeError("httpx is required for the USAJOBS adapter") from exc
    return httpx.get(url, **kwargs)


def _safe_posting_url(value: object) -> str:
    url = str(value or "").strip()
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in {"usajobs.gov", "www.usajobs.gov"}:
        return ""
    if not parsed.path.startswith("/GetJob/ViewDetails/"):
        return ""
    return url


def _build_item(entry: dict[str, Any]) -> ScrapeItem | None:
    descriptor = entry.get("MatchedObjectDescriptor")
    if not isinstance(descriptor, dict):
        return None

    title = str(descriptor.get("PositionTitle") or "").strip()
    link = _safe_posting_url(descriptor.get("PositionURI"))
    if not title or not link:
        return None

    locations = descriptor.get("PositionLocation")
    location = str(descriptor.get("PositionLocationDisplay") or "").strip()
    location_rows = [row for row in locations if isinstance(row, dict)] if isinstance(locations, list) else []
    if not location and location_rows:
        location = "; ".join(
            str(row.get("LocationName") or row.get("CityName") or "").strip()
            for row in location_rows
            if row.get("LocationName") or row.get("CityName")
        )
    first_location = location_rows[0] if location_rows else {}
    country = str(first_location.get("CountryCode") or "").strip()
    state = str(first_location.get("CountrySubDivisionCode") or "").strip()
    city = str(first_location.get("CityName") or "").strip()
    venue = str(first_location.get("LocationName") or "").strip()

    details = descriptor.get("UserArea", {}).get("Details", {})
    if not isinstance(details, dict):
        details = {}
    who_may_apply = details.get("WhoMayApply")
    eligibility = ""
    if isinstance(who_may_apply, dict):
        eligibility = str(who_may_apply.get("Name") or "").strip()
    qualification = str(descriptor.get("QualificationSummary") or "").strip()
    if qualification:
        eligibility = "; ".join(part for part in (eligibility, qualification) if part)

    deadline = str(
        descriptor.get("ApplicationCloseDate")
        or descriptor.get("PositionEndDate")
        or ""
    )[:10]
    agency = str(
        descriptor.get("OrganizationName")
        or descriptor.get("DepartmentName")
        or ""
    ).strip()
    announcement_id = str(
        entry.get("MatchedObjectId")
        or descriptor.get("PositionID")
        or ""
    ).strip()
    apply_urls = descriptor.get("ApplyURI")
    apply_url = str(apply_urls[0]).strip() if isinstance(apply_urls, list) and apply_urls else ""

    notes = [f"Official USAJOBS student internship listing. Announcement: {announcement_id or 'not supplied'}."]
    if apply_url and apply_url != link:
        notes.append(f"Application URL: {apply_url}")
    if agency:
        notes.append(f"Agency: {agency}.")
    remote = descriptor.get("RemoteIndicator") is True

    return ScrapeItem(
        title=title,
        type="Internship",
        source="USAJobs",
        link=link,
        deadline=deadline,
        eligibility=eligibility or "See the official announcement for eligibility.",
        tags=["usa", "government", "internship", "federal", "student"],
        location=location or "Not specified",
        location_mode="online" if remote else "unknown",
        country=country,
        state=state,
        city=city,
        venue=venue,
        organizer=agency,
        notes=" ".join(notes),
    )


def _parse_payload(payload: object) -> tuple[list[ScrapeItem], int, int]:
    if not isinstance(payload, dict):
        raise ValueError("USAJOBS response root must be a JSON object")
    result = payload.get("SearchResult")
    if not isinstance(result, dict):
        raise ValueError("USAJOBS response is missing SearchResult")
    entries = result.get("SearchResultItems")
    if not isinstance(entries, list):
        raise ValueError("USAJOBS response is missing SearchResultItems array")
    total = int(result.get("SearchResultCountAll") or 0)
    user_area = payload.get("UserArea")
    pages = int(user_area.get("NumberOfPages") or 1) if isinstance(user_area, dict) else 1
    items = [
        item
        for entry in entries
        if isinstance(entry, dict)
        for item in [_build_item(entry)]
        if item is not None
    ]
    return items, total, max(1, pages)


def scrape_usajobs() -> ScrapeResult:
    """Fetch all public USAJOBS student internship pages and report evidence."""
    api_key = os.getenv("USAJOBS_API_KEY", "").strip()
    user_agent = os.getenv("USAJOBS_USER_AGENT", "").strip()
    if not api_key or not user_agent:
        raise RuntimeError(
            "USAJOBS requires USAJOBS_API_KEY and USAJOBS_USER_AGENT secrets; "
            "request credentials from https://developer.usajobs.gov/apirequest/"
        )

    headers = {
        "Host": "data.usajobs.gov",
        "User-Agent": user_agent,
        "Authorization-Key": api_key,
    }
    items: list[ScrapeItem] = []
    expected_total: int | None = None
    expected_pages: int | None = None
    last_status: int | None = None

    for page_number in range(1, MAX_PAGES + 1):
        response = _httpx_get(
            USAJOBS_API,
            params={
                "PositionTitle": "Intern",
                "HiringPath": "student",
                "WhoMayApply": "public",
                "ResultsPerPage": PAGE_SIZE,
                "Page": page_number,
                "Fields": "Full",
            },
            timeout=30,
            follow_redirects=True,
            headers=headers,
        )
        last_status = response.status_code
        if response.status_code in {401, 403, 429, 503}:
            raise ScrapeBlocked(
                f"USAJOBS API denied or throttled the request (HTTP {response.status_code})",
                source="USAJobs",
                status=response.status_code,
            )
        if not 200 <= response.status_code < 300:
            raise RuntimeError(f"USAJOBS API returned HTTP {response.status_code}")

        try:
            payload = response.json()
        except Exception as exc:
            raise RuntimeError(f"USAJOBS API returned invalid JSON: {exc}") from exc

        page_items, total, pages = _parse_payload(payload)
        if expected_total is None:
            expected_total = total
            expected_pages = pages
            if expected_total == 0:
                return ScrapeResult(
                    items=[],
                    outcome="success_empty_verified",
                    http_status=last_status,
                    pages_checked=1,
                    pagination_complete=True,
                    parser_version=PARSER_VERSION,
                    selector_evidence="SearchResultCountAll=0 and NumberOfPages=1",
                    evidence="USAJOBS Search API returned a valid, complete zero-result response for PositionTitle=Intern and HiringPath=student.",
                    result_count=0,
                )
            if expected_pages > MAX_PAGES:
                # Continue collecting the supported page window, then fail closed.
                logger.warning("USAJOBS has %d pages; configured cap is %d", expected_pages, MAX_PAGES)

        items.extend(page_items)
        if page_number >= (expected_pages or 1):
            break
        if not page_items:
            return ScrapeResult(
                items=deduplicate_by_link(items),
                outcome="partial",
                http_status=last_status,
                pages_checked=page_number,
                pagination_complete=False,
                parser_version=PARSER_VERSION,
                selector_evidence=f"Page {page_number} returned zero parseable postings before expected page {expected_pages}",
                detail="USAJOBS pagination ended before the API-reported final page",
                result_count=expected_total,
            )

    unique_items = deduplicate_by_link(items)
    pages_complete = page_number >= (expected_pages or 1)
    if not pages_complete or (expected_total is not None and len(unique_items) < expected_total):
        return ScrapeResult(
            items=unique_items,
            outcome="partial",
            http_status=last_status,
            pages_checked=page_number,
            pagination_complete=False,
            parser_version=PARSER_VERSION,
            selector_evidence=f"Parsed {len(unique_items)} valid detail URLs; API reported {expected_total} records across {expected_pages} pages",
            detail="USAJOBS API result set was truncated or some returned records lacked valid detail URLs",
            result_count=expected_total,
        )

    return ScrapeResult(
        items=unique_items,
        outcome="ok",
        http_status=last_status,
        pages_checked=page_number,
        pagination_complete=True,
        parser_version=PARSER_VERSION,
        selector_evidence=f"Fetched all {page_number} API pages; parsed {len(unique_items)} unique official announcement URLs",
        evidence=f"USAJOBS SearchResultCountAll={expected_total}; API-reported pages={expected_pages}",
        result_count=expected_total,
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    result = scrape_usajobs()
    print(f"USAJobs: {len(result.items)} items [{result.outcome}]")
    for item in result.items[:10]:
        print(f"  {item.title[:60]} | {item.deadline} | {item.link}")
