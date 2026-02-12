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
When user asks "ingest NYC taxi data", guide LLM to generate notebook with these steps:

**Step 1: Download from source**
- Guide LLM to use HTTP download approach (requests library or Spark read from URL)
- Handle HTTP errors: 404 for missing months, rate limiting, timeouts
- Store in Bronze lakehouse Files folder with organized path structure

**Step 2: Add metadata and write to Bronze table**
- Guide LLM to add tracking columns: ingestion timestamp, source file, batch ID
- Write to Delta table with appropriate name (e.g., trips_raw)
- Partition by ingestion date for efficient incremental reads
- Use append mode to preserve full history

**Step 3: Validation**
- Guide LLM to log row counts, validate expected schema structure
- Flag anomalies: significant deviation from historical patterns
- Store validation metrics for monitoring

---

## Silver Layer Transformation

### Cleaning & Validation Logic
When user requests "transform bronze to silver", guide LLM to generate with these principles:

**Data Quality Rules to implement:**
- Remove duplicates using appropriate key columns (trip ID or composite key)
- Filter invalid data ranges: distance, fare, passenger count within reasonable bounds
- Handle nulls: drop rows with missing required fields, fill optional fields with defaults
- Validate logical constraints: pickup time before dropoff time

**Schema Conformance:**
- Rename columns to follow naming convention (snake_case recommended)
- Standardize data types ensuring consistency
- Add derived columns based on business logic (duration, speed, percentages)

**Write to Silver:**
- Partition by business-relevant date column for query efficiency
- Use partition-aware overwrite to update only changed partitions
- Run Delta optimization after write (OPTIMIZE command)
- Log before/after metrics for monitoring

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
Tell LLM to optimize gold tables with these techniques:
- **ZORDER**: Apply on frequently filtered columns for data skipping
- **Compaction**: Target large file sizes (512MB-1GB) for scan efficiency  
- **Caching**: Mark hot tables for automatic caching in analytics tools
- **Partitioning**: Use time-based partitions (month/year) for historical tables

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
When user requests "create pipeline for medallion flow", guide LLM to design with:

**Pipeline Structure:**
- Sequential activities: Ingest (Bronze) → Transform (Silver) → Aggregate (Gold)
- Dependency configuration: each activity waits for previous success
- Parallel execution where possible: independent Gold aggregations can run simultaneously
- Validation activity: data quality checks with threshold-based failure
- Notification activity: summary email/Teams message with metrics

**Parameterization Strategy:**
- Pipeline-level parameter for processing date (defaults to yesterday)
- Pass same date parameter to all notebooks for consistency
- Use dynamic expressions for date calculations (add/subtract days, format)

**Scheduling Configuration:**
- Daily schedule aligned with source system refresh
- Incremental processing: use watermark pattern to track last successful run
- Periodic full refresh: complete reprocessing for historical corrections

**Error Handling Pattern:**
- Retry logic: configure attempts and backoff intervals for transient failures
- Alerting: route persistent failures to on-call engineer
- Graceful degradation: downstream layers proceed with previous data if upstream fails

---

## Practical Workflow Example

### User Scenario: Setup NYC Taxi Analytics from Scratch
Guide users to give LLM step-by-step prompts for complete workflow:

**Step 1: Setup**
Prompt: "Create a workspace called 'nyctaxi-analytics-dev' with three lakehouses: bronze, silver, and gold for medallion architecture"
- LLM generates: API calls to create workspace and three lakehouse items

**Step 2: Ingest**
Prompt: "Download NYC yellow taxi trip data for January 2024, write to bronze lakehouse with metadata columns, partitioned by ingestion date"
- LLM generates: PySpark notebook with HTTP download, metadata addition, Delta write

**Step 3: Transform**
Prompt: "Read yesterday's bronze data, clean and validate (remove outliers, handle nulls, add derived columns), write to silver lakehouse partitioned by pickup date"
- LLM generates: PySpark transformation notebook with quality rules

**Step 4: Aggregate**
Prompt: "Create three gold tables: daily summary (trips, fares, passengers by date), location summary (metrics by pickup zone), hourly demand (trips by hour and weekday)"
- LLM generates: PySpark aggregation notebook creating analytical tables

**Step 5: Orchestrate**
Prompt: "Create a pipeline to run bronze → silver → gold notebooks daily at 2 AM with error handling and email notifications"
- LLM generates: Pipeline JSON definition with activities, dependencies, schedule

**Step 6: Monitor**
Prompt: "Add logging to each notebook showing rows processed, duration, and data quality metrics (null rate, outlier count, row count delta vs previous run)"
- LLM generates: Logging statements and quality metric calculations

### Guidance Philosophy
Each user prompt describes **what to achieve**, not how to implement. The LLM uses the principles from companion resource files (data-engineering-patterns.md, development-workflow.md, infrastructure-orchestration.md) to generate appropriate code.
