"""Resolve and verify the immutable dataset referenced by the publish manifest."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


class PublishedSnapshotError(RuntimeError):
    """The last published snapshot cannot be trusted as a merge baseline."""


def resolve_published_snapshot(root: Path) -> Path:
    """Return the verified immutable public snapshot path for a repository root."""
    root = Path(root).resolve()
    manifest_path = root / "data" / "manifest.json"
    public_dir = root / "public" / "data"
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PublishedSnapshotError(f"Cannot read published manifest: {exc}") from exc

    if not isinstance(manifest, dict):
        raise PublishedSnapshotError("Published manifest must be a JSON object.")

    public_manifest_path = public_dir / "manifest.json"
    try:
        public_manifest = json.loads(public_manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PublishedSnapshotError(f"Cannot read public manifest pointer: {exc}") from exc
    if not isinstance(public_manifest, dict):
        raise PublishedSnapshotError("Public manifest must be a JSON object.")

    for field in ("sha256", "item_count", "published_file"):
        if public_manifest.get(field) != manifest.get(field):
            raise PublishedSnapshotError(
                f"Private/public manifest mismatch for {field}; refusing an ambiguous baseline."
            )

    filename = manifest.get("published_file")
    if (
        not isinstance(filename, str)
        or not filename
        or Path(filename).name != filename
        or filename in {".", ".."}
    ):
        raise PublishedSnapshotError("Manifest has an invalid published_file value.")

    snapshot = public_dir / filename
    try:
        items = json.loads(snapshot.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PublishedSnapshotError(f"Cannot read published snapshot: {exc}") from exc

    if not isinstance(items, list):
        raise PublishedSnapshotError("Published snapshot must be a JSON array.")

    expected_sha = manifest.get("sha256")
    expected_count = manifest.get("item_count")
    if not isinstance(expected_sha, str) or not isinstance(expected_count, int):
        raise PublishedSnapshotError("Manifest is missing its checksum or item count.")

    canonical = json.dumps(items, ensure_ascii=False, separators=(",", ":")) + "\n"
    actual_sha = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    if actual_sha != expected_sha:
        raise PublishedSnapshotError(
            f"Published snapshot checksum mismatch: expected {expected_sha}, got {actual_sha}."
        )
    if len(items) != expected_count:
        raise PublishedSnapshotError(
            f"Published snapshot count mismatch: expected {expected_count}, got {len(items)}."
        )
    return snapshot
