#!/usr/bin/env python3
"""Read-only catalogue quality audit. Never modifies canonical or published data."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.scrapers.base import normalize_link

DEFAULT_DATASET = ROOT / "data" / "scraped_opportunities.json"

# Source-specific primary categories supported by the current adapter contract.
ALLOWED_TYPES = {
    "fastweb": {"Scholarship"},
    "buddy4study": {"Scholarship", "Fellowship"},
    "coursera": {"Course", "Certification"},
    "edx": {"Course"},
    "nptel": {"Course"},
    "swayam": {"Course"},
    "himalayas": {"Job", "Internship"},
    "remotive": {"Job", "Internship"},
    "indeed": {"Internship"},
    "linkedin jobs": {"Internship"},
    "google careers": {"Internship", "Job"},
    "microsoft careers": {"Internship"},
    "console.dev": set(),
}

DISABLED_SOURCES = {"console.dev"}
REMOTE_TAGS = {"remote", "remote-only", "fully-remote", "virtual"}


def source_key(value: object) -> str:
    return " ".join(str(value or "").strip().casefold().split())


def is_individual_detail_url(source: str, raw_url: str) -> bool | None:
    """Return True/False for sources with a known detail URL contract, else None."""
    try:
        url = urlparse(raw_url)
    except ValueError:
        return False
    host = (url.hostname or "").casefold()
    path = url.path.rstrip("/").casefold()
    if source == "indeed":
        return (
            (host == "indeed.com" or host.endswith(".indeed.com"))
            and path in {"/viewjob", "/rc/clk"}
            and bool(parse_qs(url.query).get("jk", [""])[0].strip())
        )
    if source == "linkedin jobs":
        return (
            (host == "linkedin.com" or host.endswith(".linkedin.com"))
            and bool(re.fullmatch(r"/jobs/view/[^/]+", path))
        )
    if source == "fastweb":
        return (
            host == "fastweb.com" or host.endswith(".fastweb.com")
        ) and bool(re.fullmatch(r"/college-scholarships/scholarships/\d+-[^/]+", path))
    if source == "buddy4study":
        valid_host = host == "buddy4study.com" or host.endswith(".buddy4study.com")
        valid_path = (
            path.startswith("/scholarship/")
            or path.startswith("/fellowship/")
            or path.startswith("/grant/")
            or (path.startswith("/page/") and any(tag in path for tag in ("scholarship", "fellowship")))
        )
        return valid_host and valid_path
    return None


GENERIC_PATHS = {
    "/", "/faq", "/faqs", "/frequently-asked-questions",
    "/privacy", "/privacy-policy", "/privacy-choice",
    "/terms", "/terms-of-service", "/about", "/contact",
    "/search", "/jobs", "/internships", "/hackathons", "/events",
    "/scholarships", "/competitions", "/opportunities", "/careers",
    "/employers", "/explore",
}


def generic_navigation_reason(raw_url: str) -> str | None:
    """Return a reason when a URL is clearly a navigation/FAQ/index page.

    This is deliberately conservative: programme detail pages and URLs with
    identity-bearing query parameters are not rejected merely because they
    contain words such as 'internship' or 'opportunity'.
    """
    try:
        parsed = urlparse(raw_url)
    except ValueError:
        return "URL cannot be parsed"
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        return "URL is not an absolute HTTP(S) URL"

    path = parsed.path.rstrip("/").casefold() or "/"
    segments = [segment for segment in path.split("/") if segment]
    last = segments[-1] if segments else ""
    if path in GENERIC_PATHS:
        return f"generic navigation route: {path}"
    if last in {"readme", "readme.md", "readme-inactive", "readme-inactive.md"}:
        return "repository README/index page is not an individual opportunity"
    if last.endswith((".md", ".rst")) and parsed.hostname.casefold() in {"github.com", "raw.githubusercontent.com"}:
        return "repository documentation page is not an individual opportunity"
    if any(token in path for token in (
        "/faq/", "/faqs/", "/privacy/", "/terms/", "/about/", "/contact/",
        "/search/", "/category/", "/categories/", "/tag/", "/tags/",
    )):
        return "URL resolves to FAQ, policy, search or taxonomy navigation"
    if last in {"faq", "faqs", "privacy-choice", "privacy-policy", "terms-of-use"}:
        return f"non-actionable information page: {last}"
    return None


def audit_items(items: list[dict]) -> dict:
    source_counts = Counter(source_key(item.get("source")) for item in items)
    type_counts = Counter(str(item.get("type") or "UNKNOWN") for item in items)
    issues: list[dict] = []

    def add(code: str, item: dict, detail: str) -> None:
        issues.append({
            "code": code,
            "source": item.get("source", ""),
            "title": item.get("title", ""),
            "link": item.get("link", ""),
            "detail": detail,
        })

    seen_links: set[str] = set()
    seen_fingerprints: set[str] = set()
    for item in items:
        source = source_key(item.get("source"))
        item_type = str(item.get("type") or "")
        title = str(item.get("title") or "")
        link = str(item.get("link") or "")
        mode = str(item.get("location_mode") or "unknown").casefold()
        location = str(item.get("location") or "").strip().casefold()
        tags = {str(tag).strip().casefold() for tag in (item.get("tags") or [])}

        allowed = ALLOWED_TYPES.get(source)
        if allowed is not None and item_type not in allowed:
            add("source_type_mismatch", item, f"{item_type!r} not in allowed types {sorted(allowed)}")
        if source in DISABLED_SOURCES:
            add("disabled_source_record", item, "Source is not part of the active opportunity catalogue")
        if source in {"himalayas", "remotive"} and item_type == "Internship":
            if not re.search(r"(?<![a-z])intern(?:ship)?(?![a-z])", title, re.I):
                add("job_board_internship_without_title_evidence", item, "Internship title evidence is absent; inspect structured employment type")
        if source == "microsoft careers" and item_type == "Internship":
            if not re.search(r"(?:^|\W)intern(?:ship)?(?:$|\W)", title, re.I):
                add("microsoft_internship_without_title_evidence", item, "Title has no explicit internship token")
        generic_reason = generic_navigation_reason(link)
        if generic_reason:
            add("generic_navigation_url", item, generic_reason)
        if source in {"indeed", "linkedin jobs", "fastweb", "buddy4study"}:
            detail_ok = is_individual_detail_url(source, link)
            if detail_ok is False:
                add("non_detail_listing_url", item, "URL is a search, category, promotion or non-detail page")
        if source in {"simplifyjobs", "simplify jobs"}:
            parsed = urlparse(link)
            if (parsed.hostname or "").casefold() in {"github.com", "raw.githubusercontent.com"}:
                add("non_detail_listing_url", item, "SimplifyJobs repository/list README is a source index, not an application posting")
        if source == "coursera":
            path = urlparse(link).path.casefold()
            if path.startswith("/specializations/") or path.startswith("/learn/"):
                if item_type != "Course":
                    add("coursera_course_type_mismatch", item, "Course/specialization URL must use Course type")
            elif path.startswith("/professional-certificates/") and item_type != "Certification":
                add("coursera_certificate_type_mismatch", item, "Professional certificate URL must use Certification type")
        if "remote" in tags and mode == "offline":
            add("remote_tag_offline_mode", item, "Remote tag conflicts with offline participation mode")
        if location in {"online", "offline", "hybrid"} and mode not in {"unknown", location}:
            add("location_mode_label_conflict", item, f"location={location!r}, location_mode={mode!r}")
        if not title.strip():
            add("missing_title", item, "Title is empty")
        if not link.startswith(("http://", "https://")):
            add("missing_or_invalid_link", item, "Opportunity has no valid HTTP(S) link")

        normalized_link = normalize_link(link)
        if normalized_link:
            if normalized_link in seen_links:
                add("duplicate_link", item, "Normalized URL was already seen")
            seen_links.add(normalized_link)
        fingerprint = str(item.get("fingerprint") or "")
        if fingerprint:
            if fingerprint in seen_fingerprints:
                add("duplicate_fingerprint", item, "Fingerprint was already seen")
            seen_fingerprints.add(fingerprint)

    by_code = Counter(issue["code"] for issue in issues)
    return {
        "item_count": len(items),
        "source_count": len(source_counts),
        "source_counts": dict(sorted(source_counts.items())),
        "type_counts": dict(sorted(type_counts.items())),
        "issue_count": len(issues),
        "issue_counts": dict(sorted(by_code.items())),
        "examples": issues[:100],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=DEFAULT_DATASET)
    parser.add_argument("--json", action="store_true", help="print the full JSON report")
    parser.add_argument("--strict-urls", action="store_true", help="fail if generic, non-detail or invalid URLs are found")
    args = parser.parse_args()

    try:
        items = json.loads(args.dataset.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Cannot read dataset: {exc}")
        return 2
    if not isinstance(items, list):
        print("Dataset must be a JSON array")
        return 2

    report = audit_items([item for item in items if isinstance(item, dict)])
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0

    print(f"Catalogue audit: {report['item_count']} items across {report['source_count']} sources")
    print("Types: " + ", ".join(f"{key}={value}" for key, value in report["type_counts"].items()))
    print(f"Quality signals: {report['issue_count']} across {len(report['issue_counts'])} rule(s)")
    for code, count in report["issue_counts"].items():
        print(f"  {code}: {count}")
    for issue in report["examples"][:20]:
        print(f"  [{issue['code']}] {issue['source']}: {issue['title']} — {issue['detail']}")
    if args.strict_urls:
        blocking = {"generic_navigation_url", "non_detail_listing_url", "missing_or_invalid_link"}
        failures = {code: count for code, count in report["issue_counts"].items() if code in blocking and count}
        if failures:
            print("STRICT URL AUDIT: FAIL - " + ", ".join(f"{code}={count}" for code, count in sorted(failures.items())))
            return 1
        print("STRICT URL AUDIT: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
