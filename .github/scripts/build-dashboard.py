#!/usr/bin/env python3
"""Build a static HTML dashboard from skill-test result artifacts.

Reads the schema-compliant tree documented in
`docs/skill-test-result-schema.md` (one or more `${date}/${run-id}/${skill}/`
trees) and emits a single self-contained `index.html` per-skill trend table.

Inputs:
    --input-root PATH   Directory containing one or more schema-compliant
                        `${date}/${run-id}/${skill}/` trees, typically produced
                        by downloading `smoke-results-schema-*` artifacts via
                        `gh run download`.
    --output-dir PATH   Directory to write `index.html` (and per-skill pages
                        if --per-skill-pages is set).
    --repo OWNER/NAME   Repo name for run-URL construction. Defaults to env
                        GITHUB_REPOSITORY.
    --window-days N     Aggregation window in days (default 30).

Output:
    index.html          Single-page dashboard with per-skill rows.

The output is intentionally minimalist: no JS frameworks, no Chart.js, no
build step. Sparklines are inline SVG. Total HTML payload is typically
< 50 KB for ~30 skills and ~30 days of runs.
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import sys
from collections import defaultdict
from pathlib import Path


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-root", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", "gim-home/skills-for-fabric"))
    parser.add_argument("--window-days", type=int, default=30)
    return parser.parse_args(argv)


def discover_runs(input_root: Path) -> list[dict]:
    """Walk input_root and return a list of run records.

    Returns:
        list of {date, run_id, skill, test_results: dict, run_url: str}
    """
    runs: list[dict] = []
    if not input_root.exists():
        print(f"warning: input root does not exist: {input_root}", file=sys.stderr)
        return runs

    # Expected layout: <input_root>/<...>/${date}/${run_id}/${skill}/testResults.json
    # The <...> prefix may exist when artifacts are downloaded into per-artifact subdirs.
    for results_path in input_root.rglob("testResults.json"):
        # Walk up: results_path / skill / run_id / date
        skill_dir = results_path.parent
        run_dir = skill_dir.parent
        date_dir = run_dir.parent
        skill = skill_dir.name
        run_id = run_dir.name
        date = date_dir.name

        # Skip directories that don't look like our schema (date should be yyyy-mm-dd).
        try:
            dt.datetime.strptime(date, "%Y-%m-%d")
        except ValueError:
            continue

        try:
            test_results = json.loads(results_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as e:
            print(f"warning: skipping malformed {results_path}: {e}", file=sys.stderr)
            continue

        # Sibling token-summary.jsonl (optional). One JSON object per line per
        # agent run; aggregate to per-test totals.
        token_summary_path = skill_dir / "token-summary.jsonl"
        token_totals: dict[str, dict[str, int]] = {}
        if token_summary_path.exists():
            try:
                for line in token_summary_path.read_text(encoding="utf-8").splitlines():
                    line = line.strip()
                    if not line:
                        continue
                    rec = json.loads(line)
                    name = rec.get("testName")
                    if not name:
                        continue
                    if name not in token_totals:
                        token_totals[name] = {"inputTokens": 0, "outputTokens": 0, "cacheReadTokens": 0, "cacheWriteTokens": 0, "runCount": 0}
                    for k in ("inputTokens", "outputTokens", "cacheReadTokens", "cacheWriteTokens"):
                        v = rec.get(k)
                        if isinstance(v, (int, float)):
                            token_totals[name][k] += int(v)
                    token_totals[name]["runCount"] += 1
            except (json.JSONDecodeError, OSError) as e:
                print(f"warning: skipping malformed {token_summary_path}: {e}", file=sys.stderr)

        # run_id may include an attempt suffix `<id>-<attempt>`; first segment is the run id
        # used for GH Actions URL construction.
        gh_run_id = run_id.split("-", 1)[0]
        runs.append({
            "date": date,
            "run_id": run_id,
            "gh_run_id": gh_run_id,
            "skill": skill,
            "test_results": test_results,
            "token_totals": token_totals,
            "results_path": str(results_path),
        })

    return runs


def aggregate_by_skill(runs: list[dict], window_days: int) -> dict:
    """Aggregate runs into a per-skill / per-date grid.

    Returns:
        {
            "by_skill": {skill: {"dates": {date: {"pass": int, "fail": int, "run_id": str}}}},
            "all_dates": sorted list of date strings (newest first),
            "all_skills": sorted list of skill names,
            "totals": {"runs": int, "skills": int, "dates": int},
                # runs counts only the runs that survived the window cutoff
                # (the caller may have downloaded a wider horizon for safety).
        }
    """
    today = dt.datetime.now(dt.timezone.utc).date()
    cutoff = today - dt.timedelta(days=window_days)

    by_skill: dict[str, dict] = defaultdict(lambda: {"dates": {}})
    all_dates: set[str] = set()
    all_skills: set[str] = set()
    # A "run" is one pipeline invocation = one (date, run_id) pair. The schema
    # produces one testResults.json per skill area under the same RUN_ID, so
    # counting raw file records would overcount a multi-skill nightly. Track
    # the unique (date, run_id) set instead.
    windowed_runs: set[tuple[str, str]] = set()

    def _attempt_key(run_id_str: str) -> tuple[int, int]:
        """Parse a run_id like '25858392829-1' into a (run, attempt) tuple of ints.

        Used to compare attempts within the same GitHub Actions run; without
        the attempt component, a re-run of the same workflow would lose to
        whichever attempt rglob() happened to encounter first.
        """
        parts = run_id_str.split("-", 1)
        try:
            run_int = int(parts[0])
        except ValueError:
            run_int = 0
        attempt_int = 0
        if len(parts) > 1:
            try:
                attempt_int = int(parts[1])
            except ValueError:
                attempt_int = 0
        return (run_int, attempt_int)

    for run in runs:
        run_date = dt.datetime.strptime(run["date"], "%Y-%m-%d").date()
        if run_date < cutoff:
            continue
        # A "run" is one pipeline invocation. Key by (date, gh_run_id) -- NOT
        # run_id-with-attempt -- so a re-run (attempts 1 and 2 of the same
        # workflow_run id) counts as one dashboard run, matching what the
        # per-skill grid below de-dupes to (latest attempt wins).
        windowed_runs.add((run["date"], run["gh_run_id"]))
        all_dates.add(run["date"])
        all_skills.add(run["skill"])

        pass_count = sum(1 for v in run["test_results"].values() if v.get("isPass"))
        fail_count = sum(1 for v in run["test_results"].values() if not v.get("isPass"))

        # If multiple runs landed for the same skill on the same date, keep the
        # one with the highest (run_id, attempt). Comparing as a tuple of ints
        # ensures a workflow re-run wins over the original attempt.
        prior = by_skill[run["skill"]]["dates"].get(run["date"])
        if not prior or _attempt_key(run["run_id"]) > _attempt_key(prior["run_id"]):
            # Compute per-day total tokens for the trend sparkline (sum across
            # all tests in this skill for this date).
            day_tokens = 0
            for tt in run.get("token_totals", {}).values():
                day_tokens += int(tt.get("inputTokens", 0)) + int(tt.get("outputTokens", 0))
            by_skill[run["skill"]]["dates"][run["date"]] = {
                "pass": pass_count,
                "fail": fail_count,
                "run_id": run["run_id"],
                "gh_run_id": run["gh_run_id"],
                "test_results": run["test_results"],
                "token_totals": run.get("token_totals", {}),
                "day_tokens": day_tokens,
            }

    return {
        "by_skill": dict(by_skill),
        "all_dates": sorted(all_dates, reverse=True),
        "all_skills": sorted(all_skills),
        "totals": {
            "runs": len(windowed_runs),
            "skills": len(all_skills),
            "dates": len(all_dates),
        },
    }


def render_sparkline(daily_pass_rates: list[float | None], width: int = 80, height: int = 20) -> str:
    """Render an inline SVG sparkline of pass rates (0.0..1.0, or None for missing).

    Missing days render as gaps; line connects only adjacent present points.
    """
    if not daily_pass_rates or all(v is None for v in daily_pass_rates):
        return f'<svg width="{width}" height="{height}" class="sparkline empty"><title>No data</title></svg>'

    step_x = width / max(1, len(daily_pass_rates) - 1)
    points: list[tuple[float, float]] = []
    for i, v in enumerate(daily_pass_rates):
        if v is None:
            points.append(None)  # type: ignore
        else:
            x = i * step_x
            y = height - (v * (height - 2)) - 1  # 1px padding top/bottom
            points.append((x, y))

    # Build polylines for contiguous runs of present points.
    polylines: list[str] = []
    current: list[str] = []
    for p in points:
        if p is None:
            if len(current) >= 2:
                polylines.append(f'<polyline points="{" ".join(current)}" />')
            current = []
        else:
            current.append(f"{p[0]:.1f},{p[1]:.1f}")
    if len(current) >= 2:
        polylines.append(f'<polyline points="{" ".join(current)}" />')

    # Dots for each present point.
    dots: list[str] = []
    for p in points:
        if p is not None:
            dots.append(f'<circle cx="{p[0]:.1f}" cy="{p[1]:.1f}" r="1.5" />')

    return (
        f'<svg width="{width}" height="{height}" class="sparkline" '
        f'preserveAspectRatio="none" viewBox="0 0 {width} {height}">'
        f'{"".join(polylines)}{"".join(dots)}</svg>'
    )


CSS = """
/* Lightweight Fabric-flavored theme. Uses Microsoft's Segoe UI Variable
   typography and a subset of Fabric brand tokens (the brand teal accent
   and brand-fill background tints). NOT a full Fluent UI adoption — see
   the README's "Styling" section if a richer adoption becomes warranted. */
:root {
  color-scheme: light dark;
  /* Fabric brand tokens (light) */
  --fabric-accent:        #117865;          /* Fabric brand teal */
  --fabric-accent-hover:  #0d6655;
  --bg:                   #ffffff;
  --bg-muted:             #faf9fb;          /* very light lavender tint */
  --bg-elevated:          #ffffff;
  --fg:                   #242424;
  --fg-muted:             #616161;
  --border:               #e6e4ec;
  --shadow-card:          0 1px 2px rgba(33, 31, 42, 0.06), 0 0 0 1px var(--border);
}
@media (prefers-color-scheme: dark) {
  :root {
    --fabric-accent:        #5fd2c5;
    --fabric-accent-hover:  #82e0d5;
    --bg:                   #0b0a0d;
    --bg-muted:             #161419;
    --bg-elevated:          #1a181f;
    --fg:                   #f5f5f5;
    --fg-muted:             #adacb1;
    --border:               #2c2832;
    --shadow-card:          0 1px 2px rgba(0, 0, 0, 0.5), 0 0 0 1px var(--border);
  }
}
* { box-sizing: border-box; }
body {
  font: 14px/1.5 "Segoe UI Variable", "Segoe UI", -apple-system, system-ui, sans-serif;
  font-feature-settings: "ss01";
  max-width: 1200px; margin: 0 auto; padding: 2em 1.5em;
  background: var(--bg); color: var(--fg);
}
h1 { font: 600 22px/1.2 "Segoe UI Variable Display", "Segoe UI", system-ui, sans-serif; margin: 0 0 0.25em 0; letter-spacing: -0.01em; }
h1::before { content: "🧪"; margin-right: 0.4em; font-size: 0.85em; vertical-align: -1px; }
.subtitle { color: var(--fg-muted); margin: 0 0 1.5em 0; font-size: 13px; }
.summary {
  margin: 1.5em 0; padding: 0.9em 1.1em;
  background: var(--bg-muted); border-radius: 8px;
  box-shadow: var(--shadow-card);
}
a { color: var(--fabric-accent); text-decoration: none; }
a:hover { color: var(--fabric-accent-hover); text-decoration: underline; }
table { border-collapse: separate; border-spacing: 0; width: 100%; margin-top: 1em; font-size: 13px; background: var(--bg-elevated); border-radius: 8px; overflow: hidden; box-shadow: var(--shadow-card); }
th, td { padding: 0.55em 0.9em; border-bottom: 1px solid var(--border); text-align: left; vertical-align: middle; }
tr:last-child td { border-bottom: none; }
th { background: var(--bg-muted); position: sticky; top: 0; font-weight: 600; font-size: 12px; text-transform: uppercase; letter-spacing: 0.03em; color: var(--fg-muted); }
th.num, td.num { text-align: right; font-variant-numeric: tabular-nums; }
.hint { margin-top: 0.4em; font-size: 12px; color: var(--fg-muted); font-style: italic; }
.pass-rate { font-variant-numeric: tabular-nums; font-weight: 600; }
.pass-rate.ok   { color: #117865; }
.pass-rate.warn { color: #b58300; }
.pass-rate.bad  { color: #c50f1f; }
.sparkline { display: inline-block; vertical-align: middle; }
.sparkline polyline { fill: none; stroke: #117865; stroke-width: 1.5; stroke-linejoin: round; stroke-linecap: round; }
.sparkline circle { fill: #117865; }
.sparkline.empty { opacity: 0.3; }
.tokens-cell { font-size: 13px; line-height: 1.3; }
.tokens-cell .meta { color: var(--fg-muted); }
.token-delta { font-size: 11px; font-weight: 600; margin-left: 0.4em; font-variant-numeric: tabular-nums; }
.token-delta.up   { color: #c50f1f; }
.token-delta.down { color: #117865; }
.token-delta.flat { color: var(--fg-muted); }
@media (prefers-color-scheme: dark) {
  .token-delta.up   { color: #ff6b76; }
  .token-delta.down { color: #5fd2c5; }
}
.history-block { padding: 0.6em 0.9em 0.2em; background: var(--bg-elevated); }
.history-label { font-size: 11px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.04em; color: var(--fg-muted); margin-bottom: 0.4em; }
.history-grid { width: auto; min-width: 50%; border-collapse: collapse; font-size: 12px; margin-bottom: 0.6em; background: transparent; box-shadow: none; }
.history-grid th, .history-grid td { padding: 0.3em 0.9em; border: none; border-bottom: 1px solid var(--border); background: transparent; }
.history-grid tr:last-child td { border-bottom: none; }
.history-grid th { background: transparent; position: static; }
.history-date { font-variant-numeric: tabular-nums; }
footer { margin-top: 3em; color: var(--fg-muted); font-size: 12px; }
.empty-state { text-align: center; padding: 3em; color: var(--fg-muted); }

/* Per-test detail rows (expandable under each skill row). */
tr.details td { background: var(--bg-muted); padding: 0; }
details.skill-details { margin: 0; padding: 0; }
details.skill-details > summary { cursor: pointer; padding: 0.5em 0.9em; color: var(--fg-muted); font-size: 12px; user-select: none; list-style: none; }
details.skill-details > summary::-webkit-details-marker { display: none; }
details.skill-details > summary::before { content: "▸ "; display: inline-block; transition: transform 0.15s; }
details.skill-details[open] > summary::before { content: "▾ "; }
.test-grid { width: 100%; border-collapse: collapse; font-size: 12px; background: var(--bg-elevated); }
.test-grid td { border: none; padding: 0.35em 0.9em; vertical-align: top; }
.test-grid tr + tr td { border-top: 1px solid var(--border); }
.test-grid tr:nth-child(even) td { background: var(--bg-muted); }
.status-badge { display: inline-block; min-width: 1.4em; text-align: center; padding: 0.05em 0.45em; border-radius: 4px; font-weight: 600; font-variant-numeric: tabular-nums; font-size: 11px; }
.status-badge.Y { background: #dff6dd; color: #0e7032; }
.status-badge.F { background: #fff4ce; color: #855700; }
.status-badge.N { background: #fde7e9; color: #a01f23; }
@media (prefers-color-scheme: dark) {
  .pass-rate.ok   { color: #6ccb8f; }
  .pass-rate.warn { color: #e8c466; }
  .pass-rate.bad  { color: #ff6b76; }
  .sparkline polyline { stroke: #6ccb8f; }
  .sparkline circle { fill: #6ccb8f; }
  .status-badge.Y { background: #0a3a16; color: #6ccb8f; }
  .status-badge.F { background: #3a2a00; color: #e8c466; }
  .status-badge.N { background: #4a0a14; color: #ff6b76; }
}
.test-grid .test-name { font-family: ui-monospace, "Cascadia Code", Consolas, "SF Mono", monospace; word-break: break-word; }
.test-grid .duration { color: var(--fg-muted); font-variant-numeric: tabular-nums; white-space: nowrap; }
.test-grid .meta { color: var(--fg-muted); font-size: 11px; margin-top: 0.2em; }
.test-grid .meta .miss { color: #c50f1f; }
.test-grid .meta .flaky { color: #b58300; }
@media (prefers-color-scheme: dark) {
  .test-grid .meta .miss { color: #ff6b76; }
  .test-grid .meta .flaky { color: #e8c466; }
}
"""


def _safe_url(raw: object) -> str | None:
    """Return ``raw`` if it's a string starting with ``http://`` or ``https://``.

    Used to validate URLs coming from artifact data before placing them in an
    ``<a href="...">``: a malicious or buggy ``flakyIssue`` value of
    ``javascript:alert(1)`` would otherwise execute when a reviewer clicks the
    link, even with HTML attribute escaping. Returns ``None`` for any value
    that doesn't look like a plain web URL; callers render the value as text
    in that case.
    """
    if not isinstance(raw, str):
        return None
    s = raw.strip()
    if s.lower().startswith("http://") or s.lower().startswith("https://"):
        return s
    return None


def _render_token_delta(dates_data: dict) -> str:
    """Render an inline `↑3%` / `↓5%` / `→0%` indicator next to a window-total
    token count.

    Compares the latest day with token data to the next-most-recent day with
    token data. Returns empty string when fewer than 2 token-bearing days exist
    (graceful degradation on day 1 of a fresh window). Sign convention:
    rising tokens is BAD (skill is growing in cost), falling is good.
    Threshold is ±5%; within that band we show a neutral `→` indicator so the
    viewer knows we checked, not "couldn't compute".
    """
    days_with_tokens = sorted(
        [d for d, day in dates_data.items() if isinstance(day.get("day_tokens"), (int, float)) and day["day_tokens"] > 0],
        reverse=True,  # newest first
    )
    if len(days_with_tokens) < 2:
        return ""

    latest = int(dates_data[days_with_tokens[0]]["day_tokens"])
    prior  = int(dates_data[days_with_tokens[1]]["day_tokens"])
    if prior <= 0:
        return ""
    pct = (latest - prior) / prior * 100.0

    if pct > 5:
        arrow, klass = "↑", "up"
    elif pct < -5:
        arrow, klass = "↓", "down"
    else:
        arrow, klass = "→", "flat"
    return f' <span class="token-delta {klass}" title="latest day vs prior day">{arrow}{abs(pct):.0f}%</span>'


def _render_daily_history(dates_data: dict, repo: str) -> str:
    """Render a small per-day breakdown table for one skill, newest first.

    Surfaces actual numbers per day (date · pass/total · tokens · run link)
    so viewers can read the history without inferring from a sparkline shape.
    Only renders when 2+ dates exist; single-day skills get nothing (the main
    row already covers that case).
    """
    if not dates_data or len(dates_data) < 2:
        return ""

    rows: list[str] = []
    for date in sorted(dates_data.keys(), reverse=True):
        day = dates_data[date]
        pass_count = int(day.get("pass") or 0)
        fail_count = int(day.get("fail") or 0)
        total = pass_count + fail_count
        day_tokens = int(day.get("day_tokens") or 0)
        tokens_str = f"{day_tokens:,}" if day_tokens > 0 else "—"
        rate_str = f"{int(round(pass_count / total * 100))}%" if total else "—"
        gh_run_id = day.get("gh_run_id")
        if gh_run_id:
            # Mirror the URL escape pattern used by the main skill-row link:
            # assemble first, then html.escape the whole href. This keeps both
            # call sites consistent so a future contributor doesn't have to
            # reason about which approach is in play here.
            run_url = f"https://github.com/{repo}/actions/runs/{gh_run_id}"
            link = f' <a href="{html.escape(run_url)}" title="GitHub Actions run">↗</a>'
        else:
            link = ""
        rows.append(
            "<tr>"
            f'<td class="history-date">{html.escape(date)}{link}</td>'
            f'<td class="num">{pass_count} / {total}</td>'
            f'<td class="num">{rate_str}</td>'
            f'<td class="num">{tokens_str}</td>'
            "</tr>"
        )

    return (
        '<div class="history-block">'
        '<div class="history-label">Daily history</div>'
        '<table class="history-grid">'
        '<thead><tr>'
        '<th>Date</th>'
        '<th class="num">Pass / total</th>'
        '<th class="num">Rate</th>'
        '<th class="num">Tokens</th>'
        '</tr></thead>'
        f'<tbody>{"".join(rows)}</tbody>'
        '</table>'
        '</div>'
    )


def _render_test_details(test_results: dict, token_totals: dict | None = None, daily_history_html: str = "") -> str:
    """Render a collapsible per-test details block for one skill row.

    `test_results` is the inner object of a per-skill testResults.json:
    {test_name: {isPass, message, rawStatus?, durationSeconds?,
                 foundSkills?, foundResults?, missingSkills?,
                 missingResults?, flakyIssue?, warnings?}}

    `token_totals` is the per-test token usage rollup from token-summary.jsonl:
    {test_name: {inputTokens, outputTokens, cacheReadTokens, cacheWriteTokens, runCount}}
    Missing or empty token_totals results in an em-dash placeholder per row.
    """
    if not test_results:
        return ""

    token_totals = token_totals or {}

    rows: list[str] = []
    for name, t in test_results.items():
        raw_status = t.get("rawStatus") or ("Y" if t.get("isPass") else "N")
        badge_class = raw_status if raw_status in ("Y", "F", "N") else "N"
        duration = t.get("durationSeconds")
        duration_html = f'<td class="duration">{duration:.1f}s</td>' if isinstance(duration, (int, float)) else '<td class="duration">—</td>'

        meta_parts: list[str] = []
        found_skills = t.get("foundSkills") or []
        if found_skills:
            meta_parts.append("✓ skill: " + ", ".join(html.escape(s) for s in found_skills))
        found_results = t.get("foundResults") or []
        if found_results:
            meta_parts.append("✓ result: " + ", ".join(html.escape(r) for r in found_results))
        missing_skills = t.get("missingSkills") or []
        if missing_skills:
            meta_parts.append('<span class="miss">✗ missing skill: ' + ", ".join(html.escape(s) for s in missing_skills) + "</span>")
        missing_results = t.get("missingResults") or []
        if missing_results:
            meta_parts.append('<span class="miss">✗ missing result: ' + ", ".join(html.escape(r) for r in missing_results) + "</span>")
        warnings = t.get("warnings") or []
        if warnings:
            meta_parts.append('<span class="miss">⚠ ' + "; ".join(html.escape(w) for w in warnings) + "</span>")
        flaky_issue = t.get("flakyIssue")
        if flaky_issue:
            safe_flaky = _safe_url(flaky_issue)
            if safe_flaky:
                meta_parts.append(f'<span class="flaky">🟡 flaky: <a href="{html.escape(safe_flaky)}">issue</a></span>')
            else:
                meta_parts.append(f'<span class="flaky">🟡 flaky: {html.escape(str(flaky_issue))}</span>')

        meta_html = ('<br>' + '<br>'.join(meta_parts)) if meta_parts else ""
        meta_cell = f'<div class="meta">{meta_html}</div>' if meta_html else ""

        # Per-test token rollup (sum of inputTokens + outputTokens across runs
        # of this test in the window). cache-read / cache-write are tracked but
        # not surfaced in the cell — they're noise for "is this skill drifting?".
        token_rec = token_totals.get(name) or {}
        billable = int(token_rec.get("inputTokens") or 0) + int(token_rec.get("outputTokens") or 0)
        if billable > 0:
            tokens_html = f'<td class="num">{billable:,}</td>'
        else:
            tokens_html = '<td class="num meta">&mdash;</td>'

        rows.append(
            "<tr>"
            f'<td><span class="status-badge {badge_class}">{badge_class}</span></td>'
            f'<td class="test-name">{html.escape(name)}{meta_cell}</td>'
            f"{duration_html}"
            f"{tokens_html}"
            "</tr>"
        )

    count = len(test_results)
    return (
        '<tr class="details"><td colspan="6">'
        '<details class="skill-details">'
        f'<summary>Show {count} test{"s" if count != 1 else ""}</summary>'
        f'{daily_history_html}'
        '<table class="test-grid">'
        f'{"".join(rows)}'
        "</table>"
        "</details>"
        "</td></tr>"
    )


def render_html(aggregated: dict, repo: str, window_days: int) -> str:
    """Render the aggregated data into a single index.html."""
    generated = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    by_skill = aggregated["by_skill"]
    all_dates_sorted = sorted(aggregated["all_dates"])  # oldest first for sparkline
    skills = aggregated["all_skills"]
    totals = aggregated["totals"]

    if not skills:
        return _empty_html(generated, window_days)

    rows_html: list[str] = []
    for skill in skills:
        dates_data = by_skill[skill]["dates"]

        # Pass rate per day, in chronological order (oldest -> newest) for sparkline.
        daily_rates: list[float | None] = []
        for d in all_dates_sorted:
            day = dates_data.get(d)
            if day is None:
                daily_rates.append(None)
            else:
                total = day["pass"] + day["fail"]
                daily_rates.append(day["pass"] / total if total else None)

        # Latest day for THIS skill -- not the newest date across the whole
        # dashboard. If a smoke run only covers one skill today, every other
        # skill's row should still show its most recent in-window result
        # rather than ""—"" (no data).
        skill_dates = sorted(dates_data.keys(), reverse=True) if dates_data else []
        latest_day_str = skill_dates[0] if skill_dates else None
        latest = dates_data.get(latest_day_str) if latest_day_str else None
        latest_summary = "—"
        latest_link = ""
        rate_class = ""
        rate_str = "—"
        if latest:
            total = latest["pass"] + latest["fail"]
            rate = latest["pass"] / total if total else 0
            rate_class = "ok" if rate >= 0.9 else ("warn" if rate >= 0.5 else "bad")
            rate_str = f"{rate * 100:.0f}%"
            latest_summary = f"{latest['pass']}/{total}"
            run_url = f"https://github.com/{repo}/actions/runs/{latest['gh_run_id']}"
            latest_link = f' <a href="{html.escape(run_url)}" title="GitHub Actions run">↗</a>'

        # Window totals.
        win_pass = sum(d["pass"] for d in dates_data.values())
        win_fail = sum(d["fail"] for d in dates_data.values())
        win_total = win_pass + win_fail
        win_rate = win_pass / win_total if win_total else None

        # Tokens cell = window-total tokens + a delta-vs-prior-day indicator
        # (latest day with tokens vs the next-most-recent day with tokens).
        # The delta -- not the line shape -- is what answers Shay's "track
        # tokens over time" guardrail; an inline sparkline competed visually
        # with the pass-rate trend column and added nothing once you knew the
        # direction. With <2 days of token data the delta degrades silently
        # (no arrow appended) so the cell still renders cleanly on day 1.
        win_tokens = sum(int(d.get("day_tokens") or 0) for d in dates_data.values())
        if win_tokens > 0:
            tokens_cell = f"{win_tokens:,}{_render_token_delta(dates_data)}"
        else:
            tokens_cell = '<span class="meta">no data</span>'

        rows_html.append(
            f"<tr>"
            f'<td><strong>{html.escape(skill)}</strong></td>'
            f'<td class="num">{latest_summary}{latest_link}</td>'
            f'<td class="pass-rate {rate_class}">{rate_str}</td>'
            f'<td>{render_sparkline(daily_rates)}</td>'
            f'<td class="num">{win_pass} / {win_total}</td>'
            f'<td class="num tokens-cell">{tokens_cell}</td>'
            f"</tr>"
        )
        # Expandable per-test details under the skill row, populated from
        # the latest day's enriched test_results (rawStatus / duration /
        # found+missing skills + results when present). Also surface per-test
        # billable tokens (inputTokens + outputTokens summed over the window)
        # from the day's token_totals rollup -- helps spot which specific test
        # is driving the skill's window-total token cost. The expanded view
        # also includes a per-day breakdown table when 2+ dates exist, so
        # viewers can read actual numbers instead of interpreting a sparkline.
        if latest and latest.get("test_results"):
            daily_history_html = _render_daily_history(dates_data, repo)
            rows_html.append(_render_test_details(latest["test_results"], latest.get("token_totals", {}), daily_history_html))

    # Compute the sparkline-hint banner outside the f-string for readability:
    # avoids nested ternaries inside a multi-line template and keeps the
    # template's interpolation slots one-name-each.
    if totals['dates'] < 2:
        sparkline_hint = '<div class="hint">Trend sparklines render as a single dot until at least 2 dates of data accumulate. Tokens show a delta arrow vs the prior day once a second day arrives; the per-skill expanded view also gains a daily history table.</div>'
    else:
        sparkline_hint = ''

    body = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>skills-for-fabric — smoke dashboard</title>
<style>{CSS}</style>
</head>
<body>
<h1>skills-for-fabric smoke dashboard</h1>
<p class="subtitle">Generated {html.escape(generated)} from the last {window_days} day(s) of smoke runs.
Schema: <code>docs/skill-test-result-schema.md</code>.</p>

<div class="summary">
  <strong>Window totals.</strong>
  {totals['runs']} run(s) across {totals['skills']} skill(s) over {totals['dates']} date(s).
  {sparkline_hint}
</div>

<table>
<thead>
<tr><th>Skill area</th><th class="num">Latest</th><th class="num">Rate</th><th>Trend (last {window_days}d)</th><th class="num">Window pass / total</th><th class="num">Tokens (window)</th></tr>
</thead>
<tbody>
{chr(10).join(rows_html)}
</tbody>
</table>

<footer>
Static dashboard built by <code>.github/scripts/build-dashboard.py</code>.
Source: <a href="https://github.com/{html.escape(repo)}">{html.escape(repo)}</a>.
</footer>
</body>
</html>
"""
    return body


def _empty_html(generated: str, window_days: int) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>skills-for-fabric — smoke dashboard</title>
<style>{CSS}</style>
</head>
<body>
<h1>skills-for-fabric smoke dashboard</h1>
<p class="subtitle">Generated {html.escape(generated)}. Window: last {window_days} day(s).</p>
<div class="empty-state">
  <p>No smoke-results artifacts found yet for this window.</p>
  <p>The first results will appear here after a smoke run uploads a <code>smoke-results-schema-*</code> artifact.</p>
</div>
</body>
</html>
"""


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    args.output_dir.mkdir(parents=True, exist_ok=True)

    runs = discover_runs(args.input_root)
    print(f"Discovered {len(runs)} run record(s) in {args.input_root}")

    aggregated = aggregate_by_skill(runs, args.window_days)
    print(
        f"Aggregated: {aggregated['totals']['runs']} runs, "
        f"{aggregated['totals']['skills']} skills, "
        f"{aggregated['totals']['dates']} dates within last {args.window_days} day(s)"
    )

    html_str = render_html(aggregated, repo=args.repo, window_days=args.window_days)
    out_index = args.output_dir / "index.html"
    out_index.write_text(html_str, encoding="utf-8")
    print(f"Wrote {out_index} ({len(html_str)} bytes)")

    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
