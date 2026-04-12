"""
Tests for the checked-in skill ownership manifest.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).parent))

from skill_ownership_manifest import validate_skill_ownership_manifest


def write_file(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


class SkillOwnershipManifestTests(unittest.TestCase):
    def test_repo_manifest_covers_all_checked_in_skills(self) -> None:
        repo_root = Path(__file__).parent.parent
        errors = validate_skill_ownership_manifest(repo_root)
        self.assertFalse(errors, "\n".join(errors))

    def test_validation_detects_missing_skill_entries(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            repo_root = Path(temp_dir)
            write_file(repo_root / "skills" / "alpha-skill" / "SKILL.md", "# alpha\n")
            write_file(repo_root / ".github" / "skill-ownership.yml", """
schemaVersion: 1
teams:
  platform:
    displayName: Platform
    scope: Shared tooling
skills: {}
""".strip())

            errors = validate_skill_ownership_manifest(repo_root)

            self.assertTrue(
                any("alpha-skill" in error for error in errors),
                f"Expected missing skill error, got: {errors}",
            )


if __name__ == "__main__":
    unittest.main()
