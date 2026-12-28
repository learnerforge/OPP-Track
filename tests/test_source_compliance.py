"""Tests for the source redistribution approval gate."""

import json
import tempfile
import unittest
from pathlib import Path

from scripts.audit_source_compliance import active_source_ids, audit


class SourceComplianceTests(unittest.TestCase):
    def test_active_sources_include_builtin_and_enabled_registry_sources(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "scripts" / "scrapers").mkdir(parents=True)
            (root / "data").mkdir()
            (root / "scripts" / "scrapers" / "run_all.py").write_text(
                'SCRAPERS = {\n    "alpha": ("Alpha", scrape_alpha),\n}\n',
                encoding="utf-8",
            )
            (root / "scripts" / "scrapers" / "sources.json").write_text(
                json.dumps({"sources": [
                    {"id": "beta", "enabled": True},
                    {"id": "gamma", "enabled": False},
                ]}),
                encoding="utf-8",
            )
            self.assertEqual(active_source_ids(root), {"alpha", "beta"})

    def test_strict_audit_blocks_unreviewed_active_source(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "scripts" / "scrapers").mkdir(parents=True)
            (root / "data").mkdir()
            (root / "scripts" / "scrapers" / "run_all.py").write_text(
                'SCRAPERS = {\n    "alpha": ("Alpha", scrape_alpha),\n}\n',
                encoding="utf-8",
            )
            (root / "scripts" / "scrapers" / "sources.json").write_text(
                json.dumps({"sources": [{"id": "beta", "enabled": True}]}),
                encoding="utf-8",
            )
            (root / "data" / "source_compliance.json").write_text(
                json.dumps({"sources": [
                    {"id": "alpha", "name": "Alpha", "compliance_status": "approved"},
                    {"id": "beta", "name": "Beta", "compliance_status": "unreviewed"},
                ]}),
                encoding="utf-8",
            )
            result = audit(root)
            self.assertEqual(result["active_count"], 2)
            self.assertEqual(result["approved_count"], 1)
            self.assertEqual([row["id"] for row in result["unapproved"]], ["beta"])

    def test_missing_register_entry_is_not_assumed_approved(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "scripts" / "scrapers").mkdir(parents=True)
            (root / "data").mkdir()
            (root / "scripts" / "scrapers" / "run_all.py").write_text(
                'SCRAPERS = {\n    "alpha": ("Alpha", scrape_alpha),\n}\n',
                encoding="utf-8",
            )
            (root / "scripts" / "scrapers" / "sources.json").write_text(
                json.dumps({"sources": []}),
                encoding="utf-8",
            )
            (root / "data" / "source_compliance.json").write_text(
                json.dumps({"sources": []}),
                encoding="utf-8",
            )
            result = audit(root)
            self.assertEqual(result["unapproved"][0]["status"], "missing")


if __name__ == "__main__":
    unittest.main()
