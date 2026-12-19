"""
Handshake scraper.
Only actual job cards are accepted. Navigation/footer links are never
converted into internship records.
"""
from __future__ import annotations
import logging
import httpx
from scripts.scrapers.base import ScrapeItem, clean_text, deduplicate_by_link

logger = logging.getLogger(__name__)
HS_URL = "https://joinhandshake.com/explore/"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"

def scrape_handshake() -> list[ScrapeItem]:
    items: list[ScrapeItem] = []
    logger.info("Fetching Handshake")
    try:
        resp = httpx.get(HS_URL, timeout=30, follow_redirects=True, headers={"User-Agent": UA})
    except Exception as exc:
        logger.error("Handshake failed: %s", exc)
        return items
    if resp.status_code != 200:
        logger.warning("Handshake returned HTTP %d", resp.status_code)
        return items

    from scrapling import Selector
    page = Selector(resp.text, url=HS_URL)
    cards = page.css("article, [class*='job-card'], [data-testid*='job']")
    seen: set[str] = set()
    for card in cards:
        links = card.css("a[href]")
        if not links:
            continue
        href = (links[0].attrib.get("href") or "").strip()
        title_nodes = card.css("h2, h3, h4, .title, [class*='title']")
        title = clean_text(title_nodes[0].text) if title_nodes else clean_text(links[0].text)
        if not title or len(title) < 3 or not href:
            continue
        full_url = href if href.startswith(("http://", "https://")) else f"https://joinhandshake.com/{href.lstrip('/')}"
        if full_url.rstrip("/") in {HS_URL.rstrip("/"), "https://joinhandshake.com"} or full_url in seen:
            continue
        seen.add(full_url)
        item = ScrapeItem(
            title=f"[Handshake] {title}",
            type="Internship",
            source="Handshake",
            link=full_url,
            deadline="",
            eligibility="College students; confirm institution and regional eligibility on the official listing.",
            tags=["handshake", "college", "internship", "career"],
            location="Various",
            notes="Source: Handshake job listing.",
        )
        if not item.validate():
            items.append(item)

    if not items:
        logger.warning("Handshake: no verified job cards found; publishing no placeholder record")
    return deduplicate_by_link(items)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    results = scrape_handshake()
    print(f"Handshake: {len(results)} verified job-card records")
