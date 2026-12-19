"""
NASA Internships scraper.
Rejects FAQ/help content; only internship listing cards become opportunities.
"""
from __future__ import annotations
import logging
import httpx
from scripts.scrapers.base import ScrapeItem, clean_text, deduplicate_by_link

logger = logging.getLogger(__name__)
NASA_URL = "https://www.nasa.gov/internships/"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"

def scrape_nasa_internships() -> list[ScrapeItem]:
    items: list[ScrapeItem] = []
    logger.info("Fetching NASA Internships")
    try:
        resp = httpx.get(NASA_URL, timeout=30, follow_redirects=True, headers={"User-Agent": UA})
    except Exception as exc:
        logger.error("NASA failed: %s", exc)
        return items
    if resp.status_code != 200:
        logger.warning("NASA returned HTTP %d", resp.status_code)
        return items

    from scrapling import Selector
    page = Selector(resp.text, url=NASA_URL)
    cards = page.css("article, .internship-listing, [class*='internship-card'], [data-testid*='internship']")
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
        title_key = title.casefold()
        if "?" in title or any(term in title_key for term in (
            "frequently asked", "are internships paid", "apply for multiple internships",
            "letter of recommendation", "privacy", "cookie",
        )):
            continue
        full_url = href if href.startswith(("http://", "https://")) else f"https://www.nasa.gov/{href.lstrip('/')}"
        if full_url in seen:
            continue
        seen.add(full_url)
        item = ScrapeItem(
            title=f"[NASA] {title}",
            type="Internship",
            source="NASA Internships",
            link=full_url,
            deadline="",
            eligibility="NASA internship eligibility is programme-specific; verify citizenship and student requirements on the official listing.",
            tags=["nasa", "space", "internship", "stem", "government"],
            location="Various (US)",
            organizer="NASA",
            notes="Source: nasa.gov.",
        )
        if not item.validate():
            items.append(item)

    if not items:
        logger.warning("NASA: no verified internship listing cards found; publishing no FAQ or generic placeholder")
    return deduplicate_by_link(items)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    for item in scrape_nasa_internships()[:10]:
        print(f"  {item.title[:60]} | {item.link[:50]}")
