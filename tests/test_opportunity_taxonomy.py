"""Regression tests for canonical opportunity type mapping."""

import unittest
from pathlib import Path
import json
import importlib.util
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.opportunity_taxonomy import CANONICAL_TYPES, map_source_type

# Load base.py directly: importing scripts.scrapers runs __init__.py, which
# eagerly imports network scraper modules and would require optional deps.
_base_spec = importlib.util.spec_from_file_location("opptrack_scraper_base", ROOT / "scripts" / "scrapers" / "base.py")
_base_module = importlib.util.module_from_spec(_base_spec)
sys.modules[_base_spec.name] = _base_module
_base_spec.loader.exec_module(_base_module)
EXPIRED_DEADLINE_MARKER = _base_module.EXPIRED_DEADLINE_MARKER
ScrapeItem = _base_module.ScrapeItem
filter_stale = _base_module.filter_stale
parse_deadline = _base_module.parse_deadline


class OpportunityTaxonomyTests(unittest.TestCase):
    def test_all_supported_source_labels_map_to_their_real_category(self):
        expected = {
            "hackathon": "Hackathon",
            "internship": "Internship",
            "certification": "Certification",
            "competition": "Competition",
            "scholarship": "Scholarship",
            "fellowship": "Fellowship",
        }
        for source_type, canonical_type in expected.items():
            with self.subTest(source_type=source_type):
                self.assertEqual(map_source_type(source_type), canonical_type)
                self.assertIn(canonical_type, CANONICAL_TYPES)

    def test_unknown_source_type_is_not_guessed_as_hackathon(self):
        self.assertIsNone(map_source_type("job"))
        self.assertIsNone(map_source_type("event"))
        self.assertIsNone(map_source_type(""))
        self.assertIsNone(map_source_type(None))

    def test_mapping_is_case_and_whitespace_tolerant(self):
        self.assertEqual(map_source_type("  SCHOLARSHIP "), "Scholarship")
        self.assertEqual(map_source_type("Fellowship"), "Fellowship")

    def test_types_are_consistent_across_runtime_validators(self):
        for relative in ("scripts/validate-data.mjs", "api/_lib/validate.ts", "api/_lib/types.ts"):
            content = (ROOT / relative).read_text(encoding="utf-8")
            for category in CANONICAL_TYPES:
                with self.subTest(file=relative, category=category):
                    self.assertIn(category, content)

    def test_closed_deadline_markers_are_not_treated_as_rolling(self):
        for raw in ("Ended", "Past", "Expired", "Closed", "Registration closed", "Applications closed"):
            with self.subTest(raw=raw):
                self.assertEqual(parse_deadline(raw), EXPIRED_DEADLINE_MARKER)
        for raw in ("", "TBA", "TBD", "N/A", "Rolling", "Ongoing"):
            with self.subTest(raw=raw):
                self.assertEqual(parse_deadline(raw), "")

    def test_stale_filter_drops_closed_marker_and_keeps_rolling_items(self):
        closed = ScrapeItem(title="Closed listing", type="Hackathon", source="Test", link="https://example.com/closed", deadline=EXPIRED_DEADLINE_MARKER, eligibility="Open")
        rolling = ScrapeItem(title="Rolling listing", type="Internship", source="Test", link="https://example.com/rolling", deadline="", eligibility="Open")
        self.assertEqual(filter_stale([closed, rolling]), [rolling])

    def test_scrape_item_accepts_new_canonical_categories(self):
        for category in CANONICAL_TYPES:
            item = ScrapeItem(title="Example", type=category, source="Test", link="https://example.com", deadline="", eligibility="Open")
            with self.subTest(category=category):
                self.assertEqual(item.validate(), [])

    def test_dedicated_scrapers_emit_their_real_category(self):
        expected = {
            "buddy4study.py": "Scholarship",
            "fastweb.py": "Scholarship",
            "scholarshipowl.py": "Scholarship",
            "mlh_fellowship.py": "Fellowship",
            "gsoc.py": "Fellowship",
            "nsf_reu.py": "Fellowship",
            "daad_rise.py": "Internship",
            "mitacs.py": "Internship",
            "outreachy.py": "Internship",
        }
        for filename, category in expected.items():
            content = (ROOT / "scripts" / "scrapers" / filename).read_text(encoding="utf-8")
            with self.subTest(scraper=filename):
                self.assertIn(f'type="{category}"', content)

    def test_source_registry_count_matches_actual_entries(self):
        registry = json.loads((ROOT / "scripts/scrapers/sources.json").read_text(encoding="utf-8"))
        self.assertEqual(registry["total_sources"], len(registry["sources"]))


if __name__ == "__main__":
    unittest.main()
