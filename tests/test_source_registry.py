"""Source registry metadata and pause-state invariants."""

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class SourceRegistryTests(unittest.TestCase):
    def test_registry_count_matches_actual_entries(self):
        payload = json.loads((ROOT / "scripts/scrapers/sources.json").read_text(encoding="utf-8"))
        self.assertEqual(payload["total_sources"], len(payload["sources"]))

    def test_expired_sih_registry_adapter_is_disabled(self):
        payload = json.loads((ROOT / "scripts/scrapers/sources.json").read_text(encoding="utf-8"))
        sih = next(source for source in payload["sources"] if source["id"] == "sih")
        self.assertIs(sih["enabled"], False)
        self.assertIn("2027", sih["disabled_reason"])

    def test_expired_sih_records_are_removed_from_next_candidate(self):
        payload = json.loads((ROOT / "data/retired_sources.json").read_text(encoding="utf-8"))
        policy = next(source for source in payload["sources"] if source["source"] == "Smart India Hackathon")
        self.assertIs(policy["remove_from_catalogue"], True)
        self.assertEqual(policy["issue"], 25)


if __name__ == "__main__":
    unittest.main()
