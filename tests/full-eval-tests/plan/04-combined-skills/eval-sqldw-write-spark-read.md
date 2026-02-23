# Combined Eval: SQL DW Write → Spark Read (Cross-Engine)

## Purpose
Verify that data written via `sqldw-authoring-cli` (T-SQL) can be read correctly by `spark-consumption-cli` (PySpark via Lakehouse SQL Endpoint or direct Delta access).

## Flow
```
sqldw-authoring-cli (T-SQL WRITE) → Warehouse/Lakehouse Table → spark-consumption-cli (PySpark READ)
```

## Why This Matters
Cross-engine consistency is critical in Fabric where the same data may be accessed via T-SQL or Spark. Type mappings, decimal precision, date formats, and NULL handling must be consistent across engines.

## Pre-requisites
- Fabric Data Warehouse provisioned
- Lakehouse with SQL Endpoint enabled
- Both Spark and SQL connectivity available

> **Execution Rules:** See [00-overview.md](../00-overview.md#execution-rules-mandatory) — all rules apply to every test below.

## Test Cases

### XE-SQL2SPARK-01: Write via T-SQL, Read via PySpark
1. **Write (sqldw-authoring):** "Create and populate eval.cross_engine_test in my warehouse: (1,'CrossTest',99.99,'2025-06-15'), (2,'CrossTest2',0.01,'2025-12-31')"
2. **Read (spark-consumption):** "Using PySpark, read the cross_engine_test table from the warehouse SQL endpoint and show all rows"
3. **Verify:**
   - Row count = 2
   - Decimal precision: 99.99 and 0.01 exact
   - Date format consistency

### XE-SQL2SPARK-02: Type Fidelity Across Engines
1. **Write (sqldw-authoring):** "Create eval.type_fidelity (int_col INT, bigint_col BIGINT, decimal_col DECIMAL(18,6), varchar_col VARCHAR(500), date_col DATE, bit_col BIT) and insert: (42, 9999999999, 123.456789, 'Hello World', '2025-07-04', 1)"
2. **Read (spark-consumption):** "Using PySpark, read eval.type_fidelity and show the schema and all values"
3. **Verify:**
   - INT maps to IntegerType
   - BIGINT maps to LongType
   - DECIMAL(18,6) precision preserved: 123.456789
   - VARCHAR maps to StringType
   - DATE maps to DateType
   - BIT maps to BooleanType (1 → True)

### XE-SQL2SPARK-03: NULL Handling Across Engines
1. **Write (sqldw-authoring):** "Insert into eval.cross_engine_test: (3, NULL, NULL, NULL)"
2. **Read (spark-consumption):** "Using PySpark, read row with id=3 from cross_engine_test"
3. **Verify:** NULLs preserved as None in PySpark, not empty strings

### XE-SQL2SPARK-04: Aggregation Consistency
1. **Write (sqldw-authoring):** "Load 100-row sales data into eval.sales_xe in warehouse"
2. **Read (spark-consumption):** "Using PySpark, compute SUM(total_amount), COUNT(*), AVG(unit_price) from sales_xe via SQL endpoint"
3. **Read (sqldw-consumption):** Same query via T-SQL
4. **Verify:** PySpark results = T-SQL results exactly

## Consistency Scoring
```
type_fidelity  = (correct type mappings / total columns)
value_fidelity = (matching cell values / total cells)  
null_fidelity  = (correctly preserved NULLs / total NULLs)
cross_engine_score = (type_fidelity + value_fidelity + null_fidelity) / 3
```

**Pass threshold:** cross_engine_score = 1.0

## Expected Token Range
- 3500–6000 tokens per combined test
