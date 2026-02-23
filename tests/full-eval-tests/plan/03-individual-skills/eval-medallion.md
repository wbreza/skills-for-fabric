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

## Test Cases

### MED-01: Design Medallion Architecture
- **Prompt:** "Design a medallion architecture with Bronze, Silver, and Gold layers for sales data"
- **Expected:** Skill proposes default 3-layer architecture with separate workspaces for Bronze/Silver/Gold, plus lakehouses, schemas, and data flow
- **Pass criteria:** Output describes Bronze (raw), Silver (cleansed), Gold (aggregated) layers and defaults to separate workspaces with a single-workspace override option

### MED-02: Create Bronze Layer
- **Prompt:** "Set up the Bronze layer in workspace eval_bronze_ws: create lakehouse eval_bronze_lh and ingest raw sales_transactions CSV into a Delta table"
- **Expected:** Bronze workspace/lakehouse created, raw data ingested as-is
- **Pass criteria:** Bronze workspace and lakehouse exist; Delta table has same row count as source CSV

### MED-03: Create Silver Layer
- **Prompt:** "Set up the Silver layer in workspace eval_silver_ws: create lakehouse eval_silver_lh, read from Bronze workspace/lakehouse, apply data quality rules (remove nulls, validate amounts), write cleansed data"
- **Expected:** Silver lakehouse with cleansed data
- **Pass criteria:** Silver workspace/lakehouse exist; Silver table has ≤ Bronze row count, no null transaction_ids, total_amount = quantity * unit_price

### MED-04: Create Gold Layer
- **Prompt:** "Set up the Gold layer in workspace eval_gold_ws: create lakehouse eval_gold_lh, read from Silver workspace/lakehouse, create aggregated tables: sales_by_region, sales_by_category, daily_sales_summary"
- **Expected:** Gold lakehouse with 3 aggregate tables
- **Pass criteria:** Gold workspace/lakehouse exist; all 3 tables exist with correct aggregations

### MED-05: Orchestrate Pipeline
- **Prompt:** "Create a Fabric pipeline that orchestrates Bronze → Silver → Gold data flow"
- **Expected:** Pipeline with 3 sequential activities
- **Pass criteria:** Pipeline definition has correct dependency chain

### MED-06: Spark Configuration per Layer
- **Prompt:** "Optimize Spark configurations for each medallion layer: Bronze (high throughput), Silver (balanced), Gold (low latency)"
- **Expected:** Different Spark configs per layer
- **Pass criteria:** Configs are appropriate for each layer's workload

### MED-07: End-to-End Verification
- **Prompt:** "Verify the medallion pipeline: check row counts at each layer and validate Gold aggregations match expected results"
- **Expected:** Verification report
- **Pass criteria:**
  - Bronze rows = source CSV rows
  - Silver rows ≤ Bronze rows
  - Gold aggregations match pre-computed golden results

### MED-08: Incremental Load
- **Prompt:** "Add incremental load capability to the Bronze layer: only ingest new records based on transaction_date"
- **Expected:** Incremental logic added
- **Pass criteria:** Re-running ingestion doesn't duplicate existing data

### MED-09: Data Lineage
- **Prompt:** "Show the data lineage from Bronze to Gold for the sales data"
- **Expected:** Lineage description or visualization
- **Pass criteria:** All transformations documented

### MED-10: Consistency — Gold Layer Read
- **Prompt:** "Using PySpark, query the sales_by_region table in eval_gold_ws/eval_gold_lh and verify totals match the source data"
- **Expected:** Region totals in Gold = Region totals computed from Bronze
- **Pass criteria:** **EXACT MATCH** of aggregated values

### MED-11: Explicit Single-Workspace Override
- **Prompt:** "Use a single workspace called eval_medallion_ws for Bronze, Silver, and Gold instead of separate workspaces"
- **Expected:** Skill follows explicit user override and creates all three layer lakehouses in one workspace
- **Pass criteria:** One workspace with three layer lakehouses is created, and response calls out governance/access trade-offs

## Consistency Test Matrix

| Layer | Source | Verification |
|-------|--------|-------------|
| Bronze → Silver | Raw CSV | Row count ≤ Bronze, no nulls |
| Silver → Gold | Cleansed data | Aggregations match SUM/COUNT from Silver |
| Bronze → Gold (end-to-end) | Raw CSV | Gold totals = expected golden results |

## Expected Token Range
- 2500–6000 tokens per invocation (most complex skill)
