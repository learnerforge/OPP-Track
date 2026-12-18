"""Refresh public location coordinates only after a dataset has been published."""

from __future__ import annotations

import json
import logging
from pathlib import Path

from scripts.scrapers.geocode import (
    geocode_dataset,
    load_cache,
    save_cache,
    write_locations_file,
)

ROOT = Path(__file__).resolve().parent.parent
DATASET = ROOT / "data" / "scraped_opportunities.json"


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    try:
        items = json.loads(DATASET.read_text(encoding="utf-8"))
        if not isinstance(items, list):
            raise ValueError("published dataset must be a JSON array")
        cache = load_cache()
        resolved = geocode_dataset(items, cache)
        save_cache(cache)
        output = write_locations_file(resolved)
        logging.info("Wrote %d geocoded locations to %s", len(resolved), output)
        return 0
    except Exception:
        logging.exception("Post-publish geocoding failed")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
