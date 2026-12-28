"""USAJOBS official API adapter regression tests."""

import os
import unittest
from unittest.mock import patch

from scripts.scrapers import usajobs
from scripts.scrapers.base import ScrapeBlocked, ScrapeResult


class FakeResponse:
    def __init__(self, status_code, payload):
        self.status_code = status_code
        self._payload = payload

    def json(self):
        return self._payload


def job_entry(number, title="Student Intern - Data Science"):
    return {
        "MatchedObjectId": str(number),
        "MatchedObjectDescriptor": {
            "PositionID": f"USA-{number}",
            "PositionTitle": title,
            "PositionURI": f"https://www.usajobs.gov/GetJob/ViewDetails/{number}",
            "ApplyURI": [f"https://www.usajobs.gov/GetJob/ViewDetails/{number}?PostingChannelID=RESTAPI"],
            "OrganizationName": "National Aeronautics and Space Administration",
            "PositionLocationDisplay": "Washington, DC",
            "PositionLocation": [{"LocationName": "Washington, DC", "CountryCode": "United States"}],
            "ApplicationCloseDate": "2027-01-15T23:59:59Z",
            "PublicationStartDate": "2026-12-01T00:00:00Z",
            "RemoteIndicator": False,
            "QualificationSummary": "Current undergraduate students.",
            "UserArea": {"Details": {"WhoMayApply": {"Name": "United States Citizens"}}},
        },
    }


def payload(entries, total, pages):
    return {
        "SearchResult": {
            "SearchResultCount": len(entries),
            "SearchResultCountAll": total,
            "SearchResultItems": entries,
        },
        "UserArea": {"NumberOfPages": str(pages)},
    }


class USAJobsAdapterTests(unittest.TestCase):
    def test_requires_api_key_and_registered_user_agent(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "USAJOBS_API_KEY"):
                usajobs.scrape_usajobs()

    def test_paginates_all_pages_and_uses_application_close_date(self):
        responses = [
            FakeResponse(200, payload([job_entry(101)], 2, 2)),
            FakeResponse(200, payload([job_entry(102)], 2, 2)),
        ]
        calls = []

        def fake_get(url, **kwargs):
            calls.append(kwargs)
            return responses.pop(0)

        with patch.dict(os.environ, {
            "USAJOBS_API_KEY": "test-key",
            "USAJOBS_USER_AGENT": "test@example.org",
        }):
            with patch.object(usajobs, "_httpx_get", side_effect=fake_get):
                result = usajobs.scrape_usajobs()

        self.assertIsInstance(result, ScrapeResult)
        self.assertEqual(result.outcome, "ok")
        self.assertTrue(result.pagination_complete)
        self.assertEqual(result.pages_checked, 2)
        self.assertEqual(len(result.items), 2)
        self.assertEqual(result.items[0].deadline, "2027-01-15")
        self.assertNotEqual(result.items[0].deadline, "2026-12-01")
        self.assertEqual(calls[0]["params"]["Page"], 1)
        self.assertEqual(calls[1]["params"]["Page"], 2)
        self.assertEqual(calls[0]["headers"]["Authorization-Key"], "test-key")

    def test_zero_results_are_verified_only_with_complete_api_metadata(self):
        response = FakeResponse(200, payload([], 0, 1))
        with patch.dict(os.environ, {
            "USAJOBS_API_KEY": "test-key",
            "USAJOBS_USER_AGENT": "test@example.org",
        }):
            with patch.object(usajobs, "_httpx_get", return_value=response):
                result = usajobs.scrape_usajobs()
        self.assertEqual(result.outcome, "success_empty_verified")
        self.assertTrue(result.pagination_complete)
        self.assertEqual(result.result_count, 0)

    def test_http_403_is_blocked(self):
        response = FakeResponse(403, {})
        with patch.dict(os.environ, {
            "USAJOBS_API_KEY": "test-key",
            "USAJOBS_USER_AGENT": "test@example.org",
        }):
            with patch.object(usajobs, "_httpx_get", return_value=response):
                with self.assertRaises(ScrapeBlocked):
                    usajobs.scrape_usajobs()

    def test_missing_or_generic_detail_url_is_rejected(self):
        entry = job_entry(123)
        entry["MatchedObjectDescriptor"]["PositionURI"] = "https://www.usajobs.gov/"
        self.assertIsNone(usajobs._build_item(entry))


if __name__ == "__main__":
    unittest.main()
