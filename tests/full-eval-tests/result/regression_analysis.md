# Regression Analysis

**Current Run:** 2026-02-27 (local `result/eval-results.md`) vs **Baseline:** 2026-02-19 ([GitHub](https://github.com/gim-home/FabricSkills/blob/main/tests/full-eval-tests/result/eval-results.md))

---

## Verdict: ✅ BETTER — no regressions, new coverage added

---

## 1. Overall Pass Rate

| Metric | Baseline (Feb 19) | Current (Feb 27) | Delta |
|--------|-------------------:|------------------:|------:|
| Total Tests | 74 | 87 | +13 |
| ✅ Pass | 54 | 66 | +12 |
| ❌ Fail | 3 | 3 | 0 |
| ⏭️ Skip | 17 | 18 | +1 |
| **Pass Rate** | **94.7%** | **95.7%** | **+1.0%** |

> Pass Rate = Pass / (Pass + Fail), excluding skipped tests.

---

## 2. Per-Skill Comparison

| Skill | Baseline Pass Rate | Current Pass Rate | Change |
|-------|-------------------:|------------------:|--------|
| check-updates | 100% (4/4) | 100% (4/4) | — No change |
| spark-authoring-cli | 88.9% (8/9) | 88.9% (8/9) | — No change |
| spark-consumption-cli | 100% (7/7) | 100% (7/7) | — No change |
| sqldw-authoring-cli | 77.8% (7/9) | 77.8% (7/9) | — No change |
| sqldw-consumption-cli | 100% (7/7) | 100% (7/7) | — No change |
| eventhouse-authoring-cli | 100% (10/10) | 100% (10/10) | — No change |
| eventhouse-consumption-cli | 100% (11/11) | 100% (11/11) | — No change |
| powerbi-consumption-cli | — (not in baseline) | 100% (12/12) | 🆕 New skill |

All existing skills have **identical** pass/fail/skip counts and individual test outcomes between the baseline and current run.

---

## 3. Persistent Failures

Three tests failed in both the baseline and current run, with the same root causes:

| Case | Skill | Issue | Same Root Cause? |
|------|-------|-------|-----------------|
| SA-04 | spark-authoring-cli | `CREATE SCHEMA` not supported on Starter Pool | ✅ Yes — infrastructure limitation |
| DWA-10 | sqldw-authoring-cli | `FOR TIMESTAMP AS OF` syntax not supported on warehouse endpoint | ✅ Yes — driver/syntax limitation |
| DWA-11 | sqldw-authoring-cli | Transaction scope mismatch in pooled connection driver | ✅ Yes — connection pool limitation |

> All 3 failures persist with identical root causes. SA-04 is an infrastructure limitation (Starter Pool). DWA-10 and DWA-11 are driver/syntax issues in the sqldw-authoring skill.

### Improvements

**None.** No previously failing test is now passing.

### Regressions

**None.** No previously passing test is now failing.

---

## 4. New Coverage

| Skill | New Tests | Pass | Fail | Skip | Details |
|-------|----------:|-----:|-----:|-----:|---------|
| powerbi-consumption-cli | 13 | 12 | 0 | 1 | Full semantic model metadata discovery (tables, columns, measures, relationships, hierarchies, calc groups, translations, security roles) + DAX data query + negative write test |

Additional improvements in current run:
- **Consistency tests**: Expanded from 5/5 to 6/6, adding Power BI authoring→consumption write/read verification (9 sub-checks, all exact match)
- **Skip count**: +1 (PC-13 routing test not testable in eval harness)

---

## 5. Improvements

**None.** No test that was failing in the baseline is now passing. The three failures (SA-04, DWA-10, DWA-11) persist with the same root causes — all are infrastructure or driver limitations, not skill defects.

## 6. Regressions

**None.** No test that was passing in the baseline is now failing.

---

## Summary

| Category | Count |
|----------|------:|
| 🆕 New tests (powerbi-consumption-cli) | 13 |
| 📈 Fixed (was failing, now passing) | 0 |
| 📉 Regressions (was passing, now failing) | 0 |
| ⚠️ Persistent failures (same root cause) | 3 |
| — Unchanged passing | 54 |
| — Unchanged skipped | 17 |
