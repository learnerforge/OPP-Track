#!/usr/bin/env python3
"""Verify that the manifest identifies the exact catalog bytes being served.

This is intentionally read-only and stdlib-only so it can run in CI before a
deployment. It checks the canonical dataset, the manifest's digest/name, the
public manifest, and the immutable public snapshot.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
CANONICAL = ROOT / "data" / "scraped_opportunities.json"
MANIFEST = ROOT / "data" / "manifest.json"
PUBLIC = ROOT / "public" / "data"
PUBLIC_MANIFEST = PUBLIC / "manifest.json"


def fail(message: str) -> int:
    print(f"DATA INTEGRITY: FAIL - {message}", file=sys.stderr)
    return 1


def canonical_json_bytes(obj: object) -> bytes:
    """Canonicalize JSON for comparison: compact separators, LF normalized."""
    canonical = json.dumps(obj, separators=(",", ":"), ensure_ascii=False) + "\n"
    return canonical.encode("utf-8")


def load_manifest(path: Path) -> dict[str, object] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        print(f"DATA INTEGRITY: FAIL - cannot read {path}: {exc}", file=sys.stderr)
        return None
    if not isinstance(data, dict):
        print(f"DATA INTEGRITY: FAIL - {path} must contain an object", file=sys.stderr)
        return None
    return data


def load_canonical_list(path: Path) -> tuple[list | None, bytes | None]:
    try:
        raw = path.read_bytes()
        try:
            items = json.loads(raw)
        except UnicodeDecodeError:
            items = json.loads(raw.decode("utf-8", errors="replace"))
    except (OSError, ValueError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        print(f"DATA INTEGRITY: FAIL - cannot read canonical dataset {path}: {exc}", file=sys.stderr)
        return None, None
    if not isinstance(items, list):
        print("DATA INTEGRITY: FAIL - canonical dataset must be a JSON array", file=sys.stderr)
        return None, None
    return items, canonical_json_bytes(items)


def main() -> int:
    items, canonical_bytes = load_canonical_list(CANONICAL)
    if items is None or canonical_bytes is None:
        return 1

    manifest = load_manifest(MANIFEST)
    public_manifest = load_manifest(PUBLIC_MANIFEST)
    if manifest is None or public_manifest is None:
        return 1

    canonical_digest = hashlib.sha256(canonical_bytes).hexdigest()
    expected_file = f"opportunities.{canonical_digest[:8]}.json"

    # Verify manifest fields match canonicalized dataset
    if manifest.get("sha256") != canonical_digest:
        return fail(
            "data/manifest.json sha256 mismatch: "
            f"manifest={manifest.get('sha256')!r}, canonical={canonical_digest!r}, "
            f"canonical_items={len(items)}"
        )
    if manifest.get("published_sha8") != canonical_digest[:8]:
        return fail(
            "data/manifest.json published_sha8 mismatch: "
            f"manifest={manifest.get('published_sha8')!r}, canonical={canonical_digest[:8]!r}"
        )
    if manifest.get("published_file") != expected_file:
        return fail(
            "data/manifest.json published_file mismatch: "
            f"manifest={manifest.get('published_file')!r}, expected={expected_file!r}"
        )
    if manifest.get("item_count") != len(items):
        return fail(
            "data/manifest.json item_count mismatch: "
            f"manifest={manifest.get('item_count')!r}, canonical={len(items)}"
        )

    # Verify public manifest equals data manifest canonically
    manifest_canon = canonical_json_bytes(manifest)
    public_manifest_canon = canonical_json_bytes(public_manifest)
    if manifest_canon != public_manifest_canon:
        return fail("public/data/manifest.json differs from data/manifest.json (canonical)")

    # Verify published asset exists under the name the manifest advertises.
    published = PUBLIC / expected_file
    try:
        public_raw = published.read_bytes()
    except OSError as exc:
        return fail(f"published asset missing: {exc}")

    # Canonicalized comparison between canonical and public snapshot. This is
    # line-ending safe: pretty-printed or CRLF snapshots still verify as long
    # as their parsed content is identical.
    try:
        try:
            public_items = json.loads(public_raw)
        except UnicodeDecodeError:
            public_items = json.loads(public_raw.decode("utf-8", errors="replace"))
    except (ValueError, UnicodeDecodeError) as exc:
        return fail(f"published asset not valid JSON: {exc}")
    if not isinstance(public_items, list):
        return fail("published asset must be a JSON array")
    if canonical_json_bytes(public_items) != canonical_bytes:
        return fail("canonicalized(canonical) != canonicalized(public snapshot)")

    # Verify manifest.sha256 == sha256(canonicalized canonical)
    if manifest.get("sha256") != canonical_digest:
        return fail("manifest.sha256 == sha256(canonicalized canonical) failed")

    print(f"DATA INTEGRITY: PASS - {len(items)} items, sha256 {canonical_digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
