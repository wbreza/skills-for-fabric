# Regression Analysis

**Current Run:** 2026-02-27 (local `result/eval-results.md`) vs **Baseline:** 2026-02-19 ([GitHub](https://github.com/gim-home/FabricSkills/blob/main/tests/full-eval-tests/result/eval-results.md))

---

## Verdict: ➡️ **SAME** — Results are identical to the baseline

---

## 1. Overall Pass Rate

| Metric | Baseline (Feb 19) | Current (Feb 27) | Delta |
|--------|-------------------:|------------------:|------:|
| Total Tests | 74 | 74 | 0 |
| ✅ Pass | 54 | 54 | 0 |
| ❌ Fail | 3 | 3 | 0 |
| ⏭️ Skip | 17 | 17 | 0 |
| **Pass Rate** | **94.7%** | **94.7%** | **0.0%** |

---

## 2. Per-Skill Comparison

| Skill | Baseline Pass Rate | Current Pass Rate | Delta | Status |
|-------|-------------------:|------------------:|------:|--------|
| check-updates | 100% (4/4) | 100% (4/4) | 0.0% | ➡️ Same |
| spark-authoring-cli | 88.9% (8/9) | 88.9% (8/9) | 0.0% | ➡️ Same |
| spark-consumption-cli | 100% (7/7) | 100% (7/7) | 0.0% | ➡️ Same |
| sqldw-authoring-cli | 77.8% (7/9) | 77.8% (7/9) | 0.0% | ➡️ Same |
| sqldw-consumption-cli | 100% (7/7) | 100% (7/7) | 0.0% | ➡️ Same |
| eventhouse-authoring-cli | 100% (10/10) | 100% (10/10) | 0.0% | ➡️ Same |
| eventhouse-consumption-cli | 100% (11/11) | 100% (11/11) | 0.0% | ➡️ Same |

---

## 3. Persistent Failures

Tests that failed in **both** baseline and current runs:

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

No new test cases in the current run compared to the baseline. Test inventories are identical (74 tests across 7 skills).

---

## 5. Summary

| Category | Count |
|----------|------:|
| 🆕 New tests | 0 |
| 📈 Fixed (was failing, now passing) | 0 |
| 📉 Regressions (was passing, now failing) | 0 |
| ⚠️ Persistent failures | 3 |
| ➡️ Unchanged passing | 54 |
