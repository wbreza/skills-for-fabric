#!/usr/bin/env python3
"""
Check whether a skill PR includes a Validation Results section when required.
"""

from __future__ import annotations

import argparse
import json
import os
import re
from collections.abc import Mapping, Sequence
from http.client import HTTPMessage
from pathlib import Path
from typing import Any
from urllib import error, request


REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_JSON_REPORT = REPO_ROOT / "validation-results.json"
GITHUB_API_VERSION = "2022-11-28"
VALIDATION_RESULTS_REGEX = re.compile(r"^#{2,3}\s+Validation Results\b", re.IGNORECASE | re.MULTILINE)


def has_validation_results_section(text: str | None) -> bool:
    """Return True when the markdown contains a Validation Results heading."""
    return bool(text and VALIDATION_RESULTS_REGEX.search(text))


def parse_next_link(link_header: str | None) -> str | None:
    """Extract the next-page URL from a GitHub Link header."""
    if not link_header:
        return None

    for segment in link_header.split(","):
        parts = [part.strip() for part in segment.split(";")]
        if len(parts) < 2:
            continue
        if 'rel="next"' not in parts[1:]:
            continue
        url_part = parts[0]
        if url_part.startswith("<") and url_part.endswith(">"):
            return url_part[1:-1]
    return None


def load_json_file(path: Path) -> Any:
    """Load JSON from disk."""
    return json.loads(path.read_text(encoding="utf-8"))


def coverage_report_is_usable(coverage_report: Any) -> bool:
    """Return False when the coverage report indicates the upstream step failed."""
    if not isinstance(coverage_report, Mapping):
        return False
    if coverage_report.get("overallStatus") == "ERROR":
        return False
    if "error" in coverage_report and coverage_report.get("error"):
        return False
    return True


def build_skipped_validation_results_report(
    *,
    event_payload: Mapping[str, Any],
    reason: str,
    upstream_error: str | None = None,
) -> dict[str, Any]:
    """Build a validation-results report when upstream coverage data is unavailable."""
    try:
        pull_request_number, _ = extract_pull_request_context(event_payload)
    except (ValueError, TypeError):
        pull_request_number = 0
    message = (
        "Skipped: the coverage-enforcement step did not produce a usable report. "
        f"{reason} See the 'Run coverage enforcement' step in this workflow run "
        "for the underlying error."
    )
    report: dict[str, Any] = {
        "status": "skipped",
        "required": False,
        "present": False,
        "location": None,
        "message": message,
        "pullRequestNumber": pull_request_number,
    }
    if upstream_error:
        report["upstreamError"] = upstream_error
    return report


def fetch_github_json(
    *,
    url: str,
    token: str,
    purpose: str,
) -> tuple[Any, HTTPMessage]:
    """Fetch JSON from the GitHub API."""
    if not token:
        raise ValueError(f"A GitHub token is required for {purpose}.")

    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": GITHUB_API_VERSION,
    }
    http_request = request.Request(url, headers=headers)
    try:
        with request.urlopen(http_request) as response:
            payload = json.loads(response.read().decode("utf-8"))
            return payload, response.headers
    except error.HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace").strip()
        raise RuntimeError(
            f"GitHub API returned HTTP {exc.code} while {purpose}: {details}"
        ) from exc
    except error.URLError as exc:
        raise RuntimeError(
            f"Could not reach the GitHub API while {purpose}: {exc.reason}"
        ) from exc


def extract_pull_request_context(event_payload: Mapping[str, Any]) -> tuple[int, str]:
    """Return the pull request number and body from the GitHub event payload."""
    pull_request = event_payload.get("pull_request")
    if not isinstance(pull_request, dict):
        raise ValueError("Event payload does not contain pull_request data.")

    number = pull_request.get("number") or event_payload.get("number")
    if not number:
        raise ValueError("Could not determine the pull request number from the event payload.")

    return int(number), str(pull_request.get("body") or "")


def fetch_pull_request_body(
    *,
    repo: str,
    pull_request_number: int,
    api_url: str,
    token: str,
) -> str:
    """Fetch the current pull request body from GitHub."""
    if not repo:
        raise ValueError("A GitHub repository is required to fetch PR details.")

    url = f"{api_url.rstrip('/')}/repos/{repo}/pulls/{pull_request_number}"
    payload, _headers = fetch_github_json(
        url=url,
        token=token,
        purpose="fetching pull request details",
    )
    if not isinstance(payload, Mapping):
        raise RuntimeError("GitHub pull request response was not a JSON object.")
    return str(payload.get("body") or "")


def fetch_issue_comments(
    *,
    repo: str,
    pull_request_number: int,
    api_url: str,
    token: str,
) -> list[dict[str, Any]]:
    """Fetch all issue comments for the pull request."""
    if not repo:
        raise ValueError("A GitHub repository is required to fetch PR comments.")

    comments: list[dict[str, Any]] = []
    next_url = (
        f"{api_url.rstrip('/')}/repos/{repo}/issues/{pull_request_number}/comments?per_page=100"
    )

    while next_url:
        payload, headers = fetch_github_json(
            url=next_url,
            token=token,
            purpose="fetching PR comments",
        )
        if not isinstance(payload, list):
            raise RuntimeError("GitHub comments response was not a JSON list.")
        comments.extend(item for item in payload if isinstance(item, dict))
        next_url = parse_next_link(headers.get("Link"))

    return comments


def evaluate_validation_results(
    *,
    required: bool,
    pull_request_body: str,
    comments: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Evaluate whether the Validation Results section is present."""
    if not required:
        return {
            "required": False,
            "present": False,
            "location": None,
            "status": "not-required",
            "message": "Validation Results are not required because no skill changes were detected.",
        }

    if has_validation_results_section(pull_request_body):
        return {
            "required": True,
            "present": True,
            "location": "PR body",
            "status": "present",
            "message": "Validation Results are present in the PR body.",
        }

    for comment in comments:
        user = comment.get("user")
        if isinstance(user, Mapping) and user.get("type") == "Bot":
            continue
        if has_validation_results_section(str(comment.get("body") or "")):
            return {
                "required": True,
                "present": True,
                "location": "PR comment",
                "status": "present",
                "message": "Validation Results are present in a non-bot PR comment.",
            }

    return {
        "required": True,
        "present": False,
        "location": None,
        "status": "missing",
        "message": (
            "Validation Results are required for skill PRs. Add the structured table from "
            "`.github/PULL_REQUEST_TEMPLATE/pull_request_template.md` to the PR body or a "
            "dedicated PR comment."
        ),
    }


def build_validation_results_report(
    *,
    coverage_report: Mapping[str, Any],
    event_payload: Mapping[str, Any],
    comments: Sequence[Mapping[str, Any]],
    pull_request_body: str | None = None,
) -> dict[str, Any]:
    """Build the validation-results report payload."""
    pull_request_number, event_pull_request_body = extract_pull_request_context(event_payload)
    summary = coverage_report.get("summary", {})
    if not isinstance(summary, Mapping):
        summary = {}

    report = evaluate_validation_results(
        required=bool(summary.get("validationResultsRequired")),
        pull_request_body=(
            event_pull_request_body if pull_request_body is None else pull_request_body
        ),
        comments=comments,
    )
    report["pullRequestNumber"] = pull_request_number
    return report


def write_json_report(path: Path, report: Mapping[str, Any]) -> None:
    """Write the JSON report to disk."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    """Parse command-line options."""
    parser = argparse.ArgumentParser(
        description="Check whether a pull request includes the required Validation Results section."
    )
    parser.add_argument(
        "--coverage-report",
        type=Path,
        required=True,
        help="Path to coverage-enforcement.json.",
    )
    parser.add_argument(
        "--event-path",
        type=Path,
        default=Path(os.environ.get("GITHUB_EVENT_PATH", "")) if os.environ.get("GITHUB_EVENT_PATH") else None,
        help="Path to the GitHub event payload JSON.",
    )
    parser.add_argument(
        "--repo",
        default=os.environ.get("GITHUB_REPOSITORY", ""),
        help="Repository in owner/name form.",
    )
    parser.add_argument(
        "--api-url",
        default=os.environ.get("GITHUB_API_URL", "https://api.github.com"),
        help="Base GitHub API URL.",
    )
    parser.add_argument(
        "--token",
        default=os.environ.get("GITHUB_TOKEN", ""),
        help="GitHub token used to read the current PR body and comments.",
    )
    parser.add_argument(
        "--json-output",
        type=Path,
        default=DEFAULT_JSON_REPORT,
        help="Where to write the JSON report.",
    )
    return parser.parse_args()


def main() -> int:
    """CLI entrypoint."""
    args = parse_args()
    if args.event_path is None:
        raise SystemExit("Missing --event-path (or GITHUB_EVENT_PATH).")

    event_payload = load_json_file(args.event_path.resolve())
    coverage_report_path = args.coverage_report.resolve()

    if not coverage_report_path.is_file():
        report = build_skipped_validation_results_report(
            event_payload=event_payload,
            reason=f"`{coverage_report_path.name}` was not produced.",
        )
        write_json_report(args.json_output.resolve(), report)
        print(report["message"])
        print(f"JSON report saved to: {args.json_output.resolve()}")
        return 0

    try:
        coverage_report = load_json_file(coverage_report_path)
    except (json.JSONDecodeError, OSError) as exc:
        report = build_skipped_validation_results_report(
            event_payload=event_payload,
            reason=f"`{coverage_report_path.name}` could not be parsed.",
            upstream_error=str(exc),
        )
        write_json_report(args.json_output.resolve(), report)
        print(report["message"])
        print(f"JSON report saved to: {args.json_output.resolve()}")
        return 0

    if not coverage_report_is_usable(coverage_report):
        upstream_error = None
        if isinstance(coverage_report, Mapping):
            upstream_error = (
                str(coverage_report.get("error")) if coverage_report.get("error") else None
            )
        report = build_skipped_validation_results_report(
            event_payload=event_payload,
            reason="The upstream report is flagged as ERROR.",
            upstream_error=upstream_error,
        )
        write_json_report(args.json_output.resolve(), report)
        print(report["message"])
        print(f"JSON report saved to: {args.json_output.resolve()}")
        return 0

    pull_request_number, pull_request_body = extract_pull_request_context(event_payload)
    summary = coverage_report.get("summary", {})
    required = bool(summary.get("validationResultsRequired")) if isinstance(summary, Mapping) else False

    comments: list[dict[str, Any]] = []
    if required:
        if not args.repo:
            raise SystemExit("Missing --repo (or GITHUB_REPOSITORY).")
        pull_request_body = fetch_pull_request_body(
            repo=args.repo,
            pull_request_number=pull_request_number,
            api_url=args.api_url,
            token=args.token,
        )
        if not has_validation_results_section(pull_request_body):
            comments = fetch_issue_comments(
                repo=args.repo,
                pull_request_number=pull_request_number,
                api_url=args.api_url,
                token=args.token,
            )

    report = build_validation_results_report(
        coverage_report=coverage_report,
        event_payload=event_payload,
        comments=comments,
        pull_request_body=pull_request_body,
    )
    write_json_report(args.json_output.resolve(), report)

    print(report["message"])
    print(f"JSON report saved to: {args.json_output.resolve()}")
    return 1 if report["status"] == "missing" else 0


if __name__ == "__main__":
    raise SystemExit(main())
