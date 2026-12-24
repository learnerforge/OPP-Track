"""Regression tests for recoverable two-file candidate promotion."""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.promote_candidate import (
    atomic_copy,
    promote_pair,
    recover_interrupted_promotion,
    validate_candidate_pair,
)


class CandidatePromotionTests(unittest.TestCase):
    def test_candidate_health_must_match_dataset_checksum_and_count(self):
        data = [{"title": "candidate"}]
        canonical = json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n"
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        health = {"dataset_sha256": digest, "total_items": 1}
        self.assertEqual(validate_candidate_pair(data, health), digest)

        with self.assertRaisesRegex(ValueError, "checksum"):
            validate_candidate_pair(data, {**health, "dataset_sha256": "0" * 64})
        with self.assertRaisesRegex(ValueError, "item count"):
            validate_candidate_pair(data, {**health, "total_items": 2})

    def _files(self, root: Path):
        candidate = root / "candidate.json"
        candidate_health = root / "candidate-health.json"
        canonical = root / "canonical.json"
        canonical_health = root / "canonical-health.json"
        journal = root / "promotion-journal.json"
        backups = root / "backups"
        candidate.write_text('[{"title":"new"}]\n', encoding="utf-8")
        candidate_health.write_text('{"sources":{"new":{"status":"ok"}}}\n', encoding="utf-8")
        canonical.write_text('[{"title":"approved"}]\n', encoding="utf-8")
        canonical_health.write_text('{"sources":{"old":{"status":"ok"}}}\n', encoding="utf-8")
        return candidate, candidate_health, canonical, canonical_health, journal, backups

    def test_success_promotes_both_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            candidate, health, canonical, canonical_health, journal, backups = self._files(root)

            promote_pair(
                candidate,
                health,
                canonical=canonical,
                canonical_health=canonical_health,
                journal_path=journal,
                backup_root=backups,
            )

            self.assertEqual(canonical.read_text(encoding="utf-8"), candidate.read_text(encoding="utf-8"))
            self.assertEqual(canonical_health.read_text(encoding="utf-8"), health.read_text(encoding="utf-8"))
            self.assertFalse(journal.exists())
            self.assertEqual(list(backups.glob("promotion-*")), [])

    def test_second_file_failure_restores_both_approved_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            candidate, health, canonical, canonical_health, journal, backups = self._files(root)
            original_dataset = canonical.read_bytes()
            original_health = canonical_health.read_bytes()

            def fail_health_copy(source: Path, destination: Path):
                if Path(destination) == canonical_health:
                    raise OSError("injected second-file failure")
                atomic_copy(source, destination)

            with self.assertRaisesRegex(OSError, "injected second-file failure"):
                promote_pair(
                    candidate,
                    health,
                    canonical=canonical,
                    canonical_health=canonical_health,
                    journal_path=journal,
                    backup_root=backups,
                    copy_fn=fail_health_copy,
                )

            self.assertEqual(canonical.read_bytes(), original_dataset)
            self.assertEqual(canonical_health.read_bytes(), original_health)
            self.assertFalse(journal.exists())

    def test_recovery_restores_pair_after_interrupted_first_replacement(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            candidate, health, canonical, canonical_health, journal, backups = self._files(root)
            backup_dir = backups / "promotion-interrupted"
            backup_dir.mkdir(parents=True)
            (backup_dir / "dataset.json").write_bytes(canonical.read_bytes())
            (backup_dir / "health.json").write_bytes(canonical_health.read_bytes())

            canonical.write_bytes(candidate.read_bytes())
            journal.write_text(json.dumps({
                "version": 1,
                "backup_dir": "promotion-interrupted",
                "canonical_existed": True,
                "health_existed": True,
            }), encoding="utf-8")

            recovered = recover_interrupted_promotion(
                journal_path=journal,
                backup_root=backups,
                canonical=canonical,
                canonical_health=canonical_health,
            )

            self.assertTrue(recovered)
            self.assertEqual(canonical.read_text(encoding="utf-8"), '[{"title":"approved"}]\n')
            self.assertEqual(canonical_health.read_text(encoding="utf-8"), '{"sources":{"old":{"status":"ok"}}}\n')
            self.assertFalse(journal.exists())
            self.assertFalse(backup_dir.exists())


if __name__ == "__main__":
    unittest.main()
