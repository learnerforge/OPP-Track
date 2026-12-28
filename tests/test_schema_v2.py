"""Tests for the structured geography and participation schema."""

import unittest

from scripts.scrapers.base import ScrapeItem, preserve_last_known_fields


def make_item(**kwargs):
    values = {
        "title": "Student AI Internship",
        "type": "Internship",
        "source": "Fixture",
        "link": "https://example.test/opportunities/1",
        "deadline": "",
        "eligibility": "Undergraduate students",
        "tags": [],
        "location": "Remote",
    }
    values.update(kwargs)
    return ScrapeItem(**values)


class SchemaV2Tests(unittest.TestCase):
    def test_legacy_mode_and_location_are_normalized_to_canonical_mode(self):
        item = make_item(location_mode="Online")
        self.assertEqual(item.participation_mode, "online")
        self.assertEqual(item.location_mode, "online")

    def test_remote_text_can_infer_mode_without_corrupting_geography_fields(self):
        item = make_item(country="India", state="Telangana", city="Hyderabad", venue="")
        self.assertEqual(item.participation_mode, "online")
        self.assertEqual(item.country, "India")
        self.assertEqual(item.city, "Hyderabad")
        self.assertEqual(item.location, "Remote")

    def test_missing_mode_and_geography_remain_unknown_not_offline(self):
        item = make_item(location="Not specified")
        self.assertEqual(item.participation_mode, "unknown")
        self.assertEqual(item.location_mode, "unknown")
        self.assertEqual(item.country, "")
        self.assertEqual(item.eligibility_regions, [])

    def test_eligibility_regions_are_normalized_and_deduplicated(self):
        item = make_item(eligibility_regions=["India", " India ", "United States", ""])
        self.assertEqual(item.eligibility_regions, ["India", "United States"])

    def test_merge_preserves_last_known_geography_and_mode(self):
        old = make_item(
            participation_mode="offline",
            location_mode="offline",
            country="India",
            state="Telangana",
            city="Hyderabad",
            venue="MGIT",
            eligibility_regions=["India"],
        )
        new = make_item(
            participation_mode="unknown",
            location_mode="unknown",
            country="",
            state="",
            city="",
            venue="",
            eligibility_regions=["Telangana"],
        )
        merged = preserve_last_known_fields(new, old)
        self.assertEqual(merged.participation_mode, "offline")
        self.assertEqual(merged.location_mode, "offline")
        self.assertEqual(merged.country, "India")
        self.assertEqual(merged.venue, "MGIT")
        self.assertEqual(merged.eligibility_regions, ["India", "Telangana"])

    def test_serialized_record_contains_schema_v2_fields(self):
        payload = make_item().to_dict()
        self.assertIn("participation_mode", payload)
        self.assertIn("country", payload)
        self.assertIn("eligibility_regions", payload)


if __name__ == "__main__":
    unittest.main()
