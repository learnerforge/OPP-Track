"""
LinkedIn Jobs scraper.
"""

from __future__ import annotations
import logging
from scripts.scrapers.base import (ScrapeBlocked, ScrapeItem, ScrapeResult, clean_text, deduplicate_by_link, is_blocked_response, is_explicit_internship, is_linkedin_job_detail_url)

logger = logging.getLogger(__name__)

def _httpx_get(url: str, **kwargs):
    """Load the optional HTTP client only when the live adapter is invoked."""
    try:
        import httpx
    except ImportError as exc:
        raise RuntimeError("httpx is required for the LinkedIn Jobs adapter") from exc
    return httpx.get(url, **kwargs)

LINKEDIN_URL = "https://www.linkedin.com/jobs/search/?keywords=intern&f_TPR=r604800"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"


def scrape_linkedin_jobs() -> ScrapeResult:
    items: list[ScrapeItem] = []
    logger.info("Fetching LinkedIn Jobs")
    try:
        resp = _httpx_get(LINKEDIN_URL, timeout=30, follow_redirects=True, headers={"User-Agent": UA})
    except Exception as e:
        raise RuntimeError(f"LinkedIn Jobs request failed: {e}") from e

    if resp.status_code in {403, 429, 503} or is_blocked_response(resp):
        raise ScrapeBlocked(
            f"LinkedIn Jobs denied or throttled the request (HTTP {resp.status_code})",
            source="LinkedIn Jobs",
            status=resp.status_code,
        )
    if not 200 <= resp.status_code < 300:
        raise RuntimeError(f"LinkedIn Jobs returned HTTP {resp.status_code}")

    from scrapling import Selector
    page = Selector(resp.text, url=LINKEDIN_URL)
    cards = page.css(".base-card, .job-search-card, [class*='job'], article, li")
    seen = set()
    for card in cards:
        link_el = card.css("a[href*='/jobs/view/']")
        if not link_el:
            continue
        href = link_el[0].attrib.get("href", "")
        if not is_linkedin_job_detail_url(href):
            continue
        title_el = card.css("h3, .base-search-card__title, .title, [class*='title']")
        title = clean_text(title_el[0].text) if title_el else clean_text(link_el[0].text)
        if not title or len(title) < 3:
            continue
        if not is_explicit_internship(title):
            continue
        full_url = href.split("?")[0] if href.startswith("http") else f"https://www.linkedin.com{href}"
        if full_url in seen:
            continue
        seen.add(full_url)

        company_el = card.css(".base-search-card__subtitle, [class*='company']")
        company = clean_text(company_el[0].text) if company_el else ""
        loc_el = card.css("[class*='location']")
        loc = clean_text(loc_el[0].text) if loc_el else ""

        items.append(ScrapeItem(title=f"[LinkedIn] {title}" + (f" -- {company}" if company else ""), type="Internship", source="LinkedIn Jobs", link=full_url, deadline="", eligibility="Students and graduates; global", tags=["linkedin", "internship", "jobs", "professional"], location=loc or "Various", organizer=company, notes="Source: linkedin.com."))

    items = deduplicate_by_link(items)
    logger.info("LinkedIn: parsed %d actionable internships from one public search page", len(items))
    return ScrapeResult(
        items=items,
        outcome="partial" if items else "empty_unverified",
        http_status=resp.status_code,
        pages_checked=1,
        pagination_complete=False,
        parser_version="linkedin-public-search-v2",
        selector_evidence=f"job-card selector matched {len(cards)} cards; individual /jobs/view/ URLs and explicit internship titles required",
        detail="The public search page does not expose a verified complete pagination boundary.",
    )

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    for i in scrape_linkedin_jobs().items[:10]:
        print(f"  {i.title[:60]} | {i.link[:50]}")
