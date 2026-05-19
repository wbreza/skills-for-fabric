"""Unit tests for .github/scripts/build-dashboard.py.

Covers the aggregation edge cases identified by Copilot reviewer on PR #203:
- Window cutoff: pre-cutoff runs must not inflate the rendered totals.
- Rerun ordering: a workflow re-run (higher attempt) must replace the
  prior attempt for the same (skill, date).
- Empty-state HTML render.
- Sparkline gaps for missing days.
- HTML escaping of skill names / repo names.
"""

from __future__ import annotations

import datetime as dt
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


SCRIPT_PATH = Path(__file__).resolve().parents[1] / ".github" / "scripts" / "build-dashboard.py"
SPEC = importlib.util.spec_from_file_location("build_dashboard", SCRIPT_PATH)
assert SPEC is not None and SPEC.loader is not None
build_dashboard = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(build_dashboard)


def _write_results(root: Path, date: str, run_id: str, skill: str, results: dict) -> Path:
    skill_dir = root / date / run_id / skill
    skill_dir.mkdir(parents=True, exist_ok=True)
    out = skill_dir / "testResults.json"
    out.write_text(json.dumps(results), encoding="utf-8")
    return out


class DiscoverRunsTests(unittest.TestCase):
    def test_returns_empty_list_when_root_missing(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            missing = Path(td) / "does-not-exist"
            self.assertEqual(build_dashboard.discover_runs(missing), [])

    def test_returns_empty_list_when_no_results_files(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            (Path(td) / "noise").mkdir()
            self.assertEqual(build_dashboard.discover_runs(Path(td)), [])

    def test_skips_directories_with_non_iso_dates(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            _write_results(root, "not-a-date", "1-1", "sqldw", {"t": {"isPass": True}})
            self.assertEqual(build_dashboard.discover_runs(root), [])

    def test_extracts_gh_run_id_from_run_id_with_attempt(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            today_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
            _write_results(root, today_iso, "12345-2", "sqldw", {"t": {"isPass": True}})
            runs = build_dashboard.discover_runs(root)
            self.assertEqual(len(runs), 1)
            self.assertEqual(runs[0]["run_id"], "12345-2")
            self.assertEqual(runs[0]["gh_run_id"], "12345")
            # No token-summary.jsonl present → token_totals defaults to {}.
            self.assertEqual(runs[0]["token_totals"], {})

    def test_discovers_token_summary_jsonl(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            today_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
            results_path = _write_results(root, today_iso, "1-1", "sqldw", {"t1": {"isPass": True}})
            token_path = results_path.parent / "token-summary.jsonl"
            token_path.write_text(
                '{"testName":"t1","inputTokens":4210,"outputTokens":612,"cacheReadTokens":0,"cacheWriteTokens":0}\n',
                encoding="utf-8",
            )
            runs = build_dashboard.discover_runs(root)
            self.assertIn("t1", runs[0]["token_totals"])
            self.assertEqual(runs[0]["token_totals"]["t1"]["inputTokens"], 4210)
            self.assertEqual(runs[0]["token_totals"]["t1"]["outputTokens"], 612)
            self.assertEqual(runs[0]["token_totals"]["t1"]["runCount"], 1)

    def test_token_summary_aggregates_multiple_runs_of_same_test(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            today_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
            results_path = _write_results(root, today_iso, "1-1", "sqldw", {"t1": {"isPass": True}})
            (results_path.parent / "token-summary.jsonl").write_text(
                '\n'.join([
                    '{"testName":"t1","inputTokens":1000,"outputTokens":100,"cacheReadTokens":0,"cacheWriteTokens":0}',
                    '{"testName":"t1","inputTokens":2000,"outputTokens":200,"cacheReadTokens":0,"cacheWriteTokens":0}',
                ]),
                encoding="utf-8",
            )
            runs = build_dashboard.discover_runs(root)
            self.assertEqual(runs[0]["token_totals"]["t1"]["inputTokens"], 3000)
            self.assertEqual(runs[0]["token_totals"]["t1"]["outputTokens"], 300)
            self.assertEqual(runs[0]["token_totals"]["t1"]["runCount"], 2)

    def test_malformed_token_jsonl_does_not_break_discovery(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            today_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
            results_path = _write_results(root, today_iso, "1-1", "sqldw", {"t1": {"isPass": True}})
            (results_path.parent / "token-summary.jsonl").write_text(
                "not valid json at all\n", encoding="utf-8",
            )
            # Discovery still works; token_totals is just empty.
            runs = build_dashboard.discover_runs(root)
            self.assertEqual(len(runs), 1)
            self.assertEqual(runs[0]["token_totals"], {})


class AggregateByDateWindowTests(unittest.TestCase):
    """Reviewer comment C: pre-cutoff runs must not be reported in totals.runs."""

    def _make_run(self, days_ago: int, skill: str = "sqldw") -> dict:
        run_date = (dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(days=days_ago))
        return {
            "date": run_date.strftime("%Y-%m-%d"),
            "run_id": f"{100 + days_ago}-1",
            "gh_run_id": str(100 + days_ago),
            "skill": skill,
            "test_results": {"t": {"isPass": True}},
        }

    def test_totals_runs_counts_only_post_cutoff_runs(self) -> None:
        runs = [self._make_run(2), self._make_run(40), self._make_run(50)]
        result = build_dashboard.aggregate_by_skill(runs, window_days=30)
        # Only the days_ago=2 run is within the 30-day window.
        self.assertEqual(result["totals"]["runs"], 1)
        self.assertEqual(result["totals"]["skills"], 1)
        self.assertEqual(result["totals"]["dates"], 1)

    def test_totals_runs_is_zero_when_all_runs_are_pre_cutoff(self) -> None:
        runs = [self._make_run(60), self._make_run(90)]
        result = build_dashboard.aggregate_by_skill(runs, window_days=30)
        self.assertEqual(result["totals"]["runs"], 0)
        self.assertEqual(result["all_skills"], [])


    def test_multi_skill_same_run_counts_as_one_run(self) -> None:
        """Reviewer comment I: one workflow producing testResults.json per skill
        area must register as one run, not N."""
        # Same date + run_id, three different skill areas.
        run = self._make_run(2)
        run["run_id"] = "99999-1"
        run["gh_run_id"] = "99999"
        runs = [
            {**run, "skill": "sqldw"},
            {**run, "skill": "spark"},
            {**run, "skill": "powerbi"},
        ]
        result = build_dashboard.aggregate_by_skill(runs, window_days=30)
        self.assertEqual(result["totals"]["runs"], 1)
        self.assertEqual(result["totals"]["skills"], 3)
        self.assertEqual(result["totals"]["dates"], 1)

    def test_two_distinct_runs_same_skill_count_as_two_runs(self) -> None:
        runs = [
            self._make_run(2),  # run_id 102-1
            self._make_run(3),  # run_id 103-1
        ]
        result = build_dashboard.aggregate_by_skill(runs, window_days=30)
        self.assertEqual(result["totals"]["runs"], 2)
        self.assertEqual(result["totals"]["dates"], 2)


class AttemptOrderingTests(unittest.TestCase):
    """Reviewer comment D: rerun (higher attempt) must replace the prior attempt."""

    def setUp(self) -> None:
        # Capture today's UTC date ONCE per test to avoid a midnight-rollover
        # race between fixture creation and assertion lookup (reviewer K).
        self.today_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")

    def _make_run(self, run_id_with_attempt: str, is_pass: bool) -> dict:
        return {
            "date": self.today_iso,
            "run_id": run_id_with_attempt,
            "gh_run_id": run_id_with_attempt.split("-", 1)[0],
            "skill": "sqldw",
            "test_results": {"t": {"isPass": is_pass}},
        }

    def test_higher_attempt_wins_for_same_run(self) -> None:
        # rglob() order is not deterministic; simulate the attempt-1 being seen first.
        runs = [
            self._make_run("12345-1", is_pass=False),
            self._make_run("12345-2", is_pass=True),
        ]
        result = build_dashboard.aggregate_by_skill(runs, window_days=30)
        latest = result["by_skill"]["sqldw"]["dates"][self.today_iso]
        self.assertEqual(latest["run_id"], "12345-2")
        self.assertEqual(latest["pass"], 1)
        self.assertEqual(latest["fail"], 0)

    def test_higher_attempt_wins_regardless_of_input_order(self) -> None:
        runs = [
            self._make_run("12345-2", is_pass=True),
            self._make_run("12345-1", is_pass=False),
        ]
        result = build_dashboard.aggregate_by_skill(runs, window_days=30)
        latest = result["by_skill"]["sqldw"]["dates"][self.today_iso]
        self.assertEqual(latest["run_id"], "12345-2")

    def test_higher_run_id_wins_across_distinct_runs(self) -> None:
        runs = [
            self._make_run("9999999-1", is_pass=False),
            self._make_run("88-1", is_pass=True),
        ]
        result = build_dashboard.aggregate_by_skill(runs, window_days=30)
        latest = result["by_skill"]["sqldw"]["dates"][self.today_iso]
        self.assertEqual(latest["run_id"], "9999999-1")


class SparklineTests(unittest.TestCase):
    def test_empty_data_returns_empty_svg(self) -> None:
        svg = build_dashboard.render_sparkline([])
        self.assertIn('class="sparkline empty"', svg)
        self.assertIn("No data", svg)

    def test_all_missing_returns_empty_svg(self) -> None:
        svg = build_dashboard.render_sparkline([None, None, None])
        self.assertIn('class="sparkline empty"', svg)

    def test_single_point_renders_circle_no_polyline(self) -> None:
        svg = build_dashboard.render_sparkline([1.0])
        self.assertIn("<circle", svg)
        self.assertNotIn("<polyline", svg)

    def test_gaps_break_polylines(self) -> None:
        svg = build_dashboard.render_sparkline([1.0, 1.0, None, 1.0, 1.0])
        # Two separate polyline segments either side of the gap.
        self.assertEqual(svg.count("<polyline"), 2)


class TokensColumnTests(unittest.TestCase):
    """Skill-row level token aggregation rendered into the new column."""

    def test_html_includes_tokens_column_header(self) -> None:
        today_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
        agg = {
            "by_skill": {
                "sqldw": {
                    "dates": {
                        today_iso: {
                            "pass": 1, "fail": 0, "run_id": "1-1", "gh_run_id": "1",
                            "test_results": {"t": {"isPass": True}},
                            "token_totals": {},
                            "day_tokens": 0,
                        }
                    }
                }
            },
            "all_dates": [today_iso],
            "all_skills": ["sqldw"],
            "totals": {"runs": 1, "skills": 1, "dates": 1},
        }
        html_str = build_dashboard.render_html(agg, repo="org/repo", window_days=30)
        # Header reads "Tokens (window)" and carries the num class so it
        # right-aligns the same way the cell data does.
        self.assertIn('class="num">Tokens (window)', html_str)

    def test_html_numeric_th_have_num_class(self) -> None:
        # Each numeric column header (Latest / Rate / Window pass / total /
        # Tokens) must carry class="num" so the CSS right-aligns the header
        # text. Without this, headers center-align by browser default while
        # cells right-align, producing visible misalignment under the values.
        today_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
        agg = {
            "by_skill": {
                "sqldw": {
                    "dates": {
                        today_iso: {"pass": 1, "fail": 0, "run_id": "1-1", "gh_run_id": "1", "token_totals": {}, "day_tokens": 0}
                    }
                }
            },
            "all_dates": [today_iso], "all_skills": ["sqldw"],
            "totals": {"runs": 1, "skills": 1, "dates": 1},
        }
        html_str = build_dashboard.render_html(agg, repo="org/repo", window_days=30)
        self.assertIn('<th class="num">Latest</th>', html_str)
        self.assertIn('<th class="num">Rate</th>', html_str)
        self.assertIn('<th class="num">Window pass / total</th>', html_str)
        self.assertIn('<th class="num">Tokens (window)</th>', html_str)

    def test_html_shows_sparkline_hint_when_single_date(self) -> None:
        # Single-date windows render sparklines as a single dot; surface that
        # to the viewer instead of leaving it as an unexplained mystery.
        today_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
        agg = {
            "by_skill": {
                "sqldw": {
                    "dates": {
                        today_iso: {"pass": 1, "fail": 0, "run_id": "1-1", "gh_run_id": "1", "token_totals": {}, "day_tokens": 0}
                    }
                }
            },
            "all_dates": [today_iso], "all_skills": ["sqldw"],
            "totals": {"runs": 1, "skills": 1, "dates": 1},
        }
        html_str = build_dashboard.render_html(agg, repo="org/repo", window_days=30)
        self.assertIn('class="hint"', html_str)
        self.assertIn('at least 2 dates', html_str)

    def test_html_hides_sparkline_hint_when_multiple_dates(self) -> None:
        # With 2+ dates the sparkline draws a line; no need to apologise for it.
        today_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
        yesterday_iso = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=1)).strftime("%Y-%m-%d")
        agg = {
            "by_skill": {
                "sqldw": {
                    "dates": {
                        today_iso: {"pass": 1, "fail": 0, "run_id": "2-1", "gh_run_id": "2", "token_totals": {}, "day_tokens": 0},
                        yesterday_iso: {"pass": 1, "fail": 0, "run_id": "1-1", "gh_run_id": "1", "token_totals": {}, "day_tokens": 0},
                    }
                }
            },
            "all_dates": [today_iso, yesterday_iso], "all_skills": ["sqldw"],
            "totals": {"runs": 2, "skills": 1, "dates": 2},
        }
        html_str = build_dashboard.render_html(agg, repo="org/repo", window_days=30)
        self.assertNotIn('class="hint"', html_str)

    def test_html_renders_no_data_when_tokens_missing(self) -> None:
        today_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
        agg = {
            "by_skill": {
                "sqldw": {
                    "dates": {
                        today_iso: {
                            "pass": 1, "fail": 0, "run_id": "1-1", "gh_run_id": "1",
                            "test_results": {"t": {"isPass": True}},
                        }
                    }
                }
            },
            "all_dates": [today_iso],
            "all_skills": ["sqldw"],
            "totals": {"runs": 1, "skills": 1, "dates": 1},
        }
        html_str = build_dashboard.render_html(agg, repo="org/repo", window_days=30)
        # Render does not crash when token_totals/day_tokens are absent.
        self.assertIn("no data", html_str)

    def test_html_renders_total_tokens_when_present(self) -> None:
        today_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
        agg = {
            "by_skill": {
                "sqldw": {
                    "dates": {
                        today_iso: {
                            "pass": 1, "fail": 0, "run_id": "1-1", "gh_run_id": "1",
                            "test_results": {"t": {"isPass": True}},
                            "token_totals": {"t": {"inputTokens": 4210, "outputTokens": 612, "cacheReadTokens": 0, "cacheWriteTokens": 0, "runCount": 1}},
                            "day_tokens": 4822,
                        }
                    }
                }
            },
            "all_dates": [today_iso],
            "all_skills": ["sqldw"],
            "totals": {"runs": 1, "skills": 1, "dates": 1},
        }
        html_str = build_dashboard.render_html(agg, repo="org/repo", window_days=30)
        self.assertIn("4,822", html_str)
        # Token sparkline was removed (PR #219); cells now show a delta arrow
        # vs prior day instead. With only 1 date of data, no delta is shown.
        self.assertNotIn('class="sparkline tokens"', html_str)
        self.assertNotIn('class="token-delta', html_str)

    def test_html_renders_token_delta_up_when_latest_grew(self) -> None:
        today_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
        yesterday_iso = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=1)).strftime("%Y-%m-%d")
        agg = {
            "by_skill": {
                "sqldw": {
                    "dates": {
                        today_iso:     {"pass": 1, "fail": 0, "run_id": "2-1", "gh_run_id": "2", "test_results": {"t": {"isPass": True}}, "token_totals": {}, "day_tokens": 1200},
                        yesterday_iso: {"pass": 1, "fail": 0, "run_id": "1-1", "gh_run_id": "1", "test_results": {"t": {"isPass": True}}, "token_totals": {}, "day_tokens": 1000},
                    }
                }
            },
            "all_dates": [today_iso, yesterday_iso], "all_skills": ["sqldw"],
            "totals": {"runs": 2, "skills": 1, "dates": 2},
        }
        html_str = build_dashboard.render_html(agg, repo="org/repo", window_days=30)
        # +20% growth -> up arrow, red class.
        self.assertIn('class="token-delta up"', html_str)
        self.assertIn("↑20%", html_str)

    def test_html_renders_token_delta_down_when_latest_shrank(self) -> None:
        today_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
        yesterday_iso = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=1)).strftime("%Y-%m-%d")
        agg = {
            "by_skill": {
                "sqldw": {
                    "dates": {
                        today_iso:     {"pass": 1, "fail": 0, "run_id": "2-1", "gh_run_id": "2", "test_results": {"t": {"isPass": True}}, "token_totals": {}, "day_tokens": 800},
                        yesterday_iso: {"pass": 1, "fail": 0, "run_id": "1-1", "gh_run_id": "1", "test_results": {"t": {"isPass": True}}, "token_totals": {}, "day_tokens": 1000},
                    }
                }
            },
            "all_dates": [today_iso, yesterday_iso], "all_skills": ["sqldw"],
            "totals": {"runs": 2, "skills": 1, "dates": 2},
        }
        html_str = build_dashboard.render_html(agg, repo="org/repo", window_days=30)
        # -20% shrink -> down arrow, green class (declining cost is good).
        self.assertIn('class="token-delta down"', html_str)
        self.assertIn("↓20%", html_str)

    def test_html_renders_token_delta_flat_within_threshold(self) -> None:
        today_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
        yesterday_iso = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=1)).strftime("%Y-%m-%d")
        agg = {
            "by_skill": {
                "sqldw": {
                    "dates": {
                        today_iso:     {"pass": 1, "fail": 0, "run_id": "2-1", "gh_run_id": "2", "test_results": {"t": {"isPass": True}}, "token_totals": {}, "day_tokens": 1020},
                        yesterday_iso: {"pass": 1, "fail": 0, "run_id": "1-1", "gh_run_id": "1", "test_results": {"t": {"isPass": True}}, "token_totals": {}, "day_tokens": 1000},
                    }
                }
            },
            "all_dates": [today_iso, yesterday_iso], "all_skills": ["sqldw"],
            "totals": {"runs": 2, "skills": 1, "dates": 2},
        }
        html_str = build_dashboard.render_html(agg, repo="org/repo", window_days=30)
        # +2% within the ±5% band -> flat arrow.
        self.assertIn('class="token-delta flat"', html_str)
        self.assertIn("→2%", html_str)

    def test_html_renders_no_token_delta_when_only_one_date(self) -> None:
        # With only 1 token-bearing day there is no delta to compute; cell
        # must still render the absolute number without a stray arrow.
        today_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
        agg = {
            "by_skill": {
                "sqldw": {
                    "dates": {
                        today_iso: {"pass": 1, "fail": 0, "run_id": "1-1", "gh_run_id": "1", "test_results": {"t": {"isPass": True}}, "token_totals": {}, "day_tokens": 1000},
                    }
                }
            },
            "all_dates": [today_iso], "all_skills": ["sqldw"],
            "totals": {"runs": 1, "skills": 1, "dates": 1},
        }
        html_str = build_dashboard.render_html(agg, repo="org/repo", window_days=30)
        self.assertIn(">1,000<", html_str)
        self.assertNotIn('class="token-delta', html_str)

    def test_html_renders_daily_history_when_multiple_dates(self) -> None:
        # Expanded view must show a per-day history table when 2+ dates exist,
        # so readers can see actual numbers per day instead of just a sparkline.
        today_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
        yesterday_iso = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=1)).strftime("%Y-%m-%d")
        agg = {
            "by_skill": {
                "sqldw": {
                    "dates": {
                        today_iso:     {"pass": 8, "fail": 2, "run_id": "2-1", "gh_run_id": "2", "test_results": {"t": {"isPass": True}}, "token_totals": {}, "day_tokens": 50000},
                        yesterday_iso: {"pass": 10, "fail": 0, "run_id": "1-1", "gh_run_id": "1", "test_results": {"t": {"isPass": True}}, "token_totals": {}, "day_tokens": 45000},
                    }
                }
            },
            "all_dates": [today_iso, yesterday_iso], "all_skills": ["sqldw"],
            "totals": {"runs": 2, "skills": 1, "dates": 2},
        }
        html_str = build_dashboard.render_html(agg, repo="org/repo", window_days=30)
        self.assertIn('class="history-block"', html_str)
        self.assertIn('Daily history', html_str)
        # Both dates surfaced as rows.
        self.assertIn(today_iso, html_str)
        self.assertIn(yesterday_iso, html_str)
        # Per-day formatted numbers visible.
        self.assertIn("8 / 10", html_str)
        self.assertIn("10 / 10", html_str)
        self.assertIn("50,000", html_str)
        self.assertIn("45,000", html_str)

    def test_html_hides_daily_history_when_single_date(self) -> None:
        # Single-date case: no daily history (it would be a 1-row table that
        # is redundant with the main skill row).
        today_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
        agg = {
            "by_skill": {
                "sqldw": {
                    "dates": {
                        today_iso: {"pass": 1, "fail": 0, "run_id": "1-1", "gh_run_id": "1", "test_results": {"t": {"isPass": True}}, "token_totals": {}, "day_tokens": 1000},
                    }
                }
            },
            "all_dates": [today_iso], "all_skills": ["sqldw"],
            "totals": {"runs": 1, "skills": 1, "dates": 1},
        }
        html_str = build_dashboard.render_html(agg, repo="org/repo", window_days=30)
        self.assertNotIn('class="history-block"', html_str)


class HtmlEscapingTests(unittest.TestCase):
    def test_render_html_escapes_skill_names(self) -> None:
        aggregated = {
            "by_skill": {
                "sql<>injection": {
                    "dates": {
                        dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"): {
                            "pass": 1, "fail": 0, "run_id": "1-1", "gh_run_id": "1",
                            "test_results": {"t": {"isPass": True}},
                        }
                    }
                }
            },
            "all_dates": [dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")],
            "all_skills": ["sql<>injection"],
            "totals": {"runs": 1, "skills": 1, "dates": 1},
        }
        html = build_dashboard.render_html(aggregated, repo="org/repo", window_days=30)
        self.assertNotIn("<>injection</strong>", html)
        self.assertIn("&lt;&gt;injection", html)


class EmptyHtmlTests(unittest.TestCase):
    def test_empty_aggregation_renders_empty_state(self) -> None:
        aggregated = {
            "by_skill": {},
            "all_dates": [],
            "all_skills": [],
            "totals": {"runs": 0, "skills": 0, "dates": 0},
        }
        html = build_dashboard.render_html(aggregated, repo="org/repo", window_days=30)
        self.assertIn("empty-state", html)
        self.assertIn("No smoke-results artifacts found", html)


class TestDetailsRenderingTests(unittest.TestCase):
    """Per-test detail block under each skill row (the user-visible Y/F/N + duration)."""

    def _make_aggregated(self, test_results: dict) -> dict:
        today_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
        return {
            "by_skill": {
                "sqldw": {
                    "dates": {
                        today_iso: {
                            "pass": sum(1 for v in test_results.values() if v.get("isPass")),
                            "fail": sum(1 for v in test_results.values() if not v.get("isPass")),
                            "run_id": "1-1", "gh_run_id": "1",
                            "test_results": test_results,
                        }
                    }
                }
            },
            "all_dates": [today_iso],
            "all_skills": ["sqldw"],
            "totals": {"runs": 1, "skills": 1, "dates": 1},
        }

    def test_html_includes_test_name_and_status_badge(self) -> None:
        agg = self._make_aggregated({
            "sqldw-consumption-basic-query": {"isPass": True, "rawStatus": "Y", "durationSeconds": 12.4},
        })
        html_str = build_dashboard.render_html(agg, repo="org/repo", window_days=30)
        self.assertIn("sqldw-consumption-basic-query", html_str)
        self.assertIn('class="status-badge Y"', html_str)
        self.assertIn(">Y<", html_str)

    def test_html_shows_F_badge_for_flaky_pass(self) -> None:
        agg = self._make_aggregated({
            "spark-authoring-notebook-sanity": {"isPass": True, "rawStatus": "F", "flakyIssue": "https://example.test/issues/131"},
        })
        html_str = build_dashboard.render_html(agg, repo="org/repo", window_days=30)
        self.assertIn('class="status-badge F"', html_str)
        self.assertIn("flaky", html_str)
        self.assertIn("https://example.test/issues/131", html_str)

    def test_html_shows_N_badge_with_missing_skills(self) -> None:
        agg = self._make_aggregated({
            "powerbi-consumption-basic": {
                "isPass": False, "rawStatus": "N",
                "missingSkills": ["powerbi-consumption-cli"],
                "missingResults": ["10,000"],
                "durationSeconds": 300.1,
            },
        })
        html_str = build_dashboard.render_html(agg, repo="org/repo", window_days=30)
        self.assertIn('class="status-badge N"', html_str)
        self.assertIn("missing skill", html_str)
        self.assertIn("powerbi-consumption-cli", html_str)
        self.assertIn("missing result", html_str)
        self.assertIn("10,000", html_str)
        self.assertIn("300.1s", html_str)

    def test_html_renders_duration(self) -> None:
        agg = self._make_aggregated({
            "t": {"isPass": True, "rawStatus": "Y", "durationSeconds": 102.65},
        })
        html_str = build_dashboard.render_html(agg, repo="org/repo", window_days=30)
        # Formatted with 1 decimal place.
        self.assertIn("102.7s", html_str)

    def test_html_renders_dash_when_duration_missing(self) -> None:
        agg = self._make_aggregated({
            "t": {"isPass": True, "rawStatus": "Y"},
        })
        html_str = build_dashboard.render_html(agg, repo="org/repo", window_days=30)
        self.assertIn('class="duration">—</td>', html_str)

    def test_html_renders_per_test_billable_tokens(self) -> None:
        today_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
        agg = {
            "by_skill": {
                "sqldw": {
                    "dates": {
                        today_iso: {
                            "pass": 1, "fail": 0, "run_id": "1-1", "gh_run_id": "1",
                            "test_results": {"t1": {"isPass": True, "rawStatus": "Y"}},
                            "token_totals": {"t1": {"inputTokens": 4210, "outputTokens": 612, "cacheReadTokens": 0, "cacheWriteTokens": 0, "runCount": 1}},
                            "day_tokens": 4822,
                        }
                    }
                }
            },
            "all_dates": [today_iso], "all_skills": ["sqldw"],
            "totals": {"runs": 1, "skills": 1, "dates": 1},
        }
        html_str = build_dashboard.render_html(agg, repo="org/repo", window_days=30)
        # billable = inputTokens + outputTokens (no cache tokens) = 4210 + 612 = 4822
        # Comma-formatted for readability in the per-test row.
        self.assertIn(">4,822</td>", html_str)

    def test_html_renders_dash_when_per_test_tokens_missing(self) -> None:
        # token_totals dict missing entirely from the day record -> em-dash placeholder.
        agg = self._make_aggregated({
            "t1": {"isPass": True, "rawStatus": "Y", "durationSeconds": 12.0},
        })
        html_str = build_dashboard.render_html(agg, repo="org/repo", window_days=30)
        # Expect an em-dash with the meta class in the tokens column of the test row.
        self.assertIn('class="num meta">&mdash;</td>', html_str)

    def test_html_escapes_test_names_in_detail_rows(self) -> None:
        agg = self._make_aggregated({
            "<script>alert(1)</script>": {"isPass": True, "rawStatus": "Y"},
        })
        html_str = build_dashboard.render_html(agg, repo="org/repo", window_days=30)
        self.assertNotIn("<script>alert(1)</script>", html_str)
        self.assertIn("&lt;script&gt;", html_str)

    def test_html_no_details_row_when_no_test_results(self) -> None:
        # by_skill has dates but no test_results field at all
        today_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
        agg = {
            "by_skill": {
                "sqldw": {"dates": {today_iso: {"pass": 1, "fail": 0, "run_id": "1-1", "gh_run_id": "1"}}},
            },
            "all_dates": [today_iso],
            "all_skills": ["sqldw"],
            "totals": {"runs": 1, "skills": 1, "dates": 1},
        }
        html_str = build_dashboard.render_html(agg, repo="org/repo", window_days=30)
        self.assertNotIn('class="details"', html_str)


class LatestColumnPerSkillTests(unittest.TestCase):
    """Reviewer L: 'Latest' must be per-skill, not the global newest date."""

    def test_skill_with_older_run_still_shows_latest(self) -> None:
        # Two skills: sqldw last ran today, powerbi last ran yesterday.
        # Both should show their own latest, not "—" for powerbi.
        today = dt.datetime.now(dt.timezone.utc).date()
        today_iso = today.strftime("%Y-%m-%d")
        yest_iso = (today - dt.timedelta(days=1)).strftime("%Y-%m-%d")
        agg = {
            "by_skill": {
                "sqldw": {
                    "dates": {
                        today_iso: {
                            "pass": 1, "fail": 0, "run_id": "100-1", "gh_run_id": "100",
                            "test_results": {"t": {"isPass": True}},
                        }
                    }
                },
                "powerbi": {
                    "dates": {
                        yest_iso: {
                            "pass": 0, "fail": 1, "run_id": "99-1", "gh_run_id": "99",
                            "test_results": {"t": {"isPass": False}},
                        }
                    }
                },
            },
            "all_dates": [today_iso, yest_iso],
            "all_skills": ["powerbi", "sqldw"],
            "totals": {"runs": 2, "skills": 2, "dates": 2},
        }
        html_str = build_dashboard.render_html(agg, repo="org/repo", window_days=30)
        # Both skills must have their latest summary populated (not an em-dash).
        # We check that each skill's row contains a link to its own GH run.
        self.assertIn("actions/runs/100", html_str)
        self.assertIn("actions/runs/99", html_str)
        # Verify each skill's pass-rate cell is populated (not the em-dash
        # placeholder used when latest is missing).
        # sqldw is 100% pass; powerbi is 0%.
        self.assertIn("100%", html_str)
        self.assertIn("0%", html_str)


class SafeUrlTests(unittest.TestCase):
    """Reviewer S: validate flakyIssue URL scheme to prevent javascript: injection."""

    def test_allows_https(self) -> None:
        self.assertEqual(build_dashboard._safe_url("https://example.com/issues/1"), "https://example.com/issues/1")

    def test_allows_http(self) -> None:
        self.assertEqual(build_dashboard._safe_url("http://example.com"), "http://example.com")

    def test_rejects_javascript_scheme(self) -> None:
        self.assertIsNone(build_dashboard._safe_url("javascript:alert(1)"))

    def test_rejects_data_scheme(self) -> None:
        self.assertIsNone(build_dashboard._safe_url("data:text/html,<script>alert(1)</script>"))

    def test_rejects_non_string(self) -> None:
        self.assertIsNone(build_dashboard._safe_url(None))
        self.assertIsNone(build_dashboard._safe_url(42))
        self.assertIsNone(build_dashboard._safe_url({"url": "https://example.com"}))

    def test_case_insensitive_scheme_check(self) -> None:
        self.assertEqual(build_dashboard._safe_url("HTTPS://example.com"), "HTTPS://example.com")
        # Reject mixed-case javascript:
        self.assertIsNone(build_dashboard._safe_url("JavaScript:alert(1)"))

    def test_render_html_drops_unsafe_flaky_url(self) -> None:
        today_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
        agg = {
            "by_skill": {
                "sqldw": {
                    "dates": {
                        today_iso: {
                            "pass": 1, "fail": 0, "run_id": "1-1", "gh_run_id": "1",
                            "test_results": {
                                "t": {
                                    "isPass": True,
                                    "rawStatus": "F",
                                    "flakyIssue": "javascript:alert(1)",
                                }
                            },
                        }
                    }
                },
            },
            "all_dates": [today_iso],
            "all_skills": ["sqldw"],
            "totals": {"runs": 1, "skills": 1, "dates": 1},
        }
        html_str = build_dashboard.render_html(agg, repo="org/repo", window_days=30)
        # The dangerous URL must not appear inside an href attribute.
        self.assertNotIn('href="javascript:', html_str)
        self.assertNotIn("href='javascript:", html_str)
        # Falls back to text rendering (escaped).
        self.assertIn("javascript:alert(1)", html_str)  # text content allowed (escaped)


class WindowedRunsAttemptDedupeTests(unittest.TestCase):
    """Reviewer T: re-runs (attempts 1 and 2 of same gh_run_id) must count as 1 run."""

    def setUp(self) -> None:
        self.today_iso = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")

    def _make(self, run_id: str, gh_run_id: str) -> dict:
        return {
            "date": self.today_iso,
            "run_id": run_id,
            "gh_run_id": gh_run_id,
            "skill": "sqldw",
            "test_results": {"t": {"isPass": True}},
        }

    def test_two_attempts_of_same_gh_run_count_as_one(self) -> None:
        runs = [
            self._make("12345-1", "12345"),
            self._make("12345-2", "12345"),
        ]
        result = build_dashboard.aggregate_by_skill(runs, window_days=30)
        self.assertEqual(result["totals"]["runs"], 1)

    def test_two_distinct_gh_runs_count_as_two(self) -> None:
        runs = [
            self._make("12345-1", "12345"),
            self._make("67890-1", "67890"),
        ]
        result = build_dashboard.aggregate_by_skill(runs, window_days=30)
        self.assertEqual(result["totals"]["runs"], 2)


if __name__ == "__main__":
    unittest.main()
