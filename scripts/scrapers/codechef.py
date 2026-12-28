"""
CodeChef scraper.
CodeChef has a REST API for listing contests:
  https://www.codechef.com/api/list/contests/all?sort_by=START&sorting_order=asc&offset=0&mode=all
Returns past, present, and future contests.
"""

from __future__ import annotations

import logging

import httpx

from scripts.scrapers.base import ScrapeBlocked, ScrapeItem, ScrapePartial, ScrapeResult, parse_deadline, clean_text, deduplicate_by_link

logger = logging.getLogger(__name__)

CODECHEF_API = "https://www.codechef.com/api/list/contests/all"
CODECHEF_BASE = "https://www.codechef.com"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)


def _fetch_contests(mode: str = "all", offset: int = 0) -> tuple[list[dict], int]:
    """Fetch contests and raise on transport/schema failures."""
    resp = httpx.get(
        CODECHEF_API,
        params={
            "sort_by": "START",
            "sorting_order": "asc",
            "offset": str(offset),
            "mode": mode,
        },
        timeout=30,
        follow_redirects=True,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
    )
    if resp.status_code in {403, 429, 503}:
        raise ScrapeBlocked(f"CodeChef API blocked request (HTTP {resp.status_code})", source="CodeChef", status=resp.status_code)
    if resp.status_code != 200:
        raise RuntimeError(f"CodeChef API returned HTTP {resp.status_code}")
    data = resp.json()
    if isinstance(data, dict):
        for key in ("contests", "data", "future_contests", "present_contests", "past_contests"):
            if isinstance(data.get(key), list):
                return data[key], resp.status_code
    if isinstance(data, list):
        return data, resp.status_code
    raise ValueError("CodeChef API response has no recognized contest collection")


def scrape_codechef() -> list[ScrapeItem] | ScrapeResult:
    """Scrape future and present CodeChef contests without hiding API failures."""
    items: list[ScrapeItem] = []
    failures: list[str] = []
    last_status = 200
    successful_modes = 0
    logger.info("Fetching CodeChef contests")

    for status in ("future", "present"):
        try:
            contests, response_status = _fetch_contests(mode=status)
            last_status = response_status
            successful_modes += 1
            logger.info("CodeChef %s contests: %d", status, len(contests))
        except ScrapeBlocked:
            raise
        except Exception as exc:
            failures.append(f"{status}: {type(exc).__name__}")
            continue

        for entry in contests:
            if not isinstance(entry, dict):
                continue

            name = str(entry.get("contest_name", entry.get("name", "")) or "").strip()
            code = str(entry.get("contest_code", entry.get("code", "")) or "").strip()
            if not name or not code:
                continue

            contest_url = f"{CODECHEF_BASE}/contests/{code}"
            start_time = entry.get("contest_start_date_iso", entry.get("start_date", entry.get("start_date2", "")))
            start_date = ""
            if start_time:
                if isinstance(start_time, (int, float)):
                    from datetime import datetime, timezone
                    start_date = datetime.fromtimestamp(start_time, tz=timezone.utc).strftime("%Y-%m-%d")
                else:
                    start_date = parse_deadline(str(start_time).split("T")[0])

            # Contest start is not necessarily a registration deadline.
            deadline_raw = entry.get("registration_deadline") or entry.get("registration_end_date")
            deadline = parse_deadline(str(deadline_raw)) if deadline_raw else ""

            duration_raw = entry.get("contest_duration", entry.get("duration", 0))
            try:
                duration_seconds = int(duration_raw)
            except (TypeError, ValueError):
                duration_seconds = 0
            duration_hours = duration_seconds // 3600 if duration_seconds else 0

            contest_type = str(entry.get("type", "") or "").strip()
            tags = ["competitive programming", "algorithms"]
            if contest_type:
                tags.append(contest_type.lower())

            notes_parts = ["Source: CodeChef."]
            if start_date:
                notes_parts.append(f"Contest starts: {start_date}.")
            if duration_hours:
                notes_parts.append(f"Duration: {duration_hours} hours.")

            item = ScrapeItem(
                title=name,
                type="Competition",
                source="CodeChef",
                link=contest_url,
                deadline=deadline,
                eligibility="See contest terms; eligibility and region restrictions vary.",
                tags=tags,
                location="Not specified",
                location_mode="online",
                notes=" ".join(notes_parts),
            )
            if not item.validate():
                items.append(item)

    items = deduplicate_by_link(items)
    if successful_modes == 0:
        raise RuntimeError("Both CodeChef future and present API requests failed")
    if not items:
        raise ScrapePartial(
            [],
            "CodeChef API requests succeeded but no valid contest records were extracted",
            pages_checked=2,
            pagination_complete=False,
            parser_version="codechef-contests-api-v2",
            selector_evidence=f"Successful mode responses={successful_modes}; valid contests=0",
        )
    if failures:
        raise ScrapePartial(
            items,
            "One or more CodeChef contest modes failed: " + "; ".join(failures),
            pages_checked=2,
            pagination_complete=False,
            parser_version="codechef-contests-api-v2",
            selector_evidence=f"Valid contest records={len(items)}; failed modes={len(failures)}",
        )
    return ScrapeResult(
        items=items,
        outcome="ok",
        http_status=last_status,
        pages_checked=2,
        pagination_complete=False,
        parser_version="codechef-contests-api-v2",
        selector_evidence=f"Future/present mode API responses parsed; unique contest URLs={len(items)}",
        evidence="CodeChef future and present collections parsed; endpoint pagination completion is not explicitly exposed",
        result_count=len(items),
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    results = scrape_codechef()
    print(f"CodeChef: {len(results)} items")
    for item in results[:10]:
        print(f"  {item.title[:60]} | {item.type} | {item.deadline} | {item.link[:50]}")
