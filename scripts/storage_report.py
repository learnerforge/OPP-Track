"""Measure published catalogue size and detect accidental storage duplication."""
from __future__ import annotations

import argparse
import gzip
import json
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_FILE = ROOT / "data" / "scraped_opportunities.json"
MAX_RAW_BYTES = 5 * 1024 * 1024
MAX_GZIP_BYTES = 2 * 1024 * 1024

def canonical_url(value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        return ""
    try:
        parsed = urlsplit(value.strip())
        if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
            return ""
        host = parsed.netloc.lower()
        path = parsed.path.rstrip("/") or "/"
        query = [
            (key, val) for key, val in parse_qsl(parsed.query, keep_blank_values=True)
            if not key.lower().startswith("utm_") and key.lower() not in {"fbclid", "gclid", "ref"}
        ]
        return urlunsplit((parsed.scheme.lower(), host, path, urlencode(query), ""))
    except ValueError:
        return ""

def measure(path: Path) -> dict[str, object]:
    raw = path.read_bytes()
    data = json.loads(raw.decode("utf-8"))
    if not isinstance(data, list):
        raise ValueError("catalogue root must be a JSON array")

    ids: list[str] = []
    links: list[str] = []
    categories: Counter[str] = Counter()
    sources: Counter[str] = Counter()
    missing_links = 0
    for item in data:
        if not isinstance(item, dict):
            continue
        identity = item.get("id") or item.get("fingerprint")
        if isinstance(identity, str) and identity:
            ids.append(identity)
        link = canonical_url(item.get("link"))
        if link:
            links.append(link)
        else:
            missing_links += 1
        category = item.get("type")
        source = item.get("source")
        if isinstance(category, str):
            categories[category] += 1
        if isinstance(source, str):
            sources[source] += 1

    compact = (json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
    compressed = gzip.compress(compact, compresslevel=9, mtime=0)
    duplicate_ids = len(ids) - len(set(ids))
    duplicate_links = len(links) - len(set(links))
    return {
        "file": str(path.relative_to(ROOT) if path.is_relative_to(ROOT) else path),
        "records": len(data),
        "raw_bytes": len(raw),
        "compact_bytes": len(compact),
        "gzip_bytes": len(compressed),
        "unique_ids": len(set(ids)),
        "duplicate_ids": duplicate_ids,
        "unique_links": len(set(links)),
        "duplicate_links": duplicate_links,
        "missing_or_invalid_links": missing_links,
        "categories": dict(sorted(categories.items())),
        "sources": len(sources),
    }

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", nargs="?", type=Path, default=DEFAULT_FILE)
    parser.add_argument("--max-raw-bytes", type=int, default=MAX_RAW_BYTES)
    parser.add_argument("--max-gzip-bytes", type=int, default=MAX_GZIP_BYTES)
    args = parser.parse_args()
    path = args.file if args.file.is_absolute() else ROOT / args.file
    try:
        report = measure(path.resolve())
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2, ensure_ascii=False))
    failures = []
    if report["raw_bytes"] > args.max_raw_bytes:
        failures.append(f"raw catalogue exceeds {args.max_raw_bytes} bytes")
    if report["gzip_bytes"] > args.max_gzip_bytes:
        failures.append(f"compressed catalogue exceeds {args.max_gzip_bytes} bytes")
    if failures:
        for failure in failures:
            print(f"ERROR: {failure}", file=sys.stderr)
        return 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
