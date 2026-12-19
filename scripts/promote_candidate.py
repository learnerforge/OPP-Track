"""Gate and atomically promote a scrape candidate to the canonical dataset."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CANDIDATE = ROOT / "data" / "candidates" / "scraped_opportunities.json"
DEFAULT_HEALTH = ROOT / "data" / "candidates" / "scraper_health.json"
CANONICAL = ROOT / "data" / "scraped_opportunities.json"
CANONICAL_HEALTH = ROOT / "data" / "scraper_health.json"
MANIFEST = ROOT / "data" / "manifest.json"

# The frozen legacy seed model still exposes only these four categories.
# New categories stay in candidate storage until the v2 app/seed migration lands.
LEGACY_SEED_TYPES = {"Hackathon", "Internship", "Certification", "Competition"}


def unsupported_legacy_types(records: list[dict]) -> list[str]:
    return sorted({str(record.get("type", "")) for record in records if isinstance(record, dict) and record.get("type") not in LEGACY_SEED_TYPES})


def atomic_copy(source: Path, destination: Path) -> None:
    """Copy bytes to a same-directory temp file, fsync, then atomically replace."""
    source = Path(source)
    destination = Path(destination)
    if not source.is_file():
        raise FileNotFoundError(source)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb", dir=destination.parent, prefix=f".{destination.name}.",
            suffix=".tmp", delete=False,
        ) as tmp:
            temp_path = Path(tmp.name)
            with source.open("rb") as src:
                shutil.copyfileobj(src, tmp)
            tmp.flush()
            os.fsync(tmp.fileno())
        os.replace(temp_path, destination)
        temp_path = None
        if hasattr(os, "O_DIRECTORY"):
            dir_fd = os.open(destination.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(dir_fd)
            finally:
                os.close(dir_fd)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path, default=DEFAULT_CANDIDATE)
    parser.add_argument("--health", type=Path, default=DEFAULT_HEALTH)
    args = parser.parse_args()

    candidate = (args.candidate if args.candidate.is_absolute() else ROOT / args.candidate).resolve()
    health = (args.health if args.health.is_absolute() else ROOT / args.health).resolve()
    if not candidate.is_relative_to(ROOT.resolve()) or not health.is_relative_to(ROOT.resolve()):
        parser.error("candidate and health paths must remain inside the repository")
    if not candidate.is_file() or not health.is_file():
        parser.error("candidate and candidate health report must both exist")

    # Validate basic JSON shapes before invoking the independent publication gates.
    candidate_data = json.loads(candidate.read_text(encoding="utf-8"))
    health_data = json.loads(health.read_text(encoding="utf-8"))
    if not isinstance(candidate_data, list) or not isinstance(health_data, dict):
        parser.error("candidate must be a JSON array and health report must be an object")

    unsupported = unsupported_legacy_types(candidate_data)
    if unsupported:
        parser.error(
            "candidate contains categories not supported by the frozen v1 seed model: "
            + ", ".join(unsupported)
            + ". Keep this run unpublished until the v2 frontend/seed migration is complete."
        )

    subprocess.run(
        ["node", "scripts/validate-data.mjs", str(candidate.relative_to(ROOT))],
        cwd=ROOT, check=True,
    )
    subprocess.run(
        [
            sys.executable, "scripts/sanity_gate.py",
            "--current", str(candidate.relative_to(ROOT)),
            "--previous", "data/manifest.json",
            "--health", str(health.relative_to(ROOT)),
        ],
        cwd=ROOT, check=True,
    )

    atomic_copy(candidate, CANONICAL)
    atomic_copy(health, CANONICAL_HEALTH)
    print(f"Promoted {len(candidate_data)} validated records to {CANONICAL.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
