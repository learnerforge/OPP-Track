"""
Mitacs Globalink scraper.
Information-page headings and links back to the same page are not opportunities.
"""
from __future__ import annotations
import logging
import httpx
from scripts.scrapers.base import ScrapeItem, clean_text, deduplicate_by_link

logger = logging.getLogger(__name__)
MITACS_URL = "https://www.mitacs.ca/en/programs/globalink"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
INFO_HEADINGS = {
    "program details", "funding", "eligibility", "how to apply",
    "program administration", "responsibilities", "faqs",
    "frequently asked questions",
}

def scrape_mitacs() -> list[ScrapeItem]:
    items: list[ScrapeItem] = []
    logger.info("Fetching Mitacs")
    try:
        resp = httpx.get(MITACS_URL, timeout=30, follow_redirects=True, headers={"User-Agent": UA})
    except Exception as exc:
        logger.error("Mitacs failed: %s", exc)
        return items
    if resp.status_code != 200:
        logger.warning("Mitacs returned HTTP %d", resp.status_code)
        return items

    from scrapling import Selector
    page = Selector(resp.text, url=MITACS_URL)
    cards = page.css("article, .program-card, [class*='program-card'], [data-testid*='program']")
    seen: set[str] = set()
    for card in cards:
        links = card.css("a[href]")
        if not links:
            continue
        href = (links[0].attrib.get("href") or "").strip()
        title_nodes = card.css("h2, h3, h4, .title, [class*='title']")
        title = clean_text(title_nodes[0].text) if title_nodes else clean_text(links[0].text)
        if not title or len(title) < 3 or title.casefold() in INFO_HEADINGS or not href:
            continue
        full_url = href if href.startswith(("http://", "https://")) else f"https://www.mitacs.ca/{href.lstrip('/')}"
        if full_url.rstrip("/") in {MITACS_URL.rstrip("/"), "https://www.mitacs.ca"} or full_url in seen:
            continue
        seen.add(full_url)
        item = ScrapeItem(
            title=f"[Mitacs] {title}",
            type="Internship",
            source="Mitacs",
            link=full_url,
            deadline="",
            eligibility="International undergraduate students; confirm current country and programme eligibility on the official listing.",
            tags=["mitacs", "canada", "internship", "research", "globalink"],
            location="Canada",
            organizer="Mitacs",
            notes="Mitacs Globalink research internship listing.",
        )
        if not item.validate():
            items.append(item)

    if not items:
        logger.warning("Mitacs: no distinct programme listing found; publishing no page-section placeholders")
    return deduplicate_by_link(items)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    for item in scrape_mitacs()[:10]:
        print(f"  {item.title[:60]} | {item.link[:50]}")
