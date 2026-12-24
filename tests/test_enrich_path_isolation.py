"""Regression tests for explicit enrichment dataset isolation."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.scrapers import enrich


class EnrichmentPathIsolationTests(unittest.TestCase):
    def test_enrichment_updates_only_the_explicit_candidate_path(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            canonical = root / "canonical.json"
            candidate = root / "candidate.json"
            canonical_original = '[{"title":"approved catalogue"}]\n'
            canonical.write_text(canonical_original, encoding="utf-8")
            candidate.write_text(
                json.dumps([{
                    "title": "Candidate opportunity",
                    "type": "Hackathon",
                    "source": "Devfolio",
                    "link": "https://devfolio.co/hackathons/example",
                }]),
                encoding="utf-8",
            )

            with (
                patch.object(enrich, "_needs_enrichment", return_value=True),
                patch.object(enrich, "_detect_source", return_value="devfolio"),
                patch.object(enrich, "_fetch_detail_page", return_value=object()),
                patch.object(enrich, "_extract_devfolio", return_value={"notes": "verified detail"}),
                patch.object(enrich.time, "sleep"),
            ):
                enrich.enrich_items(
                    dry_run=False,
                    threshold=50,
                    data_path=candidate,
                )

            self.assertEqual(canonical.read_text(encoding="utf-8"), canonical_original)
            enriched = json.loads(candidate.read_text(encoding="utf-8"))
            self.assertEqual(enriched[0]["notes"], "verified detail")

    def test_standalone_enrichment_refuses_approved_canonical_path(self):
        with tempfile.TemporaryDirectory() as directory:
            canonical = Path(directory) / "canonical.json"
            canonical.write_text('[{"title":"approved catalogue"}]\\n', encoding="utf-8")
            with patch.object(enrich, "APPROVED_DATA_FILE", canonical):
                with self.assertRaisesRegex(ValueError, "Refusing to enrich the approved canonical"):
                    enrich.enrich_items(data_path=canonical)

    def test_default_enrichment_target_is_candidate_directory(self):
        self.assertEqual(enrich.DATA_FILE.parent.name, "candidates")
        self.assertNotEqual(enrich.DATA_FILE, enrich.APPROVED_DATA_FILE)

    def test_missing_explicit_dataset_fails_without_falling_back_to_canonical(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            canonical = root / "canonical.json"
            missing_candidate = root / "missing-candidate.json"
            original = '[{"title":"approved catalogue"}]\n'
            canonical.write_text(original, encoding="utf-8")

            with self.assertRaises(FileNotFoundError):
                enrich.enrich_items(data_path=missing_candidate)

            self.assertEqual(canonical.read_text(encoding="utf-8"), original)


if __name__ == "__main__":
    unittest.main()
