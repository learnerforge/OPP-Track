"""Validate and transactionally promote an unpublished scrape candidate."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts.published_snapshot import resolve_published_snapshot

DATA = ROOT / "data"
DEFAULT_CANDIDATE = DATA / "candidates" / "scraped_opportunities.json"
DEFAULT_HEALTH = DATA / "candidates" / "scraper_health.json"
CANONICAL = DATA / "scraped_opportunities.json"
CANONICAL_HEALTH = DATA / "scraper_health.json"
MANIFEST = DATA / "manifest.json"
BACKUP_ROOT = DATA / "backups" / "promotions"
JOURNAL = DATA / "promotion-journal.json"


def atomic_copy(source: Path, destination: Path) -> None:
    """Copy bytes to a same-directory temp file, fsync, then atomically replace."""
    source = Path(source)
    destination = Path(destination)
    if not source.is_file():
        raise FileNotFoundError(source)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary_name: str | None = None
    try:
        fd, temporary_name = tempfile.mkstemp(
            dir=str(destination.parent),
            prefix=f".{destination.name}.",
            suffix=".tmp",
        )
        with source.open("rb") as src, os.fdopen(fd, "wb") as dst:
            shutil.copyfileobj(src, dst)
            dst.flush()
            os.fsync(dst.fileno())
        os.replace(temporary_name, destination)
        temporary_name = None
        if hasattr(os, "O_DIRECTORY"):
            directory_fd = os.open(destination.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
    finally:
        if temporary_name is not None:
            try:
                os.unlink(temporary_name)
            except OSError:
                pass


def _write_json_atomic(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(
        dir=str(path.parent),
        prefix=f".{path.name}.",
        suffix=".tmp",
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(value, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_name, path)
    except BaseException:
        try:
            os.unlink(temporary_name)
        except OSError:
            pass
        raise


def _restore_file(backup: Path, destination: Path, existed: bool) -> None:
    if existed:
        if not backup.is_file():
            raise RuntimeError(f"Promotion recovery backup is missing: {backup}")
        atomic_copy(backup, destination)
    else:
        destination.unlink(missing_ok=True)


def recover_interrupted_promotion(
    *,
    journal_path: Path = JOURNAL,
    backup_root: Path = BACKUP_ROOT,
    canonical: Path = CANONICAL,
    canonical_health: Path = CANONICAL_HEALTH,
) -> bool:
    """Restore the previous dataset/health pair if a prior process was interrupted."""
    journal_path = Path(journal_path)
    if not journal_path.exists():
        return False

    journal = json.loads(journal_path.read_text(encoding="utf-8"))
    backup_dir = (Path(backup_root).resolve() / journal["backup_dir"]).resolve()
    if not backup_dir.is_relative_to(Path(backup_root).resolve()):
        raise RuntimeError("Promotion journal points outside the approved backup directory")

    _restore_file(
        backup_dir / "dataset.json",
        Path(canonical),
        bool(journal["canonical_existed"]),
    )
    _restore_file(
        backup_dir / "health.json",
        Path(canonical_health),
        bool(journal["health_existed"]),
    )
    journal_path.unlink(missing_ok=True)
    shutil.rmtree(backup_dir, ignore_errors=True)
    return True


def promote_pair(
    candidate: Path,
    health: Path,
    *,
    canonical: Path = CANONICAL,
    canonical_health: Path = CANONICAL_HEALTH,
    journal_path: Path = JOURNAL,
    backup_root: Path = BACKUP_ROOT,
    copy_fn=atomic_copy,
) -> None:
    """Replace the approved dataset and health report as a recoverable pair.

    A durable journal is written before the first replacement. If either write
    fails, both previous files are restored. If the process is interrupted,
    the next promotion run recovers the previous pair before doing new work.
    """
    candidate = Path(candidate)
    health = Path(health)
    canonical = Path(canonical)
    canonical_health = Path(canonical_health)
    journal_path = Path(journal_path)
    backup_root = Path(backup_root)

    if not candidate.is_file() or not health.is_file():
        raise FileNotFoundError("Candidate dataset and candidate health report must both exist")
    if candidate.resolve() == canonical.resolve() or health.resolve() == canonical_health.resolve():
        raise ValueError("Candidate files must not be the approved canonical files")

    recover_interrupted_promotion(
        journal_path=journal_path,
        backup_root=backup_root,
        canonical=canonical,
        canonical_health=canonical_health,
    )

    backup_root.mkdir(parents=True, exist_ok=True)
    backup_dir = backup_root / f"promotion-{uuid.uuid4().hex}"
    backup_dir.mkdir()
    canonical_existed = canonical.is_file()
    health_existed = canonical_health.is_file()
    try:
        if canonical_existed:
            shutil.copy2(canonical, backup_dir / "dataset.json")
        if health_existed:
            shutil.copy2(canonical_health, backup_dir / "health.json")

        relative_backup = backup_dir.resolve().relative_to(backup_root.resolve())
        _write_json_atomic(
            journal_path,
            {
                "version": 1,
                "backup_dir": relative_backup.as_posix(),
                "canonical_existed": canonical_existed,
                "health_existed": health_existed,
            },
        )

        try:
            copy_fn(candidate, canonical)
            copy_fn(health, canonical_health)
        except BaseException:
            recover_interrupted_promotion(
                journal_path=journal_path,
                backup_root=backup_root,
                canonical=canonical,
                canonical_health=canonical_health,
            )
            raise

        journal_path.unlink(missing_ok=True)
        shutil.rmtree(backup_dir, ignore_errors=True)
    except BaseException:
        if not journal_path.exists():
            shutil.rmtree(backup_dir, ignore_errors=True)
        raise


def validate_candidate_pair(candidate_data: object, health_data: object) -> str:
    """Require the health report to describe the exact candidate being promoted."""
    if not isinstance(candidate_data, list) or not isinstance(health_data, dict):
        raise ValueError("Candidate must be an array and health report must be an object.")
    canonical = json.dumps(candidate_data, ensure_ascii=False, separators=(",", ":")) + "\n"
    expected_sha = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    if health_data.get("dataset_sha256") != expected_sha:
        raise ValueError("Candidate health report checksum does not match candidate dataset.")
    if health_data.get("total_items") != len(candidate_data):
        raise ValueError("Candidate health report item count does not match candidate dataset.")
    return expected_sha


def _inside_repo(path: Path) -> bool:
    return path.resolve().is_relative_to(ROOT.resolve())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path, default=DEFAULT_CANDIDATE)
    parser.add_argument("--health", type=Path, default=DEFAULT_HEALTH)
    args = parser.parse_args()

    try:
        recovered = recover_interrupted_promotion()
        if recovered:
            print("Recovered an interrupted promotion; previous approved files restored.")
        # Refuse promotion if the private manifest and public pointer no longer
        # describe the same approved baseline.
        resolve_published_snapshot(ROOT)

        # A candidate cannot be promoted from a source fleet whose downstream
        # redistribution/attribution terms have not been explicitly approved.
        subprocess.run(
            [sys.executable, "scripts/audit_source_compliance.py", "--strict"],
            cwd=ROOT,
            check=True,
        )

        candidate = (args.candidate if args.candidate.is_absolute() else ROOT / args.candidate).resolve()
        health = (args.health if args.health.is_absolute() else ROOT / args.health).resolve()
        if not _inside_repo(candidate) or not _inside_repo(health):
            parser.error("candidate and health paths must remain inside the repository")
        if candidate == CANONICAL.resolve() or health == CANONICAL_HEALTH.resolve():
            parser.error("candidate paths must not point at approved canonical files")

        candidate_data = json.loads(candidate.read_text(encoding="utf-8"))
        health_data = json.loads(health.read_text(encoding="utf-8"))
        validate_candidate_pair(candidate_data, health_data)

        # Candidate promotion must independently enforce actionable opportunity
        # URLs; a read-only audit is not enough if this helper is invoked by hand.
        subprocess.run(
            [
                sys.executable,
                "scripts/audit_catalogue.py",
                "--dataset",
                str(candidate.relative_to(ROOT)),
                "--strict-urls",
            ],
            cwd=ROOT,
            check=True,
        )
        subprocess.run(
            ["node", "scripts/validate-data.mjs", str(candidate.relative_to(ROOT))],
            cwd=ROOT,
            check=True,
        )
        subprocess.run(
            [
                sys.executable,
                "scripts/sanity_gate.py",
                "--current",
                str(candidate.relative_to(ROOT)),
                "--previous",
                "data/manifest.json",
                "--health",
                str(health.relative_to(ROOT)),
            ],
            cwd=ROOT,
            check=True,
        )

        promote_pair(candidate, health)
        print(f"Promoted {len(candidate_data)} validated records to {CANONICAL.relative_to(ROOT)}")
        return 0
    except (OSError, ValueError, json.JSONDecodeError, subprocess.CalledProcessError, RuntimeError) as exc:
        print(f"Candidate promotion failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
