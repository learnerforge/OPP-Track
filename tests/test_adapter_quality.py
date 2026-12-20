"""Dependency-free regression tests for source parsing and relevance rules."""

import importlib.util
import sys
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "scrapers" / "base.py"
SPEC = importlib.util.spec_from_file_location("adapter_quality_base", MODULE_PATH)
base = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = base
SPEC.loader.exec_module(base)

is_internship_slug = base.is_internship_slug
is_explicit_internship = base.is_explicit_internship
is_indeed_job_detail_url = base.is_indeed_job_detail_url
is_linkedin_job_detail_url = base.is_linkedin_job_detail_url
infer_location_mode = base.infer_location_mode
classify_location = base.classify_location
classify_job_type = base.classify_job_type
coursera_primary_type = base.coursera_primary_type
is_fastweb_scholarship_detail_url = base.is_fastweb_scholarship_detail_url
buddy4study_primary_type = base.buddy4study_primary_type
ScrapePartial = base.ScrapePartial


class OpportunityTypeTests(unittest.TestCase):
    def test_job_boards_distinguish_jobs_from_internships(self):
        self.assertEqual(classify_job_type("Research Intern", "Internship"), "Internship")
        self.assertEqual(classify_job_type("Research Intern", "Full-time"), "Job")
        self.assertEqual(classify_job_type("Principal ASIC Engineer", "Full-time"), "Job")
        self.assertEqual(classify_job_type("Payments Operations Specialist"), "Job")

    def test_coursera_maps_courses_and_certificates_separately(self):
        self.assertEqual(coursera_primary_type("PROFESSIONAL_CERTIFICATE"), "Certification")
        self.assertEqual(coursera_primary_type("COURSE"), "Course")
        self.assertEqual(coursera_primary_type("SPECIALIZATION"), "Course")
        self.assertEqual(coursera_primary_type("GUIDED_PROJECT"), "Course")
        self.assertIsNone(coursera_primary_type("DEGREE"))


class ScholarshipSourceUrlTests(unittest.TestCase):
    def test_fastweb_requires_individual_scholarship_detail_url(self):
        self.assertTrue(is_fastweb_scholarship_detail_url(
            "https://www.fastweb.com/college-scholarships/scholarships/195827-example-scholarship"
        ))
        self.assertFalse(is_fastweb_scholarship_detail_url("https://www.fastweb.com/"))
        self.assertFalse(is_fastweb_scholarship_detail_url("https://www.fastweb.com/college-scholarships"))

    def test_buddy4study_accepts_scholarships_and_fellowships_only(self):
        self.assertEqual(buddy4study_primary_type("/scholarship/example-award"), "Scholarship")
        self.assertEqual(buddy4study_primary_type("/fellowship/example-research"), "Fellowship")
        self.assertEqual(buddy4study_primary_type("/grant/example-award"), "Scholarship")
        self.assertEqual(buddy4study_primary_type("/page/example-scholarship-program"), "Scholarship")
        self.assertIsNone(buddy4study_primary_type("/page/buddy4study-career-test"))
        self.assertIsNone(buddy4study_primary_type("/collegeboard"))


class MicrosoftInternshipSlugTests(unittest.TestCase):
    def test_accepts_explicit_internship_tokens(self):
        self.assertTrue(is_internship_slug("197039-research-intern-efficient-ai-united-states"))
        self.assertTrue(is_internship_slug("197039-internship-opportunities-india"))

    def test_rejects_international_and_regular_roles(self):
        self.assertFalse(is_internship_slug("197039-finance-director-international-emerging-markets"))
        self.assertFalse(is_internship_slug("197039-senior-software-engineer-india"))


class IndeedJobDetailUrlTests(unittest.TestCase):
    def test_accepts_job_detail_urls_with_job_key(self):
        self.assertTrue(is_indeed_job_detail_url("/viewjob?jk=abc123"))
        self.assertTrue(is_indeed_job_detail_url("https://www.indeed.com/rc/clk?jk=xyz789"))

    def test_rejects_search_promo_salary_and_external_urls(self):
        self.assertFalse(is_indeed_job_detail_url("/q-data-scientist-jobs.html"))
        self.assertFalse(is_indeed_job_detail_url("/promo/resume?jk=abc123"))
        self.assertFalse(is_indeed_job_detail_url("/career/data-scientist/salaries?jk=abc123"))
        self.assertFalse(is_indeed_job_detail_url("https://example.com/viewjob?jk=abc123"))


class LinkedInJobDetailUrlTests(unittest.TestCase):
    def test_accepts_individual_job_detail_urls(self):
        self.assertTrue(is_linkedin_job_detail_url("/jobs/view/data-science-intern-12345"))
        self.assertTrue(is_linkedin_job_detail_url("https://www.linkedin.com/jobs/view/12345/"))

    def test_rejects_generic_search_and_external_urls(self):
        self.assertFalse(is_linkedin_job_detail_url("/jobs/search/?keywords=intern"))
        self.assertFalse(is_linkedin_job_detail_url("/company/example/"))
        self.assertFalse(is_linkedin_job_detail_url("https://example.com/jobs/view/12345"))


class LocationModeTests(unittest.TestCase):
    def test_city_or_country_is_not_physical_attendance_evidence(self):
        self.assertEqual(infer_location_mode("Hyderabad, India"), "unknown")
        self.assertEqual(infer_location_mode("Open to university students in India"), "unknown")

    def test_university_audience_is_not_offline_venue_evidence(self):
        self.assertEqual(classify_location("Opportunity for university students"), "Unknown")
        self.assertEqual(classify_location("IIT students are eligible"), "Unknown")

    def test_explicit_venue_is_offline(self):
        self.assertEqual(infer_location_mode("In-person event at the auditorium"), "offline")
        self.assertEqual(infer_location_mode("Offline"), "offline")
        self.assertEqual(classify_location("Offline"), "Offline")
        self.assertEqual(classify_location("Event venue: auditorium"), "Offline")


class JobBoardTypeTests(unittest.TestCase):
    def test_himalayas_only_accepts_explicit_internships(self):
        self.assertTrue(is_explicit_internship("Research Intern", "Internship"))
        self.assertFalse(is_explicit_internship("Principal Engineer", "Full-time"))
        self.assertFalse(is_explicit_internship("Principal ASIC Physical Design Engineer"))

    def test_partial_scan_carries_its_observed_items(self):
        observed = [object()]
        outcome = ScrapePartial(observed, "page cap")
        self.assertIs(outcome.items, observed)
        self.assertIn("page cap", str(outcome))

    def test_remotive_only_accepts_explicit_internships(self):
        self.assertTrue(is_explicit_internship("ML Intern", "Internship"))
        self.assertFalse(is_explicit_internship("Software Engineer", "Full-time"))
        self.assertFalse(is_explicit_internship("Payments Operations Specialist"))
        self.assertFalse(is_explicit_internship("International Sales Director"))


if __name__ == "__main__":
    unittest.main()
