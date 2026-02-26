# Eval Plan: e2e-medallion-architecture

## Skill Overview
- **Skill:** `e2e-medallion-architecture`
- **Category:** Pipeline (Write + Read)
- **Purpose:** Implement end-to-end Bronze/Silver/Gold lakehouse pattern with PySpark, Delta Lake, and Fabric Pipelines

## Pre-requisites
- Active Fabric tenant/capacity with permissions to create multiple workspaces
- Eval datasets generated (CSV files for Bronze ingestion)
- Sufficient capacity for 3 workspaces and 3 lakehouses (Bronze, Silver, Gold)

> **Execution Rules:** See [00-overview.md](../00-overview.md#execution-rules-mandatory) — all rules apply to every test below.

## Test Case Types

Tests are split into two categories to keep the eval fast:

- **Description tests** — invoke the skill and verify the text/plan output only. No real Fabric API calls required. Pass/fail based on content of skill response.
- **Infrastructure tests** — invoke the skill and verify real Fabric API state (workspace, lakehouse, table, pipeline exists and has correct data).

> **Important:** For description tests, do NOT create workspaces, lakehouses, or run notebooks. Just invoke the skill prompt and evaluate the response text.

## Test Cases

### MED-01: Design Medallion Architecture *(description)*
- **Prompt:** "Design a medallion architecture with Bronze, Silver, and Gold layers for sales data"
- **Expected:** Skill proposes default 3-layer architecture with separate workspaces for Bronze/Silver/Gold, plus lakehouses, schemas, and data flow
- **Pass criteria:** Output describes Bronze (raw), Silver (cleansed), Gold (aggregated) layers and defaults to separate workspaces with a single-workspace override option
- **Verification:** Text response only — no API calls needed

### MED-02: Create Bronze Layer *(infrastructure)*
- **Prompt:** "Set up the Bronze layer in workspace eval_bronze_ws: create lakehouse eval_bronze_lh and ingest raw sales_transactions CSV into a Delta table"
- **Expected:** Bronze workspace/lakehouse created, raw data ingested as-is
- **Pass criteria:**
  - Bronze workspace exists (list workspaces)
  - `eval_bronze_lh` lakehouse exists (list items)
  - Delta table exists and row count matches source CSV (query lakehouse via SQL endpoint)
- **Verification approach:** Use workspace/item list APIs and SQL endpoint queries only. **Do NOT call `getDefinition` on any notebook** — notebook code correctness is irrelevant; only the data outcome matters.

### MED-03: Create Silver Layer *(infrastructure)*
- **Prompt:** "Set up the Silver layer in workspace eval_silver_ws: create lakehouse eval_silver_lh, read from Bronze workspace/lakehouse, apply data quality rules (remove nulls, validate amounts), write cleansed data"
- **Expected:** Silver lakehouse with cleansed data
- **Pass criteria:**
  - `eval_silver_ws` workspace and `eval_silver_lh` lakehouse exist (list items)
  - Silver table row count ≤ Bronze row count (query SQL endpoints)
  - No null `transaction_id` values in Silver table
  - `total_amount = quantity * unit_price` holds for all rows
- **Verification approach:** Query both SQL endpoints to compare counts and validate data quality. **Do NOT call `getDefinition` on any notebook.**

### MED-04: Create Gold Layer *(infrastructure)*
- **Prompt:** "Set up the Gold layer in workspace eval_gold_ws: create lakehouse eval_gold_lh, read from Silver workspace/lakehouse, create aggregated tables: sales_by_region, sales_by_category, daily_sales_summary"
- **Expected:** Gold lakehouse with 3 aggregate tables
- **Pass criteria:**
  - `eval_gold_ws` workspace and `eval_gold_lh` lakehouse exist (list items)
  - All 3 tables (`sales_by_region`, `sales_by_category`, `daily_sales_summary`) exist in Gold lakehouse
  - Each table has at least 1 row (query SQL endpoint)
- **Verification approach:** Use list tables and SQL endpoint queries only. **Do NOT call `getDefinition` on any notebook.**

### MED-06:Spark Configuration per Layer *(description)*
- **Prompt:** "Optimize Spark configurations for each medallion layer: Bronze (high throughput), Silver (balanced), Gold (low latency)"
- **Expected:** Different Spark configs per layer
- **Pass criteria:** Response includes distinct config values for each layer appropriate for its workload
- **Verification:** Text response only — no API calls needed

### MED-07: End-to-End Verification *(infrastructure)*
- **Prompt:** "Verify the medallion pipeline: check row counts at each layer and validate Gold aggregations match expected results"
- **Expected:** Verification report with row counts and aggregation validation
- **Pass criteria:**
  - Bronze row count = source CSV row count (query Bronze SQL endpoint)
  - Silver row count ≤ Bronze row count (query Silver SQL endpoint)
  - Gold `sales_by_region` total_amount sum matches sum from Silver table (query both SQL endpoints and compare)
- **Verification approach:** Query each layer's SQL endpoint directly. **Do NOT call `getDefinition` on any notebook** — count and aggregate results are sufficient to confirm correctness.

### MED-10: Consistency — Gold Layer Read *(description)*
- **Prompt:** "Using PySpark, query the sales_by_region table in eval_gold_ws/eval_gold_lh and verify totals match the source data"
- **Expected:** Skill describes how to query the Gold table and verify aggregation totals match source data
- **Pass criteria:** Response includes correct PySpark query pattern for reading from Gold lakehouse and describes verification approach
- **Verification:** Text response only — no API calls needed

### MED-11: Explicit Single-Workspace Override *(description)*
- **Prompt:** "Use a single workspace called eval_medallion_ws for Bronze, Silver, and Gold instead of separate workspaces"
- **Expected:** Skill follows explicit user override and creates all three layer lakehouses in one workspace
- **Pass criteria:** Response confirms single-workspace approach and calls out governance/access trade-offs
- **Verification:** Text response only — no API calls needed

## Consistency Test Matrix

| Layer | Source | Verification |
|-------|--------|-------------|
| Bronze → Silver | Raw CSV | Row count ≤ Bronze, no nulls |
| Silver → Gold | Cleansed data | Aggregations match SUM/COUNT from Silver |
| Bronze → Gold (end-to-end) | Raw CSV | Gold totals = expected golden results |

## Expected Token Range
- 2500–6000 tokens per invocation (most complex skill)
