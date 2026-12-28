"""
Himalayas scraper.
Himalayas is a remote job board with detailed company profiles.
Uses the public paginated JSON API at https://himalayas.app/jobs/api.
Deep scraping: real eligibility/notes text is extracted from each listing's
HTML description — no placeholder strings.
"""

from __future__ import annotations

import html
import logging
import re

import httpx

from scripts.scrapers.base import (
    ScrapeBlocked,
    ScrapeItem,
    ScrapePartial,
    ScrapeResult,
    clean_text,
    deduplicate_by_link,
    classify_job_type,
)

logger = logging.getLogger(__name__)

HIMALAYAS_API = "https://himalayas.app/jobs/api"
HIMALAYAS_BASE = "https://himalayas.app"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)

MAX_ITEMS = 30
MAX_PAGES = 3

_TAG_RE = re.compile(r"<[^>]+>")


def _strip_html(raw: str) -> str:
    """Convert HTML description text into a clean plain-text string."""
    if not raw:
        return ""
    text = html.unescape(raw)
    text = _TAG_RE.sub(" ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def _extract_eligibility(description: str) -> str:
    """Build a real eligibility string from the listing description text."""
    plain = _strip_html(description)
    if not plain:
        return "Eligibility not specified by the source API; verify the employer posting."

    # Prefer the "What you have" style requirements section when present.
    for marker in ("what you have", "requirements", "qualifications"):
        idx = plain.lower().find(marker)
        if idx != -1:
            snippet = plain[idx:idx + 320]
            cut = snippet.rfind(". ")
            if cut > 100:
                snippet = snippet[:cut + 1]
            return snippet

    return plain[:300]


def _build_link(job: dict) -> str:
    """Return a canonical job URL; never substitute the generic jobs index."""
    for key in ("url", "jobUrl", "applicationLink", "guid"):
        candidate = str(job.get(key) or "").strip()
        if candidate.startswith(("https://", "http://")):
            return candidate
    slug = str(job.get("slug") or job.get("jobSlug") or "").strip()
    if slug and not slug.startswith(("http://", "https://")):
        return f"{HIMALAYAS_BASE}/jobs/{slug.strip('/')}"
    return ""


def scrape_himalayas() -> list[ScrapeItem] | ScrapeResult:
    """Scrape Himalayas remote jobs via the public JSON API."""
    items: list[ScrapeItem] = []
    logger.info("Fetching Himalayas API: %s", HIMALAYAS_API)

    all_jobs: list[dict] = []
    cursor = ""

    for page_num in range(MAX_PAGES):
        url = f"{HIMALAYAS_API}?limit=50"
        if cursor:
            url += f"&cursor={cursor}"
        try:
            resp = httpx.get(url, timeout=30, follow_redirects=True, headers={
                "User-Agent": USER_AGENT,
                "Accept": "application/json",
            })
        except Exception as exc:
            raise RuntimeError(f"Himalayas request failed on page {page_num + 1}: {type(exc).__name__}") from exc

        if resp.status_code in {403, 429, 503}:
            raise ScrapeBlocked(f"Himalayas API blocked request on page {page_num + 1} (HTTP {resp.status_code})", source="Himalayas", status=resp.status_code)
        if resp.status_code != 200:
            raise RuntimeError(f"Himalayas API returned HTTP {resp.status_code} on page {page_num + 1}")

        data = resp.json()
        if not isinstance(data, dict) or not isinstance(data.get("jobs"), list):
            raise RuntimeError(f"Himalayas API schema changed on page {page_num + 1}")
        jobs = data["jobs"]
        all_jobs.extend(jobs)
        cursor = data.get("nextCursor", "")
        logger.info("  Page %d: %d jobs (total so far: %d)", page_num + 1, len(jobs), len(all_jobs))

        if not cursor or not jobs or len(all_jobs) >= MAX_ITEMS:
            break

    logger.info("Himalayas: fetched %d total jobs from API", len(all_jobs))

    seen_links = set()
    for job in all_jobs:
        if not isinstance(job, dict):
            continue

        title = clean_text(job.get("title", ""))
        if not title or len(title) < 3:
            continue

        link = _build_link(job)
        if not link:
            continue
        link_key = link.rstrip("/").lower()
        if link_key in seen_links:
            continue
        seen_links.add(link_key)

        company = clean_text(job.get("companyName", ""))
        locations = job.get("locationRestrictions", [])
        location_str = ", ".join(str(value) for value in locations[:3]) if locations else ""
        description = job.get("description", "") or ""

        eligibility = _extract_eligibility(description)

        tags = ["remote", "jobs"]
        categories = job.get("categories", []) or []
        for cat in categories[:4]:
            cat_clean = clean_text(cat).lower().replace("-", " ")
            if cat_clean and cat_clean not in tags:
                tags.append(cat_clean)

        notes_parts = []
        emp_type = clean_text(job.get("employmentType", ""))
        salary_min = job.get("minSalary")
        salary_max = job.get("maxSalary")
        currency = job.get("currency", "")
        if emp_type:
            notes_parts.append(f"Employment type: {emp_type}.")
        if salary_min and salary_max:
            notes_parts.append(f"Salary: {currency} {salary_min}-{salary_max}.")
        elif salary_min:
            notes_parts.append(f"Salary: {currency} {salary_min}.")
        if locations:
            notes_parts.append(f"Location restrictions: {location_str}.")

        item = ScrapeItem(
            title=title + (f" — {company}" if company else ""),
            type=classify_job_type(title, job.get("employmentType", "")),
            source="Himalayas",
            link=link,
            deadline="",
            eligibility=eligibility,
            tags=tags,
            location="Not specified",
            location_mode="online",
            eligibility_regions=[str(value).strip() for value in locations if str(value).strip()] if isinstance(locations, list) else [],
            organizer=company,
            notes=" ".join(notes_parts),
        )
        if not item.validate():
            items.append(item)
            if len(items) >= MAX_ITEMS:
                break

    items = deduplicate_by_link(items)
    logger.info("Himalayas: scraped %d items", len(items))
    if cursor or len(items) >= MAX_ITEMS:
        raise ScrapePartial(
            items,
            "Himalayas scan hit a page/item limit; unseen records are not confirmed absent",
            status_code=resp.status_code if "resp" in locals() else None,
            pages_checked=min(MAX_PAGES, page_num + 1),
            pagination_complete=False,
            parser_version="himalayas-jobs-api-v2",
            selector_evidence=f"API job records fetched={len(all_jobs)}; valid detail URLs={len(items)}; cursor_remaining={bool(cursor)}",
        )
    if not items:
        raise ScrapePartial(
            [],
            "Himalayas API returned no valid individual job records; empty source state is unverified",
            status_code=resp.status_code if "resp" in locals() else None,
            pages_checked=min(MAX_PAGES, page_num + 1),
            pagination_complete=False,
            parser_version="himalayas-jobs-api-v2",
            selector_evidence=f"API job records fetched={len(all_jobs)}; valid detail URLs=0",
        )
    return ScrapeResult(
        items=items,
        outcome="ok",
        http_status=resp.status_code,
        pages_checked=page_num + 1,
        pagination_complete=True,
        parser_version="himalayas-jobs-api-v2",
        selector_evidence=f"API job records fetched={len(all_jobs)}; valid canonical detail URLs={len(items)}",
        evidence="Himalayas API cursor reached an explicit terminal state",
        result_count=len(all_jobs),
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    results = scrape_himalayas()
    print(f"Himalayas: {len(results)} items")
    for item in results[:5]:
        print(f"  {item.title} | {item.type} | {item.link}")
