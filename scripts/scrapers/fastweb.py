"""
Fastweb scraper.
Scrapes Fastweb for US scholarships.
"""

from __future__ import annotations
import logging
import httpx
from scripts.scrapers.base import ScrapeItem, clean_text, deduplicate_by_link, is_fastweb_scholarship_detail_url

logger = logging.getLogger(__name__)
FW_URL = "https://www.fastweb.com/college-scholarships"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"


def scrape_fastweb() -> list[ScrapeItem]:
    items: list[ScrapeItem] = []
    logger.info("Fetching Fastweb")
    try:
        resp = httpx.get(FW_URL, timeout=30, follow_redirects=True, headers={"User-Agent": UA})
    except Exception as e:
        logger.error("Fastweb failed: %s", e)
        return items

    if resp.status_code != 200:
        logger.warning("Fastweb returned %d", resp.status_code)
        return items

    from scrapling import Selector
    page = Selector(resp.text, url=FW_URL)
    cards = page.css("article, .card, [class*='scholarship'], a[href*='scholarship']")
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
        items.append(ScrapeItem(title=f"[Fastweb] {title}", type="Scholarship", source="Fastweb", link=full_url, deadline="", eligibility="US students; college scholarships", tags=["fastweb", "scholarship", "us", "financial-aid"], location="US", notes="US scholarship search engine. Source: fastweb.com."))

    items = deduplicate_by_link(items)
    logger.info("Fastweb: %d items", len(items))
    return items

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    for i in scrape_fastweb()[:10]:
        print(f"  {i.title[:60]} | {i.link[:50]}")
