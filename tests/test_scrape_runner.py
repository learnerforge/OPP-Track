"""Tests for evidence-aware scraper orchestration."""

import unittest

from scripts.scrapers.base import ScrapeResult
from scripts.scrapers.run_all import run_scraper


class ScrapeRunnerTests(unittest.TestCase):
    def test_success_without_pagination_proof_is_downgraded_to_partial(self):
        result = ScrapeResult(
            items=[object()],
            outcome="ok",
            http_status=200,
            pages_checked=1,
            pagination_complete=False,
            parser_version="test-v1",
            selector_evidence="one page parsed",
        )
        items, health = run_scraper("fixture", lambda: result, retries=0)
        self.assertEqual(len(items), 1)
        self.assertEqual(health["status"], "partial")
        self.assertFalse(health["pagination_complete"])

    def test_evidence_backed_verified_empty_is_not_downgraded(self):
        result = ScrapeResult(
            items=[],
            outcome="success_empty_verified",
            http_status=200,
            pages_checked=1,
            pagination_complete=True,
            parser_version="test-v1",
            selector_evidence="total=0; has_more=false",
            evidence="source explicitly reports zero total",
            result_count=0,
        )
        items, health = run_scraper("fixture", lambda: result, retries=0)
        self.assertEqual(items, [])
        self.assertEqual(health["status"], "success_empty_verified")

    def test_legacy_empty_list_remains_unverified(self):
        items, health = run_scraper("legacy", lambda: [], retries=0)
        self.assertEqual(items, [])
        self.assertEqual(health["status"], "empty_unverified")
        self.assertEqual(health["parser_version"], "legacy-uninstrumented")


if __name__ == "__main__":
    unittest.main()
