"""
Fastweb scraper.
Scrapes Fastweb for US scholarships.
"""

from __future__ import annotations
import logging
import httpx
from scripts.scrapers.base import ScrapeBlocked, ScrapeItem, ScrapePartial, ScrapeResult, clean_text, deduplicate_by_link, is_fastweb_scholarship_detail_url

logger = logging.getLogger(__name__)
FW_URL = "https://www.fastweb.com/college-scholarships"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"


def scrape_fastweb() -> list[ScrapeItem] | ScrapeResult:
    logger.info("Fetching Fastweb")
    try:
        resp = httpx.get(FW_URL, timeout=30, follow_redirects=True, headers={"User-Agent": UA})
    except Exception as exc:
        raise RuntimeError(f"Fastweb request failed: {type(exc).__name__}") from exc

    if resp.status_code in {403, 429, 503}:
        raise ScrapeBlocked(f"Fastweb blocked request (HTTP {resp.status_code})", source="Fastweb", status=resp.status_code)
    if resp.status_code != 200:
        raise RuntimeError(f"Fastweb returned HTTP {resp.status_code}")

    from scrapling import Selector
    page = Selector(resp.text, url=FW_URL)
    cards = page.css("article, .card, [class*='scholarship'], a[href*='scholarship']")
    if not cards:
        raise ScrapePartial(
            [],
            "Fastweb listing selectors matched zero scholarship cards; parser drift or source emptiness is unverified",
            status_code=resp.status_code,
            pages_checked=1,
            parser_version="fastweb-cards-v2",
            selector_evidence="Configured scholarship card selectors matched 0 elements",
        )

    items: list[ScrapeItem] = []
    seen = set()
    for card in cards:
        link_el = card.css("a[href]")
        if not link_el:
            continue
        href = link_el[0].attrib.get("href", "")
        title_el = card.css("h2, h3, h4, .title, [class*='title']")
        title = clean_text(title_el[0].text) if title_el else clean_text(link_el[0].text)
        if not title or len(title) < 3:
            continue
        full_url = href if href.startswith("http") else f"https://www.fastweb.com{href}"
        if not is_fastweb_scholarship_detail_url(full_url):
            continue
        if full_url in seen:
            continue
        seen.add(full_url)
        items.append(ScrapeItem(
            title=f"[Fastweb] {title}",
            type="Scholarship",
            source="Fastweb",
            link=full_url,
            deadline="",
            eligibility="US students; verify state, school and award-specific restrictions on the source listing.",
            tags=["fastweb", "scholarship", "us", "financial-aid"],
            location="US",
            notes="US scholarship search engine. Source: fastweb.com.",
        ))

    items = deduplicate_by_link(items)
    if not items:
        raise ScrapePartial(
            [],
            f"Fastweb matched {len(cards)} cards but extracted no valid scholarship detail URLs",
            status_code=resp.status_code,
            pages_checked=1,
            parser_version="fastweb-cards-v2",
            selector_evidence=f"Cards={len(cards)}; valid scholarship detail records=0",
        )
    next_links = page.css('a[rel="next"], .pagination a.next, a.next')
    return ScrapeResult(
        items=items,
        outcome="ok",
        http_status=resp.status_code,
        pages_checked=1,
        pagination_complete=False,
        parser_version="fastweb-cards-v2",
        selector_evidence=f"Scholarship cards={len(cards)}; valid detail records={len(items)}",
        evidence="Fastweb scholarship listing page parsed; absence of a next link does not prove the full catalogue was enumerated",
        result_count=len(items),
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    for i in scrape_fastweb()[:10]:
        print(f"  {i.title[:60]} | {i.link[:50]}")
