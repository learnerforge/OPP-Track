"""
edX scraper.
edX offers university courses and MicroMasters programs.
The browse page at edx.org/browse has been removed.
We parse the sitemap for /learn/ course URLs, then extract JSON-LD
structured data from each course page.
"""

from __future__ import annotations

import json
import logging
import re

import httpx

from scripts.scrapers.base import ScrapeBlocked, ScrapeItem, ScrapePartial, ScrapeResult, clean_text, deduplicate_by_link

logger = logging.getLogger(__name__)

EDX_SITEMAP = "https://www.edx.org/sitemap.xml"
EDX_BASE = "https://www.edx.org"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)

HEADERS = {"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml"}


def _get_course_urls(limit: int = 50) -> tuple[list[str], bool, int]:
    """Parse the edX sitemap and report whether the result was capped."""
    resp = httpx.get(EDX_SITEMAP, timeout=20, follow_redirects=True, headers=HEADERS)
    if resp.status_code in {403, 429, 503}:
        raise ScrapeBlocked(f"edX sitemap blocked (HTTP {resp.status_code})", source="edX", status=resp.status_code)
    if resp.status_code != 200:
        raise RuntimeError(f"edX sitemap returned HTTP {resp.status_code}")
    urls = re.findall(r"<loc>(.*?)</loc>", resp.text)
    courses = []
    for url in urls:
        match = re.match(r"https://www\\.edx\\.org/learn/([^/]+)/([^/]+)", url)
        if match and "/es/" not in url:
            courses.append(url)
    if not courses:
        raise ScrapePartial(
            [],
            "edX sitemap parsed successfully but contained no recognized /learn/ course URLs",
            status_code=resp.status_code,
            pages_checked=1,
            parser_version="edx-sitemap-jsonld-v2",
            selector_evidence=f"Sitemap loc entries={len(urls)}; recognized course URLs=0",
        )
    return courses[:limit], len(courses) > limit, resp.status_code


def _extract_jsonld_course(html: str) -> dict | None:
    """Extract Course JSON-LD from page HTML."""
    ld_blocks = re.findall(
        r'<script type="application/ld\+json">(.*?)</script>', html, re.S
    )
    for block in ld_blocks:
        try:
            data = json.loads(block)
            graph = data.get("@graph", [data])
            for item in graph:
                if item.get("@type") == "Course":
                    return item
        except (json.JSONDecodeError, AttributeError):
            continue
    return None


def scrape_edx() -> list[ScrapeItem] | ScrapeResult:
    """Scrape edX courses from sitemap and individual Course JSON-LD pages."""
    logger.info("Fetching edX course URLs from sitemap")
    course_urls, capped, sitemap_status = _get_course_urls(limit=50)
    items: list[ScrapeItem] = []
    failures: list[str] = []
    last_status = sitemap_status

    for url in course_urls:
        try:
            resp = httpx.get(url, timeout=20, follow_redirects=True, headers=HEADERS)
            last_status = resp.status_code
            if resp.status_code in {403, 429, 503}:
                raise ScrapeBlocked(f"edX course page blocked (HTTP {resp.status_code})", source="edX", status=resp.status_code)
            if resp.status_code != 200:
                failures.append(f"{url}: HTTP {resp.status_code}")
                continue

            course = _extract_jsonld_course(resp.text)
            if not course:
                failures.append(f"{url}: Course JSON-LD missing or invalid")
                continue

            title = clean_text(course.get("name", ""))
            if not title:
                failures.append(f"{url}: Course JSON-LD has no name")
                continue

            providers = course.get("provider", [])
            if isinstance(providers, dict):
                providers = [providers]
            org = providers[0].get("name", "") if providers and isinstance(providers[0], dict) else ""
            tags = ["online course", "mooc"]
            if org:
                tags.append(org.lower())

            notes_parts = ["Source: edX."]
            if org:
                notes_parts.append(f"Provider: {org}.")

            item = ScrapeItem(
                title=title,
                type="Course",
                source="edX",
                link=url,
                deadline="",
                eligibility="See the course page for enrollment and regional restrictions.",
                tags=tags,
                location="Not specified",
                location_mode="online",
                notes=" ".join(notes_parts),
            )
            errors = item.validate()
            if errors:
                failures.append(f"{url}: normalized record failed validation")
                continue
            items.append(item)
        except ScrapeBlocked:
            raise
        except Exception as exc:
            failures.append(f"{url}: {type(exc).__name__}")

    items = deduplicate_by_link(items)
    logger.info("edX: scraped %d courses from %d detail pages", len(items), len(course_urls))
    if capped or failures:
        detail = "; ".join(failures[:5])
        if capped:
            detail = (detail + "; " if detail else "") + "sitemap contained more than 50 course URLs"
        raise ScrapePartial(
            items,
            detail or "edX course scan was capped",
            status_code=last_status,
            pages_checked=1 + len(course_urls),
            pagination_complete=False,
            parser_version="edx-sitemap-jsonld-v2",
            selector_evidence=f"Sitemap URLs={len(course_urls)}; valid Course JSON-LD records={len(items)}; failures={len(failures)}",
        )
    if not items:
        raise ScrapePartial(
            [],
            "edX pages were fetched but no valid Course JSON-LD records were extracted",
            status_code=last_status,
            pages_checked=1 + len(course_urls),
            pagination_complete=False,
            parser_version="edx-sitemap-jsonld-v2",
            selector_evidence=f"Course URLs={len(course_urls)}; valid records=0",
        )
    return ScrapeResult(
        items=items,
        outcome="ok",
        http_status=last_status,
        pages_checked=1 + len(course_urls),
        pagination_complete=True,
        parser_version="edx-sitemap-jsonld-v2",
        selector_evidence=f"Course JSON-LD extracted from {len(items)} of {len(course_urls)} detail pages",
        evidence="Sitemap was fully enumerated within configured limit and every course detail page parsed successfully",
        result_count=len(items),
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    results = scrape_edx()
    print(f"edX: {len(results)} items")
    for item in results[:10]:
        print(f"  {item.title[:60]} | {item.type} | {item.link[:60]}")
