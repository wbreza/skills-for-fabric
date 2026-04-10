"""
Semantic validation tests for skill metadata and structure.
"""

import pytest

from skill_validation import (
    analyze_naming_convention,
    analyze_structural_compliance,
    find_duplicate_triggers,
    find_semantic_conflicts,
)


@pytest.fixture(scope="module")
def structural_checks(all_skills):
    """Collect structural checks once per module for assertion messages."""
    return [
        (
            skill_name,
            analyze_structural_compliance(
                skill_data["content"],
                skill_data["frontmatter"],
                skill_name,
            ),
        )
        for skill_name, skill_data in sorted(all_skills.items())
    ]


@pytest.mark.semantic
def test_skill_names_match_general_pattern(all_skills):
    invalid_names = [
        skill_name
        for skill_name in sorted(all_skills)
        if not analyze_naming_convention(skill_name)["matches_general_pattern"]
    ]

    assert not invalid_names, f"Invalid skill names: {', '.join(invalid_names)}"


@pytest.mark.semantic
def test_skill_files_have_required_frontmatter(structural_checks):
    failures = []
    for skill_name, checks in structural_checks:
        missing = []
        for field in ("has_frontmatter", "has_name", "has_description"):
            if not checks[field]:
                missing.append(field)
        if missing:
            failures.append(f"{skill_name}: missing {', '.join(missing)}")

    assert not failures, "\n".join(failures)


@pytest.mark.semantic
def test_non_utility_skills_include_update_notice(structural_checks):
    missing_update_notice = [
        skill_name
        for skill_name, checks in structural_checks
        if skill_name != "check-updates" and not checks["has_update_notice"]
    ]

    assert not missing_update_notice, (
        "Missing update notice: " + ", ".join(missing_update_notice)
    )


@pytest.mark.semantic
def test_key_structure_sections_exist(structural_checks):
    failures = []
    for skill_name, checks in structural_checks:
        missing = []
        if not checks["has_must_prefer_avoid"]:
            missing.append("Must/Prefer/Avoid or equivalent sections")
        if not checks["has_examples"]:
            missing.append("examples")
        if missing:
            failures.append(f"{skill_name}: {', '.join(missing)}")

    assert not failures, "\n".join(failures)


@pytest.mark.semantic
def test_trigger_phrases_are_unique(skill_index):
    duplicates = find_duplicate_triggers(skill_index)
    assert not duplicates, f"Duplicate triggers found: {duplicates}"


@pytest.mark.semantic
def test_skill_descriptions_stay_below_similarity_threshold(skill_index):
    conflicts = find_semantic_conflicts(skill_index)
    assert not conflicts, f"Semantic conflicts found: {conflicts}"
