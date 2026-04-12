"""
Helpers for validating the checked-in skill ownership manifest.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


def discover_skills(skills_dir: Path) -> list[str]:
    """Return checked-in skill folder names that contain SKILL.md."""
    return sorted(
        skill_dir.name
        for skill_dir in skills_dir.iterdir()
        if skill_dir.is_dir() and (skill_dir / "SKILL.md").exists()
    )


def load_skill_ownership_manifest(manifest_path: Path) -> dict[str, Any]:
    """Load the YAML ownership manifest."""
    raw = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    return raw if isinstance(raw, dict) else {}


def validate_skill_ownership_manifest(repo_root: Path) -> list[str]:
    """Return validation errors for the ownership manifest."""
    manifest_path = repo_root / ".github" / "skill-ownership.yml"
    if not manifest_path.exists():
        return [f"Missing ownership manifest: {manifest_path}"]

    manifest = load_skill_ownership_manifest(manifest_path)
    errors: list[str] = []

    teams = manifest.get("teams")
    skills = manifest.get("skills")

    if not isinstance(teams, dict) or not teams:
        errors.append("Manifest must define a non-empty 'teams' mapping.")
        teams = {}

    if not isinstance(skills, dict) or not skills:
        errors.append("Manifest must define a non-empty 'skills' mapping.")
        skills = {}

    for team_name, team_data in teams.items():
        if not isinstance(team_data, dict):
            errors.append(f"Team '{team_name}' must map to an object.")
            continue
        if not team_data.get("displayName"):
            errors.append(f"Team '{team_name}' is missing 'displayName'.")
        if not team_data.get("scope"):
            errors.append(f"Team '{team_name}' is missing 'scope'.")

    repo_skills = discover_skills(repo_root / "skills")
    manifest_skills = sorted(skills.keys()) if isinstance(skills, dict) else []

    missing_entries = sorted(set(repo_skills) - set(manifest_skills))
    extra_entries = sorted(set(manifest_skills) - set(repo_skills))

    for skill_name in missing_entries:
        errors.append(f"Skill '{skill_name}' is missing from .github/skill-ownership.yml.")

    for skill_name in extra_entries:
        errors.append(f"Manifest contains unknown skill '{skill_name}'.")

    for skill_name in set(repo_skills) & set(manifest_skills):
        metadata = skills.get(skill_name)
        if not isinstance(metadata, dict):
            errors.append(f"Skill '{skill_name}' must map to an object.")
            continue

        owning_team = metadata.get("owningTeam")
        area = metadata.get("area")

        if not owning_team:
            errors.append(f"Skill '{skill_name}' is missing 'owningTeam'.")
        elif owning_team not in teams:
            errors.append(
                f"Skill '{skill_name}' references unknown team '{owning_team}'."
            )

        if not area:
            errors.append(f"Skill '{skill_name}' is missing 'area'.")

    return errors
