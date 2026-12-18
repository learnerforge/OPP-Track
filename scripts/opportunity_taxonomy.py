"""Canonical opportunity taxonomy shared by Python ingestion and validation."""

CANONICAL_TYPES = (
    "Hackathon",
    "Internship",
    "Certification",
    "Competition",
    "Scholarship",
    "Fellowship",
)

# Source registry labels are intentionally separate from record-level types.
SOURCE_TYPE_MAP = {
    "hackathon": "Hackathon",
    "internship": "Internship",
    "certification": "Certification",
    "competition": "Competition",
    "scholarship": "Scholarship",
    "fellowship": "Fellowship",
}

def map_source_type(value: object) -> str | None:
    """Map a known source-level label; unknown values must be reviewed, not guessed."""
    if not isinstance(value, str):
        return None
    return SOURCE_TYPE_MAP.get(value.strip().lower())
