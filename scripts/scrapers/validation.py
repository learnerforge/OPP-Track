"""Fail-closed dataset validation helpers for scraper output.

Invalid candidates are quarantined to a sidecar report. The target dataset is
never replaced when any candidate fails validation.
"""
from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Iterable


class DatasetValidationError(RuntimeError):
    """Raised when one or more scraped candidates fail schema validation."""

    def __init__(self, report_path: Path, rejected_count: int, errors: list[dict]):
        self.report_path = report_path
        self.rejected_count = rejected_count
        self.errors = errors
        super().__init__(
            f"{rejected_count} candidate(s) failed validation; "
            f"dataset was not written. Rejection report: {report_path}"
        )


def validate_or_raise(
    items: Iterable[object],
    validator: Callable[[list], tuple[list, list[dict]]],
    output_path: Path | str,
) -> list:
    """Return validated items or persist diagnostics and fail without replacing output."""
    candidates = list(items)
    valid_items, errors = validator(candidates)
    if not errors:
        return valid_items

    destination = Path(output_path)
    report_path = destination.with_name(destination.name + ".validation-errors.json")
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "target_dataset": str(destination),
        "candidate_count": len(candidates),
        "valid_count": len(valid_items),
        "rejected_count": len(errors),
        "errors": errors,
    }
    payload = json.dumps(report, indent=2, ensure_ascii=False) + "\n"

    report_path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(
        dir=str(report_path.parent),
        prefix=f".{report_path.name}.",
        suffix=".tmp",
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_name, report_path)
    except BaseException:
        try:
            os.unlink(temporary_name)
        except OSError:
            pass
        raise

    raise DatasetValidationError(report_path, len(errors), errors)
