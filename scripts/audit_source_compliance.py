"""Audit source redistribution/attribution review before candidate promotion."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
APPROVED = "approved"


def active_source_ids(root: Path = ROOT) -> set[str]:
    """Collect sources that the orchestrator can currently execute."""
    run_all = (root / "scripts" / "scrapers" / "run_all.py").read_text(encoding="utf-8")
    builtins = set(re.findall(r'^\s*"([a-z0-9_]+)": \("[^"]+",', run_all, flags=re.MULTILINE))
    registry_path = root / "scripts" / "scrapers" / "sources.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    configured = {
        str(source.get("id", "")).strip()
        for source in registry.get("sources", [])
        if source.get("enabled") is True and source.get("id")
    }
    return builtins | configured


def audit(root: Path = ROOT) -> dict[str, Any]:
    """Return active sources whose redistribution review is not approved."""
    active = active_source_ids(root)
    register_path = root / "data" / "source_compliance.json"
    register = json.loads(register_path.read_text(encoding="utf-8"))
    entries = {
        str(source.get("id", "")).strip(): source
        for source in register.get("sources", [])
        if source.get("id")
    }
    unreviewed = []
    for source_id in sorted(active):
        entry = entries.get(source_id)
        status = entry.get("compliance_status", "missing") if entry else "missing"
        if status != APPROVED:
            unreviewed.append({
                "id": source_id,
                "name": entry.get("name", source_id) if entry else source_id,
                "status": status,
                "review_notes": entry.get("review_notes", "") if entry else "No compliance register entry exists.",
            })
    return {
        "active_count": len(active),
        "approved_count": len(active) - len(unreviewed),
        "unapproved_count": len(unreviewed),
        "unapproved": unreviewed,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strict", action="store_true", help="fail when any active source is not approved")
    args = parser.parse_args(argv)
    result = audit()
    print(
        f"Source compliance: {result['approved_count']}/{result['active_count']} active sources approved; "
        f"{result['unapproved_count']} require review."
    )
    for source in result["unapproved"]:
        print(f"  {source['id']} [{source['status']}]: {source['review_notes']}")
    if args.strict and result["unapproved_count"]:
        print("FAIL: production promotion is blocked until every active source is approved.")
        return 1
    print("PASS: no strict compliance requirement requested." if not args.strict else "PASS: all active sources approved.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
