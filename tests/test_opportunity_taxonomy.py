"""Regression tests for the canonical opportunity taxonomy."""
import unittest

from scripts.opportunity_taxonomy import (
    CATEGORIES,
    classify_source_record,
    normalize_category,
    normalize_format,
    normalize_topics,
)

class TaxonomyTests(unittest.TestCase):
    def test_categories_are_closed_and_unique(self):
        self.assertEqual(len(CATEGORIES), len(set(CATEGORIES)))
        self.assertEqual(
            set(CATEGORIES),
            {"Hackathon", "Internship", "Certification", "Competition", "Scholarship", "Fellowship", "Event"},
        )

    def test_known_category_aliases(self):
        self.assertEqual(normalize_category("scholarships"), "Scholarship")
        self.assertEqual(normalize_category("Research Fellowship"), "Fellowship")
        self.assertEqual(normalize_category("student internship"), "Internship")
        self.assertEqual(normalize_category("hackathons"), "Hackathon")

    def test_event_formats_are_not_primary_categories(self):
        self.assertEqual(normalize_category("Conference"), "Event")
        self.assertEqual(normalize_format("Conference"), "Conference")
        self.assertEqual(normalize_format("career fair"), "CareerFair")

    def test_unknown_category_is_not_guessed(self):
        self.assertIsNone(normalize_category("miscellaneous opportunity"))
        result = classify_source_record({"type": "miscellaneous opportunity"})
        self.assertTrue(result["needs_review"])
        self.assertIsNone(result["category"])

    def test_topic_aliases_are_deduplicated(self):
        self.assertEqual(
            normalize_topics(["AI", "machine learning", "Gen AI", "generative AI", "unknown"]),
            ["AI", "GenAI"],
        )

    def test_event_format_does_not_override_category(self):
        result = classify_source_record({"type": "Scholarship", "event_type": "Workshop"})
        self.assertEqual(result["category"], "Scholarship")
        self.assertEqual(result["format"], "Workshop")
        self.assertFalse(result["needs_review"])

if __name__ == "__main__":
    unittest.main()
