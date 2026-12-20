"""Tests for the read-only catalogue quality audit."""

import importlib.util
import sys
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "audit_catalogue.py"
SPEC = importlib.util.spec_from_file_location("catalogue_audit", MODULE_PATH)
audit = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = audit
SPEC.loader.exec_module(audit)


def item(source, item_type, title, link, *, location="Online", mode="online", tags=None):
    return {
        "source": source,
        "type": item_type,
        "title": title,
        "link": link,
        "location": location,
        "location_mode": mode,
        "tags": tags or [],
    }


class CatalogueAuditTests(unittest.TestCase):
    def test_rejects_fastweb_category_page_and_wrong_type(self):
        report = audit.audit_items([
            item("Fastweb", "Internship", "Find Scholarships", "https://www.fastweb.com/college-scholarships")
        ])
        self.assertEqual(report["issue_counts"]["source_type_mismatch"], 1)
        self.assertEqual(report["issue_counts"]["non_detail_listing_url"], 1)

    def test_accepts_fastweb_individual_scholarship(self):
        report = audit.audit_items([
            item(
                "Fastweb",
                "Scholarship",
                "Example Scholarship",
                "https://www.fastweb.com/college-scholarships/scholarships/195827-example-scholarship",
                location="US",
                mode="unknown",
            )
        ])
        self.assertEqual(report["issue_count"], 0)

    def test_buddy4study_rejects_non_opportunity_pages(self):
        report = audit.audit_items([
            item("Buddy4Study", "Scholarship", "Career Test", "https://www.buddy4study.com/page/buddy4study-career-test", location="India", mode="unknown"),
        ])
        self.assertEqual(report["issue_counts"]["non_detail_listing_url"], 1)

    def test_flags_job_board_role_misclassified_as_internship(self):
        report = audit.audit_items([
            item("Himalayas", "Internship", "Principal ASIC Engineer", "https://himalayas.app/jobs/example")
        ])
        self.assertIn("job_board_internship_without_title_evidence", report["issue_counts"])

    def test_accepts_regular_job_from_job_board(self):
        report = audit.audit_items([
            item("Remotive", "Job", "Principal Engineer", "https://remotive.com/remote-jobs/example")
        ])
        self.assertEqual(report["issue_count"], 0)

    def test_flags_remote_offline_conflict_and_disabled_source(self):
        report = audit.audit_items([
            item("Remotive", "Job", "Remote Analyst", "https://remotive.com/remote-jobs/example", location="Offline", mode="offline", tags=["remote"]),
            item("Console.dev", "Certification", "Example Tool", "https://console.dev/tools/example"),
        ])
        self.assertIn("remote_tag_offline_mode", report["issue_counts"])
        self.assertIn("disabled_source_record", report["issue_counts"])

    def test_coursera_url_path_must_match_primary_type(self):
        report = audit.audit_items([
            item("Coursera", "Certification", "Python for Everybody", "https://www.coursera.org/specializations/python"),
            item("Coursera", "Course", "Google Data Analytics", "https://www.coursera.org/professional-certificates/google-data-analytics"),
        ])
        self.assertEqual(report["issue_counts"]["coursera_course_type_mismatch"], 1)
        self.assertEqual(report["issue_counts"]["coursera_certificate_type_mismatch"], 1)

    def test_duplicate_links_are_reported(self):
        url = "https://example.com/opportunity"
        report = audit.audit_items([
            item("Source A", "Event", "First", url),
            item("Source B", "Event", "Second", url),
        ])
        self.assertEqual(report["issue_counts"]["duplicate_link"], 1)


if __name__ == "__main__":
    unittest.main()
