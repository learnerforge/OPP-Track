"""Tests for the conservative v1 to v2 migration."""
import unittest

from scripts.migrate_v1_to_v2 import migrate_record

def legacy(**overrides):
    record = {
        "title": "Example Student Hackathon",
        "type": "Hackathon",
        "source": "Official organiser",
        "link": "https://example.org/events/hackathon",
        "deadline": "2027-01-15",
        "eligibility": "Students",
        "tags": ["AI", "Machine Learning", "Robotics"],
        "location": "Nagpur, Maharashtra, India",
        "organizer": "Example Org",
        "fingerprint": "abc123456789",
        "date_added": "2026-10-21",
        "prize_pool": "₹50,000",
    }
    record.update(overrides)
    return record

class V1ToV2MigrationTests(unittest.TestCase):
    def test_migration_preserves_source_and_does_not_invent_event_or_registration_dates(self):
        migrated, review = migrate_record(legacy(), 0)
        self.assertIsNone(review)
        self.assertEqual(migrated["category"], "Hackathon")
        self.assertEqual(migrated["dates"]["application_deadline"], "2027-01-15")
        self.assertIsNone(migrated["dates"]["start_at"])
        self.assertIsNone(migrated["urls"]["registration"])
        self.assertEqual(migrated["cost"]["type"], "Unknown")
        self.assertEqual(migrated["verification"]["status"], "NeedsReview")
        self.assertEqual(migrated["verification"]["first_seen_at"], "2026-10-21")
        self.assertIsNone(migrated["verification"]["last_seen_at"])

    def test_category_aliases_are_migrated_without_coercion(self):
        for old_type, expected in (
            ("Scholarship", "Scholarship"),
            ("Fellowship", "Fellowship"),
            ("Event", "Event"),
        ):
            with self.subTest(old_type=old_type):
                migrated, review = migrate_record(legacy(type=old_type), 0)
                self.assertIsNone(review)
                self.assertEqual(migrated["category"], expected)

    def test_unknown_category_goes_to_review(self):
        migrated, review = migrate_record(legacy(type="Miscellaneous"), 0)
        self.assertIsNone(migrated)
        self.assertIn("unknown category", review["reasons"][0])

    def test_missing_source_link_goes_to_review(self):
        migrated, review = migrate_record(legacy(link=""), 0)
        self.assertIsNone(migrated)
        self.assertIn("source link", " ".join(review["reasons"]))

    def test_online_mode_is_preserved_without_a_physical_venue(self):
        migrated, review = migrate_record(legacy(location="Online"), 0)
        self.assertIsNone(review)
        self.assertEqual(migrated["location"]["mode"], "Online")
        self.assertIsNone(migrated["location"]["venue"])

    def test_known_non_opportunity_source_pages_go_to_review(self):
        cases = (
            legacy(source="NASA Internships", title="[NASA] Frequently Asked Questions"),
            legacy(source="Mitacs", title="[Mitacs] Program Details"),
            legacy(source="Handshake", title="[Handshake] Your Privacy Choices"),
            legacy(source="SimplifyJobs", title="[SimplifyJobs] See 782 more closed roles", link="https://github.com/SimplifyJobs/Summer2027-Internships/blob/dev/README-Inactive.md"),
        )
        for record in cases:
            with self.subTest(title=record["title"]):
                migrated, review = migrate_record(record, 0)
                self.assertIsNone(migrated)
                self.assertTrue(review["reasons"])

    def test_blank_deadline_is_not_assumed_to_be_rolling(self):
        migrated, review = migrate_record(legacy(deadline=""), 0)
        self.assertIsNone(review)
        self.assertIsNone(migrated["dates"]["application_deadline"])
        self.assertEqual(migrated["dates"]["deadline_type"], "NotAnnounced")

if __name__ == "__main__":
    unittest.main()
