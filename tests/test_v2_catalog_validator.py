"""Tests for strict v2 catalogue validation."""
import unittest

from scripts.validate_v2_catalog import validate_catalog

def valid_record(record_id="example-event-0001"):
    return {
        "schema_version": 2,
        "id": record_id,
        "title": "Example AI Workshop",
        "summary": None,
        "category": "Event",
        "format": "Workshop",
        "topics": ["AI"],
        "organizer": "Example Org",
        "source": {"name": "Official organiser", "url": "https://example.org/event", "record_id": None},
        "urls": {"canonical": "https://example.org/event", "registration": "https://example.org/register", "organizer": None},
        "dates": {
            "start_at": "2027-01-15T09:00:00+05:30",
            "end_at": "2027-01-15T17:00:00+05:30",
            "registration_opens_at": None,
            "application_deadline": None,
            "deadline_type": "NotAnnounced",
            "timezone": "Asia/Kolkata",
        },
        "location": {
            "mode": "InPerson", "venue": "Example Hall", "city": "Hyderabad",
            "state": "Telangana", "country": "India", "latitude": None, "longitude": None,
        },
        "cost": {"type": "Unknown", "amount": None, "currency": None, "note": None},
        "eligibility": {"student_only": None, "education_levels": [], "regions": [], "description": None},
        "registration_status": "Unknown",
        "verification": {
            "status": "Verified", "first_seen_at": "2026-12-19T10:00:00Z",
            "last_seen_at": "2026-12-19T10:00:00Z", "last_verified_at": "2026-12-19T10:00:00Z",
            "method": "official_page", "confidence": 1.0, "notes": [],
        },
        "tags": [],
    }

class V2CatalogValidatorTests(unittest.TestCase):
    def test_valid_record_passes(self):
        self.assertEqual(validate_catalog([valid_record()]), [])

    def test_date_only_source_dates_and_unknown_last_seen_are_valid(self):
        item = valid_record()
        item["dates"]["application_deadline"] = "2027-01-15"
        item["verification"]["first_seen_at"] = "2026-10-21"
        item["verification"]["last_seen_at"] = None
        self.assertEqual(validate_catalog([item]), [])

    def test_unknown_category_fails(self):
        item = valid_record()
        item["category"] = "Miscellaneous"
        self.assertTrue(any("invalid category" in e for e in validate_catalog([item])))

    def test_missing_provenance_fails(self):
        item = valid_record()
        item["source"]["url"] = ""
        self.assertTrue(any("source.url" in e for e in validate_catalog([item])))

    def test_unknown_deadline_is_not_rolling(self):
        item = valid_record()
        item["dates"]["application_deadline"] = None
        item["dates"]["deadline_type"] = "Rolling"
        self.assertEqual(validate_catalog([item]), [])

    def test_end_before_start_fails(self):
        item = valid_record()
        item["dates"]["end_at"] = "2027-01-14T17:00:00+05:30"
        self.assertTrue(any("end_at cannot precede" in e for e in validate_catalog([item])))

    def test_duplicate_ids_fail(self):
        self.assertTrue(any("duplicate id" in e for e in validate_catalog([valid_record(), valid_record()])))

    def test_online_record_cannot_claim_physical_venue(self):
        item = valid_record()
        item["location"]["mode"] = "Online"
        self.assertTrue(any("physical venue" in e for e in validate_catalog([item])))

if __name__ == "__main__":
    unittest.main()
