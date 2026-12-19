"""Canonical OPP-Track taxonomy and conservative source-label normalization.

This module intentionally returns None for unknown labels. Unknown data must
enter a review queue; it must never silently become a Hackathon or Event.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Final

CATEGORIES: Final[tuple[str, ...]] = (
    "Hackathon",
    "Internship",
    "Certification",
    "Competition",
    "Scholarship",
    "Fellowship",
    "Event",
)

CANONICAL_TYPES: Final[tuple[str, ...]] = CATEGORIES

FORMATS: Final[tuple[str, ...]] = (
    "Meetup",
    "Conference",
    "Workshop",
    "Webinar",
    "Bootcamp",
    "Summit",
    "Networking",
    "CareerFair",
    "DemoDay",
    "Other",
)

DELIVERY_MODES: Final[tuple[str, ...]] = ("InPerson", "Online", "Hybrid", "Unknown")
COST_TYPES: Final[tuple[str, ...]] = ("Free", "Paid", "FreeWithOptionalCost", "Unknown")
REGISTRATION_STATES: Final[tuple[str, ...]] = (
    "Open", "OpensSoon", "Closed", "Waitlist", "Unknown"
)

def _key(value: str) -> str:
    """Normalize a source label without throwing away meaningful words."""
    value = unicodedata.normalize("NFKC", value).strip().casefold()
    value = value.replace("&", " and ")
    return re.sub(r"[^a-z0-9]+", " ", value).strip()

_CATEGORY_ALIASES: Final[dict[str, str]] = {
    "hackathon": "Hackathon",
    "hackathons": "Hackathon",
    "coding hackathon": "Hackathon",
    "internship": "Internship",
    "internships": "Internship",
    "student internship": "Internship",
    "certification": "Certification",
    "certificate": "Certification",
    "certifications": "Certification",
    "competition": "Competition",
    "contest": "Competition",
    "challenge": "Competition",
    "scholarship": "Scholarship",
    "scholarships": "Scholarship",
    "grant": "Scholarship",
    "fellowship": "Fellowship",
    "research fellowship": "Fellowship",
    "residency": "Fellowship",
    "event": "Event",
    "events": "Event",
    "meetup": "Event",
    "conference": "Event",
    "workshop": "Event",
    "webinar": "Event",
    "bootcamp": "Event",
    "summit": "Event",
    "networking": "Event",
    "career fair": "Event",
    "demo day": "Event",
}

SOURCE_TYPE_MAP: Final[dict[str, str]] = {
    "hackathon": "Hackathon",
    "internship": "Internship",
    "certification": "Certification",
    "competition": "Competition",
    "contest": "Competition",
    "scholarship": "Scholarship",
    "fellowship": "Fellowship",
    "event": "Event",
}

_FORMAT_ALIASES: Final[dict[str, str]] = {
    "meetup": "Meetup",
    "community meetup": "Meetup",
    "conference": "Conference",
    "summit": "Summit",
    "workshop": "Workshop",
    "webinar": "Webinar",
    "bootcamp": "Bootcamp",
    "networking": "Networking",
    "networking meetup": "Networking",
    "career fair": "CareerFair",
    "job fair": "CareerFair",
    "demo day": "DemoDay",
    "hackathon": "Other",
}

_TOPIC_ALIASES: Final[dict[str, str]] = {
    "ai": "AI",
    "artificial intelligence": "AI",
    "machine learning": "AI",
    "ml": "AI",
    "gen ai": "GenAI",
    "generative ai": "GenAI",
    "llm": "GenAI",
    "llms": "GenAI",
    "data science": "DataScience",
    "data analytics": "DataScience",
    "analytics": "DataScience",
    "web development": "Web",
    "web": "Web",
    "cloud computing": "Cloud",
    "cloud": "Cloud",
    "cyber security": "Cybersecurity",
    "cybersecurity": "Cybersecurity",
    "internet of things": "IoT",
    "iot": "IoT",
    "robotics": "Robotics",
    "space technology": "Space",
    "space": "Space",
    "startup": "Startups",
    "startups": "Startups",
    "entrepreneurship": "Startups",
    "open source": "OpenSource",
    "open source software": "OpenSource",
}

def normalize_category(value: object) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return None
    return _CATEGORY_ALIASES.get(_key(value))

def normalize_format(value: object) -> str | None:
    if not isinstance(value, str) or not value.strip():
        return None
    return _FORMAT_ALIASES.get(_key(value))

def normalize_topics(values: object) -> list[str]:
    if not isinstance(values, (list, tuple, set)):
        return []
    topics: set[str] = set()
    for value in values:
        if isinstance(value, str):
            normalized = _TOPIC_ALIASES.get(_key(value))
            if normalized:
                topics.add(normalized)
    return sorted(topics)

def classify_source_record(record: dict[str, object]) -> dict[str, object]:
    """Normalize explicit source fields; do not infer from title alone.

    A source may provide category/type and format/event_type. If the primary
    label is unknown, the caller must route the record to NeedsReview.
    """
    raw_category = record.get("category", record.get("type"))
    raw_format = record.get("format", record.get("event_type"))
    category = normalize_category(raw_category)
    event_format = normalize_format(raw_format)
    return {
        "category": category,
        "format": event_format or ("Other" if category == "Event" else None),
        "topics": normalize_topics(record.get("topics", record.get("tags"))),
        "needs_review": category is None,
    }

__all__ = [
    "CATEGORIES", "CANONICAL_TYPES", "SOURCE_TYPE_MAP", "FORMATS", "DELIVERY_MODES", "COST_TYPES",
    "REGISTRATION_STATES", "normalize_category", "normalize_format",
    "normalize_topics", "classify_source_record",
]
