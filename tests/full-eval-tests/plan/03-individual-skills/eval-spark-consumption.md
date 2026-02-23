# Eval Plan: spark-consumption-cli

## Skill Overview
- **Skill:** `spark-consumption-cli`
- **Category:** Spark / Analytics (Read)
- **Purpose:** Analyze lakehouse data via Livy sessions, PySpark/Spark SQL, DataFrames, cross-lakehouse joins, Delta time-travel, JSON data

## Pre-requisites
- Lakehouse `eval_sales_lh` with tables populated by `spark-authoring-cli` evals
- Livy session available or will be created by skill
- Eval datasets loaded: `sales_transactions` (100 rows), `products` (5+ rows), `customers` (100 rows)

> **Execution Rules:** See [00-overview.md](../00-overview.md#execution-rules-mandatory) — all rules apply to every test below.

## Phase 0: Data Prerequisites

Before running the test cases below, the evaluating agent **MUST** verify and create all prerequisite data in `eval_sales_lh`. These tables may or may not exist from a prior spark-authoring eval. The agent should check each one and create any that are missing.

> **Data source:** All pre-generated data files are in `evalsets/data-generation/`. Use those files instead of generating data inline. The files are produced by `evalsets/data-generation/generate.py` and match the spec in `plan/01-data-generation.md`.

### 0a: Verify `sales_transactions` schema

Check that `sales_transactions` exists with a `region` column and 100 rows. If the table is missing, has the wrong schema, or has the wrong row count:

1. Upload `evalsets/data-generation/sales_transactions_100.csv` to `Files/sales_transactions_100.csv` in `eval_sales_lh`
2. Load it into a Delta table called `sales_transactions` using PySpark (read CSV with header, infer schema, overwrite the table)

Expected schema: `transaction_id INT, customer_id INT, product_id INT, product_name STRING, category STRING, quantity INT, unit_price DECIMAL(10,2), total_amount DECIMAL(10,2), transaction_date DATE, region STRING`

### 0b: Create `customers` table (if missing)

Check that `customers` exists with 100 rows. If missing:

1. Upload `evalsets/data-generation/customers.csv` to `Files/customers.csv` in `eval_sales_lh`
2. Load it as Delta table `customers`

Expected schema: `customer_id INT, customer_name STRING, email STRING, signup_date DATE, tier STRING`

### 0c: Create `sensor_readings` table (if missing)

Check that `sensor_readings` exists with 500 rows. If missing:

1. Upload `evalsets/data-generation/sensor_readings.json` to `Files/sensor_readings.json` in `eval_sales_lh`
2. Load it as Delta table `sensor_readings` using PySpark (read JSON, flatten the nested `readings` struct into top-level columns: `temperature`, `humidity`, `pressure`)

Expected schema: `device_id STRING, timestamp STRING, temperature DOUBLE, humidity DOUBLE, pressure DOUBLE, tag1 STRING, tag2 STRING`

### 0d: Create `eval_dim_lh` lakehouse with `customers` table (if missing)

1. Create lakehouse `eval_dim_lh` in the workspace (if it doesn't exist)
2. Create a Livy session against `eval_dim_lh`
3. Write the same `customers` data (from 0b above) as a Delta table called `customers` in `eval_dim_lh`

This is required for SC-08 (cross-lakehouse query).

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
- **Prompt:** "Using PySpark, read the products table from eval_sales_lh and the customers table from eval_dim_lh (use three-part name: FabricCLITest.eval_dim_lh.dbo.customers) and join them to create a denormalized sales view"
- **Expected result:** Successful cross-lakehouse join
- **Pass criteria:** Join executes without error, result has columns from both sources
- **Note:** Requires `eval_dim_lh` lakehouse created in Phase 0d above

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
| SC-01 | SA-09 or Phase 0a | sales_transactions | Row count = 100 |
| SC-02 | SA-09 or Phase 0a | sales_transactions | Electronics count = 20 (deterministic: rows where i%5==0) |
| SC-03 | SA-09 or Phase 0a | sales_transactions | 4 regions: East(25), West(25), North(25), South(25) |
| SC-04 | Phase 0b | customers | 100 rows, 3 tiers |
| SC-05 | SA-08 | products | Cell-level exact match, 5 rows |
| SC-07 | Phase 0c | sensor_readings | 500 rows, 10 devices |
| SC-08 | Phase 0d | eval_dim_lh.customers | Cross-lakehouse join |

## Expected Token Range
- 1500–3500 tokens per invocation
