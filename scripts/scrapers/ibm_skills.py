"""
IBM Skills Network scraper.
IBM offers certifications through ibm.com/training.
We parse the ibm.com/training/sitemap.xml for /certification/ URLs,
then extract title and description from each certification page's
HTML title and meta description tags.
"""

from __future__ import annotations

import logging
import re

import httpx

from scripts.scrapers.base import ScrapeBlocked, ScrapeItem, ScrapePartial, ScrapeResult, clean_text, deduplicate_by_link

logger = logging.getLogger(__name__)

IBM_SITEMAP = "https://www.ibm.com/training/sitemap.xml"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)

HEADERS = {"User-Agent": USER_AGENT, "Accept": "text/html"}


def _get_cert_urls(limit: int = 50) -> tuple[list[str], bool, int]:
    """Parse the IBM Training sitemap and report any configured cap."""
    resp = httpx.get(IBM_SITEMAP, timeout=20, follow_redirects=True, headers=HEADERS)
    if resp.status_code in {403, 429, 503}:
        raise ScrapeBlocked(f"IBM sitemap blocked (HTTP {resp.status_code})", source="IBM Skills", status=resp.status_code)
    if resp.status_code != 200:
        raise RuntimeError(f"IBM sitemap returned HTTP {resp.status_code}")
    urls = re.findall(r"<loc>(.*?)</loc>", resp.text)
    cert_urls = [url for url in urls if "/certification/" in url and url.startswith("https://www.ibm.com/")]
    if not cert_urls:
        raise ScrapePartial(
            [],
            "IBM Training sitemap contained no recognized certification detail URLs",
            status_code=resp.status_code,
            pages_checked=1,
            parser_version="ibm-training-sitemap-v2",
            selector_evidence=f"Sitemap loc entries={len(urls)}; certification URLs=0",
        )
    return cert_urls[:limit], len(cert_urls) > limit, resp.status_code


def scrape_ibm_skills() -> list[ScrapeItem] | ScrapeResult:
    """Scrape IBM certifications from the official training sitemap."""
    logger.info("Fetching IBM certification URLs from sitemap")
    cert_urls, capped, sitemap_status = _get_cert_urls(limit=50)
    items: list[ScrapeItem] = []
    failures: list[str] = []
    last_status = sitemap_status

    for url in cert_urls:
        try:
            resp = httpx.get(url, timeout=20, follow_redirects=True, headers=HEADERS)
            last_status = resp.status_code
            if resp.status_code in {403, 429, 503}:
                raise ScrapeBlocked(f"IBM certification page blocked (HTTP {resp.status_code})", source="IBM Skills", status=resp.status_code)
            if resp.status_code != 200:
                failures.append(f"{url}: HTTP {resp.status_code}")
                continue

            html = resp.text
            title_match = re.search(r"<title[^>]*>(.*?)</title>", html)
            title = ""
            if title_match:
                title = re.sub(r"<[^>]+>", "", title_match.group(1)).strip()
                title = re.sub(r"\\s*\\|\\s*IBM Training Certification\\s*$", "", title)
            if not title:
                failures.append(f"{url}: title metadata missing")
                continue

            description = ""
            desc_match = re.search(r'<meta[^>]*name="description"[^>]*content="([^"]*)"', html)
            if desc_match:
                description = clean_text(desc_match.group(1))

            tags = ["ibm", "certification"]
            title_lower = title.lower()
            if "security" in title_lower:
                tags.append("security")
            if "ai" in title_lower or "watson" in title_lower:
                tags.append("ai")
            if "cloud" in title_lower:
                tags.append("cloud")
            if "data" in title_lower:
                tags.append("data science")
            if "hashicorp" in title_lower:
                tags.append("hashicorp")

            notes_parts = ["Source: IBM Training."]
            if description:
                notes_parts.append(description[:200])

            item = ScrapeItem(
                title=title,
                type="Certification",
                source="IBM Skills",
                link=url,
                deadline="",
                eligibility="See the official certification page for exam and regional restrictions.",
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
    logger.info("IBM Skills: scraped %d certifications", len(items))
    if capped or failures:
        detail = "; ".join(failures[:5])
        if capped:
            detail = (detail + "; " if detail else "") + "sitemap contained more than 50 certification URLs"
        raise ScrapePartial(
            items,
            detail or "IBM certification scan was capped",
            status_code=last_status,
            pages_checked=1 + len(cert_urls),
            pagination_complete=False,
            parser_version="ibm-training-sitemap-v2",
            selector_evidence=f"Certification URLs={len(cert_urls)}; parsed records={len(items)}; failures={len(failures)}",
        )
    if not items:
        raise ScrapePartial(
            [],
            "IBM Training pages returned no valid certification records",
            status_code=last_status,
            pages_checked=1 + len(cert_urls),
            pagination_complete=False,
            parser_version="ibm-training-sitemap-v2",
            selector_evidence=f"Certification URLs={len(cert_urls)}; valid records=0",
        )
    return ScrapeResult(
        items=items,
        outcome="ok",
        http_status=last_status,
        pages_checked=1 + len(cert_urls),
        pagination_complete=True,
        parser_version="ibm-training-sitemap-v2",
        selector_evidence=f"Parsed title metadata from {len(items)} of {len(cert_urls)} certification detail pages",
        evidence="IBM Training sitemap was fully enumerated within configured limit and every detail page parsed",
        result_count=len(items),
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    results = scrape_ibm_skills()
    print(f"IBM Skills: {len(results)} items")
    for item in results[:10]:
        print(f"  {item.title[:60]} | {item.type} | {item.link[:60]}")
