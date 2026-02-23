# Combined Eval: Spark Authoring + Consumption

## Purpose
Verify that data written by `spark-authoring-cli` is exactly retrievable by `spark-consumption-cli`.

## Flow
```
spark-authoring-cli (WRITE) → Lakehouse Delta Table → spark-consumption-cli (READ)
```

## Pre-requisites
- Fabric workspace with Spark capacity
- Lakehouse `eval_sales_lh` (will be created by authoring skill)

> **Execution Rules:** See [00-overview.md](../00-overview.md#execution-rules-mandatory) — all rules apply to every test below.

## Test Cases

### SAC-01: Write 5 Rows, Read Back Exactly
1. **Write (spark-authoring):** "Create a Delta table called eval_products in eval_sales_lh and insert 5 rows: (1,'Product_001','Electronics',9.99), (2,'Product_002','Clothing',19.98), (3,'Product_003','Food',29.97), (4,'Product_004','Home',39.96), (5,'Product_005','Sports',49.95)"
2. **Read (spark-consumption):** "Using PySpark, read all rows from eval_products in eval_sales_lh ordered by product_id"
3. **Verify:**
   - Row count = 5
   - Each cell matches exactly (product_id, product_name, category, base_price)
   - Decimal precision preserved (9.99 not 9.990000...)

### SAC-02: Bulk Load CSV, Verify Aggregates
- **Pre-step:** Upload `evalsets/data-generation/sales_transactions_100.csv` to `Files/sales_transactions_100.csv` in `eval_sales_lh`
1. **Write (spark-authoring):** "Load the CSV file at Files/sales_transactions_100.csv in eval_sales_lh into a Delta table called eval_sales. It has 100 rows of sales transactions with transaction_id, customer_id, product info, categories, prices, and regions."
2. **Read (spark-consumption):** "Using PySpark, compute COUNT(*), SUM(total_amount), and COUNT(DISTINCT category) from eval_sales in eval_sales_lh"
3. **Verify:**
   - COUNT = 100
   - SUM matches golden value
   - DISTINCT categories = 5

### SAC-03: Write with Schema, Read Schema Back
1. **Write (spark-authoring):** "Create eval_typed_table with columns: id INT, name STRING, amount DECIMAL(10,2), created DATE, active BOOLEAN in eval_sales_lh"
2. **Read (spark-consumption):** "Using PySpark, describe the schema of eval_typed_table in eval_sales_lh"
3. **Verify:**
   - Column names match exactly
   - Data types match (INT, STRING, DECIMAL, DATE, BOOLEAN)

### SAC-04: Append Data, Verify Cumulative Count
1. **Write (spark-authoring):** "Insert 10 rows into eval_sales in eval_sales_lh" (rows 101-110)
2. **Read (spark-consumption):** "Using PySpark, count rows in eval_sales in eval_sales_lh"
3. **Verify:** COUNT = 110

### SAC-05: Overwrite Data, Verify New State
1. **Write (spark-authoring):** "Overwrite eval_products in eval_sales_lh with 3 new rows: (10,'New_001','Tech',99.99), (20,'New_002','Health',49.99), (30,'New_003','Auto',79.99)"
2. **Read (spark-consumption):** "Using PySpark, read all rows from eval_products in eval_sales_lh"
3. **Verify:**
   - Row count = 3 (not 5+3=8)
   - Only new rows present

## Consistency Scoring

For each test case, compute:
```
schema_match  = (all column names and types match) ? 1 : 0
row_count_ok  = (actual count == expected count) ? 1 : 0
cell_accuracy = (matching cells / total cells)
consistency   = (schema_match + row_count_ok + cell_accuracy) / 3
```

**Pass threshold:** consistency = 1.0 for all test cases

## Expected Token Range
- 3000–6000 tokens per combined test (write + read + verify)
