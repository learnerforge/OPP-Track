"""
Codabench scraper — fetches competitions via API (returns a JSON list),
then checks each for active phases (status != "Previous").
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone, timedelta

import httpx

from scripts.scrapers.base import ScrapeBlocked, ScrapeItem, ScrapePartial, parse_deadline, clean_text, deduplicate_by_link

logger = logging.getLogger(__name__)

CODABENCH_LIST = "https://www.codabench.org/api/competitions/"
CODABENCH_BASE = "https://www.codabench.org"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)
HEADERS = {"User-Agent": USER_AGENT, "Accept": "application/json"}


def _fetch_all_competitions() -> list[dict]:
    """Fetch the first API page and refuse to call a capped page complete."""
    resp = httpx.get(
        CODABENCH_LIST,
        params={"page": "1", "page_size": "100"},
        timeout=30,
        follow_redirects=True,
        headers=HEADERS,
    )
    if resp.status_code in {403, 429, 503}:
        raise ScrapeBlocked(f"Codabench API blocked request (HTTP {resp.status_code})", source="Codabench", status=resp.status_code)
    if resp.status_code != 200:
        raise RuntimeError(f"Codabench API returned HTTP {resp.status_code}")
    data = resp.json()
    if isinstance(data, list):
        competitions = data
        if len(competitions) >= 100:
            raise ScrapePartial([], "Codabench API returned a full 100-record page; pagination is not implemented")
        return competitions
    if isinstance(data, dict) and isinstance(data.get("results"), list):
        competitions = data["results"]
        next_page = data.get("next")
        count = data.get("count")
        if next_page or (isinstance(count, int) and count > len(competitions)):
            raise ScrapePartial([], "Codabench API response indicates more pages; adapter has not traversed pagination")
        return competitions
    raise ValueError("Codabench API response has no recognized competition collection")


def _get_active_phases(comp_id: int) -> list[dict]:
    """Fetch detail and return non-Previous phases with future end dates."""
    resp = httpx.get(
        f"{CODABENCH_BASE}/api/competitions/{comp_id}/",
        timeout=20,
        headers=HEADERS,
    )
    if resp.status_code in {403, 429, 503}:
        raise ScrapeBlocked(f"Codabench detail API blocked request (HTTP {resp.status_code})", source="Codabench", status=resp.status_code)
    if resp.status_code != 200:
        raise RuntimeError(f"Codabench detail API returned HTTP {resp.status_code} for competition {comp_id}")
    detail = resp.json()
    if not isinstance(detail, dict) or not isinstance(detail.get("phases"), list):
        raise ValueError(f"Codabench detail schema changed for competition {comp_id}")
    phases = detail["phases"]
    now = datetime.now(timezone.utc)
    active = []
    for ph in phases:
        status = ph.get("status", "")
        if status == "Previous":
            continue
        end_str = ph.get("end", "")
        if not end_str:
            active.append(ph)
            continue
        try:
            end_dt = datetime.fromisoformat(end_str.replace("Z", "+00:00"))
            if end_dt > now:
                active.append(ph)
        except (ValueError, TypeError):
            active.append(ph)
    return active


def scrape_codabench() -> list[ScrapeItem]:
    """Scrape Codabench competitions — only active/upcoming ones."""
    items: list[ScrapeItem] = []
    logger.info("Fetching Codabench competitions")

    all_comps = _fetch_all_competitions()
    if not all_comps:
        raise ScrapePartial([], "Codabench API returned zero competitions without complete empty-result evidence")

    # Sort by most recently created first
    sorted_comps = sorted(
        all_comps,
        key=lambda c: c.get("created_when", ""),
        reverse=True,
    )

    # Only check the 15 most recent for speed
    logger.info("Codabench: %d total competitions, checking 15 most recent", len(sorted_comps))

    for comp in sorted_comps[:15]:
        comp_id = comp.get("id")
        title = (comp.get("title") or "").strip()
        if not comp_id or not title:
            continue

        phases = _get_active_phases(comp_id)
        if not phases:
            continue

        comp_url = f"{CODABENCH_BASE}/competitions/{comp_id}"

        # Take the latest phase end date as deadline
        deadline = ""
        for ph in sorted(phases, key=lambda p: p.get("end") or "", reverse=True):
            end_str = ph.get("end", "")
            if end_str:
                deadline = parse_deadline(end_str)
                if deadline:
                    break

        description = comp.get("description", "")
        tags = ["machine learning", "benchmarking"]
        if description:
            desc_lower = description.lower()
            if any(kw in desc_lower for kw in ("nlp", "language", "text")):
                tags.append("nlp")
            if any(kw in desc_lower for kw in ("vision", "image", "video")):
                tags.append("computer vision")
            if any(kw in desc_lower for kw in ("reinforcement", "rl", "game")):
                tags.append("reinforcement learning")

        participants = str(comp.get("participants_count") or "")

        item = ScrapeItem(
            title=title,
            type="Competition",
            source="Codabench",
            link=comp_url,
            deadline=deadline,
            eligibility="Global participants",
            tags=tags,
            location="Online",
            participants=participants,
            notes=f"Source: Codabench. Phases: {len(phases)} active.",
        )
        if not item.validate():
            items.append(item)
            logger.info("  Found: %s | %s", title[:60], deadline)

    items = deduplicate_by_link(items)
    logger.info("Codabench: scraped %d active competitions", len(items))
    if len(sorted_comps) > 15:
        raise ScrapePartial(items, f"Codabench detail inspection capped at 15 of {len(sorted_comps)} competitions")
    return items


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    results = scrape_codabench()
    print(f"Codabench: {len(results)} items")
    for item in results[:15]:
        print(f"  {item.title[:60]} | {item.deadline} | {item.link}")
