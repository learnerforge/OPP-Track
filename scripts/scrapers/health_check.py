"""Manual source-health diagnostic; never writes the approved health report."""

from __future__ import annotations

import concurrent.futures
import logging
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from scripts.scrapers.run_all import atomic_write_json, check_scraper_dependencies, load_scrapers, run_scraper

logger = logging.getLogger("opptrack.health_check")
OUTPUT_FILE = PROJECT_ROOT / "data" / "candidates" / "scraper_health.diagnostic.json"

# Skip adapters whose detail-page/browser work is intentionally reserved for
# the full pipeline. This diagnostic is a light source-availability check.
SKIP = {
    "devfolio",
    "devpost",
    "hackerearth",
    "internshala",
    "unstop",
    "mlh",
    "hack2skill",
    "techgig",
    "hackindia",
    "swayam",
    "nptel",
    "coursera",
    "analytics_vidhya",
    "machinehack",
}


def run_one(pair):
    source_id, (label, func) = pair
    _, outcome = run_scraper(source_id, func, retries=0)
    return source_id, {
        **outcome,
        "source": label,
        "time_s": outcome.get("elapsed_s", 0.0),
        "diagnostic_only": True,
    }

def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )
    check_scraper_dependencies()
    scrapers = load_scrapers()
    pairs = [(key, value) for key, value in scrapers.items() if key not in SKIP]
    logger.info("Checking %d sources with at most 3 concurrent requests", len(pairs))

    results = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
        for source_id, result in executor.map(run_one, pairs):
            results[source_id] = result
            logger.info(
                "%-18s %4d items  %5.2fs  %s",
                source_id,
                result["items"],
                result["time_s"],
                result["status"],
            )

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_items": sum(entry["items"] for entry in results.values()),
        "sources": dict(sorted(results.items())),
        "diagnostic_only": True,
    }
    atomic_write_json(OUTPUT_FILE, report)

    failures = sum(entry["status"] in {"blocked", "error"} for entry in results.values())
    empty = sum(entry["status"] == "empty_unverified" for entry in results.values())
    logger.info(
        "Saved diagnostic report to %s (%d blocked/errors, %d unverified empty results)",
        OUTPUT_FILE,
        failures,
        empty,
    )
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
