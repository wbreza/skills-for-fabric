# Combined Eval: SQL DW Authoring + Consumption

## Purpose
Verify that data written by `sqldw-authoring-cli` is exactly retrievable by `sqldw-consumption-cli`.

## Flow
```
sqldw-authoring-cli (WRITE) → Fabric Warehouse Table → sqldw-consumption-cli (READ)
```

## Pre-requisites
- Fabric Data Warehouse provisioned
- Eval CSV datasets available

> **Execution Rules:** See [00-overview.md](../00-overview.md#execution-rules-mandatory) — all rules apply to every test below.

## Test Cases

### DWC-01: Create Table + Insert, Read Back Exactly
1. **Write (sqldw-authoring):** "Create table eval.consistency_test (id INT, name VARCHAR(50), amount DECIMAL(10,2), created_date DATE) in my warehouse and insert: (1,'Alpha',100.50,'2025-01-01'), (2,'Beta',200.75,'2025-01-02'), (3,'Gamma',300.00,'2025-01-03')"
2. **Read (sqldw-consumption):** "Query all rows from eval.consistency_test in my warehouse ordered by id"
3. **Verify:**
   - Row count = 3
   - id: [1, 2, 3]
   - name: ["Alpha", "Beta", "Gamma"]
   - amount: [100.50, 200.75, 300.00] — exact decimal match
   - created_date: ["2025-01-01", "2025-01-02", "2025-01-03"]

### DWC-02: COPY INTO from CSV, Verify Count and Sum
1. **Write (sqldw-authoring):** "Load Files/sales_transactions_100.csv into eval.sales_transactions using COPY INTO in my warehouse"
2. **Read (sqldw-consumption):** "What is the row count and total sales amount in eval.sales_transactions in my warehouse?"
3. **Verify:**
   - COUNT = 100
   - SUM(total_amount) = golden value

### DWC-03: Update Data, Verify Changes
1. **Write (sqldw-authoring):** "Update eval.consistency_test set amount = 999.99 where id = 2 in my warehouse"
2. **Read (sqldw-consumption):** "Show row with id=2 from eval.consistency_test in my warehouse"
3. **Verify:**
   - amount = 999.99 (not 200.75)
   - Other columns unchanged

### DWC-04: Delete + Verify
1. **Write (sqldw-authoring):** "Delete from eval.consistency_test where id = 3 in my warehouse"
2. **Read (sqldw-consumption):** "Count rows in eval.consistency_test in my warehouse"
3. **Verify:** COUNT = 2

### DWC-05: NULL Handling
1. **Write (sqldw-authoring):** "Insert into eval.consistency_test: (4, NULL, NULL, '2025-01-04')"
2. **Read (sqldw-consumption):** "Show row with id=4 from eval.consistency_test in my warehouse"
3. **Verify:**
   - name IS NULL
   - amount IS NULL
   - NULLs preserved, not converted to empty strings or zeros

### DWC-06: Schema Discovery Consistency
1. **Write (sqldw-authoring):** "Create table eval.typed_test (col_int INT, col_bigint BIGINT, col_varchar VARCHAR(255), col_decimal DECIMAL(18,4), col_date DATE, col_datetime DATETIME2, col_bit BIT) in my warehouse"
2. **Read (sqldw-consumption):** "Describe the schema of eval.typed_test in my warehouse"
3. **Verify:** All 7 columns present with correct types

### DWC-07: Large Dataset Consistency
1. **Write (sqldw-authoring):** "Load the 10000-row sales dataset into eval.sales_large in my warehouse"
2. **Read (sqldw-consumption):** "Count rows and compute SUM(total_amount), AVG(unit_price) from eval.sales_large in my warehouse"
3. **Verify:** All aggregates match golden values

## Consistency Scoring

Same formula as spark combined eval:
```
consistency = (schema_match + row_count_ok + cell_accuracy) / 3
```

**Pass threshold:** consistency = 1.0 for all test cases

## Expected Token Range
- 2500–5000 tokens per combined test
