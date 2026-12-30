"""Contract and classification tests for the Google and LinkedIn adapters."""

import sys
import types
import unittest
from unittest.mock import patch

from scripts.scrapers import google_careers, linkedin_jobs
from scripts.scrapers.base import ScrapeBlocked, ScrapeResult


class GoogleCareerClassificationTests(unittest.TestCase):
    def test_only_explicit_internship_titles_are_internships(self):
        self.assertEqual(google_careers._google_role_type("Software Engineering Intern"), "Internship")
        self.assertEqual(google_careers._google_role_type("PhD Student Researcher"), "Job")
        self.assertEqual(google_careers._google_role_type("Early Career Software Engineer"), "Job")


class LinkedInAdapterContractTests(unittest.TestCase):
    def test_http_429_is_reported_as_blocked_not_empty(self):
        response = types.SimpleNamespace(status_code=429, text="rate limited")
        with patch.object(linkedin_jobs, "_httpx_get", return_value=response):
            with self.assertRaises(ScrapeBlocked):
                linkedin_jobs.scrape_linkedin_jobs()

    def test_zero_cards_are_unverified_empty_not_successful_empty(self):
        response = types.SimpleNamespace(status_code=200, text="<html></html>")
        fake_scrapling = types.SimpleNamespace(Selector=lambda *args, **kwargs: types.SimpleNamespace(css=lambda selector: []))
        with patch.object(linkedin_jobs, "_httpx_get", return_value=response), patch.dict(sys.modules, {"scrapling": fake_scrapling}):
            result = linkedin_jobs.scrape_linkedin_jobs()
        self.assertIsInstance(result, ScrapeResult)
        self.assertEqual(result.outcome, "empty_unverified")
        self.assertFalse(result.pagination_complete)
        self.assertEqual(result.http_status, 200)

    def test_parsed_job_is_partial_without_pagination_proof(self):
        class Link:
            attrib = {"href": "/jobs/view/data-science-intern-12345"}
            text = "Data Science Intern"

        class Card:
            def css(self, selector):
                if "a[href*='/jobs/view/']" in selector:
                    return [Link()]
                if selector.startswith("h3"):
                    return [Link()]
                return []

        class Page:
            def css(self, selector):
                return [Card()] if selector.startswith(".base-card") else []

        response = types.SimpleNamespace(status_code=200, text="<html>job card</html>")
        fake_scrapling = types.SimpleNamespace(Selector=lambda *args, **kwargs: Page())
        with patch.object(linkedin_jobs, "_httpx_get", return_value=response), patch.dict(sys.modules, {"scrapling": fake_scrapling}):
            result = linkedin_jobs.scrape_linkedin_jobs()
        self.assertIsInstance(result, ScrapeResult)
        self.assertEqual(result.outcome, "partial")
        self.assertEqual(len(result.items), 1)
        self.assertFalse(result.pagination_complete)
        self.assertEqual(result.items[0].type, "Internship")


if __name__ == "__main__":
    unittest.main()
