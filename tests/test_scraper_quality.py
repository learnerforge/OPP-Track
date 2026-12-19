"""Tests for scraper record quality rules."""
import unittest
from scripts.scrapers.base import ScrapeItem

def item(title):
    return ScrapeItem(
        title=title,
        type="Internship",
        source="Example",
        link="https://example.org/opportunity",
        deadline="",
        eligibility="Students",
    )

class ScraperQualityTests(unittest.TestCase):
    def test_navigation_and_inactive_placeholders_are_rejected(self):
        for title in (
            "Skip to content",
            "Your Privacy Choices",
            "See 782 more closed roles",
            "[Handshake] Skip to content",
        ):
            with self.subTest(title=title):
                self.assertTrue(any("placeholder" in error for error in item(title).validate()))

    def test_real_opportunity_titles_are_not_rejected(self):
        self.assertEqual(item("Summer Research Internship 2027").validate(), [])

if __name__ == "__main__":
    unittest.main()
