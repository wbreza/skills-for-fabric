# Data Engineering Patterns — Skill Resource

Essential patterns and principles for PySpark data engineering in Microsoft Fabric.

## Must

1. **Always define explicit schemas** for production data ingestion — avoid `inferSchema=true` which adds overhead and inconsistency
2. **Use Delta Lake format** for all managed tables — provides ACID guarantees, time travel, and optimized reads
3. **Validate data quality** at ingestion boundaries — check nulls, data types, and business rules before persisting
4. **Add metadata columns** to track lineage — `ingestion_timestamp`, `source_system`, `pipeline_run_id` for debugging
5. **Handle errors gracefully** — wrap ingestion/transformation logic in try-except with proper logging and recovery
6. **Use MERGE for upserts** — leverage Delta Lake's `MERGE INTO` for incremental updates based on merge keys
7. **Partition large tables** — use date or category columns for partition pruning to improve query performance

## Prefer

1. **Batch processing over streaming** unless real-time requirements exist — simpler to debug and monitor
2. **Read-optimized writes** for analytical workloads — use `.coalesce()` or `.repartition()` to right-size output files
3. **Window functions over self-joins** — more efficient for ranking, running totals, and lag/lead operations
4. **Broadcast joins for small dimensions** — use `.broadcast()` hint when one table fits in memory (<100MB)
5. **Columnar operations over row-wise** — leverage DataFrame/SQL API instead of UDFs when possible
6. **Lazy evaluation mindset** — build transformation chains, then execute with actions (`.write()`, `.count()`)

## Avoid

1. **Don't use `.collect()` on large DataFrames** — brings all data to driver, causes OOM errors
2. **Don't chain multiple `.count()` calls** — each triggers a full scan; cache DataFrame if needed
3. **Don't ignore skew** — salting keys or adaptive query execution prevents straggler tasks
4. **Don't skip Delta optimization** — run `OPTIMIZE` and `VACUUM` regularly to prevent small file problem
5. **Don't hardcode paths or credentials** — use parameters and secure configuration patterns
6. **Don't mix append and overwrite** carelessly — understand partition scope for `.mode("overwrite")`

---

## 1. Data Ingestion Principles

### Schema Management
When generating ingestion code, the LLM should:
- Define `StructType` schemas with nullable constraints matching source system
- Include data type validation (e.g., `IntegerType` for numeric IDs, `DateType` for dates)
- Add comments in schema definitions explaining business meaning of columns

### Source Format Handling
Guide LLM to choose appropriate readers:
- **CSV/TSV**: Use `.option("header", "true")` and explicit schema to avoid type mismatches
- **Parquet/ORC**: Efficient columnar formats, schema embedded
- **JSON**: Use `.option("multiLine", "true")` for nested objects; flatten with `.select(col("nested.field"))`
- **ADLS Gen2**: Use `abfss://container@storage.dfs.core.windows.net/path` format
- **OneLake**: Use `abfss://workspace@onelake.dfs.fabric.microsoft.com/lakehouse.Lakehouse/Files/path`

### Validation Patterns
Prompt LLM to generate validation logic:
- **Completeness**: Filter out rows with null required fields using `.filter(col("key").isNotNull())`
- **Referential integrity**: Join with dimension tables, flag orphaned records
- **Business rules**: Apply domain-specific checks (e.g., `amount > 0`, `end_date > start_date`)
- **Duplicate detection**: Use `.dropDuplicates(["key_column"])` or `.groupBy().count()` to identify issues

### Error Handling Strategy
Guide LLM to implement:
- **Try-except blocks** around read/write operations with specific exception types
- **Logging** with context (e.g., `logger.info(f"Read {df.count()} records from {source}")`)
- **Dead letter queues** — write invalid records to separate error table for investigation
- **Retry logic** for transient failures (network, throttling)

---

## 2. Transformation Patterns

### When to Use Different Operations

**Aggregations** (`.groupBy().agg()`):
- Use for summarization, metrics calculation
- Combine multiple aggregations in single pass: `.agg(sum("amount"), avg("quantity"), countDistinct("customer_id"))`
- Add `.alias()` to rename aggregated columns clearly

**Window Functions** (`.over(Window.partitionBy())`):
- Use for ranking within groups: `row_number()`, `rank()`, `dense_rank()`
- Use for running calculations: cumulative sums, moving averages with `.rowsBetween()`
- Use for lead/lag comparisons: `lag("amount", 1).over(window)`
- More efficient than self-joins for these operations

**Joins**:
- **Inner join**: Default, use when only matching records needed
- **Left join**: Keep all left records, null right side for non-matches (common for dimension lookups)
- **Broadcast join**: Use `.broadcast(small_df)` when right side <100MB to avoid shuffle
- **Join conditions**: Prefer equality joins; complex conditions can cause performance issues

### Customer Segmentation Example Approach
Instead of providing code, guide LLM to generate logic for:
1. Calculate customer lifetime metrics using window functions partitioned by `customer_id`
2. Apply business rule thresholds with `when().otherwise()` chains for segment classification
3. Add temporal dimension (recency) by comparing last purchase date to current date
4. Create composite segments (e.g., "High Value + Active", "Low Value + At Risk")

### Product Analytics Example Approach
Prompt LLM to:
1. Join transactions with product dimensions
2. Aggregate metrics by product/category: total sales, units sold, unique customers
3. Calculate rankings within categories using `row_number().over(Window.partitionBy("category").orderBy(desc("revenue")))`
4. Compute percentiles with `percent_rank()` for benchmarking

---

## 3. Delta Lake Best Practices

### MERGE Operations (Upserts)
When to use:
- Incremental loads where source sends changed/new records
- Slowly changing dimensions (SCD Type 1 or Type 2)
- Deduplication scenarios

Guide LLM to generate MERGE with:
- `.merge(source_df, "target.id = source.id")` on unique key
- `.whenMatchedUpdateAll()` to update existing records
- `.whenNotMatchedInsertAll()` to insert new records
- Optional: `.whenMatchedDelete()` for hard deletes based on condition

### Optimization Strategies
Tell LLM to include:
- **Z-Ordering**: `OPTIMIZE table_name ZORDER BY (frequently_filtered_column)` improves query speed
- **VACUUM**: `VACUUM table_name RETAIN 168 HOURS` cleans up old file versions after retention period
- **Partition pruning**: Query with partition columns in WHERE clause to skip irrelevant data
- **File compaction**: Run `OPTIMIZE` to combine small files into right-sized files (128MB-1GB)

### Time Travel
Use cases:
- **Point-in-time queries**: `spark.read.format("delta").option("versionAsOf", 5).load(path)`
- **Rollback bad writes**: Restore to previous version with `RESTORE TABLE table_name TO VERSION AS OF 10`
- **Audit trail**: Query historical data for compliance, debugging

---

## 4. Quality Assurance Strategies

### Testing Levels
Guide LLM to implement:

**Unit Testing** (local Spark):
- Test transformation logic with small sample DataFrames
- Use `pytest` fixtures to create test Spark session
- Assert row counts, column values, schema correctness
- Focus on business logic in isolation

**Integration Testing** (Fabric API):
- Validate workspace/lakehouse creation succeeded
- Test notebook deployment via REST API
- Verify Livy session creation and code execution
- Check end-to-end data flow through bronze → silver → gold

**Data Quality Checks** (production):
- Row count validation: compare source vs target
- Schema validation: ensure expected columns exist with correct types
- Null checks: flag unexpected nulls in required fields
- Range checks: validate numeric values within expected bounds
- Freshness checks: ensure data updated within SLA timeframe

### Quality Gates
Define when pipelines should fail:
- **Critical failures**: schema mismatch, zero rows ingested, primary key violations
- **Warnings**: elevated null rate, data volume anomaly (>20% change), late arrival
- **Monitoring**: track ingestion lag, transformation duration, error rates over time

### Logging and Observability
Prompt LLM to generate:
- **Structured logging**: JSON-formatted logs with timestamp, severity, context
- **Metrics emission**: log key counts (rows processed, errors, duration) for monitoring
- **Error context**: capture input values, stack traces, environment details for debugging
