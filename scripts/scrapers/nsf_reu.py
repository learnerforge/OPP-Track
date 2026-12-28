"""
NSF REU scraper.
Scrapes NSF Research Experiences for Undergraduates listings.
"""

from __future__ import annotations
import logging
import httpx
from scripts.scrapers.base import ScrapeBlocked, ScrapeItem, ScrapePartial, ScrapeResult, clean_text, deduplicate_by_link

logger = logging.getLogger(__name__)
NSF_URL = "https://www.nsf.gov/crssprgm/reu/reu_search.jsp"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"


def scrape_nsf_reu() -> list[ScrapeItem] | ScrapeResult:
    logger.info("Fetching NSF REU")
    try:
        resp = httpx.get(NSF_URL, timeout=30, follow_redirects=True, headers={"User-Agent": UA})
    except Exception as exc:
        raise RuntimeError(f"NSF REU request failed: {type(exc).__name__}") from exc

    if resp.status_code in {403, 429, 503}:
        raise ScrapeBlocked(f"NSF REU blocked request (HTTP {resp.status_code})", source="NSF REU", status=resp.status_code)
    if resp.status_code != 200:
        raise RuntimeError(f"NSF REU returned HTTP {resp.status_code}")

    from scrapling import Selector
    page = Selector(resp.text, url=NSF_URL)
    rows = page.css("table tr, [class*='reu'], [class*='program'], article")
    if not rows:
        raise ScrapePartial(
            [],
            "NSF REU listing selectors matched zero programme rows",
            status_code=resp.status_code,
            pages_checked=1,
            parser_version="nsf-reu-table-v2",
            selector_evidence="Configured table/programme selectors matched 0 elements",
        )

    items: list[ScrapeItem] = []
    seen = set()
    for row in rows:
        link_el = row.css("a[href]")
        if not link_el:
            continue
        href = link_el[0].attrib.get("href", "")
        title_el = row.css("td:first-child, h2, h3, .title, [class*='title']")
        title = clean_text(title_el[0].text) if title_el else clean_text(link_el[0].text)
        if not title or len(title) < 3:
            continue
        full_url = href if href.startswith("http") else f"https://www.nsf.gov{href}"
        if not full_url.startswith("https://www.nsf.gov/") or full_url.rstrip("/") == "https://www.nsf.gov":
            continue
        if full_url.rstrip("/") == NSF_URL.rstrip("/"):
            continue
        if full_url in seen:
            continue
        seen.add(full_url)
        items.append(ScrapeItem(
            title=f"[NSF REU] {title}",
            type="Internship",
            source="NSF REU",
            link=full_url,
            deadline="",
            eligibility="US undergraduates; confirm institution-specific citizenship and enrolment restrictions.",
            tags=["nsf", "reu", "research", "stem", "undergrad"],
            location="US",
            location_mode="unknown",
            organizer="NSF",
            notes="NSF Research Experiences for Undergraduates. Confirm programme dates and host-site location on the individual listing.",
        ))

    items = deduplicate_by_link(items)
    if not items:
        raise ScrapePartial(
            [],
            f"NSF REU matched {len(rows)} rows but extracted no individual programme URLs",
            status_code=resp.status_code,
            pages_checked=1,
            parser_version="nsf-reu-table-v2",
            selector_evidence=f"Rows={len(rows)}; valid detail URLs=0",
        )
    next_links = page.css('a[rel="next"], .pagination a.next, a.next')
    return ScrapeResult(
        items=items,
        outcome="ok",
        http_status=resp.status_code,
        pages_checked=1,
        pagination_complete=False,
        parser_version="nsf-reu-table-v2",
        selector_evidence=f"Rows={len(rows)}; valid programme detail records={len(items)}",
        evidence="NSF REU listing page parsed; absence of a next link does not prove the full catalogue was enumerated",
        result_count=len(items),
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    for i in scrape_nsf_reu()[:10]:
        print(f"  {i.title[:60]} | {i.link[:50]}")
