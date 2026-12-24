"""Import-safe orchestration and candidate-write regression tests."""

import json
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

from scripts.scrapers import run_all
from scripts.scrapers.base import ScrapeItem


class RunAllCandidateTests(unittest.TestCase):
    def test_core_orchestrator_import_does_not_load_optional_scraper_adapters(self):
        self.assertEqual(run_all.CANDIDATE_FILE.name, "scraped_opportunities.json")
        self.assertEqual(run_all.CANDIDATE_FILE.parent.name, "candidates")
        self.assertNotEqual(run_all.CANDIDATE_FILE, run_all.OUTPUT_FILE)

    def test_atomic_candidate_write_preserves_approved_canonical_file(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            candidate = root / "candidates" / "scraped_opportunities.json"
            canonical = root / "scraped_opportunities.json"
            canonical_bytes = b'[{"title":"approved"}]\n'
            canonical.write_bytes(canonical_bytes)

            item = ScrapeItem(
                title="Candidate opportunity",
                type="Hackathon",
                source="Test",
                link="https://example.com/candidate",
                deadline="",
                eligibility="Open to students",
            )
            run_all.atomic_write_json(candidate, [item.to_dict()])

            self.assertEqual(canonical.read_bytes(), canonical_bytes)
            saved = json.loads(candidate.read_text(encoding="utf-8"))
            self.assertEqual(len(saved), 1)
            self.assertEqual(saved[0]["title"], "Candidate opportunity")
            self.assertTrue(candidate.read_bytes().endswith(b"\n"))

    def test_enrich_cli_refuses_to_overwrite_approved_canonical_file(self):
        with patch.object(
            sys,
            "argv",
            ["run_all.py", "--enrich", "--output", str(run_all.OUTPUT_FILE)],
        ):
            with self.assertRaises(SystemExit) as raised:
                run_all.main()
        self.assertEqual(raised.exception.code, 2)

    def test_enrichment_staging_uses_explicit_candidate_path_without_network(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            candidate = root / "candidates" / "candidate.json"
            canonical = root / "canonical.json"
            canonical.write_text('[{"title":"approved"}]\n', encoding="utf-8")
            canonical_before = canonical.read_bytes()

            item = ScrapeItem(
                title="Complete opportunity",
                type="Hackathon",
                source="Test",
                link="https://example.com/complete",
                deadline="",
                eligibility="Open to students",
                tags=["student"],
                notes="Detailed source notes",
                location="Online",
            )
            result = run_all.enrich_low_quality(
                [item],
                threshold=0,
                target_path=candidate,
            )
            run_all.atomic_write_json(candidate, [entry.to_dict() for entry in result])

            self.assertEqual(canonical.read_bytes(), canonical_before)
            saved = json.loads(candidate.read_text(encoding="utf-8"))
            self.assertEqual(saved[0]["title"], "Complete opportunity")


if __name__ == "__main__":
    unittest.main()
