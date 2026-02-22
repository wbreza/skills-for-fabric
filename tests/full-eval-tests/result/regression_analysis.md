# Regression Analysis

**Current Run:** 2026-02-21 (local) vs **Baseline:** 2026-02-19 ([remote](https://github.com/gim-home/FabricSkillsEvals/blob/main/eval-results.md))

---

## Verdict: ✅ This run is BETTER than the baseline — no regressions detected

---

## Overall Pass Rate

| Metric | Baseline (Feb 19) | Current (Feb 21) | Delta |
|--------|-------------------:|------------------:|------:|
| Total Tests | 74 | 84 | +10 |
| ✅ Pass | 54 | 64 | +10 |
| ❌ Fail | 3 | 2 | −1 |
| ⏭️ Skip | 17 | 18 | +1 |
| **Pass Rate** | **94.7%** | **97.0%** | **+2.3%** |

---

## Per-Skill Comparison

| Skill | Baseline Pass Rate | Current Pass Rate | Change |
|-------|-------------------:|------------------:|--------|
| check-updates | 100% | 100% | — No change |
| spark-authoring-cli | 88.9% | 88.9% | — No change |
| spark-consumption-cli | 100% | 100% | — No change |
| sqldw-authoring-cli | 77.8% | 88.9% | 📈 **+11.1% improvement** |
| sqldw-consumption-cli | 100% | 100% | — No change |
| eventhouse-authoring-cli | 100% | 100% | — No change |
| eventhouse-consumption-cli | 100% | 100% | — No change |
| e2e-medallion-architecture | — (not tested) | 100% | 🆕 New skill |

---

## Improvements

| Case | Skill | Baseline | Current | Details |
|------|-------|----------|---------|---------|
| DWA-11 | sqldw-authoring-cli | ❌ FAIL | ✅ PASS | Transaction rollback now succeeds (was: connection pool scope conflict) |

## Regressions

**None.** No test that passed in the baseline is failing in the current run.

## Persistent Failures (unchanged)

| Case | Skill | Issue | Same Root Cause? |
|------|-------|-------|-----------------|
| SA-04 | spark-authoring-cli | `CREATE SCHEMA` not supported on Starter Pool | ✅ Yes — infrastructure limitation |
| DWA-10 | sqldw-authoring-cli | `FOR TIMESTAMP AS OF` not supported | ✅ Yes — warehouse endpoint limitation |

## New Coverage

- **e2e-medallion-architecture**: 10 new tests added (9 pass, 1 skip), covering Bronze/Silver/Gold lakehouse pattern end-to-end
- **Consistency tests**: Expanded from 5/5 to 6/6, adding medallion cross-layer verification (Gold total = Silver total = 143,856.00)

---

## Summary

| Category | Count |
|----------|------:|
| 🆕 New tests | 10 |
| 📈 Fixed (was failing, now passing) | 1 |
| 📉 Regressions (was passing, now failing) | 0 |
| ⚠️ Persistent failures | 2 |
| — Unchanged passing | 53 |
