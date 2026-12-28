"""
Turing scraper.
Turing.com connects remote developers with top US companies.
The /jobs page is JS-rendered and does not expose individual job listings.
We parse the sitemap for /jobs/<slug> individual job role pages, then extract
role data from the __NEXT_DATA__ embedded JSON.
"""

from __future__ import annotations

import json
import logging
import re

import httpx

from scripts.scrapers.base import ScrapeBlocked, ScrapeItem, ScrapePartial, ScrapeResult, clean_text, deduplicate_by_link, classify_job_type

logger = logging.getLogger(__name__)

TURING_SITEMAP = "https://www.turing.com/sitemap.xml"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)

HEADERS = {"User-Agent": USER_AGENT}


def _get_job_urls(limit: int = 50) -> tuple[list[str], bool, int]:
    """Parse the Turing sitemap and report whether the URL list was capped."""
    resp = httpx.get(TURING_SITEMAP, timeout=20, follow_redirects=True, headers=HEADERS)
    if resp.status_code in {403, 429, 503}:
        raise ScrapeBlocked(f"Turing sitemap blocked (HTTP {resp.status_code})", source="Turing", status=resp.status_code)
    if resp.status_code != 200:
        raise RuntimeError(f"Turing sitemap returned HTTP {resp.status_code}")
    urls = re.findall(r"<loc>(.*?)</loc>", resp.text)
    job_urls = [
        url for url in urls
        if re.match(r"https://www\\.turing\\.com/jobs/[a-z0-9-]+$", url)
    ]
    if not job_urls:
        raise ScrapePartial(
            [],
            "Turing sitemap contained no recognized individual job URLs",
            status_code=resp.status_code,
            pages_checked=1,
            parser_version="turing-sitemap-nextdata-v2",
            selector_evidence=f"Sitemap loc entries={len(urls)}; job detail URLs=0",
        )
    return job_urls[:limit], len(job_urls) > limit, resp.status_code


def _extract_job_data(html: str) -> dict | None:
    """Extract job role data from __NEXT_DATA__."""
    nd_match = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html)
    if not nd_match:
        return None
    try:
        nd = json.loads(nd_match.group(1))
        page = nd.get("props", {}).get("pageProps", {}).get("page", {})
        return page.get("data", {})
    except (json.JSONDecodeError, KeyError):
        return None


def scrape_turing() -> list[ScrapeItem] | ScrapeResult:
    """Scrape Turing remote job roles from sitemap and individual pages."""
    logger.info("Fetching Turing job URLs from sitemap")
    job_urls, capped, sitemap_status = _get_job_urls(limit=50)
    items: list[ScrapeItem] = []
    failures: list[str] = []
    last_status = sitemap_status

    for url in job_urls:
        try:
            resp = httpx.get(url, timeout=20, follow_redirects=True, headers=HEADERS)
            last_status = resp.status_code
            if resp.status_code in {403, 429, 503}:
                raise ScrapeBlocked(f"Turing job page blocked (HTTP {resp.status_code})", source="Turing", status=resp.status_code)
            if resp.status_code != 200:
                failures.append(f"{url}: HTTP {resp.status_code}")
                continue

            data = _extract_job_data(resp.text)
            if not data:
                failures.append(f"{url}: __NEXT_DATA__ job payload missing")
                continue

            title = clean_text(data.get("j_title") or data.get("meta_title") or data.get("name") or "")
            if not title:
                failures.append(f"{url}: structured job title missing")
                continue

            skills = clean_text(data.get("j_required_skills", ""))
            experience = data.get("j_experience_months", 0)
            description = clean_text(data.get("meta_description", ""))

            notes_parts = ["Remote developer role. Source: turing.com."]
            if skills:
                notes_parts.append(f"Skills: {skills}.")
            if experience:
                notes_parts.append(f"Experience: approximately {experience} months.")
            if description:
                notes_parts.append(description[:150])

            tags = ["remote", "developer", "turing"]
            title_lower = title.lower()
            for skill in ["python", "react", "java", "node", "flutter", "devops", "data", "angular", "php", "ruby", "typescript", "kubernetes", "docker", "aws", "gcp"]:
                if skill in title_lower:
                    tags.append(skill)

            item = ScrapeItem(
                title=f"[Turing] {title}",
                type=classify_job_type(title, data.get("employment_type", "")),
                source="Turing",
                link=url,
                deadline="",
                eligibility="See the employer posting for hiring-country and work-authorisation restrictions.",
                tags=tags,
                location="Remote",
                location_mode="online",
                organizer="Turing",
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
    logger.info("Turing: scraped %d jobs from %d detail pages", len(items), len(job_urls))
    if capped or failures:
        detail = "; ".join(failures[:5])
        if capped:
            detail = (detail + "; " if detail else "") + "sitemap contained more than 50 job URLs"
        raise ScrapePartial(
            items,
            detail or "Turing scan was capped",
            status_code=last_status,
            pages_checked=1 + len(job_urls),
            pagination_complete=False,
            parser_version="turing-sitemap-nextdata-v2",
            selector_evidence=f"Job URLs={len(job_urls)}; parsed records={len(items)}; failures={len(failures)}",
        )
    if not items:
        raise ScrapePartial(
            [],
            "Turing returned no valid structured job postings",
            status_code=last_status,
            pages_checked=1 + len(job_urls),
            pagination_complete=False,
            parser_version="turing-sitemap-nextdata-v2",
            selector_evidence=f"Job URLs={len(job_urls)}; valid records=0",
        )
    return ScrapeResult(
        items=items,
        outcome="ok",
        http_status=last_status,
        pages_checked=1 + len(job_urls),
        pagination_complete=True,
        parser_version="turing-sitemap-nextdata-v2",
        selector_evidence=f"Parsed structured __NEXT_DATA__ from all {len(job_urls)} job detail pages",
        evidence="Turing sitemap was fully enumerated within configured limit and every page returned valid job data",
        result_count=len(items),
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    results = scrape_turing()
    print(f"Turing: {len(results)} items")
    for item in results[:10]:
        print(f"  {item.title[:60]} | {item.type} | {item.link[:60]}")
