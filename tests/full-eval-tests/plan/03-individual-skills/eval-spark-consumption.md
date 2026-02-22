# Eval Plan: spark-consumption-cli

## Skill Overview
- **Skill:** `spark-consumption-cli`
- **Category:** Spark / Analytics (Read)
- **Purpose:** Analyze lakehouse data via Livy sessions, PySpark/Spark SQL, DataFrames, cross-lakehouse joins, Delta time-travel, JSON data

## Pre-requisites
- Lakehouse `eval_sales_lh` with tables populated by `spark-authoring-cli` evals
- Livy session available or will be created by skill
- Eval datasets loaded: `sales_transactions` (100 rows), `products` (5+ rows), `customers` (100 rows)

## Test Cases

### SC-01: Simple Row Count
- **Prompt:** "Using PySpark, count the rows in the sales_transactions table in eval_sales_lh"
- **Expected result:** 100
- **Pass criteria:** Exact match to expected row count

### SC-02: Filtered Query
- **Prompt:** "Using Spark SQL, find all sales transactions in the Electronics category from eval_sales_lh"
- **Expected result:** 20 rows (for 100-row dataset, every 5th row)
- **Pass criteria:** Row count = 20, all rows have category = "Electronics"

### SC-03: Aggregation
- **Prompt:** "Using PySpark DataFrames, calculate total sales amount per region from sales_transactions in eval_sales_lh"
- **Expected result:** 4 rows (East, West, North, South), amounts match golden results
- **Pass criteria:** 4 regions, amounts match pre-computed values

### SC-04: Join Query
- **Prompt:** "Using Spark SQL, join sales_transactions with customers on customer_id and show total sales per customer tier from eval_sales_lh"
- **Expected result:** 3 rows (Bronze, Silver, Gold tiers)
- **Pass criteria:** Correct tier names, amounts match golden results

### SC-05: Read Back Known Data (Consistency with SA-08)
- **Prompt:** "Using PySpark, read all rows from the products table in eval_sales_lh and show them ordered by product_id"
- **Expected result:** Exactly 5 rows matching SA-08 write data
- **Pass criteria:** 
  - Row count = 5
  - product_id values: [1, 2, 3, 4, 5]
  - product_name values: ["Product_001", "Product_002", "Product_003", "Product_004", "Product_005"]
  - base_price values: [9.99, 19.98, 29.97, 39.96, 49.95]
  - **EXACT MATCH required — this is a consistency test**

### SC-06: Delta Time Travel
- **Prompt:** "Using PySpark, read version 0 of the products table in eval_sales_lh using Delta time travel"
- **Expected result:** Data from the initial version of the table
- **Pass criteria:** Skill uses `.option("versionAsOf", 0)` or equivalent, returns data

### SC-07: Semi-structured JSON Data
- **Prompt:** "Using PySpark, read the sensor_readings JSON data from eval_sales_lh and extract device_id and temperature from the nested readings field"
- **Expected result:** DataFrame with device_id and temperature columns
- **Pass criteria:** Correct schema flattening, non-null values

### SC-08: Cross-Lakehouse Query
- **Prompt:** "Using PySpark, read the products table from eval_sales_lh and the customers table from eval_dim_lh and join them to create a denormalized sales view"
- **Expected result:** Successful cross-lakehouse join
- **Pass criteria:** Join executes without error, result has columns from both sources

### SC-09: Complex Analytics
- **Prompt:** "Using PySpark, find the top 5 products by total revenue from sales_transactions in eval_sales_lh"
- **Expected result:** 5 rows, sorted descending by revenue
- **Pass criteria:** Results match golden top-5 computation

### SC-10: Data Quality Check
- **Prompt:** "Using PySpark, check data quality of sales_transactions in eval_sales_lh: verify no nulls in transaction_id, all quantities > 0, all total_amounts match quantity * unit_price"
- **Expected result:** All checks pass
- **Pass criteria:** Report shows 0 quality issues

## Consistency Test Matrix

| Read Case | Write Case | Table | Verification |
|-----------|-----------|-------|-------------|
| SC-01 | SA-09 | sales_transactions | Row count = 100 |
| SC-05 | SA-08 | products | Cell-level exact match, 5 rows |

## Expected Token Range
- 1500–3500 tokens per invocation
