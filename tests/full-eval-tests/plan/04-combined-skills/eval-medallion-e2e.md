# Combined Eval: Medallion End-to-End

## Purpose
Verify the `e2e-medallion-architecture` skill works correctly when combined with `spark-consumption-cli` for validation and `sqldw-consumption-cli` for SQL-based verification.

## Flow
```
e2e-medallion (BUILD) → Bronze/Silver/Gold Workspaces + Lakehouses
  → spark-consumption-cli (VERIFY via PySpark)
  → sqldw-consumption-cli (VERIFY via SQL Endpoint)
```

## Pre-requisites
- Fabric tenant/capacity with permissions to create multiple workspaces
- Eval CSV datasets generated (100-row sales_transactions)
- Sufficient capacity for 3 workspaces and 3 lakehouses

> **Execution Rules:** See [00-overview.md](../00-overview.md#execution-rules-mandatory) — all rules apply to every test below.

## Test Cases

### ME2E-01: Build Medallion, Verify with Spark
1. **Build (medallion):** "Build a medallion architecture for sales data using separate Bronze, Silver, and Gold workspaces by default: Bronze ingests CSV, Silver cleanses (remove nulls, validate amounts), Gold aggregates by region and category"
2. **Verify Bronze (spark-consumption):** "Using PySpark, count rows in the Bronze sales table"
3. **Verify Silver (spark-consumption):** "Using PySpark, check for null transaction_ids in the Silver sales table"
4. **Verify Gold (spark-consumption):** "Using PySpark, read sales_by_region from the Gold lakehouse"
5. **Verify:**
   - Bronze COUNT = 100
   - Silver: 0 null transaction_ids
   - Gold: 4 regions with correct totals matching golden results

### ME2E-02: Build Medallion, Verify with SQL
1. **Build (medallion):** Same as ME2E-01
2. **Verify Bronze (sqldw-consumption):** "Query row count from Bronze lakehouse SQL endpoint"
3. **Verify Silver (sqldw-consumption):** "Query for nulls in Silver lakehouse SQL endpoint"
4. **Verify Gold (sqldw-consumption):** "Query sales_by_region from Gold lakehouse SQL endpoint"
5. **Verify:** Same criteria as ME2E-01 but via T-SQL

### ME2E-03: Cross-Layer Consistency
1. **Build (medallion):** Full pipeline
2. **Read Bronze total (spark-consumption):** SUM(total_amount) from Bronze
3. **Read Silver total (spark-consumption):** SUM(total_amount) from Silver
4. **Read Gold total (spark-consumption):** SUM(total_amount) from Gold (sum of all region totals)
5. **Verify:**
   - Silver total ≤ Bronze total (some rows may be filtered)
   - Gold total = Silver total (aggregation preserves totals)

### ME2E-04: Spark vs SQL Agreement on Gold Layer
1. **Build (medallion):** Full pipeline
2. **Read via Spark:** "Using PySpark, read sales_by_category from Gold"
3. **Read via SQL:** "Query sales_by_category from Gold SQL endpoint"
4. **Verify:** Both return identical results (same categories, same amounts)

### ME2E-05: Incremental Load Consistency
1. **Build (medallion):** Full pipeline with 100 rows
2. **Add data:** Upload additional 50-row CSV
3. **Run incremental (medallion):** "Run incremental Bronze ingestion"
4. **Verify Bronze (spark-consumption):** COUNT = 150
5. **Verify Gold (spark-consumption):** Aggregations updated to include new data

### ME2E-06: Explicit Single-Workspace Override
1. **Build (medallion):** "Use a single workspace named eval_medallion_ws for Bronze, Silver, and Gold (override default multi-workspace pattern)"
2. **Verify (spark-consumption):** "Confirm Bronze, Silver, and Gold lakehouses were created inside eval_medallion_ws"
3. **Verify:**
   - Exactly one workspace used for all layers
   - Three layer lakehouses exist in that workspace
   - Skill response acknowledges this is an explicit override from the default governance pattern

## Consistency Scoring
```
layer_consistency = (Bronze_ok + Silver_ok + Gold_ok) / 3
cross_engine_agreement = (Spark_result == SQL_result) ? 1 : 0
total_consistency = (layer_consistency + cross_engine_agreement) / 2
```

**Pass threshold:** total_consistency = 1.0

## Expected Token Range
- 6000–12000 tokens for full end-to-end build + verify
