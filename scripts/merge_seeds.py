"""
merge_seeds.py — Reads scraped_opportunities.json and generates SEED_DATA entries.

This script:
1. Reads scraped data from data/scraped_opportunities.json
2. Reads existing SEED_DATA from src/lib/storage.ts
3. Deduplicates against existing entries
4. Generates new seed entries with proper IDs
5. Outputs new entries to data/new_seed_entries.json (manual review before merging)

Usage:
    python scripts/merge_seeds.py                    # Generate new entries
    python scripts/merge_seeds.py --auto             # Auto-merge into storage.ts
    python scripts/merge_seeds.py --preview          # Preview only, no file output
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
from scripts.published_snapshot import resolve_published_snapshot
STORAGE_FILE = PROJECT_ROOT / "src" / "lib" / "storage.ts"
OUTPUT_FILE = PROJECT_ROOT / "data" / "new_seed_entries.json"


def extract_existing_titles(storage_path: Path) -> set[str]:
    """Extract existing seed titles from storage.ts to avoid duplicates."""
    if not storage_path.exists():
        return set()

    content = storage_path.read_text(encoding="utf-8")
    # Match title: 'Some Title' patterns in SEED_DATA
    titles = set()
    for match in re.finditer(r"title:\s*['\"](.+?)['\"]", content):
        titles.add(match.group(1).lower().strip())
    return titles


def extract_existing_links(storage_path: Path) -> set[str]:
    """Extract existing seed links from storage.ts to avoid duplicates."""
    if not storage_path.exists():
        return set()

    content = storage_path.read_text(encoding="utf-8")
    links = set()
    for match in re.finditer(r"link:\s*['\"](.+?)['\"]", content):
        links.add(match.group(1).strip())
    return links


def get_next_seed_id(storage_path: Path) -> int:
    """Find the next available seed ID number."""
    if not storage_path.exists():
        return 1

    content = storage_path.read_text(encoding="utf-8")
    ids = []
    for match in re.finditer(r"id:\s*['\"]seed_(\d+)['\"]", content):
        ids.append(int(match.group(1)))

    return max(ids) + 1 if ids else 1


def generate_seed_entry(item: dict, seed_id: int) -> str:
    """Generate a TypeScript SEED_DATA entry string."""
    id_str = f"seed_{seed_id:03d}"
    title = item["title"].replace("'", "\\'")
    opp_type = item["type"]
    source = item["source"].replace("'", "\\'")
    link = item["link"].replace("'", "\\'")
    deadline = item.get("deadline", "")
    eligibility = item.get("eligibility", "").replace("'", "\\'")
    tags = item.get("tags", [])
    notes = item.get("notes", "").replace("'", "\\'")
    date_added = item.get("date_added", "2026-08-18")
    location = item.get("location", "").replace("'", "\\'")
    prize_pool = item.get("prize_pool", "").replace("'", "\\'")
    participants = item.get("participants", "")
    organizer = item.get("organizer", "").replace("'", "\\'")

    tags_str = ", ".join(f"'{t}'" for t in tags) if tags else ""
    participants_str = f"'{participants}'" if participants else ""
    location_str = f"'{location}'" if location else ""
    prize_pool_str = f"'{prize_pool}'" if prize_pool else ""
    organizer_str = f"'{organizer}'" if organizer else ""

    return f"""  {{
    id: '{id_str}',
    title: '{title}',
    type: '{opp_type}',
    source: '{source}',
    link: '{link}',
    deadline: '{deadline}',
    eligibility: '{eligibility}',
    tags: [{tags_str}],
    status: 'Not Started',
    notes: '{notes}',
    date_added: '{date_added}',
    location: {location_str},
    prize_pool: {prize_pool_str},
    participants: {participants_str},
    organizer: {organizer_str},
  }},"""


def main():
    parser = argparse.ArgumentParser(description="Generate reviewed seed entries from published opportunities")
    parser.add_argument("--auto", action="store_true", help="Deprecated: automatic writes to frozen src/ are disabled")
    parser.add_argument("--preview", action="store_true", help="Preview only")
    parser.add_argument("--scraped", type=str, default=None, help="Explicit JSON input; defaults to the verified published snapshot")
    parser.add_argument("--output", type=str, default=str(OUTPUT_FILE))
    args = parser.parse_args()

    if args.auto:
        parser.error("--auto is disabled because src/ is frozen and is not the deployed application.")

    scraped_path = (
        Path(args.scraped).resolve()
        if args.scraped
        else resolve_published_snapshot(PROJECT_ROOT)
    )
    output_path = Path(args.output)

    if not scraped_path.is_file():
        parser.error(f"Input dataset does not exist: {scraped_path}")

    with scraped_path.open("r", encoding="utf-8") as handle:
        scraped_data = json.load(handle)
    if not isinstance(scraped_data, list):
        parser.error("Input dataset must be a JSON array.")

    print(f"Loaded {len(scraped_data)} published items from {scraped_path}")

    existing_titles = extract_existing_titles(STORAGE_FILE)
    existing_links = extract_existing_links(STORAGE_FILE)
    next_id = get_next_seed_id(STORAGE_FILE)
    print(f"Existing seeds: {len(existing_titles)} titles, {len(existing_links)} links")
    print(f"Next seed ID: {next_id}")

    new_items = []
    skipped = 0
    for item in scraped_data:
        title_lower = item.get("title", "").lower().strip()
        link = item.get("link", "")
        if not title_lower or title_lower in existing_titles or (link and link in existing_links):
            skipped += 1
            continue
        new_items.append(item)

    print(f"New items: {len(new_items)} (skipped {skipped} duplicates)")
    if args.preview:
        print("\n--- Preview ---")
        for item in new_items:
            print(f"  {item['title']} | {item['type']} | {item.get('deadline', 'N/A')}")
        return

    entries = [
        generate_seed_entry(item, next_id + index)
        for index, item in enumerate(new_items)
    ]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="\n") as handle:
        json.dump(new_items, handle, indent=2, ensure_ascii=False)
        handle.write("\n")

    ts_path = output_path.with_suffix(".ts")
    with ts_path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write("// Auto-generated SEED_DATA entries from the verified published snapshot\n")
        handle.write("// Review before adding to the deployed app; src/ is frozen.\n\n")
        handle.write("export const NEW_SEED_ENTRIES = [\n")
        for entry in entries:
            handle.write(entry + "\n")
        handle.write("];\n")

    print(f"Saved {len(new_items)} reviewed candidates to {output_path}")
    print(f"Saved TypeScript preview to {ts_path}")

    by_source: dict[str, int] = {}
    for item in new_items:
        source = item.get("source", "Unknown")
        by_source[source] = by_source.get(source, 0) + 1
    if by_source:
        print("\nBy source:")
        for source, count in sorted(by_source.items()):
            print(f"  {source}: {count}")


if __name__ == "__main__":
    main()
