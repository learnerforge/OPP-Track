"""Tests for last-known-good retention after scraper failures."""

import unittest

from scripts.scrapers.base import next_missing_run_count


class SourceRecoveryTest(unittest.TestCase):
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

    def test_missing_counter_is_clamped_to_non_negative(self):
        self.assertEqual(next_missing_run_count("Devpost", -5, set()), 1)


if __name__ == "__main__":
    unittest.main()
