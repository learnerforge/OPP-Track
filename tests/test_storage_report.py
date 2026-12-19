"""Tests for the catalogue storage report."""
import unittest
from scripts.storage_report import canonical_url, measure
import json
import tempfile
from pathlib import Path

class StorageReportTests(unittest.TestCase):
    def test_tracking_parameters_are_removed_but_real_query_is_preserved(self):
        self.assertEqual(
            canonical_url("https://Example.com/event/?utm_source=mail&id=7&fbclid=abc"),
            "https://example.com/event?id=7",
        )

    def test_invalid_urls_are_not_counted_as_links(self):
        self.assertEqual(canonical_url("javascript:alert(1)"), "")

    def test_measure_reports_compressed_size_and_duplicates(self):
        records = [
            {"id": "record-0001", "link": "https://example.org/a?utm_campaign=x", "type": "Event", "source": "Org"},
            {"id": "record-0001", "link": "https://example.org/a", "type": "Event", "source": "Org"},
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "catalog.json"
            path.write_text(json.dumps(records), encoding="utf-8")
            report = measure(path)
        self.assertEqual(report["records"], 2)
        self.assertEqual(report["duplicate_ids"], 1)
        self.assertEqual(report["duplicate_links"], 1)
        self.assertGreater(report["raw_bytes"], 0)
        self.assertGreater(report["gzip_bytes"], 0)

if __name__ == "__main__":
    unittest.main()
