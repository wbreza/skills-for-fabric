"""
Unit tests for the Validation Results gate helper.
"""

from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock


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

    def test_build_validation_results_report_prefers_live_pr_body(self) -> None:
        report = validation_results_check.build_validation_results_report(
            coverage_report={"summary": {"validationResultsRequired": True}},
            event_payload={
                "number": 166,
                "pull_request": {
                    "number": 166,
                    "body": "## Description\n\nNo validation section in stale event body.\n",
                },
            },
            comments=[],
            pull_request_body="## Validation Results\n\n| Check | Result |\n",
        )

        self.assertEqual(report["status"], "present")
        self.assertEqual(report["location"], "PR body")

    def test_fetch_pull_request_body_uses_pulls_api(self) -> None:
        with mock.patch.object(
            validation_results_check,
            "fetch_github_json",
            return_value=({"body": "## Validation Results\n"}, mock.Mock()),
        ) as fetch_github_json:
            body = validation_results_check.fetch_pull_request_body(
                repo="owner/repo",
                pull_request_number=166,
                api_url="https://api.github.test",
                token="token",
            )

        self.assertEqual(body, "## Validation Results\n")
        fetch_github_json.assert_called_once_with(
            url="https://api.github.test/repos/owner/repo/pulls/166",
            token="token",
            purpose="fetching pull request details",
        )

    def test_main_uses_live_pr_body_when_event_payload_is_stale(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            coverage_path = temp_path / "coverage-enforcement.json"
            event_path = temp_path / "event.json"
            output_path = temp_path / "validation-results.json"
            coverage_path.write_text(
                json.dumps({"summary": {"validationResultsRequired": True}}),
                encoding="utf-8",
            )
            event_path.write_text(
                json.dumps(
                    {
                        "number": 166,
                        "pull_request": {
                            "number": 166,
                            "body": "## Description\n\nNo validation section in stale event body.\n",
                        },
                    }
                ),
                encoding="utf-8",
            )

            with (
                mock.patch(
                    "sys.argv",
                    [
                        "check_validation_results.py",
                        "--coverage-report",
                        str(coverage_path),
                        "--event-path",
                        str(event_path),
                        "--repo",
                        "owner/repo",
                        "--api-url",
                        "https://api.github.test",
                        "--token",
                        "token",
                        "--json-output",
                        str(output_path),
                    ],
                ),
                mock.patch.object(
                    validation_results_check,
                    "fetch_pull_request_body",
                    return_value="## Validation Results\n\n| Check | Result |\n",
                ) as fetch_pull_request_body,
                mock.patch.object(
                    validation_results_check,
                    "fetch_issue_comments",
                ) as fetch_issue_comments,
            ):
                exit_code = validation_results_check.main()

            self.assertEqual(exit_code, 0)
            fetch_pull_request_body.assert_called_once_with(
                repo="owner/repo",
                pull_request_number=166,
                api_url="https://api.github.test",
                token="token",
            )
            fetch_issue_comments.assert_not_called()
            report = json.loads(output_path.read_text(encoding="utf-8"))
            self.assertTrue(report["present"])
            self.assertEqual(report["location"], "PR body")

    def test_coverage_report_is_usable_handles_error_states(self) -> None:
        self.assertTrue(
            validation_results_check.coverage_report_is_usable(
                {"summary": {"validationResultsRequired": True}}
            )
        )
        self.assertFalse(
            validation_results_check.coverage_report_is_usable(
                {"overallStatus": "ERROR", "error": "no merge base"}
            )
        )
        self.assertFalse(
            validation_results_check.coverage_report_is_usable(
                {"overallStatus": "PASSED", "error": "fallback path triggered"}
            )
        )
        self.assertFalse(validation_results_check.coverage_report_is_usable(None))
        self.assertFalse(validation_results_check.coverage_report_is_usable([]))

    def test_main_skips_when_coverage_report_is_missing(self) -> None:
        """A missing coverage-enforcement.json (upstream step crashed) must
        produce a `skipped` validation-results report and exit 0 instead of
        cascading with FileNotFoundError. The upstream step's own non-zero
        exit already signals failure to the aggregator.
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            coverage_path = temp_path / "coverage-enforcement.json"
            event_path = temp_path / "event.json"
            output_path = temp_path / "validation-results.json"
            event_path.write_text(
                json.dumps(
                    {
                        "number": 197,
                        "pull_request": {"number": 197, "body": "## Description\n"},
                    }
                ),
                encoding="utf-8",
            )

            with mock.patch(
                "sys.argv",
                [
                    "check_validation_results.py",
                    "--coverage-report",
                    str(coverage_path),
                    "--event-path",
                    str(event_path),
                    "--repo",
                    "owner/repo",
                    "--api-url",
                    "https://api.github.test",
                    "--token",
                    "token",
                    "--json-output",
                    str(output_path),
                ],
            ):
                exit_code = validation_results_check.main()

            self.assertEqual(exit_code, 0)
            report = json.loads(output_path.read_text(encoding="utf-8"))
            self.assertEqual(report["status"], "skipped")
            self.assertFalse(report["required"])
            self.assertFalse(report["present"])
            self.assertEqual(report["pullRequestNumber"], 197)
            self.assertIn("coverage-enforcement.json", report["message"])
            self.assertIn("Run coverage enforcement", report["message"])

    def test_main_skips_when_coverage_report_is_errored(self) -> None:
        """A coverage-enforcement.json with overallStatus=ERROR (the degraded
        report shape) must produce a `skipped` validation-results report and
        exit 0. The upstream error is surfaced in `upstreamError`.
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            coverage_path = temp_path / "coverage-enforcement.json"
            event_path = temp_path / "event.json"
            output_path = temp_path / "validation-results.json"
            coverage_path.write_text(
                json.dumps(
                    {
                        "overallStatus": "ERROR",
                        "error": "git diff base...HEAD failed: no merge base",
                        "summary": {"validationResultsRequired": False},
                    }
                ),
                encoding="utf-8",
            )
            event_path.write_text(
                json.dumps(
                    {
                        "number": 197,
                        "pull_request": {"number": 197, "body": "## Description\n"},
                    }
                ),
                encoding="utf-8",
            )

            with mock.patch(
                "sys.argv",
                [
                    "check_validation_results.py",
                    "--coverage-report",
                    str(coverage_path),
                    "--event-path",
                    str(event_path),
                    "--repo",
                    "owner/repo",
                    "--api-url",
                    "https://api.github.test",
                    "--token",
                    "token",
                    "--json-output",
                    str(output_path),
                ],
            ):
                exit_code = validation_results_check.main()

            self.assertEqual(exit_code, 0)
            report = json.loads(output_path.read_text(encoding="utf-8"))
            self.assertEqual(report["status"], "skipped")
            self.assertFalse(report["required"])
            self.assertEqual(report["upstreamError"], "git diff base...HEAD failed: no merge base")

    def test_main_skips_when_coverage_report_is_malformed(self) -> None:
        """A coverage-enforcement.json with invalid JSON must still produce a
        `skipped` report and exit 0 instead of crashing.
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_path = Path(temp_dir)
            coverage_path = temp_path / "coverage-enforcement.json"
            event_path = temp_path / "event.json"
            output_path = temp_path / "validation-results.json"
            coverage_path.write_text("not valid json {", encoding="utf-8")
            event_path.write_text(
                json.dumps(
                    {
                        "number": 197,
                        "pull_request": {"number": 197, "body": "## Description\n"},
                    }
                ),
                encoding="utf-8",
            )

            with mock.patch(
                "sys.argv",
                [
                    "check_validation_results.py",
                    "--coverage-report",
                    str(coverage_path),
                    "--event-path",
                    str(event_path),
                    "--repo",
                    "owner/repo",
                    "--api-url",
                    "https://api.github.test",
                    "--token",
                    "token",
                    "--json-output",
                    str(output_path),
                ],
            ):
                exit_code = validation_results_check.main()

            self.assertEqual(exit_code, 0)
            report = json.loads(output_path.read_text(encoding="utf-8"))
            self.assertEqual(report["status"], "skipped")
            self.assertIn("could not be parsed", report["message"])


if __name__ == "__main__":
    unittest.main()
