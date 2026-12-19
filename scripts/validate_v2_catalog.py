"""Strict, dependency-free validation for the v2 opportunity catalogue."""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
CATEGORIES = {"Hackathon", "Internship", "Certification", "Competition", "Scholarship", "Fellowship", "Event"}
FORMATS = {"Meetup", "Conference", "Workshop", "Webinar", "Bootcamp", "Summit", "Networking", "CareerFair", "DemoDay", "Other"}
MODES = {"InPerson", "Online", "Hybrid", "Unknown"}
COSTS = {"Free", "Paid", "FreeWithOptionalCost", "Unknown"}
REGISTRATION = {"Open", "OpensSoon", "Closed", "Waitlist", "Unknown"}
VERIFICATION = {"Verified", "PartiallyVerified", "Unverified", "NeedsReview"}
DEADLINE_TYPES = {"Fixed", "Rolling", "NotAnnounced", "NotApplicable"}
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$")

def _is_url(value: object) -> bool:
    if not isinstance(value, str):
        return False
    parsed = urlparse(value)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)

def _is_datetime(value: object, nullable: bool = False) -> bool:
    if value is None:
        return nullable
    if not isinstance(value, str) or not DATE_RE.match(value):
        return False
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
        return True
    except ValueError:
        return False

def validate_record(item: object, index: int = 0) -> list[str]:
    errors: list[str] = []
    prefix = f"[record {index}]"
    if not isinstance(item, dict):
        return [f"{prefix} must be an object"]

    required = {
        "schema_version", "id", "title", "category", "format", "topics",
        "source", "urls", "dates", "location", "cost", "eligibility",
        "registration_status", "verification", "tags",
    }
    missing = required - item.keys()
    if missing:
        errors.append(f"{prefix} missing fields: {', '.join(sorted(missing))}")
        return errors
    if item["schema_version"] != 2:
        errors.append(f"{prefix} schema_version must equal 2")
    if not isinstance(item["id"], str) or len(item["id"]) < 8:
        errors.append(f"{prefix} id must be a stable string of at least 8 characters")
    if not isinstance(item["title"], str) or not 3 <= len(item["title"].strip()) <= 240:
        errors.append(f"{prefix} title must contain 3–240 characters")
    if not isinstance(item["category"], str) or item["category"] not in CATEGORIES:
        errors.append(f"{prefix} invalid category: {item['category']!r}")
    if item["format"] is not None and (not isinstance(item["format"], str) or item["format"] not in FORMATS):
        errors.append(f"{prefix} invalid format: {item['format']!r}")
    for field in ("topics", "tags"):
        value = item[field]
        if not isinstance(value, list) or any(not isinstance(v, str) for v in value):
            errors.append(f"{prefix} {field} must be an array of strings")

    source = item["source"]
    if not isinstance(source, dict) or not isinstance(source.get("name"), str):
        errors.append(f"{prefix} source.name is required")
    elif not _is_url(source.get("url")):
        errors.append(f"{prefix} source.url must be an http(s) URL")

    urls = item["urls"]
    if not isinstance(urls, dict) or not _is_url(urls.get("canonical")):
        errors.append(f"{prefix} urls.canonical must be an http(s) URL")
    elif urls.get("registration") is not None and not _is_url(urls.get("registration")):
        errors.append(f"{prefix} urls.registration must be null or an http(s) URL")
    if isinstance(urls, dict) and urls.get("organizer") is not None and not _is_url(urls.get("organizer")):
        errors.append(f"{prefix} urls.organizer must be null or an http(s) URL")

    dates = item["dates"]
    if not isinstance(dates, dict):
        errors.append(f"{prefix} dates must be an object")
    else:
        for field in ("start_at", "end_at", "registration_opens_at", "application_deadline"):
            if not _is_datetime(dates.get(field), nullable=True):
                errors.append(f"{prefix} dates.{field} must be an RFC3339 timestamp or null")
        if not isinstance(dates.get("deadline_type"), str) or dates.get("deadline_type") not in DEADLINE_TYPES:
            errors.append(f"{prefix} invalid deadline_type")
        start, end = dates.get("start_at"), dates.get("end_at")
        if start and end and _is_datetime(start) and _is_datetime(end):
            if datetime.fromisoformat(end.replace("Z", "+00:00")) < datetime.fromisoformat(start.replace("Z", "+00:00")):
                errors.append(f"{prefix} end_at cannot precede start_at")

    location = item["location"]
    if not isinstance(location, dict) or not isinstance(location.get("mode"), str) or location.get("mode") not in MODES:
        errors.append(f"{prefix} location.mode is invalid")
    elif location.get("mode") == "Online" and location.get("venue"):
        errors.append(f"{prefix} online records must not claim a physical venue")

    cost = item["cost"]
    if not isinstance(cost, dict) or not isinstance(cost.get("type"), str) or cost.get("type") not in COSTS:
        errors.append(f"{prefix} cost.type is invalid")
    else:
        amount = cost.get("amount")
        if amount is not None and (
            not isinstance(amount, (int, float)) or isinstance(amount, bool) or amount < 0
        ):
            errors.append(f"{prefix} cost amount must be null or non-negative")
        currency = cost.get("currency")
        if currency is not None and (
            not isinstance(currency, str) or not re.fullmatch(r"[A-Z]{3}", currency)
        ):
            errors.append(f"{prefix} cost currency must be null or a three-letter uppercase code")

    eligibility = item["eligibility"]
    if not isinstance(eligibility, dict):
        errors.append(f"{prefix} eligibility must be an object")
    elif eligibility.get("student_only") not in (True, False, None):
        errors.append(f"{prefix} eligibility.student_only must be boolean or null")

    if not isinstance(item["registration_status"], str) or item["registration_status"] not in REGISTRATION:
        errors.append(f"{prefix} registration_status is invalid")

    verification = item["verification"]
    if not isinstance(verification, dict) or not isinstance(verification.get("status"), str) or verification.get("status") not in VERIFICATION:
        errors.append(f"{prefix} verification.status is invalid")
    else:
        if verification.get("method") not in {"official_page", "official_registration", "trusted_partner", "aggregator", "manual", "unknown"}:
            errors.append(f"{prefix} verification.method is invalid")
        if not isinstance(verification.get("confidence"), (int, float)) or isinstance(verification.get("confidence"), bool) or not 0 <= verification["confidence"] <= 1:
            errors.append(f"{prefix} verification.confidence must be between 0 and 1")
        else:
            if not _is_datetime(verification.get("first_seen_at")):
                errors.append(f"{prefix} verification.first_seen_at is invalid")
            if not _is_datetime(verification.get("last_seen_at")):
                errors.append(f"{prefix} verification.last_seen_at is invalid")
            if not _is_datetime(verification.get("last_verified_at"), nullable=True):
                errors.append(f"{prefix} verification.last_verified_at is invalid")
    return errors

def validate_catalog(payload: object) -> list[str]:
    if not isinstance(payload, list):
        return ["catalog root must be a JSON array"]
    errors: list[str] = []
    seen: set[str] = set()
    for index, item in enumerate(payload):
        errors.extend(validate_record(item, index))
        if isinstance(item, dict) and isinstance(item.get("id"), str):
            if item["id"] in seen:
                errors.append(f"[record {index}] duplicate id: {item['id']}")
            seen.add(item["id"])
    return errors

def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "v2" / "opportunities.json"
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"FAIL: cannot read valid JSON from {path}: {exc}", file=sys.stderr)
        return 1
    errors = validate_catalog(payload)
    if errors:
        for error in errors[:200]:
            print(f"ERROR {error}")
        print(f"FAIL: {len(errors)} validation error(s)")
        return 1
    print(f"PASS: {len(payload)} v2 record(s) validated")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())

        errors.append(f"{prefix} verification.confidence must be between 0 and 1")
    else:
        if not _is_datetime(verification.get("first_seen_at")):
            errors.append(f"{prefix} verification.first_seen_at is invalid")
        if not _is_datetime(verification.get("last_seen_at")):
            errors.append(f"{prefix} verification.last_seen_at is invalid")
        if not _is_datetime(verification.get("last_verified_at"), nullable=True):
            errors.append(f"{prefix} verification.last_verified_at is invalid")

    return errors

def validate_catalog(payload: object) -> list[str]:
    if not isinstance(payload, list):
        return ["catalog root must be a JSON array"]
    errors: list[str] = []
    seen: set[str] = set()
    for index, item in enumerate(payload):
        errors.extend(validate_record(item, index))
        if isinstance(item, dict) and isinstance(item.get("id"), str):
            if item["id"] in seen:
                errors.append(f"[record {index}] duplicate id: {item['id']}")
            seen.add(item["id"])
    return errors

def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "v2" / "opportunities.json"
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"FAIL: cannot read valid JSON from {path}: {exc}", file=sys.stderr)
        return 1
    errors = validate_catalog(payload)
    if errors:
        for error in errors[:200]:
            print(f"ERROR {error}")
        print(f"FAIL: {len(errors)} validation error(s)")
        return 1
    print(f"PASS: {len(payload)} v2 record(s) validated")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
