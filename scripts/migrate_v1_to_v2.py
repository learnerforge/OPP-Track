"""Conservatively migrate the legacy flat catalogue into v2 candidate records.

This script never edits the canonical v1 dataset and never publishes its output.
Records that cannot be migrated without guessing are written to a review queue.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

from scripts.opportunity_taxonomy import normalize_category, normalize_topics
from scripts.scrapers.base import infer_location_mode, normalize_link

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "data" / "scraped_opportunities.json"
DEFAULT_OUTPUT = ROOT / "data" / "candidates" / "v2_opportunities.json"
DEFAULT_REVIEW = ROOT / "data" / "candidates" / "v2_review.json"
KNOWN_COUNTRIES = {"india", "usa", "united states", "canada", "uk", "united kingdom", "singapore", "uae", "australia"}

def valid_http_url(value: object) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = urlparse(value.strip())
        return parsed.scheme in {"http", "https"} and bool(parsed.netloc)
    except ValueError:
        return False

def valid_date(value: object) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        return date.fromisoformat(value.strip()).isoformat()
    except ValueError:
        return None

def stable_id(record: dict, category: str, url: str) -> str:
    fingerprint = record.get("fingerprint")
    if isinstance(fingerprint, str) and len(fingerprint) >= 8:
        return f"legacy-{fingerprint}"
    seed = f"{category}|{url}|{str(record.get('title', '')).strip().casefold()}"
    return "legacy-" + hashlib.sha256(seed.encode("utf-8")).hexdigest()[:24]

def normalize_mode(record: dict, location_text: str) -> str:
    explicit = record.get("location_mode")
    if isinstance(explicit, str):
        key = explicit.strip().casefold()
        aliases = {
            "online": "Online", "virtual": "Online",
            "offline": "InPerson", "inperson": "InPerson", "in person": "InPerson",
            "hybrid": "Hybrid", "unknown": "Unknown",
        }
        if key in aliases:
            return aliases[key]
    if location_text.strip().casefold() in {"various", "various (us)", "unknown", "n/a"}:
        return "Unknown"
    inferred = infer_location_mode(location_text)
    return {"online": "Online", "offline": "InPerson", "hybrid": "Hybrid"}.get(inferred, "Unknown")

def normalize_location(location_text: str, mode: str) -> dict:
    text = location_text.strip()
    result = {
        "mode": mode,
        "venue": None,
        "city": None,
        "state": None,
        "country": None,
        "latitude": None,
        "longitude": None,
    }
    if not text or text.casefold() in {"various", "various (us)", "unknown"} or mode == "Online":
        return result
    parts = [part.strip() for part in text.split(",") if part.strip()]
    if len(parts) == 2 and parts[-1].casefold() in KNOWN_COUNTRIES:
        result["city"], result["country"] = parts
    elif len(parts) == 3 and parts[-1].casefold() in KNOWN_COUNTRIES:
        result["city"], result["state"], result["country"] = parts
    else:
        # Preserve the exact source text as venue; do not guess which token is a city.
        result["venue"] = text
    return result

def migrate_record(record: object, index: int) -> tuple[dict | None, dict | None]:
    if not isinstance(record, dict):
        return None, {"index": index, "reasons": ["legacy row is not an object"], "original": record}

    reasons: list[str] = []
    title = record.get("title")
    if not isinstance(title, str) or len(title.strip()) < 3:
        reasons.append("missing or invalid title")
    category = normalize_category(record.get("type"))
    if category is None:
        reasons.append(f"unknown category: {record.get('type')!r}")
    link = record.get("link")
    if not valid_http_url(link):
        reasons.append("missing or invalid source link")
    added = valid_date(record.get("date_added"))
    if added is None:
        reasons.append("missing or invalid first-seen date")
    source_name = record.get("source")
    if not isinstance(source_name, str) or not source_name.strip():
        reasons.append("source name is missing")

    title_key = title.strip().casefold() if isinstance(title, str) else ""
    source_key = source_name.strip().casefold() if isinstance(source_name, str) else ""
    link_key = str(link).casefold() if isinstance(link, str) else ""
    if title_key in {"skip to content", "your privacy choices", "frequently asked questions", "faq", "faqs"}:
        reasons.append("navigation or FAQ content is not an opportunity")
    if source_key == "nasa internships" and ("?" in title_key or "frequently asked" in title_key):
        reasons.append("NASA FAQ/help content is not an internship opportunity")
    if source_key == "mitacs" and title_key.removeprefix("[mitacs] ").strip() in {
        "program details", "funding", "eligibility", "how to apply",
        "program administration", "responsibilities", "faqs",
    }:
        reasons.append("Mitacs information-page section is not a distinct opportunity")
    if source_key == "simplifyjobs" and ("readme-inactive" in link_key or "readme.md" in link_key):
        reasons.append("SimplifyJobs index/closed-role README is not a direct opportunity listing")
    if source_key == "handshake" and any(term in title_key for term in ("skip to content", "privacy choices")):
        reasons.append("Handshake navigation/footer content is not an opportunity")

    deadline_raw = record.get("deadline")
    application_deadline = valid_date(deadline_raw)
    if deadline_raw and application_deadline is None:
        reasons.append("legacy application deadline is not a valid date")

    if reasons:
        return None, {
            "index": index,
            "legacy_id": record.get("fingerprint"),
            "title": title,
            "reasons": reasons,
            "original": record,
        }

    location_text = record.get("location") if isinstance(record.get("location"), str) else ""
    mode = normalize_mode(record, location_text)
    notes = [
        "Migrated from v1; verify source, registration status, event date, cost and eligibility before publication.",
        "The v1 link is preserved as the canonical source link; a separate registration URL was not verified.",
    ]
    if not application_deadline:
        notes.append("The v1 deadline was empty; this migration does not assume a rolling deadline.")
    if mode == "Unknown":
        notes.append("Delivery mode was not explicit enough to classify safely.")

    old_tags = record.get("tags") if isinstance(record.get("tags"), list) else []
    tags = sorted({tag.strip() for tag in old_tags if isinstance(tag, str) and tag.strip()})
    source_url = link.strip()
    legacy_seen = record.get("last_seen")
    last_seen = valid_date(legacy_seen) if legacy_seen else None
    legacy_verified = record.get("last_verified")
    last_verified = valid_date(legacy_verified) if legacy_verified else None

    migrated = {
        "schema_version": 2,
        "id": stable_id(record, category, source_url),
        "title": title.strip(),
        "summary": None,
        "category": category,
        "format": None,
        "topics": normalize_topics(tags),
        "organizer": record.get("organizer") if isinstance(record.get("organizer"), str) and record.get("organizer").strip() else None,
        "source": {
            "name": source_name.strip(),
            "url": source_url,
            "record_id": record.get("fingerprint") if isinstance(record.get("fingerprint"), str) else None,
        },
        "urls": {
            "canonical": source_url,
            "registration": None,
            "organizer": None,
        },
        "dates": {
            "start_at": None,
            "end_at": None,
            "registration_opens_at": None,
            "application_deadline": application_deadline,
            "deadline_type": "Fixed" if application_deadline else "NotAnnounced",
            "timezone": None,
        },
        "location": normalize_location(location_text, mode),
        "cost": {
            "type": "Unknown",
            "amount": None,
            "currency": None,
            "note": None,
        },
        "eligibility": {
            "student_only": None,
            "education_levels": [],
            "regions": [],
            "description": record.get("eligibility") if isinstance(record.get("eligibility"), str) and record.get("eligibility").strip() else None,
        },
        "registration_status": "Unknown",
        "verification": {
            "status": "NeedsReview",
            "first_seen_at": added,
            "last_seen_at": last_seen,
            "last_verified_at": last_verified,
            "method": "unknown",
            "confidence": 0.0,
            "notes": notes,
        },
        "tags": tags,
    }
    return migrated, None

def atomic_json_write(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent,
        prefix=f".{path.name}.", suffix=".tmp", delete=False,
    )
    temp_path = Path(handle.name)
    try:
        with handle:
            json.dump(value, handle, ensure_ascii=False, separators=(",", ":"))
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, path)
    finally:
        if temp_path.exists():
            temp_path.unlink()

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--review-output", type=Path, default=DEFAULT_REVIEW)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    input_path = args.input if args.input.is_absolute() else ROOT / args.input
    output_path = args.output if args.output.is_absolute() else ROOT / args.output
    review_path = args.review_output if args.review_output.is_absolute() else ROOT / args.review_output
    for path in (output_path, review_path):
        try:
            path.resolve().relative_to(ROOT)
        except ValueError:
            parser.error("output paths must remain inside the repository root")

    try:
        legacy = json.loads(input_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        parser.error(f"cannot read valid v1 JSON: {exc}")
    if not isinstance(legacy, list):
        parser.error("v1 catalogue root must be an array")

    migrated: list[dict] = []
    review: list[dict] = []
    seen_ids: set[str] = set()
    seen_links: set[str] = set()
    for index, row in enumerate(legacy):
        record, rejected = migrate_record(row, index)
        if rejected:
            review.append(rejected)
            continue
        assert record is not None
        link_key = normalize_link(record["urls"]["canonical"])
        if link_key in seen_links:
            review.append({
                "index": index,
                "legacy_id": record["id"],
                "title": record["title"],
                "reasons": ["canonical URL is shared by multiple legacy records; review identity before publication"],
                "original": row,
            })
            continue
        seen_links.add(link_key)
        if record["id"] in seen_ids:
            review.append({
                "index": index,
                "legacy_id": record["id"],
                "title": record["title"],
                "reasons": ["duplicate stable identity"],
                "original": row,
            })
            continue
        seen_ids.add(record["id"])
        migrated.append(record)

    print(json.dumps({
        "input_records": len(legacy),
        "migrated_records": len(migrated),
        "review_records": len(review),
        "output": str(output_path),
        "review_output": str(review_path),
        "published": False,
    }, indent=2))
    if not args.dry_run:
        atomic_json_write(output_path, migrated)
        atomic_json_write(review_path, review)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
