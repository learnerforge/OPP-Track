"""Tests for last-known-good retention after scraper failures."""

import importlib.util
import sys
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "scrapers" / "base.py"
SPEC = importlib.util.spec_from_file_location("scraper_base_for_tests", MODULE_PATH)
scraper_base = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = scraper_base
SPEC.loader.exec_module(scraper_base)
next_missing_run_count = scraper_base.next_missing_run_count
classify_scrape_result = scraper_base.classify_scrape_result


class SourceRecoveryTest(unittest.TestCase):
    def test_empty_adapter_result_is_unverified_not_success(self):
        self.assertEqual(classify_scrape_result([]), "empty_unverified")

    def test_nonempty_adapter_result_is_success(self):
        self.assertEqual(classify_scrape_result([object()]), "ok")

    def test_unavailable_source_does_not_advance_missing_counter(self):
        self.assertEqual(
            next_missing_run_count("NPTEL", 2, {"NPTEL", "SWAYAM"}),
            2,
        )

    def test_unavailable_source_matching_is_case_insensitive(self):
        self.assertEqual(
            next_missing_run_count("sWaYaM", 1, {"SWAYAM"}),
            1,
        )

    def test_successful_source_advances_missing_counter(self):
        self.assertEqual(next_missing_run_count("Devpost", 0, {"NPTEL"}), 1)

    def test_empty_unverified_source_does_not_advance_missing_counter(self):
        self.assertEqual(
            next_missing_run_count("Fastweb", 2, {"Fastweb", "Indeed"}),
            2,
        )

    def test_partial_source_does_not_advance_missing_counter(self):
        self.assertEqual(
            next_missing_run_count("Himalayas", 2, {"Himalayas"}),
            2,
        )

    def test_missing_counter_is_clamped_to_non_negative(self):
        self.assertEqual(next_missing_run_count("Devpost", -5, set()), 1)


if __name__ == "__main__":
    unittest.main()
