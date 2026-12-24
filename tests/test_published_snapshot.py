"""Tests for safe resolution of the last approved published snapshot."""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.published_snapshot import PublishedSnapshotError, resolve_published_snapshot


class PublishedSnapshotTests(unittest.TestCase):
    def _repo(self, root: Path, *, filename: str = "opportunities.test.json") -> tuple[Path, list[dict]]:
        items = [{
            "title": "Approved opportunity",
            "type": "Hackathon",
            "source": "Test",
            "link": "https://example.com/approved",
            "deadline": "",
        }]
        public_dir = root / "public" / "data"
        public_dir.mkdir(parents=True)
        data_dir = root / "data"
        data_dir.mkdir(parents=True)
        snapshot = public_dir / filename
        snapshot.write_text(json.dumps(items, indent=2), encoding="utf-8")
        canonical = json.dumps(items, ensure_ascii=False, separators=(",", ":")) + "\n"
        manifest = {
            "published_file": filename,
            "sha256": hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
            "item_count": len(items),
        }
        (data_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        (public_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        return snapshot, items

    def test_repository_published_snapshot_matches_checked_in_manifest(self):
        repository_root = Path(__file__).resolve().parents[1]
        snapshot = resolve_published_snapshot(repository_root)
        self.assertTrue(snapshot.is_file())

    def test_resolves_only_verified_published_snapshot(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            expected, _ = self._repo(root)
            self.assertEqual(resolve_published_snapshot(root), expected)

    def test_rejects_checksum_mismatch(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._repo(root)
            manifest_path = root / "data" / "manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["sha256"] = "0" * 64
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaises(PublishedSnapshotError):
                resolve_published_snapshot(root)

    def test_rejects_count_mismatch(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._repo(root)
            manifest_path = root / "data" / "manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["item_count"] += 1
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaises(PublishedSnapshotError):
                resolve_published_snapshot(root)

    def test_rejects_private_public_manifest_pointer_mismatch(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._repo(root)
            public_manifest_path = root / "public" / "data" / "manifest.json"
            public_manifest = json.loads(public_manifest_path.read_text(encoding="utf-8"))
            public_manifest["published_file"] = "another-snapshot.json"
            public_manifest_path.write_text(json.dumps(public_manifest), encoding="utf-8")
            with self.assertRaises(PublishedSnapshotError):
                resolve_published_snapshot(root)

    def test_rejects_path_traversal_in_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self._repo(root)
            manifest_path = root / "data" / "manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["published_file"] = "../../data/scraped_opportunities.json"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaises(PublishedSnapshotError):
                resolve_published_snapshot(root)


if __name__ == "__main__":
    unittest.main()
