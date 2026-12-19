"""Static regression checks for candidate/published dataset isolation."""

import unittest
import importlib.util
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class CandidateIsolationTests(unittest.TestCase):
    def test_scraper_can_write_candidate_while_merging_published_history(self):
        source = (ROOT / "scripts" / "scrapers" / "run_all.py").read_text(encoding="utf-8")
        self.assertIn('default=str(CANDIDATE_FILE)', source)
        self.assertIn('BooleanOptionalAction, default=True', source)
        self.assertIn('Refusing to write directly to the canonical dataset', source)
        self.assertIn('--preserve-history', source)
        self.assertIn('--health-output', source)
        self.assertIn('previous_path = OUTPUT_FILE if args.preserve_history else None', source)
        self.assertIn('enrich_items(dry_run=False, threshold=threshold, data_path=output_path)', source)
        enricher = (ROOT / "scripts" / "scrapers" / "enrich.py").read_text(encoding="utf-8")
        self.assertIn('DATA_FILE = PROJECT_ROOT / "data" / "candidates" / "scraped_opportunities.json"', enricher)

    def test_full_and_quick_workflows_validate_candidate_before_promotion(self):
        for workflow_name in ("scrape-full.yml", "scrape-quick.yml"):
            workflow = (ROOT / ".github" / "workflows" / workflow_name).read_text(encoding="utf-8")
            with self.subTest(workflow=workflow_name):
                self.assertIn('--output data/candidates/scraped_opportunities.json', workflow)
                self.assertIn('--health-output data/candidates/scraper_health.json', workflow)
                self.assertIn('--current data/candidates/scraped_opportunities.json', workflow)
                self.assertIn('--health data/candidates/scraper_health.json', workflow)
                self.assertIn('with open("data/candidates/scraper_health.json"', workflow)
                self.assertIn('python scripts/promote_candidate.py --candidate data/candidates/scraped_opportunities.json', workflow)
                self.assertLess(workflow.index('Sanity / regression gate'), workflow.index('Promote approved candidate'))
                self.assertLess(workflow.index('Node data validation'), workflow.index('Promote approved candidate'))
                if workflow_name == "scrape-full.yml":
                    self.assertLess(workflow.index('Publish dataset'), workflow.index('Geocode published locations'))

    def test_candidate_directory_is_never_committed_by_default(self):
        ignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("data/candidates/", ignore)

    def test_promotion_script_rechecks_gates_before_atomic_replace(self):
        source = (ROOT / "scripts" / "promote_candidate.py").read_text(encoding="utf-8")
        self.assertLess(source.index("subprocess.run("), source.index("atomic_copy(candidate, CANONICAL)"))
        self.assertIn("os.replace(temp_path, destination)", source)
        self.assertIn("os.fsync(tmp.fileno())", source)

    def test_v2_categories_wait_for_legacy_seed_migration(self):
        spec = importlib.util.spec_from_file_location("promote_candidate_types_test", ROOT / "scripts" / "promote_candidate.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        records = [
            {"type": "Hackathon"},
            {"type": "Scholarship"},
            {"type": "Fellowship"},
            {"type": "Event"},
        ]
        self.assertEqual(
            module.unsupported_legacy_types(records),
            ["Event", "Fellowship", "Scholarship"],
        )

    def test_atomic_copy_replaces_destination_without_changing_source(self):
        spec = importlib.util.spec_from_file_location("promote_candidate_test", ROOT / "scripts" / "promote_candidate.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as temp_dir:
            source = Path(temp_dir) / "candidate.json"
            destination = Path(temp_dir) / "canonical.json"
            source.write_text('[{"id":"new"}]', encoding="utf-8")
            destination.write_text('[{"id":"old"}]', encoding="utf-8")
            module.atomic_copy(source, destination)
            self.assertEqual(destination.read_text(encoding="utf-8"), '[{"id":"new"}]')
            self.assertEqual(source.read_text(encoding="utf-8"), '[{"id":"new"}]')
            self.assertEqual(list(Path(temp_dir).glob(".canonical.json.*.tmp")), [])

    def test_publisher_still_uses_only_the_canonical_dataset(self):
        publisher = (ROOT / "scripts" / "publish_dataset.py").read_text(encoding="utf-8")
        self.assertIn('CANONICAL_FILE = DATA_DIR / "scraped_opportunities.json"', publisher)
        self.assertIn('str(CANONICAL_FILE)', publisher)


if __name__ == "__main__":
    unittest.main()
