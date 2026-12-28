"""Tests for the dependency-free scraper AST audit."""

import unittest
from pathlib import Path

from scripts.audit_scraper_adapters import inspect_source


class ScraperAuditTests(unittest.TestCase):
    def test_detects_empty_list_return_from_broad_exception_handler(self):
        source = """
def scrape_example():
    items = []
    try:
        return items
    except Exception:
        return items
"""
        result = inspect_source(Path("example.py"), source)
        self.assertEqual(result["adapter_functions"], ["scrape_example"])
        self.assertEqual(result["silent_empty_returns"], 1)
        self.assertEqual(result["generic_exception_handlers"], 1)
        self.assertEqual(result["risk"], "high")

    def test_detects_typed_outcome_contract(self):
        source = """
def scrape_example():
    return ScrapeResult(items=[item], outcome="ok")
"""
        result = inspect_source(Path("example.py"), source)
        self.assertTrue(result["typed_outcome_contract"])
        self.assertEqual(result["risk"], "instrumented")

    def test_reports_syntax_errors_without_crashing(self):
        result = inspect_source(Path("broken.py"), "def scrape_broken(:\n")
        self.assertIsNotNone(result["parse_error"])
        self.assertEqual(result["risk"], "critical")


if __name__ == "__main__":
    unittest.main()
