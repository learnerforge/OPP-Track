"""Regression tests for the scraper audit baseline gate."""

import unittest

from scripts.check_scraper_audit_baseline import compare_reports


def module(path, risk, silent=0, contract=False):
    return {
        "path": path,
        "risk": risk,
        "silent_empty_returns": silent,
        "typed_outcome_contract": contract,
        "adapter_functions": ["scrape_example"],
    }


class ScraperAuditBaselineTests(unittest.TestCase):
    def test_unchanged_existing_debt_is_allowed(self):
        baseline = {"modules": [module("scripts/scrapers/old.py", "high", 2)]}
        current = {"modules": [module("scripts/scrapers/old.py", "high", 2)]}
        self.assertEqual(compare_reports(current, baseline), [])

    def test_new_adapter_must_be_instrumented(self):
        baseline = {"modules": []}
        current = {"modules": [module("scripts/scrapers/new.py", "legacy-uninstrumented")]}
        errors = compare_reports(current, baseline)
        self.assertTrue(any("new adapter must use" in error for error in errors))

    def test_new_silent_empty_return_is_rejected(self):
        baseline = {"modules": []}
        current = {"modules": [module("scripts/scrapers/new.py", "instrumented", 1, True)]}
        errors = compare_reports(current, baseline)
        self.assertTrue(any("silent-empty" in error for error in errors))

    def test_existing_adapter_cannot_add_silent_empty_returns(self):
        baseline = {"modules": [module("scripts/scrapers/old.py", "high", 1)]}
        current = {"modules": [module("scripts/scrapers/old.py", "high", 2)]}
        errors = compare_reports(current, baseline)
        self.assertTrue(any("increased" in error for error in errors))

    def test_existing_adapter_cannot_lose_contract(self):
        baseline = {"modules": [module("scripts/scrapers/old.py", "instrumented", 0, True)]}
        current = {"modules": [module("scripts/scrapers/old.py", "legacy-uninstrumented")]}
        errors = compare_reports(current, baseline)
        self.assertTrue(any("removed" in error for error in errors))

    def test_existing_adapter_cannot_worsen_risk(self):
        baseline = {"modules": [module("scripts/scrapers/old.py", "legacy-uninstrumented")]}
        current = {"modules": [module("scripts/scrapers/old.py", "high", 1)]}
        errors = compare_reports(current, baseline)
        self.assertTrue(any("risk worsened" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
