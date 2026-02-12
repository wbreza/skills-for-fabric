# Medallion Architecture Example — NYC Taxi Analytics

Complete end-to-end example demonstrating Bronze/Silver/Gold lakehouse architecture with automated workspace setup and data ingestion.

## Architecture Overview

**Medallion Architecture** is a data lakehouse pattern with three progressive layers:

### Bronze Layer (Raw Ingestion)
- **Purpose**: Land raw data exactly as received from source systems
- **Characteristics**: Minimal transformation, preserves original format, full history
- **Schema**: Flexible, adds metadata only (ingestion timestamp, source file)
- **Optimization**: Write-optimized (append-only), partitioned by ingestion date
- **Use case**: Audit trail, reprocessing capability, data lineage

### Silver Layer (Cleaned & Validated)
- **Purpose**: Cleaned, conformed, and validated data ready for analysis
- **Characteristics**: Deduplication, data quality rules applied, standardized types
- **Schema**: Business-friendly column names, enforced data types, null handling
- **Optimization**: Balanced read/write, partitioned by business date (trip date)
- **Use case**: Feature engineering, data science, operational reporting

### Gold Layer (Business Aggregates)
- **Purpose**: Highly aggregated, denormalized data for analytics and dashboards
- **Characteristics**: Pre-calculated metrics, star/snowflake schema, optimized for queries
- **Schema**: Dimension and fact tables, surrogate keys, slowly changing dimensions
- **Optimization**: Read-optimized (ZORDER, compaction), partitioned by month/year
- **Use case**: Power BI reports, executive dashboards, ad-hoc analytics

---

## Workspace Setup Guidance

### Automated Workspace Creation
When user requests "create medallion architecture workspace", guide LLM to generate commands for:

1. **Create workspace**: POST to `/v1/workspaces` with name pattern `{project}-data-engineering`
2. **Create three lakehouses** within workspace:
   - `nyctaxi_bronze` — for raw data ingestion
   - `nyctaxi_silver` — for cleaned data
   - `nyctaxi_gold` — for aggregated analytics
3. **Assign RBAC**: Add data engineering team as Members, analysts as Contributors to gold only
4. **Create notebooks** for each layer (bronze ingestion, silver transformation, gold aggregation)
5. **Create pipeline** to orchestrate bronze → silver → gold flow

### Environment-Specific Configuration
Prompt LLM to parameterize:
- **Workspace name**: Include environment suffix (`-dev`, `-prod`)
- **Data volume**: Dev uses 1-month sample, prod uses full historical dataset
- **Capacity**: Dev on F2, prod on F64 with autoscale
- **Retention**: Bronze retains 30 days in dev, 2 years in prod

---

## NYC Taxi Data Ingestion Pattern

### Data Source
NYC Taxi & Limousine Commission publishes monthly trip data:
- **URL pattern**: `https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_{YYYY-MM}.parquet`
- **Format**: Parquet (columnar, compressed)
- **Schema**: 19 columns including pickup/dropoff times, locations, fares, trip distance
- **Volume**: ~3-4 million trips per month, ~100MB compressed per file

### Automated Download & Bronze Ingestion
When user asks "ingest NYC taxi data", guide LLM to generate notebook with:

**Step 1: Download from source**
- Use `requests` library or Spark's `spark.read.parquet()` with HTTP URL
- Handle HTTP errors (404 for missing months, rate limiting)
- Store raw files in Bronze lakehouse: `Files/raw/nyctaxi/{YYYY-MM}/tripdata.parquet`

**Step 2: Add metadata and write to Bronze table**
- Read Parquet file into DataFrame
- Add metadata columns: `ingestion_timestamp=current_timestamp()`, `source_file=filename`, `ingestion_batch_id=uuid`
- Write to Delta table: `nyctaxi_bronze.trips_raw`
- Partition by `ingestion_date` for efficient incremental processing
- Use `.mode("append")` to preserve history

**Step 3: Validation**
- Log row count ingested
- Check for expected columns (19 columns)
- Flag anomalies: row count deviation >20% from previous month average

### Code Generation Prompt Example
```
Generate a PySpark notebook to:
1. Download NYC yellow taxi trip data for January 2024 from the TLC website
2. Add metadata columns: ingestion_timestamp, source_file, ingestion_batch_id
3. Write to Delta table 'trips_raw' in bronze lakehouse, partitioned by ingestion_date
4. Log total rows ingested and validate schema has 19 columns
5. Handle HTTP errors gracefully with retry logic
```

---

## Silver Layer Transformation

### Cleaning & Validation Logic
When user requests "transform bronze to silver", guide LLM to generate:

**Data Quality Rules:**
- **Remove duplicates**: Use `.dropDuplicates()` on trip ID or composite key (pickup time + pickup location + fare)
- **Filter invalid trips**: 
  - Trip distance > 0 and < 500 miles (outlier detection)
  - Fare amount > 0 and < 10,000 (outlier detection)
  - Passenger count between 1 and 6 (business rule)
  - Pickup datetime < dropoff datetime (logical constraint)
- **Null handling**: 
  - Drop rows with null pickup/dropoff times (required fields)
  - Fill missing payment types with 'Unknown' (optional field)
  - Default tip to 0 if null (cash trips don't track tips)

**Schema Conformance:**
- Rename columns to snake_case: `tpep_pickup_datetime` → `pickup_datetime`
- Standardize data types: Ensure timestamps are `TimestampType`, fares are `DoubleType`
- Add derived columns:
  - `trip_duration_minutes = (dropoff - pickup) / 60`
  - `speed_mph = trip_distance / trip_duration_hours`
  - `tip_percentage = tip_amount / fare_amount * 100`

**Write to Silver:**
- Write to `nyctaxi_silver.trips_cleaned` table
- Partition by `pickup_date` (extract date from pickup_datetime) for efficient date-range queries
- Use `.mode("overwrite")` with `.partitionBy("pickup_date")` to replace only updated partitions
- Run Delta OPTIMIZE to consolidate small files

### Code Generation Prompt Example
```
Generate a PySpark notebook to:
1. Read from bronze 'trips_raw' table for yesterday's ingestion batch
2. Apply data quality rules: remove duplicates, filter invalid trip distances/fares, drop null required fields
3. Conform schema: rename columns to snake_case, add derived columns (trip_duration_minutes, speed_mph, tip_percentage)
4. Write to silver 'trips_cleaned' table, partitioned by pickup_date
5. Log row counts before/after cleaning, percent of rows dropped
```

---

## Gold Layer Aggregation

### Business Aggregates
When user requests "create gold analytics tables", guide LLM to generate:

**Daily Trip Summary:**
- Aggregate metrics per day:
  - Total trips, total passengers, total fare amount
  - Average trip distance, average fare, average tip percentage
  - Peak hour (hour with most trips)
- Partition by month for dashboard performance
- Pre-calculate for faster Power BI queries

**Pickup Location Analysis:**
- Group by pickup location zone (join with taxi zone lookup table)
- Metrics: trip count, average fare, average distance per zone
- Top 10 busiest zones
- Enable geographic heat map visualizations

**Payment Type Breakdown:**
- Aggregate by payment type (credit card, cash, no charge, dispute)
- Metrics: transaction count, total revenue, average fare per type
- Trend analysis: payment preference over time

**Hourly Demand Patterns:**
- Aggregate trips by hour of day and day of week
- Identify demand patterns for capacity planning
- Support predictive modeling for surge pricing

### Optimization for Analytics
Tell LLM to optimize gold tables:
- **ZORDER** on frequently filtered columns: `OPTIMIZE gold.daily_summary ZORDER BY (trip_date, location_zone)`
- **Compaction**: Combine small files into 512MB-1GB files for scan efficiency
- **Caching**: Mark frequently queried tables for automatic caching in Power BI Premium
- **Partitioning**: By month or year for large historical tables

### Code Generation Prompt Example
```
Generate a PySpark notebook to:
1. Read from silver 'trips_cleaned' table for the last 7 days
2. Create daily_summary table: aggregate by pickup_date with total trips, passengers, fares, averages
3. Create location_summary table: aggregate by pickup location zone with trip counts and average fares
4. Create hourly_demand table: aggregate by hour of day and day of week
5. Write all summaries to gold lakehouse with appropriate partitioning
6. Run OPTIMIZE with ZORDER on key columns
```

---

## Environment Optimization Guidance

### Bronze Lakehouse (Write-Heavy)
Optimize for high-volume ingestion:
- **Partitioning**: By ingestion date for efficient incremental reads
- **Compaction**: Run OPTIMIZE less frequently (weekly) to avoid blocking writes
- **Retention**: Use VACUUM to clean up old versions after 7-30 days
- **Concurrency**: Append-only writes minimize conflicts
- **File size**: Target 128MB files; don't over-compact

### Silver Lakehouse (Balanced)
Optimize for transformation workloads:
- **Partitioning**: By business date (pickup_date) for date-range queries
- **Compaction**: OPTIMIZE after each transformation run to consolidate small files
- **Z-Ordering**: On frequently filtered columns (pickup_date, location_id)
- **Caching**: Cache dimension tables (taxi zones, rate codes) for join efficiency
- **Checkpointing**: Use Delta checkpoints every 10 versions for faster reads

### Gold Lakehouse (Read-Heavy)
Optimize for analytical queries:
- **Pre-aggregation**: Compute summaries ahead of time to avoid runtime aggregation
- **Denormalization**: Flatten star schema for single-table queries
- **Partitioning**: By month/year for historical analysis
- **Z-Ordering**: On all filter columns (date, category, location)
- **Compaction**: Aggressive file compaction (512MB-1GB files)
- **Caching**: Enable Delta caching, use Power BI aggregations

---

## Pipeline Orchestration

### End-to-End Pipeline Design
When user requests "create pipeline for medallion flow", guide LLM to design:

**Pipeline Activities:**
1. **Ingest Activity**: Execute bronze notebook with parameters (start_date, end_date)
2. **Transform Activity**: Execute silver notebook, depends on Ingest success
3. **Aggregate Activity**: Execute gold notebooks (can run in parallel if independent)
4. **Validation Activity**: Run data quality checks, fail pipeline if critical thresholds breached
5. **Notification Activity**: Send email/Teams message with run summary (rows processed, duration)

**Parameterization:**
- Pipeline parameter: `ProcessingDate` (defaults to yesterday)
- Pass to all notebooks so they process same date consistently
- Use expressions: `@formatDateTime(addDays(utcnow(), -1), 'yyyy-MM-dd')`

**Scheduling:**
- Daily schedule: Run at 2 AM after source system updates
- Incremental: Process only new data since last run (use watermark pattern)
- Full refresh: Weekly full reprocessing for historical corrections (run on Sunday)

**Error Handling:**
- Retry transient failures: 3 attempts with exponential backoff
- Alert on persistent failures: Send to on-call engineer
- Graceful degradation: Silver/Gold can proceed with previous day's data if Bronze fails

### Code Generation Prompt Example
```
Generate a Fabric pipeline JSON definition to:
1. Execute bronze notebook 'ingest_nyctaxi' with parameter ProcessingDate
2. On success, execute silver notebook 'transform_nyctaxi' with same date
3. On success, execute gold notebook 'aggregate_nyctaxi' with same date
4. Add retry logic: 3 attempts with 60 second intervals
5. On pipeline failure, send notification email
6. Schedule to run daily at 2 AM UTC
```

---

## Practical Workflow Example

### User Scenario: Setup NYC Taxi Analytics from Scratch
Step-by-step prompts user would give to LLM:

**Step 1: Setup**
"Create a workspace called 'nyctaxi-analytics-dev' with three lakehouses: bronze, silver, and gold for medallion architecture"

**Step 2: Ingest**
"Download NYC yellow taxi trip data for January 2024, write to bronze lakehouse with metadata columns, partitioned by ingestion date"

**Step 3: Transform**
"Read yesterday's bronze data, clean and validate (remove outliers, handle nulls, add derived columns), write to silver lakehouse partitioned by pickup date"

**Step 4: Aggregate**
"Create three gold tables: daily summary (trips, fares, passengers by date), location summary (metrics by pickup zone), hourly demand (trips by hour and weekday)"

**Step 5: Orchestrate**
"Create a pipeline to run bronze → silver → gold notebooks daily at 2 AM with error handling and email notifications"

**Step 6: Monitor**
"Add logging to each notebook showing rows processed, duration, and data quality metrics (null rate, outlier count, row count delta vs previous run)"

Each prompt generates specific PySpark/API commands following the principles in companion resource files.
