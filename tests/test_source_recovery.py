"""Tests for last-known-good retention after scraper failures."""

import importlib.util
import sys
import unittest
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "scrapers" / "base.py"
SPEC = importlib.util.spec_from_file_location("scraper_base_for_tests", MODULE_PATH)
scraper_base = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = scraper_base
SPEC.loader.exec_module(scraper_base)
next_missing_run_count = scraper_base.next_missing_run_count
classify_scrape_result = scraper_base.classify_scrape_result
preserve_last_known_fields = scraper_base.preserve_last_known_fields
ScrapeItem = scraper_base.ScrapeItem
ScrapeEmptyVerified = scraper_base.ScrapeEmptyVerified
ScrapeResult = scraper_base.ScrapeResult


class SourceRecoveryTest(unittest.TestCase):
    def test_empty_adapter_result_is_unverified_not_success(self):
        self.assertEqual(classify_scrape_result([]), "empty_unverified")

    def test_nonempty_adapter_result_is_success(self):
        self.assertEqual(classify_scrape_result([object()]), "ok")

    def test_verified_empty_requires_auditable_evidence(self):
        result = ScrapeEmptyVerified(
            evidence="Fetched and parsed the complete listing page; zero eligible records.",
            pages_checked=1,
            status_code=200,
            parser_version="v1",
            pagination_complete=True,
            result_count=0,
            selector_evidence="API total=0; has_more=false; selector matched zero opportunity nodes",
        )
        self.assertEqual(result.pages_checked, 1)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.parser_version, "v1")

    def test_verified_empty_rejects_missing_or_invalid_evidence(self):
        with self.assertRaises(ValueError):
            ScrapeEmptyVerified(evidence="", pages_checked=1, status_code=200, parser_version="v1", pagination_complete=True, result_count=0, selector_evidence="API total=0")
        with self.assertRaises(ValueError):
            ScrapeEmptyVerified(evidence="No results", pages_checked=0, status_code=200, parser_version="v1", pagination_complete=True, result_count=0, selector_evidence="API total=0")
        with self.assertRaises(ValueError):
            ScrapeEmptyVerified(evidence="No results", pages_checked=1, status_code=403, parser_version="v1", pagination_complete=True, result_count=0, selector_evidence="API total=0")


    def test_verified_empty_rejects_incomplete_pagination(self):
        with self.assertRaisesRegex(ValueError, "pagination completion"):
            ScrapeEmptyVerified(
                evidence="HTTP 200 but pagination state unknown",
                pages_checked=1,
                status_code=200,
                parser_version="v1",
                pagination_complete=False,
                result_count=0,
                selector_evidence="zero cards",
            )

    def test_verified_empty_rejects_nonzero_result_count(self):
        with self.assertRaisesRegex(ValueError, "result_count"):
            ScrapeEmptyVerified(
                evidence="contradictory count",
                pages_checked=1,
                status_code=200,
                parser_version="v1",
                pagination_complete=True,
                result_count=1,
                selector_evidence="API total=1",
            )

    def test_common_scrape_result_contract_accepts_evidence_backed_empty(self):
        result = ScrapeResult(
            items=[],
            outcome="success_empty_verified",
            http_status=200,
            pages_checked=2,
            pagination_complete=True,
            parser_version="api-v2",
            selector_evidence="items=[]; total=0; next_cursor=null",
            evidence="Fetched both pages and source metadata confirms total=0",
            result_count=0,
        )
        self.assertEqual(result.outcome, "success_empty_verified")
        self.assertTrue(result.pagination_complete)

    def test_common_scrape_result_rejects_unproven_empty(self):
        with self.assertRaisesRegex(ValueError, "complete pagination"):
            ScrapeResult(
                items=[],
                outcome="success_empty_verified",
                http_status=200,
                pages_checked=1,
                pagination_complete=False,
                parser_version="v1",
                selector_evidence="no cards",
                evidence="HTTP 200",
                result_count=0,
            )

    def test_common_scrape_result_rejects_empty_ok(self):
        with self.assertRaisesRegex(ValueError, "empty result"):
            ScrapeResult(items=[], outcome="ok")

    def test_common_scrape_result_accepts_legacy_nonempty_items(self):
        result = ScrapeResult(items=[object()], outcome="ok")
        self.assertEqual(len(result.items), 1)

    def test_verified_empty_advances_missing_lifecycle(self):
        # Verified absence is not an unavailable source; the normal three-run
        # lifecycle can retire records that the source has genuinely removed.
        self.assertEqual(next_missing_run_count("Example Source", 1, set()), 2)

    def test_unavailable_source_does_not_advance_missing_counter(self):
        self.assertEqual(
            next_missing_run_count("NPTEL", 2, {"NPTEL", "SWAYAM"}),
            2,
        )

    def test_unavailable_source_matching_is_case_insensitive(self):
        self.assertEqual(
            next_missing_run_count("sWaYaM", 1, {"SWAYAM"}),
            1,
        )

    def test_successful_source_advances_missing_counter(self):
        self.assertEqual(next_missing_run_count("Devpost", 0, {"NPTEL"}), 1)

    def test_empty_unverified_source_does_not_advance_missing_counter(self):
        self.assertEqual(
            next_missing_run_count("Fastweb", 2, {"Fastweb", "Indeed"}),
            2,
        )

    def test_partial_source_does_not_advance_missing_counter(self):
        self.assertEqual(
            next_missing_run_count("Himalayas", 2, {"Himalayas"}),
            2,
        )

    def test_empty_new_fields_preserve_last_known_verified_values(self):
        old = ScrapeItem(
            title="Research Internship",
            type="Internship",
            source="Example Source",
            link="https://example.org/opportunity",
            deadline="2027-01-15",
            eligibility="India; undergraduate students",
            tags=["AI", "Research"],
            notes="Prior source evidence",
            location="Hyderabad",
            location_mode="offline",
            organizer="Example University",
            prize_pool="₹50,000",
            participants="Teams of 2",
            duration="8 weeks",
        )
        new = ScrapeItem(
            title="Research Internship",
            type="Job",
            source="Example Source",
            link="https://example.org/opportunity",
            deadline="",
            eligibility="",
            tags=["AI", "ML"],
            notes="",
            location="Various",
            location_mode="unknown",
            organizer="",
            prize_pool="",
            participants="",
            duration="",
        )
        merged = preserve_last_known_fields(new, old)
        self.assertEqual(merged.type, "Job")
        self.assertEqual(merged.deadline, "2027-01-15")
        self.assertEqual(merged.eligibility, "India; undergraduate students")
        self.assertEqual(merged.location, "Hyderabad")
        self.assertEqual(merged.location_mode, "offline")
        self.assertEqual(merged.organizer, "Example University")
        self.assertEqual(merged.prize_pool, "₹50,000")
        self.assertEqual(merged.participants, "Teams of 2")
        self.assertEqual(merged.duration, "8 weeks")
        self.assertEqual(merged.notes, "Prior source evidence")
        self.assertEqual(merged.tags, ["AI", "Research", "ML"])

    def test_missing_counter_is_clamped_to_non_negative(self):
        self.assertEqual(next_missing_run_count("Devpost", -5, set()), 1)


if __name__ == "__main__":
    unittest.main()
