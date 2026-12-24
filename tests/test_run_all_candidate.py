"""Import-safe orchestration and candidate-write regression tests."""

import hashlib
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

    def test_scrape_cli_writes_candidate_and_health_without_touching_approved_pair(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            candidate = root / "candidates" / "scraped_opportunities.json"
            health = root / "candidates" / "scraper_health.json"
            approved = root / "data" / "scraped_opportunities.json"
            approved_health = root / "data" / "scraper_health.json"
            baseline = root / "public" / "data" / "approved.json"
            baseline.parent.mkdir(parents=True)
            approved.parent.mkdir(parents=True)
            approved.write_text('[{"title":"approved"}]\\n', encoding="utf-8")
            approved_health.write_text('{"sources":{"approved":{"status":"ok"}}}\\n', encoding="utf-8")
            baseline.write_text("[]", encoding="utf-8")
            approved_before = approved.read_bytes()
            health_before = approved_health.read_bytes()

            item = ScrapeItem(
                title="Fresh candidate opportunity",
                type="Hackathon",
                source="Devfolio",
                link="https://example.com/fresh",
                deadline="",
                eligibility="Open to students",
                tags=["student"],
                notes="Verified source detail",
                location="Online",
            )

            with (
                patch.object(run_all, "OUTPUT_FILE", approved),
                patch.object(run_all, "HEALTH_FILE", approved_health),
                patch.object(run_all, "SOURCES_FILE", root / "missing-sources.json"),
                patch.object(run_all, "resolve_published_snapshot", return_value=baseline),
                patch.object(run_all, "check_scraper_dependencies"),
                patch.object(run_all, "load_scrapers", return_value={"devfolio": ("Devfolio", lambda: [item])}),
                patch.object(
                    sys,
                    "argv",
                    [
                        "run_all.py",
                        "--source",
                        "devfolio",
                        "--quick",
                        "--output",
                        str(candidate),
                        "--health-output",
                        str(health),
                    ],
                ),
            ):
                run_all.main()

            self.assertEqual(approved.read_bytes(), approved_before)
            self.assertEqual(approved_health.read_bytes(), health_before)
            self.assertEqual(json.loads(candidate.read_text(encoding="utf-8"))[0]["title"], "Fresh candidate opportunity")
            health_report = json.loads(health.read_text(encoding="utf-8"))
            self.assertEqual(health_report["total_items"], 1)
            self.assertEqual(
                health_report["dataset_sha256"],
                hashlib.sha256(
                    (json.dumps(json.loads(candidate.read_text(encoding="utf-8")), ensure_ascii=False, separators=(",", ":")) + "\\n").encode("utf-8")
                ).hexdigest(),
            )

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
