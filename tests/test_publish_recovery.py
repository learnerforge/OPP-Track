"""Regression tests for recovery from an interrupted multi-file publication."""

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "publish_dataset.py"
SPEC = importlib.util.spec_from_file_location("publish_dataset_module", MODULE_PATH)
publisher = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = publisher
SPEC.loader.exec_module(publisher)


class PublishRecoveryTests(unittest.TestCase):
    def test_matching_hash_with_incomplete_public_files_repairs_instead_of_skipping(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data_dir = root / "data"
            public_dir = root / "public" / "data"
            reports_dir = data_dir / "reports"
            backups_dir = data_dir / "backups"
            for directory in (data_dir, public_dir, reports_dir, backups_dir):
                directory.mkdir(parents=True, exist_ok=True)

            canonical = data_dir / "scraped_opportunities.json"
            items = [{
                "title": "Example student hackathon",
                "type": "Hackathon",
                "source": "Example Source",
                "link": "https://example.org/hackathon",
                "deadline": "",
                "eligibility": "Students",
                "tags": ["AI"],
                "location": "Online",
            }]
            canonical.write_text(json.dumps(items, indent=2), encoding="utf-8")
            canonical_bytes = publisher.canonical_json_bytes(items)
            digest = publisher.hashlib.sha256(canonical_bytes).hexdigest()
            sha8 = digest[:8]
            old_manifest = {
                "sha256": digest,
                "published_sha8": sha8,
                "published_file": f"opportunities.{sha8}.json",
                "item_count": len(items),
            }
            (data_dir / "manifest.json").write_text(json.dumps(old_manifest), encoding="utf-8")

            validator = root / "validate-data.mjs"
            sanity = root / "sanity_gate.py"
            verifier = root / "verify_published_data.py"
            validator.touch()
            sanity.touch()
            verifier.touch()

            publisher.PROJECT_ROOT = root
            publisher.DATA_DIR = data_dir
            publisher.CANONICAL_FILE = canonical
            publisher.MANIFEST_FILE = data_dir / "manifest.json"
            publisher.REPORTS_DIR = reports_dir
            publisher.BACKUPS_DIR = backups_dir
            publisher.PUBLIC_DATA_DIR = public_dir
            publisher.VALIDATOR = validator
            publisher.SANITY_GATE = sanity
            publisher.VERIFY_PUBLISHED_DATA = verifier
            publisher.ROTATE_BACKUPS = root / "missing-rotate.py"
            publisher.REGENERATE_SEEDS = root / "missing-seeds.py"
            publisher.STORAGE_TS = root / "missing-storage.ts"

            # Validator and sanity gate pass; first verifier detects the
            # interrupted publication; post-write verifier passes after repair.
            results = [
                type("Proc", (), {"returncode": 0, "stdout": "", "stderr": ""})(),
                type("Proc", (), {"returncode": 0, "stdout": "", "stderr": ""})(),
                type("Proc", (), {"returncode": 1, "stdout": "", "stderr": "public manifest missing"})(),
                type("Proc", (), {"returncode": 0, "stdout": "integrity pass", "stderr": ""})(),
            ]
            with patch.object(publisher, "run_step", side_effect=results) as run_step, \
                 patch.object(publisher, "git_head", return_value="test-head"), \
                 patch.object(publisher, "read_seed_version", return_value=None), \
                 patch.object(publisher, "read_validator_version", return_value="test"), \
                 patch.object(sys, "argv", ["publish_dataset.py"]):
                result = publisher.main()

            self.assertEqual(result, 0)
            self.assertEqual(run_step.call_count, 4)
            published_file = public_dir / f"opportunities.{sha8}.json"
            self.assertTrue(published_file.is_file())
            self.assertEqual(published_file.read_bytes(), canonical_bytes)
            data_manifest = json.loads((data_dir / "manifest.json").read_text(encoding="utf-8"))
            public_manifest = json.loads((public_dir / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(data_manifest, public_manifest)
            self.assertEqual(data_manifest["sha256"], digest)


if __name__ == "__main__":
    unittest.main()
