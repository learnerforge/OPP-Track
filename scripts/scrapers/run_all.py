"""
run_all.py — Candidate-only scraper orchestrator; never writes approved canonical data.

Pipeline:
    1. Scrape (existing 5 scrapers + multi-source if --multi)
    2. Deduplicate
    3. Quality score all items
    4. Classify locations
    5. Enrich low-score items (if --detailed or --enrich)
    6. Validate
    7. Save

Usage:
    python scripts/scrapers/run_all.py                  # Full pipeline
    python scripts/scrapers/run_all.py --detailed       # Enrich low-quality items after scraping
    python scripts/scrapers/run_all.py --quick          # Scrape listing pages only, no enrichment
    python scripts/scrapers/run_all.py --enrich         # Enrich existing data only (no scraping)
    python scripts/scrapers/run_all.py --quality        # Run quality scoring on existing data
    python scripts/scrapers/run_all.py --multi          # Include multi-source scrapers from sources.json
    python scripts/scrapers/run_all.py --source devfolio  # Run only a specific source
    python scripts/scrapers/run_all.py --validate       # Validate the candidate JSON only

Default output is data/candidates/scraped_opportunities.json. Each scrape is
merged against the last approved catalogue and writes a separate source-health
candidate. The approved data files are read-only here; use promote_candidate.py
only after both the Node validation and Python sanity/regression gates pass.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from scripts.published_snapshot import resolve_published_snapshot
from scripts.scrapers.base import (
    ScrapeItem,
    ScrapeBlocked,
    ScrapePartial,
    ScrapeEmptyVerified,
    ScrapeResult,
    deduplicate,
    deduplicate_by_link,
    filter_stale,
    normalize_link,
    quality_score,
    classify_location,
    infer_location_mode,
    next_missing_run_count,
    classify_scrape_result,
    preserve_last_known_fields,
)
from scripts.scrapers.validation import DatasetValidationError, validate_or_raise
OUTPUT_FILE = PROJECT_ROOT / "data" / "scraped_opportunities.json"
CANDIDATE_FILE = PROJECT_ROOT / "data" / "candidates" / "scraped_opportunities.json"
SOURCES_FILE = PROJECT_ROOT / "scripts" / "scrapers" / "sources.json"
# Per-source health/status report written every run (and committed by the CI
# workflows, which already `git add` it). Previously nothing generated this
# file — the tracked copy was a stale artefact of a manual local script.
HEALTH_FILE = PROJECT_ROOT / "data" / "scraper_health.json"
CANDIDATE_HEALTH_FILE = PROJECT_ROOT / "data" / "candidates" / "scraper_health.json"
ENRICH_THRESHOLD = 50
# Back-off before retrying a blocked source, multiplied by the attempt number.
BLOCK_RETRY_DELAY_S = 5.0

def check_scraper_dependencies() -> None:
    # ── Interpreter guard ──────────────────────────────────────────────────
    # requirements.txt targets Python 3.13. On Windows, a *different* interpreter
    # can have a msgspec build that Application Control (Smart App Control / WDAC)
    # blocks: "ImportError: DLL load failed while importing _core: An Application
    # Control policy has blocked this file." That surfaces from scrapling's browser
    # engine and reads like a code bug. Check the same canary up front so the fix
    # is obvious. Uses the stdlib only — do this before importing the scrapers.
    try:
        import msgspec  # noqa: F401  (canary for scrapling's compiled dependency)
    except ModuleNotFoundError:
        sys.stderr.write(
            "[run_all] Scraper dependencies are missing for this interpreter:\n"
            f"          {sys.executable}\n"
            "          Install them with: python -m pip install -r requirements.txt\n"
        )
        sys.exit(2)
    except ImportError as exc:
        if "Application Control" in str(exc) or "blocked" in str(exc):
            sys.stderr.write(
                "[run_all] This interpreter's msgspec build is blocked by Windows\n"
                "          Application Control, so scrapling's browser engine cannot\n"
                "          load:\n"
                f"            {sys.executable}\n"
                "          Run the pipeline with the project's Python 3.13 instead:\n"
                "            py -3.13 scripts/scrapers/run_all.py ...\n"
            )
            sys.exit(2)
        raise
    
def load_scrapers() -> dict[str, tuple[str, object]]:
    from scripts.scrapers.devfolio import scrape_devfolio
    from scripts.scrapers.devpost import scrape_devpost
    from scripts.scrapers.unstop import scrape_unstop
    from scripts.scrapers.hackerearth import scrape_hackerearth
    from scripts.scrapers.internshala import scrape_internshala
    from scripts.scrapers.codeforces import scrape_codeforces
    from scripts.scrapers.mlh import scrape_mlh
    from scripts.scrapers.dorahacks import scrape_dorahacks
    from scripts.scrapers.ethglobal import scrape_ethglobal
    from scripts.scrapers.kaggle import scrape_kaggle
    from scripts.scrapers.analytics_vidhya import scrape_analytics_vidhya
    from scripts.scrapers.machinehack import scrape_machinehack
    from scripts.scrapers.hackerrank import scrape_hackerrank
    from scripts.scrapers.coursera import scrape_coursera
    from scripts.scrapers.nptel import scrape_nptel
    from scripts.scrapers.swayam import scrape_swayam
    from scripts.scrapers.hack2skill import scrape_hack2skill
    from scripts.scrapers.techgig import scrape_techgig
    from scripts.scrapers.hackindia import scrape_hackindia
    from scripts.scrapers.angelhack import scrape_angelhack
    # SIH paused after the 2026 deadline; awaiting a verified 2027 source (issue #25).
    from scripts.scrapers.tcs_codevita import scrape_tcs_codevita
    from scripts.scrapers.buddy4study import scrape_buddy4study
    from scripts.scrapers.hackwithinfy import scrape_hackwithinfy
    # Phase 2A - Competitive Programming
    from scripts.scrapers.atcoder import scrape_atcoder
    from scripts.scrapers.codechef import scrape_codechef
    from scripts.scrapers.topcoder import scrape_topcoder
    from scripts.scrapers.leetcode_contest import scrape_leetcode_contest
    from scripts.scrapers.meta_hacker_cup import scrape_meta_hacker_cup
    from scripts.scrapers.advent_of_code import scrape_advent_of_code
    # Phase 2B - AI/ML Competitions
    from scripts.scrapers.aicrowd import scrape_aicrowd
    from scripts.scrapers.codabench import scrape_codabench
    from scripts.scrapers.zindi import scrape_zindi
    from scripts.scrapers.drivendata import scrape_drivendata
    from scripts.scrapers.signate import scrape_signate
    # Phase 2C - Bug Bounty
    from scripts.scrapers.hackerone import scrape_hackerone
    from scripts.scrapers.bugcrowd import scrape_bugcrowd
    from scripts.scrapers.immunefi import scrape_immunefi
    # Phase 2D - Hackathon Platforms
    from scripts.scrapers.lablab_ai import scrape_lablab_ai
    from scripts.scrapers.hackclub import scrape_hackclub
    from scripts.scrapers.hackathon_dotcom import scrape_hackathon_dotcom
    from scripts.scrapers.qureka import scrape_qureka
    from scripts.scrapers.codegladiators import scrape_codegladiators
    # Phase 2E - Certifications
    from scripts.scrapers.edx import scrape_edx
    from scripts.scrapers.udacity import scrape_udacity
    from scripts.scrapers.aws_training import scrape_aws_training
    from scripts.scrapers.ibm_skills import scrape_ibm_skills
    from scripts.scrapers.google_cloud_skills import scrape_google_cloud_skills
    # Phase 4 - Niche Sources
    from scripts.scrapers.outreachy import scrape_outreachy
    from scripts.scrapers.mlh_fellowship import scrape_mlh_fellowship
    from scripts.scrapers.gsoc import scrape_gsoc
    from scripts.scrapers.prepbytes import scrape_prepbytes
    from scripts.scrapers.interviewbit import scrape_interviewbit
    from scripts.scrapers.codingninjas import scrape_codingninjas
    # Remotive is intentionally disabled pending redistribution permission (issue #22).
    from scripts.scrapers.himalayas import scrape_himalayas
    from scripts.scrapers.turing import scrape_turing
    # Tier 1 - Corporate Careers
    from scripts.scrapers.leetcode_problems import scrape_leetcode_problems
    from scripts.scrapers.google_careers import scrape_google_careers
    from scripts.scrapers.amazon_jobs import scrape_amazon_jobs
    from scripts.scrapers.microsoft_careers import scrape_microsoft_careers
    from scripts.scrapers.apple_jobs import scrape_apple_jobs
    from scripts.scrapers.meta_careers import scrape_meta_careers
    from scripts.scrapers.goldman_sachs import scrape_goldman_sachs
    from scripts.scrapers.jpmorgan import scrape_jpmorgan
    from scripts.scrapers.flipkart import scrape_flipkart
    from scripts.scrapers.aiesec import scrape_aiesec
    # Tier 2 - Government/Institutional
    from scripts.scrapers.usajobs import scrape_usajobs
    from scripts.scrapers.challenge_gov import scrape_challenge_gov
    from scripts.scrapers.nsf_reu import scrape_nsf_reu
    from scripts.scrapers.cern_internships import scrape_cern_internships
    from scripts.scrapers.daad_rise import scrape_daad_rise
    # Tier 3 - Job Aggregators & Scholarships
    from scripts.scrapers.linkedin_jobs import scrape_linkedin_jobs
    from scripts.scrapers.indeed import scrape_indeed
    from scripts.scrapers.wellfound import scrape_wellfound
    from scripts.scrapers.yc_jobs import scrape_yc_jobs
    from scripts.scrapers.forage import scrape_forage
    from scripts.scrapers.virtual_internships import scrape_virtual_internships
    from scripts.scrapers.fastweb import scrape_fastweb
    from scripts.scrapers.scholarshipowl import scrape_scholarshipowl
    from scripts.scrapers.reskilll import scrape_reskilll
    from scripts.scrapers.heapheaphurray import scrape_heapheaphurray
    return {
        # Console.dev intentionally omitted: it publishes developer tools, not opportunity records.
        "devfolio": ("Devfolio", scrape_devfolio),
        "devpost": ("Devpost", scrape_devpost),
        "unstop": ("Unstop", scrape_unstop),
        "hackerearth": ("HackerEarth", scrape_hackerearth),
        "internshala": ("Internshala", scrape_internshala),
        "codeforces": ("Codeforces", scrape_codeforces),
        "mlh": ("MLH", scrape_mlh),
        "dorahacks": ("DoraHacks", scrape_dorahacks),
        "ethglobal": ("ETHGlobal", scrape_ethglobal),
        "kaggle": ("Kaggle", scrape_kaggle),
        "analytics_vidhya": ("Analytics Vidhya", scrape_analytics_vidhya),
        "machinehack": ("MachineHack", scrape_machinehack),
        "hackerrank": ("HackerRank", scrape_hackerrank),
        "coursera": ("Coursera", scrape_coursera),
        "nptel": ("NPTEL", scrape_nptel),
        "swayam": ("SWAYAM", scrape_swayam),
        "hack2skill": ("Hack2Skill", scrape_hack2skill),
        "techgig": ("TechGig", scrape_techgig),
        "hackindia": ("HackIndia", scrape_hackindia),
        "angelhack": ("AngelHack", scrape_angelhack),
        "tcs_codevita": ("TCS CodeVita", scrape_tcs_codevita),
        "buddy4study": ("Buddy4Study", scrape_buddy4study),
        "hackwithinfy": ("HackWithInfy", scrape_hackwithinfy),
        # Phase 2A - Competitive Programming
        "atcoder": ("AtCoder", scrape_atcoder),
        "codechef": ("CodeChef", scrape_codechef),
        "topcoder": ("Topcoder", scrape_topcoder),
        "leetcode_contest": ("LeetCode Contests", scrape_leetcode_contest),
        "meta_hacker_cup": ("Meta Hacker Cup", scrape_meta_hacker_cup),
        "advent_of_code": ("Advent of Code", scrape_advent_of_code),
        # Phase 2B - AI/ML Competitions
        "aicrowd": ("AIcrowd", scrape_aicrowd),
        "codabench": ("CodaBench", scrape_codabench),
        "zindi": ("Zindi", scrape_zindi),
        "drivendata": ("DrivenData", scrape_drivendata),
        "signate": ("SIGNATE", scrape_signate),
        # Phase 2C - Bug Bounty
        "hackerone": ("HackerOne", scrape_hackerone),
        "bugcrowd": ("Bugcrowd", scrape_bugcrowd),
        "immunefi": ("Immunefi", scrape_immunefi),
        # Phase 2D - Hackathon Platforms
        "lablab_ai": ("lablab.ai", scrape_lablab_ai),
        "hackclub": ("Hack Club", scrape_hackclub),
        "hackathon_dotcom": ("Hackathon.com", scrape_hackathon_dotcom),
        "qureka": ("Qureka", scrape_qureka),
        "codegladiators": ("CodeGladiators", scrape_codegladiators),
        # Phase 2E - Certifications
        "edx": ("edX", scrape_edx),
        "udacity": ("Udacity", scrape_udacity),
        "aws_training": ("AWS Training", scrape_aws_training),
        "ibm_skills": ("IBM Skills", scrape_ibm_skills),
        "google_cloud_skills": ("Google Cloud Skills", scrape_google_cloud_skills),
        # Phase 4 - Niche Sources
        "outreachy": ("Outreachy", scrape_outreachy),
        "mlh_fellowship": ("MLH Fellowship", scrape_mlh_fellowship),
        "gsoc": ("Google Summer of Code", scrape_gsoc),
        "prepbytes": ("PrepBytes", scrape_prepbytes),
        "interviewbit": ("InterviewBit", scrape_interviewbit),
        "codingninjas": ("CodingNinjas", scrape_codingninjas),
        # Remotive disabled pending written permission for third-party redistribution; see issue #22.
        # SimplifyJobs paused: public GitHub repository has no explicit redistribution license; see issue #22.
        "himalayas": ("Himalayas", scrape_himalayas),
        "turing": ("Turing", scrape_turing),
        # Tier 1 - Corporate Careers
        "leetcode_problems": ("LeetCode Problems", scrape_leetcode_problems),
        "google_careers": ("Google Careers", scrape_google_careers),
        "amazon_jobs": ("Amazon Jobs", scrape_amazon_jobs),
        "microsoft_careers": ("Microsoft Careers", scrape_microsoft_careers),
        "apple_jobs": ("Apple Jobs", scrape_apple_jobs),
        "meta_careers": ("Meta Careers", scrape_meta_careers),
        "goldman_sachs": ("Goldman Sachs", scrape_goldman_sachs),
        "jpmorgan": ("JPMorgan", scrape_jpmorgan),
        "flipkart": ("Flipkart", scrape_flipkart),
        "aiesec": ("AIESEC", scrape_aiesec),
        # Tier 2 - Government/Institutional
        # NASA, Mitacs and Handshake paused: current adapters emitted program/FAQ/navigation pages, not actionable listings; see issue #23.
        "usajobs": ("USAJobs", scrape_usajobs),
        "challenge_gov": ("Challenge.gov", scrape_challenge_gov),
        "nsf_reu": ("NSF REU", scrape_nsf_reu),
        "cern_internships": ("CERN Internships", scrape_cern_internships),
        "daad_rise": ("DAAD RISE", scrape_daad_rise),
        # Tier 3 - Job Aggregators & Scholarships
        "linkedin_jobs": ("LinkedIn Jobs", scrape_linkedin_jobs),
        "indeed": ("Indeed", scrape_indeed),
        "wellfound": ("Wellfound", scrape_wellfound),
        "yc_jobs": ("YC Jobs", scrape_yc_jobs),
        "forage": ("Forage", scrape_forage),
        "virtual_internships": ("Virtual Internships", scrape_virtual_internships),
        "fastweb": ("Fastweb", scrape_fastweb),
        "scholarshipowl": ("ScholarshipOwl", scrape_scholarshipowl),
        "reskilll": ("Reskilll", scrape_reskilll),
        "heapheaphurray": ("Heap Heap Hurray", scrape_heapheaphurray),
    }



def _load_multi_sources() -> dict[str, dict]:
    """Load sources.json and return {id: source_config} for enabled sources."""
    if not SOURCES_FILE.exists():
        return {}
    with open(SOURCES_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    return {
        s["id"]: s
        for s in data.get("sources", [])
        if s.get("enabled", True)
    }


def run_scraper(name: str, func, *, retries: int = 1) -> tuple[list[ScrapeItem], dict]:
    """Run a scraper and classify its outcome conservatively."""
    for attempt in range(1, retries + 2):
        logging.info(f"--- Running {name} scraper" + (f" (attempt {attempt})" if attempt > 1 else "") + " ---")
        t0 = time.time()
        try:
            raw_result = func()
            elapsed = time.time() - t0
            if isinstance(raw_result, ScrapeResult):
                results = raw_result.items
                status = raw_result.outcome
                if status == "ok" and not raw_result.pagination_complete:
                    status = "partial"
                logging.info(f"    {name} finished in {elapsed:.1f}s — {len(results)} items [{status}]")
                return results, {
                    "status": status,
                    "outcome": status,
                    "items": len(results),
                    "elapsed_s": round(elapsed, 1),
                    "http_status": raw_result.http_status,
                    "pages_checked": raw_result.pages_checked,
                    "pagination_complete": raw_result.pagination_complete,
                    "parser_version": raw_result.parser_version,
                    "selector_evidence": raw_result.selector_evidence,
                    "evidence": raw_result.evidence,
                    "detail": raw_result.detail,
                    "result_count": raw_result.result_count,
                }
            results = raw_result
            status = classify_scrape_result(results)
            logging.info(f"    {name} finished in {elapsed:.1f}s — {len(results)} items [{status}]")
            return results, {
                "status": status,
                "outcome": status,
                "items": len(results),
                "elapsed_s": round(elapsed, 1),
                "http_status": None,
                "pages_checked": 0,
                "pagination_complete": False,
                "parser_version": "legacy-uninstrumented",
                "selector_evidence": "Legacy list-returning adapter supplied no transport or selector evidence",
            }
        except ScrapeEmptyVerified as e:
            elapsed = time.time() - t0
            logging.info(f"    {name} verified empty after {elapsed:.1f}s: {e.evidence}")
            return [], {
                "status": "success_empty_verified",
                "items": 0,
                "elapsed_s": round(elapsed, 1),
                "evidence": e.evidence[:200],
                "pages_checked": e.pages_checked,
                "status_code": e.status_code,
                "parser_version": e.parser_version,
                "pagination_complete": e.pagination_complete,
                "result_count": e.result_count,
                "selector_evidence": e.selector_evidence,
                "http_status": e.status_code,
                "outcome": "success_empty_verified",
            }
        except ScrapePartial as e:
            elapsed = time.time() - t0
            logging.warning(f"    {name} PARTIAL after {elapsed:.1f}s ({e}) — preserving unseen prior records")
            return e.items, {
                "status": "partial",
                "outcome": "partial",
                "items": len(e.items),
                "elapsed_s": round(elapsed, 1),
                "detail": str(e)[:200],
                "http_status": e.status_code,
                "pages_checked": e.pages_checked,
                "pagination_complete": e.pagination_complete,
                "parser_version": e.parser_version,
                "selector_evidence": e.selector_evidence,
            }
        except ScrapeBlocked as e:
            elapsed = time.time() - t0
            if attempt <= retries:
                delay = BLOCK_RETRY_DELAY_S * attempt
                logging.warning(
                    f"    {name} BLOCKED after {elapsed:.1f}s ({e}) — "
                    f"retrying in {delay}s (attempt {attempt + 1}/{retries + 1})"
                )
                time.sleep(delay)
                continue
            logging.error(
                f"    {name} BLOCKED after {elapsed:.1f}s ({e}) — giving up after {attempt} attempt(s); "
                "source skipped, not counted as a data regression"
            )
            return [], {
                "status": "blocked",
                "outcome": "blocked",
                "items": 0,
                "elapsed_s": round(elapsed, 1),
                "detail": str(e) or "blocked",
                "http_status": e.status,
                "pages_checked": 0,
                "pagination_complete": False,
                "parser_version": "unavailable",
                "selector_evidence": "Transport access was blocked before extraction",
            }
        except Exception as e:
            elapsed = time.time() - t0
            logging.error(f"Scraper {name} failed after {elapsed:.1f}s: {e}")
            return [], {
                "status": "error",
                "outcome": "error",
                "items": 0,
                "elapsed_s": round(elapsed, 1),
                "detail": str(e)[:200],
                "http_status": None,
                "pages_checked": 0,
                "pagination_complete": False,
                "parser_version": "unavailable",
                "selector_evidence": "Transport/parser failure; no verified result set",
            }
    return [], {"status": "error", "items": 0, "elapsed_s": 0.0, "detail": "unreachable"}

def probe_source(url: str, *, timeout: float = 10.0) -> int:
    """Cheap reachability probe: return the HTTP status of ``url``.

    Used to tell a *permanent* block from a transient one before spending a full
    scrape on a source. A 4xx that is not 429 means "forbidden/not found" — the
    caller should report it and skip, not retry forever. Returns 0 when the
    request itself failed (DNS, timeout, TLS).
    """
    try:
        import httpx
    except ImportError:
        return 0
    try:
        resp = httpx.get(
            url,
            timeout=timeout,
            follow_redirects=True,
            headers={"User-Agent": "Mozilla/5.0 (compatible; OPP-Track/1.0)"},
        )
        return resp.status_code
    except Exception as e:
        logging.warning(f"probe_source({url}) failed: {e}")
        return 0


def run_multi_source_scraper(source_id: str, source_config: dict) -> tuple[list[ScrapeItem], dict]:
    """Run a registry adapter through the same evidence-aware outcome path."""
    try:
        from scripts.scrapers.multi_source import scrape_source
    except ImportError as exc:
        logging.error("Multi-source adapter import failed for %s: %s", source_id, exc)
        return [], {
            "status": "error",
            "outcome": "error",
            "items": 0,
            "elapsed_s": 0.0,
            "detail": "multi-source adapter import failed",
            "http_status": None,
            "pages_checked": 0,
            "pagination_complete": False,
            "parser_version": "unavailable",
            "selector_evidence": "Adapter could not be imported",
        }

    logging.info("--- Running multi-source: %s ---", source_config.get("name", source_id))
    return run_scraper(
        source_id,
        lambda: scrape_source(source_config),
        retries=1,
    )

def score_items(items: list[ScrapeItem]) -> list[ScrapeItem]:
    """Fill in location + location_mode and return the same list."""
    for item in items:
        raw_location = (item.location or "").strip()
        context = f"{item.title} {item.eligibility} {item.notes} {raw_location}"
        if not raw_location:
            item.location = classify_location(context)
        if not (item.location_mode or "").strip():
            item.location_mode = infer_location_mode(f"{item.title} {item.location} {item.notes}")
    return items


def _item_from_previous(previous: dict) -> ScrapeItem | None:
    """Rebuild a ScrapeItem from a previous canonical record, or None."""
    try:
        kwargs = {
            k: v
            for k, v in previous.items()
            if k in ScrapeItem.__dataclass_fields__ and k != "fingerprint"
        }
        return ScrapeItem(**kwargs)
    except (TypeError, ValueError):
        return None


def load_retired_source_names(data_dir: Path) -> set[str]:
    """Load source labels that policy explicitly excludes from catalogue data."""
    path = Path(data_dir) / "retired_sources.json"
    if not path.is_file():
        return set()
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise RuntimeError(f"retired source policy is unreadable: {exc}") from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("sources"), list):
        raise RuntimeError("retired source policy must contain a sources array")
    retired = set()
    for entry in payload["sources"]:
        if not isinstance(entry, dict) or entry.get("remove_from_catalogue") is not True:
            continue
        source = str(entry.get("source") or "").strip()
        if source:
            retired.add(source.casefold())
    return retired


def merge_with_previous(
    items: list[ScrapeItem],
    previous_path: Path,
    now_iso: str,
    unavailable_sources: set[str] | None = None,
) -> list[ScrapeItem]:
    """Merge this run into the previous catalog so history is not erased.

    The scraper rebuilds the catalog from scratch, which previously reset
    ``date_added`` on every run and deleted any item a flaky source did not
    return that day. This keeps:

    * ``date_added`` / ``first_seen`` from the first time an item was seen;
    * ``last_seen`` / ``last_verified`` for items present this run;
    * ``missing_runs`` for items that vanished (they are only dropped after
      ``filter_stale`` sees three consecutive misses).
    """
    unavailable_sources = {name.strip().casefold() for name in (unavailable_sources or set())}
    retired_sources = load_retired_source_names(previous_path.parent)
    items = [item for item in items if item.source.strip().casefold() not in retired_sources]
    previous_map: dict[str, ScrapeItem] = {}
    previous_by_link: dict[str, ScrapeItem] = {}
    if previous_path.is_file():
        try:
            with open(previous_path, "r", encoding="utf-8") as f:
                for record in json.load(f):
                    old = _item_from_previous(record)
                    if old is None or old.source.strip().casefold() in retired_sources:
                        continue
                    previous_map[old.fingerprint] = old
                    link_key = normalize_link(old.link)
                    if link_key:
                        previous_by_link[link_key] = old
        except (OSError, ValueError) as exc:
            logging.warning(f"Could not read previous data for merge: {exc}")

    merged: list[ScrapeItem] = []
    seen_fingerprints: set[str] = set()
    seen_links: set[str] = set()

    for item in items:
        old = previous_map.get(item.fingerprint) or previous_by_link.get(
            normalize_link(item.link)
        )
        if old is not None:
            preserve_last_known_fields(item, old)
            item.date_added = old.date_added or item.date_added
            item.first_seen = old.first_seen or old.date_added or now_iso
            if not item.location_mode:
                item.location_mode = old.location_mode
        else:
            item.date_added = item.date_added or now_iso[:10]
            item.first_seen = item.first_seen or now_iso
        item.last_seen = now_iso
        item.last_verified = now_iso
        item.missing_runs = 0
        merged.append(item)
        seen_fingerprints.add(item.fingerprint)
        seen_links.add(normalize_link(item.link))

    for fingerprint, old in previous_map.items():
        link_key = normalize_link(old.link)
        if fingerprint in seen_fingerprints or (link_key and link_key in seen_links):
            continue
        # A source-level transport/parser failure is not evidence that its
        # previously published records disappeared. Preserve those records
        # without incrementing missing_runs; a successful future scrape resets
        # missing_runs to zero through the normal seen-item path.
        old.missing_runs = next_missing_run_count(
            old.source, old.missing_runs, unavailable_sources
        )
        # Keep the previous last_seen/last_verified: we did not actually see it.
        merged.append(old)
        seen_fingerprints.add(fingerprint)
        if link_key:
            seen_links.add(link_key)

    logging.info(
        f"Merge: {len(merged) - len(items)} carried over, "
        f"{sum(1 for i in merged if i.missing_runs)} missing this run"
    )
    return merged



def enrich_low_quality(
    items: list[ScrapeItem],
    threshold: int = ENRICH_THRESHOLD,
    target_path: Path | None = None,
) -> list[ScrapeItem]:
    """Enrich a staged copy and return it without mutating the target dataset."""
    output_path = (target_path or OUTPUT_FILE).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    import tempfile

    fd, temporary_name = tempfile.mkstemp(
        dir=str(output_path.parent),
        prefix=f".{output_path.name}.enrich.",
        suffix=".json",
    )
    temporary_path = Path(temporary_name)
    try:
        with open(fd, "w", encoding="utf-8", closefd=True) as handle:
            json.dump([item.to_dict() for item in items], handle, indent=2, ensure_ascii=False)

        low_score_items = [item for item in items if quality_score(item) < threshold]
        logging.info(f"Enriching {len(low_score_items)} items below quality score {threshold}...")

        from scripts.scrapers.enrich import enrich_items
        enrich_items(dry_run=False, threshold=threshold, data_path=temporary_path)

        with temporary_path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
        return [
            ScrapeItem(**{k: v for k, v in d.items() if k != "fingerprint"})
            for d in data
        ]
    finally:
        temporary_path.unlink(missing_ok=True)


def atomic_write_json(path: Path, payload: object) -> None:
    """Durably replace one JSON file without exposing a partially written file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(
        dir=str(path.parent),
        prefix=f".{path.name}.",
        suffix=".tmp",
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(payload, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_name, path)
    except BaseException:
        try:
            os.unlink(temporary_name)
        except OSError:
            pass
        raise


def validate_items(items: list[ScrapeItem]) -> tuple[list[ScrapeItem], list[dict]]:
    """Validate all items. Returns (valid_items, errors)."""
    valid = []
    errors = []
    for item in items:
        errs = item.validate()
        if errs:
            errors.append({"title": item.title, "source": item.source, "errors": errs})
        else:
            valid.append(item)
    return valid, errors


def print_quality_summary(items: list[ScrapeItem], threshold: int = ENRICH_THRESHOLD) -> None:
    """Print a summary of quality scores across all items."""
    if not items:
        return
    scores = [quality_score(item) for item in items]
    avg = sum(scores) / len(scores)
    below = [item for item in items if quality_score(item) < threshold]

    logging.info("\n─── Quality Summary ───")
    logging.info(f"  Total items:   {len(items)}")
    logging.info(f"  Avg score:     {avg:.1f}/100")
    logging.info(f"  Below {threshold}:    {len(below)}")

    if below:
        logging.info(f"\n  Lowest-scoring items:")
        for item in sorted(below, key=quality_score)[:10]:
            sc = quality_score(item)
            logging.info(f"    [{sc:3d}] {item.title} ({item.source})")


def main():
    parser = argparse.ArgumentParser(description="OPP-Track Scraper Orchestrator")

    # Scraper selection
    parser.add_argument("--devfolio", action="store_true", help="Run only Devfolio scraper")
    parser.add_argument("--devpost", action="store_true", help="Run only Devpost scraper")
    parser.add_argument("--unstop", action="store_true", help="Run only Unstop scraper")
    parser.add_argument("--hackerearth", action="store_true", help="Run only HackerEarth scraper")
    parser.add_argument("--internshala", action="store_true", help="Run only Internshala scraper")
    parser.add_argument("--multi", action="store_true", help="Include additional sources from sources.json")
    parser.add_argument("--source", type=str, default=None, help="Run only a specific source ID (from scrapers or sources.json)")

    # Pipeline control
    parser.add_argument("--detailed", action="store_true", help="After scraping, enrich items with low quality scores")
    parser.add_argument("--quick", action="store_true", help="Skip enrichment, just scrape listing pages")
    parser.add_argument("--enrich", action="store_true", help="Only run enrichment on existing scraped data (no scraping)")
    parser.add_argument("--quality", action="store_true", help="Run quality scoring on all items")
    parser.add_argument("--validate", action="store_true", help="Validate existing JSON only")

    # General
    parser.add_argument("--output", type=str, default=str(CANDIDATE_FILE), help="Candidate JSON path (never writes the approved catalogue)")
    parser.add_argument("--health-output", type=str, default=None, help="Candidate source-health JSON path")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose logging")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )

    output_path = Path(args.output).resolve()
    health_output_path = (
        Path(args.health_output).resolve()
        if args.health_output
        else (CANDIDATE_HEALTH_FILE if output_path == CANDIDATE_FILE.resolve()
              else output_path.with_name("scraper_health.json"))
    )
    pipeline_start = time.time()

    # ── Refuse to clobber the canonical dataset with a partial run ──
    # A single-source (or single-flag) run produces a subset of the catalog;
    # writing it to the canonical path silently destroys every other source's
    # items. Require an explicit --output for any partial run.
    partial_run = bool(
        args.source or args.devfolio or args.devpost or args.unstop
        or args.hackerearth or args.internshala
    )
    if partial_run and output_path.resolve() == OUTPUT_FILE.resolve():
        logging.error(
            "Refusing to write a partial run to the canonical dataset:\n"
            f"  output path: {output_path}\n"
            "A single-source run would replace all other sources' items.\n"
            "Pass an explicit --output, e.g.:\n"
            f"  python scripts/scrapers/run_all.py --source {args.source or '<flag>'} "
            "--output data/_scratch.json"
        )
        sys.exit(2)

    # ── Validate-only mode ─────────────────────────────────────────
    if args.validate:
        if not output_path.exists():
            logging.error(f"File not found: {output_path}")
            sys.exit(1)
        with open(output_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        items = [ScrapeItem(**{k: v for k, v in d.items() if k != "fingerprint"}) for d in data]
        valid, errors = validate_items(items)
        logging.info(f"Validated {len(valid)} items, {len(errors)} errors")
        for err in errors:
            logging.warning(f"  {err['title']} ({err['source']}): {', '.join(err['errors'])}")
        sys.exit(1 if errors else 0)

    # The approved catalogue and health report are read-only inputs. Promotion
    # is a separate, gated operation; the scraper must never write either file.
    if output_path == OUTPUT_FILE.resolve() or health_output_path == HEALTH_FILE.resolve():
        logging.error(
            "Direct writes to the approved catalogue/source-health files are forbidden. "
            "Write a candidate under data/candidates/ and promote it only after both gates pass."
        )
        sys.exit(2)

    # ── Enrich-only mode ───────────────────────────────────────────
    if args.enrich:
        if not output_path.exists():
            logging.error(f"File not found: {output_path}")
            sys.exit(1)
        with open(output_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        items = [ScrapeItem(**{k: v for k, v in d.items() if k != "fingerprint"}) for d in data]
        items = enrich_low_quality(items, target_path=output_path)
        valid_items = validate_or_raise(items, validate_items, output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = output_path.with_name(f".{output_path.name}.tmp")
        try:
            with temporary_path.open("w", encoding="utf-8", newline="\n") as f:
                json.dump([item.to_dict() for item in valid_items], f, indent=2, ensure_ascii=False)
                f.write("\n")
                f.flush()
                import os
                os.fsync(f.fileno())
            os.replace(temporary_path, output_path)
        finally:
            temporary_path.unlink(missing_ok=True)
        print_quality_summary(valid_items)
        logging.info(f"\nSaved {len(valid_items)} enriched items to {output_path}")
        sys.exit(0)

    # ── Quality-only mode ──────────────────────────────────────────
    if args.quality:
        if not output_path.exists():
            logging.error(f"File not found: {output_path}")
            sys.exit(1)
        with open(output_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        items = [ScrapeItem(**{k: v for k, v in d.items() if k != "fingerprint"}) for d in data]
        items = score_items(items)
        print_quality_summary(items)
        # Write back with scores using the same atomic candidate writer.
        atomic_write_json(output_path, [item.to_dict() for item in items])
        logging.info(f"\nUpdated quality scores for {len(items)} items")
        sys.exit(0)

    # Resolve the last published immutable snapshot, never the mutable
    # canonical candidate left by a failed or interrupted earlier pipeline.
    try:
        previous_path = resolve_published_snapshot(PROJECT_ROOT)
    except Exception as exc:
        logging.error("Cannot start candidate run without a verified published baseline: %s", exc)
        sys.exit(2)

    check_scraper_dependencies()
    scrapers = load_scrapers()

    # ── Determine which scrapers to run ────────────────────────────
    source_flag = args.source
    has_scraper_flags = (
        args.devfolio or args.devpost or args.unstop
        or args.hackerearth or args.internshala
    )
    run_all_scrapers = not has_scraper_flags and not source_flag

    scraper_names: list[str] = []
    multi_source_ids: list[str] = []

    if source_flag:
        if source_flag in scrapers:
            scraper_names = [source_flag]
        else:
            multi_source_ids = [source_flag]
    else:
        if has_scraper_flags:
            if args.devfolio:
                scraper_names.append("devfolio")
            if args.devpost:
                scraper_names.append("devpost")
            if args.unstop:
                scraper_names.append("unstop")
            if args.hackerearth:
                scraper_names.append("hackerearth")
            if args.internshala:
                scraper_names.append("internshala")
        else:
            scraper_names = list(scrapers.keys())

    # Add multi-source if requested
    if args.multi or (source_flag and source_flag not in scrapers):
        all_sources = _load_multi_sources()
        if source_flag and source_flag in all_sources:
            multi_source_ids = [source_flag]
        elif args.multi:
            multi_source_ids = [
                sid for sid in all_sources
                if sid not in scrapers  # skip sources already covered by built-in scrapers
            ]

    # ── Scrape ─────────────────────────────────────────────────────
    all_items: list[ScrapeItem] = []
    scraper_timings: dict[str, float] = {}
    source_status: dict[str, dict] = {}

    for name in scraper_names:
        label, func = scrapers[name]
        results, status = run_scraper(name, func)
        scraper_timings[label] = status["elapsed_s"]
        source_status[label] = status
        all_items.extend(results)
        logging.info(f"{label}: {len(results)} items")

    for sid in multi_source_ids:
        all_sources = _load_multi_sources()
        if sid in all_sources:
            results, status = run_multi_source_scraper(sid, all_sources[sid])
            scraper_timings[sid] = status["elapsed_s"]
            source_status[sid] = status
            all_items.extend(results)
            logging.info(f"{sid}: {len(results)} items")

    # ── Source-health report ───────────────────────────────────────
    # Classified outcomes (blocked/empty/error), not just an item count. This is
    # what lets the sanity gate and the alert issue tell "we were blocked" apart
    # from "the source shrank".
    blocked = sorted(k for k, v in source_status.items() if v["status"] == "blocked")
    errored = sorted(k for k, v in source_status.items() if v["status"] == "error")
    empties = sorted(k for k, v in source_status.items() if v["status"] == "empty_unverified")
    verified_empties = sorted(k for k, v in source_status.items() if v["status"] == "success_empty_verified")
    partial = sorted(k for k, v in source_status.items() if v["status"] == "partial")
    if blocked:
        logging.warning(f"\nBLOCKED sources ({len(blocked)}): {', '.join(blocked)}")
    if errored:
        logging.warning(f"ERRORED sources ({len(errored)}): {', '.join(errored)}")
    logging.info(
        f"Source outcomes — ok: {sum(1 for v in source_status.values() if v['status'] == 'ok')}, "
        f"empty_unverified: {len(empties)}, verified_empty: {len(verified_empties)}, partial: {len(partial)}, blocked: {len(blocked)}, error: {len(errored)}"
    )

    logging.info(f"\nTotal scraped items: {len(all_items)}")

    # ── Deduplicate ────────────────────────────────────────────────
    all_items = deduplicate(all_items)
    logging.info(f"After fingerprint dedup: {len(all_items)} items")
    all_items = deduplicate_by_link(all_items)
    logging.info(f"After link dedup: {len(all_items)} items")

    # ── Merge with previous data (preserve history) ─────────────────
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    # Every scrape is a candidate built against the last approved catalogue.
    # This preserves records from unavailable/partial sources without mutating
    # the approved file before the independent release gates pass.
    unavailable_sources = {
        name
        for name, status in source_status.items()
        if status.get("status") in {"blocked", "error", "empty_unverified", "partial"}
    }
    all_items = merge_with_previous(
        all_items, previous_path, now_iso, unavailable_sources=unavailable_sources
    )

    # ── Filter stale / expired ──────────────────────────────────────
    all_items = filter_stale(all_items, missing_runs_threshold=3, grace_days=2)
    logging.info(f"After stale filter: {len(all_items)} items")

    # ── Quality score + location classification ────────────────────
    all_items = score_items(all_items)
    scores = [quality_score(item) for item in all_items]
    avg_score = sum(scores) / len(scores) if scores else 0
    logging.info(f"Quality scores — avg: {avg_score:.1f}, range: {min(scores) if scores else 0}-{max(scores) if scores else 0}")

    # ── Enrichment ─────────────────────────────────────────────────
    if args.detailed and not args.quick:
        all_items = enrich_low_quality(all_items, target_path=output_path)
    elif not args.quick:
        logging.info("Skipping enrichment (use --detailed to enable)")

    # ── Validate (fail closed; never silently drop candidates) ────
    try:
        valid_items = validate_or_raise(all_items, validate_items, output_path)
    except DatasetValidationError as exc:
        logging.error(str(exc))
        for err in exc.errors:
            logging.error(
                "  rejected: %s (%s): %s",
                err.get("title", ""),
                err.get("source", ""),
                ", ".join(err.get("errors", [])),
            )
        # Preserve the existing dataset. The rejection report is the input
        # for source-level remediation; no partial valid subset is written.
        sys.exit(1)

    # ── Save candidate output atomically ───────────────────────────
    output_data = [item.to_dict() for item in valid_items]
    atomic_write_json(output_path, output_data)
    logging.info(f"\nSaved {len(valid_items)} candidate items to {output_path}")

    # ── Geocode locations (OpenStreetMap) ──────────────────────────
    # Writes public/data/locations.json so the frontend can sort by true
    # distance. Only a canonical run may rewrite it — a scratch `--output`
    # run must not clobber the published coordinates (same rule as the
    # health file below). Skipped by --quick, which must stay fast.
    if output_path.resolve() == OUTPUT_FILE.resolve() and not args.quick:
        try:
            from scripts.scrapers.geocode import (
                geocode_dataset,
                load_cache,
                save_cache,
                write_locations_file,
            )

            cache = load_cache()
            resolved = geocode_dataset(output_data, cache)
            save_cache(cache)
            path = write_locations_file(resolved)
            logging.info(f"Wrote {len(resolved)} location(s) to {path}")
        except Exception as exc:  # never let geocoding break a publish
            logging.warning(f"Geocoding skipped: {exc}")

    # ── Summary ────────────────────────────────────────────────────
    by_source: dict[str, int] = {}
    by_type: dict[str, int] = {}
    for item in valid_items:
        by_source[item.source] = by_source.get(item.source, 0) + 1
        by_type[item.type] = by_type.get(item.type, 0) + 1

    logging.info("\nBy source:")
    for src, count in sorted(by_source.items()):
        logging.info(f"  {src}: {count}")
    logging.info("\nBy type:")
    for t, count in sorted(by_type.items()):
        logging.info(f"  {t}: {count}")

    # ── Candidate source-health report ─────────────────────────────
    saved_candidate = json.loads(output_path.read_text(encoding="utf-8"))
    candidate_canonical = json.dumps(
        saved_candidate, ensure_ascii=False, separators=(",", ":")
    ) + "\n"
    candidate_sha256 = hashlib.sha256(candidate_canonical.encode("utf-8")).hexdigest()
    health = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "dataset_sha256": candidate_sha256,
        "total_items": len(saved_candidate),
        "sources": {
            name: {
                "status": st["status"],
                "items": st["items"],
                "time_s": st["elapsed_s"],
                "outcome": st.get("outcome", st["status"]),
                "http_status": st.get("http_status", st.get("status_code")),
                "pages_checked": st.get("pages_checked", 0),
                "pagination_complete": st.get("pagination_complete", False),
                "parser_version": st.get("parser_version", "legacy-uninstrumented"),
                "selector_evidence": st.get("selector_evidence", ""),
                **({"detail": st["detail"]} if st.get("detail") else {}),
                **({"evidence": st["evidence"]} if st.get("evidence") else {}),
                **({"result_count": st["result_count"]} if st.get("result_count") is not None else {}),
                **({"status_code": st["status_code"]} if st.get("status_code") is not None else {}),
            }
            for name, st in sorted(source_status.items())
        },
    }
    atomic_write_json(health_output_path, health)
    logging.info(f"\nWrote candidate source health for {len(source_status)} sources to {health_output_path}")

    # Quality summary
    print_quality_summary(valid_items)

    # Timing summary
    total_time = time.time() - pipeline_start
    logging.info("\n─── Timing ───")
    for name, elapsed in sorted(scraper_timings.items(), key=lambda x: -x[1]):
        logging.info(f"  {name}: {elapsed:.1f}s")
    logging.info(f"  Total pipeline: {total_time:.1f}s")


if __name__ == "__main__":
    main()
