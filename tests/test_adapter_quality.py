"""Regression tests for source-specific opportunity relevance and role parsing."""

import unittest

from scripts.scrapers.indeed import _is_job_detail_url
from scripts.scrapers.microsoft_careers import _is_internship_slug
from scripts.scrapers.himalayas import _is_internship_job as himalayas_is_internship
from scripts.scrapers.remotive import _is_internship_job as remotive_is_internship


class MicrosoftInternshipSlugTests(unittest.TestCase):
    def test_accepts_explicit_internship_tokens(self):
        self.assertTrue(_is_internship_slug("197039-research-intern-efficient-ai-united-states"))
        self.assertTrue(_is_internship_slug("197039-internship-opportunities-india"))

    def test_rejects_international_and_regular_roles(self):
        self.assertFalse(_is_internship_slug("197039-finance-director-international-emerging-markets"))
        self.assertFalse(_is_internship_slug("197039-senior-software-engineer-india"))


class IndeedJobDetailUrlTests(unittest.TestCase):
    def test_accepts_job_detail_urls_with_job_key(self):
        self.assertTrue(_is_job_detail_url("/viewjob?jk=abc123"))
        self.assertTrue(_is_job_detail_url("https://www.indeed.com/rc/clk?jk=xyz789"))

    def test_rejects_search_promo_salary_and_external_urls(self):
        self.assertFalse(_is_job_detail_url("/q-data-scientist-jobs.html"))
        self.assertFalse(_is_job_detail_url("/promo/resume?jk=abc123"))
        self.assertFalse(_is_job_detail_url("/career/data-scientist/salaries?jk=abc123"))
        self.assertFalse(_is_job_detail_url("https://example.com/viewjob?jk=abc123"))


class JobBoardTypeTests(unittest.TestCase):
    def test_himalayas_only_accepts_explicit_internships(self):
        self.assertTrue(himalayas_is_internship({"employmentType": "Internship", "title": "Research Intern"}))
        self.assertFalse(himalayas_is_internship({"employmentType": "Full-time", "title": "Principal Engineer"}))
        self.assertFalse(himalayas_is_internship({"title": "Principal ASIC Physical Design Engineer"}))

    def test_remotive_only_accepts_explicit_internships(self):
        self.assertTrue(remotive_is_internship({"job_type": "Internship", "title": "ML Intern"}))
        self.assertFalse(remotive_is_internship({"job_type": "Full-time", "title": "Software Engineer"}))
        self.assertFalse(remotive_is_internship({"title": "Payments Operations Specialist"}))


if __name__ == "__main__":
    unittest.main()
