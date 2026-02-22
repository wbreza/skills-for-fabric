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
1. **Write (spark-authoring):** "Load 100-row sales CSV into eval_xe_sales Delta table in eval_sales_lh"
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
