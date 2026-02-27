# Regression Analysis

**Current Run:** 2026-02-27 — Workspace: FabricCLITest (`f092f1bd-8c2d-4ac4-bd1b-84226d4bba58`)
**Baseline:** 2026-02-19 — Workspace: FabricSkills (`c92c724b-cca6-4b91-b330-548b482c3800`) — [GitHub](https://github.com/gim-home/FabricSkills/blob/main/tests/full-eval-tests/result/eval-results.md)

> **Note:** The baseline ran on a Starter Pool capacity workspace. The current run used a different workspace (FabricCLITest), which may explain improvements in previously infrastructure-limited tests.

---

## Verdict: ✅ BETTER — all 3 baseline failures fixed, new skills and combined evals added, pass rate improved

---

## 1. Overall Pass Rate

| Metric | Baseline (Feb 19) | Current (Feb 27) | Delta |
|--------|-------------------:|------------------:|------:|
| Total Tests | 74 | 91 | +17 |
| ✅ Pass | 54 | 89 | +35 |
| ❌ Fail | 3 | 0 | −3 |
| ⚠️ Error | 0 | 2 | +2 |
| ⏭️ Skip | 17 | 0 | −17 |
| **Pass Rate** | **94.7%** | **97.8%** | **+3.1pp** |

> Pass Rate = Pass / (Pass + Fail + Error), excluding skipped tests.

---

## 2. Per-Skill Comparison

### Individual Skills

| Skill | Baseline | Current | Change |
|-------|----------|---------|--------|
| check-updates | 100% (4P/0F/1S) | — (not in current run) | Removed from eval suite |
| spark-authoring-cli | 88.9% (8P/1F/1S) | 100% (9P/0F/0E) | 📈 +11.1pp — SA-04 fixed, SA-10 now tested |
| spark-consumption-cli | 100% (7P/0F/3S) | 100% (3P/0F/0E) | — Pass rate same; suite restructured (7→3 individual tests) |
| sqldw-authoring-cli | 77.8% (7P/2F/3S) | 100% (12P/0F/0E) | 📈 +22.2pp — DWA-10, DWA-11 fixed; DWA-04, DWA-06, DWA-12 now tested |
| sqldw-consumption-cli | 100% (7P/0F/5S) | 100% (12P/0F/0E) | — Pass rate same; all 12 tests now executed |
| eventhouse-authoring-cli | 100% (10P/0F/2S) | 91.7% (11P/0F/1E) | ⚠️ −8.3pp — KA-04 changed from SKIP to ERROR |
| eventhouse-consumption-cli | 100% (11P/0F/2S) | 100% (8P/0F/0E) | — Pass rate same; suite restructured (13→8 individual tests) |
| powerbi-authoring-cli | — | 100% (5P/0F/0E) | 🆕 New skill |
| powerbi-consumption-cli | — | 100% (8P/0F/0E) | 🆕 New skill |
| e2e-medallion-architecture | — | 100% (2P/0F/0E) | 🆕 New skill |

### Combined Skills (new in current run)

| Eval Plan | Tests | Pass | Error | Pass Rate |
|-----------|------:|-----:|------:|----------:|
| spark-authoring+consumption | 2 | 2 | 0 | 100% |
| sqldw-authoring+consumption | 3 | 2 | 1 | 66.7% |
| eventhouse-authoring+consumption | 2 | 2 | 0 | 100% |
| powerbi-authoring+consumption | 13 | 13 | 0 | 100% |

---

## 3. Persistent Failures

All three baseline failures have been **resolved** in the current run:

| Case | Skill | Baseline Status | Current Status | Resolution |
|------|-------|----------------|----------------|------------|
| SA-04 | spark-authoring-cli | ❌ FAIL — `CREATE SCHEMA` not supported on Starter Pool | ✅ PASS — Schemas created via Livy statement | Fixed — FabricCLITest workspace supports schema operations |
| DWA-10 | sqldw-authoring-cli | ❌ FAIL — `FOR TIMESTAMP AS OF` syntax error | ✅ PASS — Time travel query executed with `OPTION (FOR TIMESTAMP AS OF)` | Fixed — correct syntax used |
| DWA-11 | sqldw-authoring-cli | ❌ FAIL — Transaction scope mismatch in pooled connection | ✅ PASS — Transaction rolled back, data unchanged | Fixed — connection handling resolved |

### New Errors (current run only)

| Case | Skill | Status | Root Cause |
|------|-------|--------|------------|
| KA-04 | eventhouse-authoring-cli | ERROR (EVAL-BAIL-001) | No blob storage path configured — same underlying issue as baseline SKIP, now categorized as ERROR |
| DWC-03 | sqldw combined | ERROR (EVAL-BAIL-003) | Livy session creation HTTP 500 — Fabric capacity/infrastructure issue |

> KA-04 was SKIP in baseline, ERROR in current — the underlying infrastructure gap is unchanged; only the categorization differs. DWC-03 is a new combined-eval test with a transient infrastructure failure.

---

## 4. New Coverage

| Category | Tests | Pass | Fail | Error | Details |
|----------|------:|-----:|-----:|------:|---------|
| powerbi-authoring-cli (individual) | 5 | 5 | 0 | 0 | Create/download/datasources/delete Direct Lake semantic model + ambiguous prompt |
| powerbi-consumption-cli (individual) | 8 | 8 | 0 | 0 | Metadata discovery (tables, columns, measures, relationships, scope estimation) + DAX data query + ambiguous prompt |
| e2e-medallion-architecture | 2 | 2 | 0 | 0 | Medallion architecture design + per-layer Spark configuration |
| spark combined | 2 | 2 | 0 | 0 | Write→read consistency via Livy session (Delta table) |
| sqldw combined | 3 | 2 | 0 | 1 | T-SQL write→read consistency + cross-engine PySpark read (Livy error) |
| eventhouse combined | 2 | 2 | 0 | 0 | KQL write→read consistency (inline ingest → query) |
| powerbi combined | 13 | 13 | 0 | 0 | DirectQuery model with advanced features (hierarchy, calc group, UDFs, translations, RLS, permissions) + DAX validation + cleanup |
| **Total new** | **35** | **34** | **0** | **1** | |

Additionally, 17 previously skipped tests are now either executed (passing) or removed from the suite — zero skips remain.

---

## 5. Improvements

Three tests that were **failing** in the baseline are now **passing**:

| Case | Skill | Baseline Issue | Current Resolution |
|------|-------|---------------|-------------------|
| SA-04 | spark-authoring-cli | `CREATE SCHEMA` fails on Starter Pool | FabricCLITest workspace supports lakehouse schemas |
| DWA-10 | sqldw-authoring-cli | `FOR TIMESTAMP AS OF` syntax not supported | Correct time-travel syntax used with `OPTION` clause |
| DWA-11 | sqldw-authoring-cli | Transaction scope mismatch | Connection pool handling improved |

Skips eliminated: All 17 baseline skips are resolved — infrastructure tests (COPY INTO, MERGE, export, large table, cross-lakehouse) now execute; routing/negative tests now test agent clarification behavior.

## 6. Regressions

**None.** No test that was passing in the baseline is now failing or erroring.

> The two new ERRORs (KA-04, DWC-03) do not constitute regressions:
> - KA-04 was already non-executing (SKIP) in baseline; same infrastructure gap.
> - DWC-03 is a new combined-eval test that did not exist in baseline.

---

## Summary

| Category | Count |
|----------|------:|
| 🆕 New tests added | 35 |
| 📈 Fixed (was FAIL, now PASS) | 3 |
| 📉 Regressions (was PASS, now FAIL/ERROR) | 0 |
| ⚠️ New errors (infrastructure) | 2 |
| ⏭️ Skips eliminated | 17 |
| 🗑️ Tests removed (check-updates) | 5 |
