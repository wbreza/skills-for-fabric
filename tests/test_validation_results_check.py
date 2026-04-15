"""
Unit tests for the Validation Results gate helper.
"""

from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path


SCRIPT_PATH = Path(__file__).resolve().parents[1] / ".github" / "scripts" / "check_validation_results.py"
SPEC = importlib.util.spec_from_file_location("validation_results_check", SCRIPT_PATH)
assert SPEC is not None and SPEC.loader is not None
validation_results_check = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validation_results_check)


class ValidationResultsCheckTests(unittest.TestCase):
    def test_has_validation_results_section_detects_heading(self) -> None:
        self.assertTrue(
            validation_results_check.has_validation_results_section(
                "## Validation Results\n\n| Check | Result |\n"
            )
        )

    def test_evaluate_validation_results_is_not_required_without_skill_changes(self) -> None:
        report = validation_results_check.evaluate_validation_results(
            required=False,
            pull_request_body="",
            comments=[],
        )

        self.assertEqual(report["status"], "not-required")
        self.assertFalse(report["present"])

    def test_evaluate_validation_results_accepts_pr_body(self) -> None:
        report = validation_results_check.evaluate_validation_results(
            required=True,
            pull_request_body="## Validation Results\n\n| Check | Result |\n",
            comments=[],
        )

        self.assertEqual(report["status"], "present")
        self.assertEqual(report["location"], "PR body")

    def test_evaluate_validation_results_accepts_non_bot_comment(self) -> None:
        report = validation_results_check.evaluate_validation_results(
            required=True,
            pull_request_body="",
            comments=[
                {
                    "body": "### Validation Results\n\n| Check | Result |\n",
                    "user": {"type": "User"},
                }
            ],
        )

        self.assertEqual(report["status"], "present")
        self.assertEqual(report["location"], "PR comment")

    def test_evaluate_validation_results_ignores_bot_comments(self) -> None:
        report = validation_results_check.evaluate_validation_results(
            required=True,
            pull_request_body="",
            comments=[
                {
                    "body": "## Validation Results\n\n| Check | Result |\n",
                    "user": {"type": "Bot"},
                }
            ],
        )

        self.assertEqual(report["status"], "missing")
        self.assertIsNone(report["location"])


if __name__ == "__main__":
    unittest.main()
