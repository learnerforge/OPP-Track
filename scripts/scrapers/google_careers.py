"""
Google Careers scraper.
Scrapes Google's career page for internship and new grad roles.

The Google careers search page is a JS-rendered SPA: job data is fetched
client-side and embedded in AF_initDataCallback blocks. We render the page and
parse the "ds:1" AF_initDataCallback JSON which contains the job listings.
"""

from __future__ import annotations

import json
import logging
import re

from scripts.scrapers.base import ScrapeBlocked, ScrapeItem, ScrapeResult, clean_text, deduplicate_by_link, is_explicit_internship

logger = logging.getLogger(__name__)

GOOGLE_JOBS_URL = "https://www.google.com/about/careers/applications/jobs/results?q=intern"
GOOGLE_RESULTS = "https://www.google.com/about/careers/applications/jobs/results"


def _extract_balanced(text: str, start_idx: int):
    """Return (start, end) of balanced JSON array/object starting at start_idx."""
    i = start_idx
    while i < len(text) and text[i] in " \n\r\t":
        i += 1
    ch = text[i]
    open_ch = ch
    close_ch = "]" if ch == "[" else ("}" if ch == "{" else None)
    if close_ch is None:
        return None
    depth = 0
    in_str = False
    esc = False
    j = i
    while j < len(text):
        c = text[j]
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
        else:
            if c == '"':
                in_str = True
            elif c == open_ch:
                depth += 1
            elif c == close_ch:
                depth -= 1
                if depth == 0:
                    return (i, j + 1)
        j += 1
    return None


def _google_role_type(title: str) -> str:
    """Classify Google roles from explicit title evidence, never the search query."""
    return "Internship" if is_explicit_internship(title) else "Job"


def scrape_google_careers() -> ScrapeResult:
    """Scrape Google internships and new grad roles."""
    items: list[ScrapeItem] = []
    logger.info("Fetching Google Careers")

    from scrapling import StealthyFetcher

    try:
        page = StealthyFetcher.fetch(
            GOOGLE_JOBS_URL,
            headless=True,
            disable_resources=True,
            network_idle=True,
            timeout=45000,
        )
    except Exception as e:
        raise RuntimeError(f"Google Careers fetch failed: {e}") from e

    if page.status in {403, 429, 503}:
        raise ScrapeBlocked(
            f"Google Careers denied or throttled the request (HTTP {page.status})",
            source="Google Careers",
            status=page.status,
        )
    if page.status != 200:
        raise RuntimeError(f"Google Careers returned HTTP {page.status}")

    body = page.body
    text = body.decode("utf-8", errors="replace") if isinstance(body, bytes) else str(body)

    # Locate the ds:1 AF_initDataCallback block (contains job listings).
    idx = text.find("AF_initDataCallback({key: 'ds:1'")
    if idx < 0:
        idx = text.find("ds:1")
    data_start = text.find("data:", idx)
    span = _extract_balanced(text, data_start + len("data:")) if data_start >= 0 else None
    if span is None:
        raise RuntimeError("Google Careers page no longer contains the expected ds:1 job-data block")

    raw = text[span[0]:span[1]]
    try:
        data = json.loads(raw)
    except Exception as e:
        raise RuntimeError(f"Google Careers job-data JSON parse failed: {e}") from e

    # top-level is a list whose first element is the list of jobs
    jobs = data[0] if isinstance(data, list) and data and isinstance(data[0], list) else data
    if not isinstance(jobs, list):
        raise RuntimeError("Google Careers ds:1 payload did not contain a job list")

    seen = set()
    for job in jobs:
        if not isinstance(job, list) or len(job) < 2:
            continue
        job_id = str(job[0] or "").strip()
        title = clean_text(job[1] or "")
        if not title or not job_id:
            continue
        if job_id in seen:
            continue
        seen.add(job_id)

        link = f"{GOOGLE_RESULTS}/{job_id}"

        # locations at index [9]: list of [display, addresses, city, zip, state, country] entries
        locations = job[9] if len(job) > 9 and isinstance(job[9], list) else []
        locs = []
        for loc in locations:
            if isinstance(loc, list) and loc and isinstance(loc[0], str) and loc[0]:
                locs.append(loc[0])
        location = ", ".join(dict.fromkeys(locs)) if locs else "Various"

        is_internship = _google_role_type(title) == "Internship"
        item_type = "Internship" if is_internship else "Job"
        tags = ["google", "careers", "tech", "internship" if is_internship else "job"]
        # Graduate/research indicators are descriptive; they do not make a role
        # an internship unless the title explicitly establishes that category.
        tl = title.lower()
        if "phd" in tl:
            tags.append("phd")
        if "new grad" in tl or "early career" in tl:
            tags.append("new-grad")
        eligibility = (
            "Student internship; verify country-specific eligibility on the official listing."
            if is_internship
            else "Recent graduates or experienced candidates; verify eligibility on the official listing."
        )

        item = ScrapeItem(
            title=f"[Google] {title}",
            type=item_type,
            source="Google Careers",
            link=link,
            deadline="",
            eligibility=eligibility,
            tags=tags,
            location=location,
            organizer="Google",
            notes="Source: google.com/about/careers.",
        )
        if not item.validate():
            items.append(item)

    items = deduplicate_by_link(items)
    logger.info("Google Careers: parsed %d actionable roles from one search page", len(items))
    return ScrapeResult(
        items=items,
        outcome="partial" if items else "empty_unverified",
        http_status=page.status,
        pages_checked=1,
        pagination_complete=False,
        parser_version="google-careers-af-init-data-v2",
        selector_evidence="AF_initDataCallback ds:1 job payload; unique job IDs and title tokens parsed",
        detail="The public search page does not expose a verified complete pagination boundary.",
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    results = scrape_google_careers()
    print(f"Google Careers: {len(results.items)} items [{results.outcome}]")
    for item in results[:15]:
        print(f"  {item.title[:60]} | {item.type} | {item.link[:60]}")
