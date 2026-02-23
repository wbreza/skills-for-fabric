# Combined Eval: Spark Write → SQL DW Read (Cross-Engine)

## Purpose
Verify that data written via `spark-authoring-cli` (PySpark/Delta) can be read correctly by `sqldw-consumption-cli` (T-SQL via Lakehouse SQL Endpoint).

## Flow
```
spark-authoring-cli (PySpark WRITE) → Lakehouse Delta Table → sqldw-consumption-cli (T-SQL READ via SQL Endpoint)
```

## Why This Matters
Delta tables written by Spark are exposed via the Lakehouse SQL Endpoint. T-SQL consumers must see the exact same data, types, and values that Spark wrote.

## Pre-requisites
- Lakehouse `eval_sales_lh` with SQL Endpoint enabled
- Spark capacity available
- SQL connectivity to Lakehouse SQL Endpoint

> **Execution Rules:** See [00-overview.md](../00-overview.md#execution-rules-mandatory) — all rules apply to every test below.

## SQL Endpoint Metadata Sync — Important

> **⚠️ Known Issue:** Delta tables written by Spark are NOT immediately visible via the Lakehouse SQL Endpoint.
> The SQL endpoint requires a metadata sync to discover new tables, which can take **5–60+ minutes** depending
> on the Fabric environment (MSIT environments may be slower).
>
> **Required approach for each T-SQL read step:**
> 1. After the Spark write, wait **at least 60 seconds** before the first T-SQL query attempt.
> 2. If the table is not found (`Invalid object name`), retry with 60-second intervals.
> 3. Maximum retry duration: **15 minutes** per test case.
> 4. If the table is still not visible after 15 minutes, mark the T-SQL read as `FAIL_SYNC_DELAY`
>    (distinct from a logic failure) and continue to the next test.
> 5. For XE-SPARK2SQL-04, upload the pre-generated CSV from `evalsets/data-generation/sales_transactions_100.csv`
>    (matches the spec in `01-data-generation.md`).
>
> **Sync trigger (optional):** If using the Fabric REST API, try querying
> `GET /v1/workspaces/{workspaceId}/lakehouses/{lakehouseId}` — accessing the lakehouse properties
> may accelerate the SQL endpoint sync.

## Test Cases

### XE-SPARK2SQL-01: Write Delta via PySpark, Read via T-SQL
1. **Write (spark-authoring):** "Create a Delta table eval_xe_products in eval_sales_lh with 5 rows: (1,'Product_001','Electronics',9.99), (2,'Product_002','Clothing',19.98), (3,'Product_003','Food',29.97), (4,'Product_004','Home',39.96), (5,'Product_005','Sports',49.95)"
2. **Read (sqldw-consumption):** "Query all rows from eval_xe_products via the SQL endpoint of eval_sales_lh ordered by product_id"
3. **Verify:**
   - Row count = 5
   - All values match exactly
   - DECIMAL precision preserved

### XE-SPARK2SQL-02: Spark Schema → SQL Types
1. **Write (spark-authoring):** "Create Delta table eval_xe_typed in eval_sales_lh with schema: id INT, name STRING, amount DECIMAL(10,2), ts TIMESTAMP, flag BOOLEAN and insert: (1,'Test',50.25,'2025-01-15T10:30:00',true)"
2. **Read (sqldw-consumption):** "Describe the schema and read all data from eval_xe_typed via SQL endpoint of eval_sales_lh"
3. **Verify:**
   - Spark STRING → SQL VARCHAR/NVARCHAR
   - Spark DECIMAL(10,2) → SQL DECIMAL with same precision
   - Spark TIMESTAMP → SQL DATETIME2
   - Spark BOOLEAN → SQL BIT
   - Values preserved

### XE-SPARK2SQL-03: NULL Handling
1. **Write (spark-authoring):** "Insert row (2, NULL, NULL, NULL, NULL) into eval_xe_typed in eval_sales_lh"
2. **Read (sqldw-consumption):** "Query eval_xe_typed where id=2 from SQL endpoint of eval_sales_lh"
3. **Verify:** All NULLs preserved in T-SQL result

### XE-SPARK2SQL-04: Aggregation Parity
- **Pre-step:** Upload `evalsets/data-generation/sales_transactions_100.csv` to `Files/sales_transactions_100.csv` in `eval_sales_lh`
1. **Write (spark-authoring):** "Load the CSV at Files/sales_transactions_100.csv in eval_sales_lh into a Delta table called eval_xe_sales. It's 100 rows of sales data with transaction IDs, customers, products, categories, prices, dates, and regions."
2. **Read (spark-consumption):** "Using PySpark, compute SUM(total_amount) from eval_xe_sales"
3. **Read (sqldw-consumption):** "Query SUM(total_amount) from eval_xe_sales via SQL endpoint"
4. **Verify:** Both results are identical

### XE-SPARK2SQL-05: Delta Table Update Visibility
1. **Write (spark-authoring):** "Update eval_xe_products: set base_price=99.99 where product_id=1 in eval_sales_lh"
2. **Read (sqldw-consumption):** "Query eval_xe_products where product_id=1 from SQL endpoint"
3. **Verify:** base_price = 99.99 (updated value visible via SQL)

## Consistency Scoring
Same formula as SQL→Spark cross-engine eval.

**Pass threshold:** cross_engine_score = 1.0

## Expected Token Range
- 3500–6000 tokens per combined test
