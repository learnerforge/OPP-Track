"""Deprecated legacy scraper runner.

The old implementation wrote directly to data/scraped_opportunities.json and
bypassed candidate validation/promotion. Use run_all.py instead.
"""

from __future__ import annotations

import sys


def main() -> int:
    print(
        "This legacy runner is disabled because it wrote directly to the approved "
        "catalogue. Use: python scripts/scrapers/run_all.py --multi --quick",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
