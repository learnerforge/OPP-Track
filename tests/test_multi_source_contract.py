"""Contract tests for the registry-driven multi-source adapters."""

import unittest
from unittest.mock import patch
import sys
import types

from scripts.scrapers import multi_source
from scripts.scrapers.base import ScrapeBlocked, ScrapePartial, ScrapeResult


class FakeResponse:
    def __init__(self, status_code=200, payload=None, text=""):
        self.status_code = status_code
        self._payload = payload
        self.text = text

    def json(self):
        if isinstance(self._payload, Exception):
            raise self._payload
        return self._payload


def api_source():
    return {
        "id": "fixture",
        "name": "Fixture Source",
        "url": "https://example.test/api/opportunities",
        "type": "hackathon",
        "scrape_method": "api",
        "parser_version": "fixture-v1",
    }


class MultiSourceOutcomeTests(unittest.TestCase):
    def test_http_403_is_blocked_not_empty(self):
        with patch.object(multi_source, "_httpx_get", return_value=FakeResponse(403, {}, "Forbidden")):
            with self.assertRaises(ScrapeBlocked) as raised:
                multi_source._scrape_api(api_source())
        self.assertEqual(raised.exception.status, 403)

    def test_unknown_api_shape_is_partial_not_empty(self):
        with patch.object(multi_source, "_httpx_get", return_value=FakeResponse(200, {"message": "ok"})):
            with self.assertRaises(ScrapePartial) as raised:
                multi_source._scrape_api(api_source())
        self.assertIn("response shape", str(raised.exception))
        self.assertEqual(raised.exception.status_code, 200)

    def test_empty_api_collection_without_pagination_evidence_is_unverified(self):
        with patch.object(multi_source, "_httpx_get", return_value=FakeResponse(200, {"items": []})):
            with self.assertRaises(ScrapePartial) as raised:
                multi_source._scrape_api(api_source())
        self.assertIn("without explicit total=0 and end-of-pagination evidence", str(raised.exception))

    def test_explicit_zero_total_and_end_cursor_is_verified_empty(self):
        payload = {"items": [], "total": 0, "has_more": False}
        with patch.object(multi_source, "_httpx_get", return_value=FakeResponse(200, payload)):
            result = multi_source._scrape_api(api_source())
        self.assertIsInstance(result, ScrapeResult)
        self.assertEqual(result.outcome, "success_empty_verified")
        self.assertTrue(result.pagination_complete)
        self.assertEqual(result.result_count, 0)
        self.assertEqual(result.http_status, 200)

    def test_nonempty_api_with_explicit_end_returns_evidence_result(self):
        payload = {
            "items": [{"title": "Open AI Hackathon", "url": "https://example.test/hackathon/1"}],
            "total": 1,
            "has_more": False,
        }
        with patch.object(multi_source, "_httpx_get", return_value=FakeResponse(200, payload)):
            result = multi_source._scrape_api(api_source())
        self.assertIsInstance(result, ScrapeResult)
        self.assertEqual(result.outcome, "ok")
        self.assertTrue(result.pagination_complete)
        self.assertEqual(result.pages_checked, 1)
        self.assertEqual(result.result_count, 1)

    def test_nonempty_api_with_next_page_is_partial(self):
        payload = {
            "items": [{"title": "Open AI Hackathon", "url": "https://example.test/hackathon/1"}],
            "has_more": True,
        }
        with patch.object(multi_source, "_httpx_get", return_value=FakeResponse(200, payload)):
            with self.assertRaises(ScrapePartial) as raised:
                multi_source._scrape_api(api_source())
        self.assertEqual(len(raised.exception.items), 1)
        self.assertFalse(raised.exception.pagination_complete)

    def test_http_html_zero_selector_matches_is_partial(self):
        source = {
            "id": "fixture",
            "name": "Fixture Source",
            "url": "https://example.test/list",
            "type": "hackathon",
            "scrape_method": "httpx",
            "selectors": {"item": ".opportunity-card"},
        }
        response = FakeResponse(200, None, "<html><body><main>New page layout</main></body></html>")
        fake_scrapling = types.ModuleType("scrapling")
        class EmptySelector:
            def __init__(self, html, url=None):
                pass
            def css(self, selector):
                return []
        fake_scrapling.Selector = EmptySelector
        with patch.dict(sys.modules, {"scrapling": fake_scrapling}):
            with patch.object(multi_source, "_httpx_get", return_value=response):
                with self.assertRaises(ScrapePartial) as raised:
                    multi_source._scrape_httpx(source)
        self.assertIn("matched zero cards", str(raised.exception))
        self.assertEqual(raised.exception.status_code, 200)

    def test_html_adapter_requires_a_card_selector(self):
        source = {
            "id": "fixture",
            "name": "Fixture Source",
            "url": "https://example.test/list",
            "type": "hackathon",
            "scrape_method": "httpx",
            "selectors": {},
        }
        with self.assertRaisesRegex(ValueError, "Missing required item/card selector"):
            multi_source._scrape_httpx(source)

    def test_registry_supports_all_nine_canonical_opportunity_types(self):
        expected = {
            "hackathon": "Hackathon",
            "competition": "Competition",
            "event": "Event",
            "internship": "Internship",
            "job": "Job",
            "scholarship": "Scholarship",
            "fellowship": "Fellowship",
            "course": "Course",
            "certification": "Certification",
        }
        for source_type, primary_type in expected.items():
            with self.subTest(source_type=source_type):
                self.assertEqual(multi_source._TYPE_MAP[source_type], primary_type)

    def test_unsupported_scrape_method_is_configuration_error(self):
        source = {**api_source(), "scrape_method": "unknown"}
        with self.assertRaisesRegex(ValueError, "Unsupported scrape_method"):
            multi_source.scrape_source(source)


if __name__ == "__main__":
    unittest.main()
