"""Tests for policy-driven retirement of blocked and non-actionable sources."""

import json
import tempfile
import unittest
from pathlib import Path

from scripts.sanity_gate import regression_checks
from scripts.scrapers.base import ScrapeItem
from scripts.scrapers.run_all import merge_with_previous


def item(source, title):
    return ScrapeItem(
        title=title,
        type="Internship",
        source=source,
        link=f"https://example.test/{title.lower().replace(' ', '-')}",
        deadline="",
        eligibility="",
        tags=[],
        location="Not specified",
    )


class SourceRetirementTests(unittest.TestCase):
    def test_merge_drops_retired_previous_and_current_records(self):
        with tempfile.TemporaryDirectory() as temp:
            data_dir = Path(temp)
            previous_path = data_dir / "scraped_opportunities.json"
            retired_path = data_dir / "retired_sources.json"
            previous = [
                item("Remotive", "Old remote job").to_dict(),
                item("Active Source", "Existing opportunity").to_dict(),
            ]
            previous_path.write_text(json.dumps(previous), encoding="utf-8")
            retired_path.write_text(json.dumps({
                "sources": [
                    {"source": "Remotive", "remove_from_catalogue": True},
                ]
            }), encoding="utf-8")

            current = [
                item("Remotive", "New remote job"),
                item("Active Source", "New opportunity"),
            ]
            merged = merge_with_previous(
                current,
                previous_path,
                "2026-12-28T00:00:00Z",
                unavailable_sources=set(),
            )
            self.assertTrue(all(row.source.casefold() != "remotive" for row in merged))
            self.assertIn("New opportunity", [row.title for row in merged])
            self.assertIn("Existing opportunity", [row.title for row in merged])

    def test_retired_source_is_exempted_without_changing_other_thresholds(self):
        current = [{"source": "Active Source"} for _ in range(4)]
        errors, warnings = regression_checks(
            current,
            baseline_total=None,
            baseline_per_source={"Remotive": 10, "Active Source": 10},
            retired_sources={"remotive"},
        )
        self.assertEqual(len(errors), 1)
        self.assertIn("Active Source", errors[0])
        self.assertIn("regressed", errors[0])
        self.assertTrue(any("Remotive" in warning and "intentionally retired" in warning for warning in warnings))

    def test_invalid_retirement_policy_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            data_dir = Path(temp)
            previous_path = data_dir / "scraped_opportunities.json"
            previous_path.write_text("[]", encoding="utf-8")
            (data_dir / "retired_sources.json").write_text("{invalid", encoding="utf-8")
            with self.assertRaises(RuntimeError):
                merge_with_previous([], previous_path, "2026-12-28T00:00:00Z")


if __name__ == "__main__":
    unittest.main()
