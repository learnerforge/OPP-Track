"""Regression tests for fail-closed scraper dataset validation."""
import json
import tempfile
import unittest
from pathlib import Path

from scripts.scrapers.validation import DatasetValidationError, validate_or_raise


def fake_validator(items):
    valid = [item for item in items if item.get("valid")]
    errors = [
        {"title": item.get("title", ""), "source": item.get("source", ""), "errors": ["invalid type"]}
        for item in items if not item.get("valid")
    ]
    return valid, errors


class DatasetValidationTests(unittest.TestCase):
    def test_valid_candidates_return_without_creating_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "candidate.json"
            items = [{"title": "Valid", "valid": True}]
            self.assertEqual(validate_or_raise(items, fake_validator, output), items)
            self.assertFalse(Path(str(output) + ".validation-errors.json").exists())

    def test_invalid_candidate_writes_report_and_preserves_existing_dataset(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "candidate.json"
            original = '[{"title":"last known good"}]\n'
            output.write_text(original, encoding="utf-8")
            items = [
                {"title": "Valid", "source": "A", "valid": True},
                {"title": "Rejected", "source": "B", "valid": False},
            ]

            with self.assertRaises(DatasetValidationError) as caught:
                validate_or_raise(items, fake_validator, output)

            report_path = Path(str(output) + ".validation-errors.json")
            self.assertEqual(caught.exception.report_path, report_path)
            self.assertEqual(caught.exception.rejected_count, 1)
            self.assertEqual(output.read_text(encoding="utf-8"), original)
            report = json.loads(report_path.read_text(encoding="utf-8"))
            self.assertEqual(report["candidate_count"], 2)
            self.assertEqual(report["valid_count"], 1)
            self.assertEqual(report["rejected_count"], 1)
            self.assertEqual(report["errors"][0]["title"], "Rejected")


if __name__ == "__main__":
    unittest.main()
