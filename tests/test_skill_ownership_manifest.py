"""
Tests for the checked-in skill ownership manifest.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import sys

sys.path.insert(0, str(Path(__file__).parent))

from skill_ownership_manifest import (
    get_team_contact,
    load_skill_ownership_manifest,
    validate_skill_ownership_manifest,
)


def write_file(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


V2_VALID_MANIFEST = """
schemaVersion: 2
teams:
  platform:
    displayName: Platform
    scope: Shared tooling
    contact:
      name: Alice Example
      email: alice@example.com
      github: alice_example
skills:
  alpha-skill:
    owningTeam: platform
    area: utility
""".strip()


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

    def test_v1_manifest_without_contact_still_validates(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            repo_root = Path(temp_dir)
            write_file(repo_root / "skills" / "alpha-skill" / "SKILL.md", "# alpha\n")
            write_file(repo_root / ".github" / "skill-ownership.yml", """
schemaVersion: 1
teams:
  platform:
    displayName: Platform
    scope: Shared tooling
skills:
  alpha-skill:
    owningTeam: platform
    area: utility
""".strip())
            errors = validate_skill_ownership_manifest(repo_root)
            self.assertEqual(errors, [])

    def test_v2_team_with_skills_missing_contact_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            repo_root = Path(temp_dir)
            write_file(repo_root / "skills" / "alpha-skill" / "SKILL.md", "# alpha\n")
            write_file(repo_root / ".github" / "skill-ownership.yml", """
schemaVersion: 2
teams:
  platform:
    displayName: Platform
    scope: Shared tooling
skills:
  alpha-skill:
    owningTeam: platform
    area: utility
""".strip())
            errors = validate_skill_ownership_manifest(repo_root)
            self.assertTrue(
                any("contact" in e and "platform" in e for e in errors),
                f"Expected contact-missing error for 'platform', got: {errors}",
            )

    def test_v2_team_with_partial_contact_fails(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            repo_root = Path(temp_dir)
            write_file(repo_root / "skills" / "alpha-skill" / "SKILL.md", "# alpha\n")
            write_file(repo_root / ".github" / "skill-ownership.yml", """
schemaVersion: 2
teams:
  platform:
    displayName: Platform
    scope: Shared tooling
    contact:
      name: Alice
      email: alice@example.com
      # github missing
skills:
  alpha-skill:
    owningTeam: platform
    area: utility
""".strip())
            errors = validate_skill_ownership_manifest(repo_root)
            self.assertTrue(
                any("github" in e for e in errors),
                f"Expected missing github error, got: {errors}",
            )

    def test_v2_team_without_skills_is_not_required_to_have_contact(self) -> None:
        # A team that owns NO skills shouldn't force contact info (allows
        # teams to exist as placeholders without forcing fake contact data).
        with tempfile.TemporaryDirectory() as temp_dir:
            repo_root = Path(temp_dir)
            write_file(repo_root / "skills" / "alpha-skill" / "SKILL.md", "# alpha\n")
            write_file(repo_root / ".github" / "skill-ownership.yml", """
schemaVersion: 2
teams:
  platform:
    displayName: Platform
    scope: Shared tooling
    contact:
      name: Alice
      email: alice@example.com
      github: alice_example
  unused:
    displayName: Unused team
    scope: Has no skills yet
skills:
  alpha-skill:
    owningTeam: platform
    area: utility
""".strip())
            errors = validate_skill_ownership_manifest(repo_root)
            self.assertEqual(errors, [], f"Unexpected errors: {errors}")

    def test_get_team_contact_returns_dict_for_v2(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            manifest_path = Path(temp_dir) / "manifest.yml"
            manifest_path.write_text(V2_VALID_MANIFEST, encoding="utf-8")
            manifest = load_skill_ownership_manifest(manifest_path)
            contact = get_team_contact(manifest, "platform")
            self.assertIsNotNone(contact)
            self.assertEqual(contact["github"], "alice_example")

    def test_get_team_contact_returns_none_for_missing_team(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            manifest_path = Path(temp_dir) / "manifest.yml"
            manifest_path.write_text(V2_VALID_MANIFEST, encoding="utf-8")
            manifest = load_skill_ownership_manifest(manifest_path)
            self.assertIsNone(get_team_contact(manifest, "nonexistent"))

    def test_schema_version_string_is_coerced_to_int(self) -> None:
        # Some YAML editors / hand-edits write '2' as a string. Validation
        # must coerce, not raise TypeError when comparing schema_version to
        # the integer CONTACT_REQUIRED_SCHEMA_VERSION.
        with tempfile.TemporaryDirectory() as temp_dir:
            repo_root = Path(temp_dir)
            write_file(repo_root / "skills" / "alpha-skill" / "SKILL.md", "# alpha\n")
            write_file(repo_root / ".github" / "skill-ownership.yml", """
schemaVersion: "2"
teams:
  platform:
    displayName: Platform
    scope: Shared tooling
    contact:
      name: Alice
      email: alice@example.com
      github: alice_example
skills:
  alpha-skill:
    owningTeam: platform
    area: utility
""".strip())
            # Should validate cleanly (contact present); the string '2' must
            # be coerced so the >= comparison doesn't raise.
            errors = validate_skill_ownership_manifest(repo_root)
            self.assertEqual(errors, [], f"Unexpected errors: {errors}")

    def test_schema_version_unparseable_string_reports_error(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            repo_root = Path(temp_dir)
            write_file(repo_root / "skills" / "alpha-skill" / "SKILL.md", "# alpha\n")
            write_file(repo_root / ".github" / "skill-ownership.yml", """
schemaVersion: "not-a-number"
teams:
  platform:
    displayName: Platform
    scope: Shared tooling
    contact:
      name: Alice
      email: alice@example.com
      github: alice_example
skills:
  alpha-skill:
    owningTeam: platform
    area: utility
""".strip())
            errors = validate_skill_ownership_manifest(repo_root)
            self.assertTrue(
                any("schemaVersion" in e and "integer" in e for e in errors),
                f"Expected schemaVersion-must-be-int error, got: {errors}",
            )


if __name__ == "__main__":
    unittest.main()
