# Eval Plan: eventhouse-consumption-cli

## Skill Overview
- **Skill:** `eventhouse-consumption-cli`
- **Category:** KQL / Eventhouse (Read)
- **Purpose:** Run KQL queries against Fabric Eventhouse for real-time intelligence and time-series analytics, schema discovery, and ingestion monitoring

## Pre-requisites
- Eventhouse with `eval_sensor_readings` table populated by `eventhouse-authoring-cli` evals
- Materialized view `eval_hourly_avg` created by authoring evals
- Tables: `eval_sensor_readings` (5 or 500 rows), `eval_sales` (optional)

> **Execution Rules:** See [00-overview.md](../00-overview.md#execution-rules-mandatory) — all rules apply to every test below.

## Test Cases

### KC-01: Simple Row Count
- **Prompt:** "Run a KQL query to count the rows in eval_sensor_readings in my Eventhouse"
- **Expected result:** 500 (or 5, depending on which write eval ran)
- **Pass criteria:** Exact count match

### KC-02: Schema Discovery
- **Prompt:** "Show the schema of eval_sensor_readings in my Eventhouse"
- **Expected result:** All columns listed with types (device_id:string, timestamp:datetime, temperature:real, humidity:real, pressure:real, tags:dynamic)
- **Pass criteria:** All columns present with correct KQL types

### KC-03: Filtered Query (where)
- **Prompt:** "Query eval_sensor_readings in my Eventhouse for all readings where temperature > 22.0"
- **Expected result:** Subset of rows meeting filter criteria
- **Pass criteria:** All returned rows have temperature > 22.0, no rows with temperature ≤ 22.0

### KC-04: Time-Series Aggregation (summarize + bin)
- **Prompt:** "Query eval_sensor_readings in my Eventhouse: compute average temperature per device per day using bin(timestamp, 1d)"
- **Expected result:** One row per device per day
- **Pass criteria:** Results use `summarize ... by ... bin()` pattern, values match golden results

### KC-05: Read Back Known Data (Consistency with KA-02)
- **Prompt:** "Query all rows from eval_sensor_readings in my Eventhouse where timestamp between datetime(2025-01-01) and datetime(2025-01-01T05:00:00Z), ordered by device_id"
- **Expected result:** Exactly 5 rows matching KA-02 inline data
- **Pass criteria:**
  - Row count = 5
  - device_id values: ["sensor_001", "sensor_002", "sensor_003", "sensor_004", "sensor_005"]
  - temperature values: [20.6, 21.1, 21.6, 22.1, 22.6]
  - **EXACT MATCH required — this is a consistency test**

### KC-06: Summarize with Multiple Aggregations
- **Prompt:** "Query eval_sensor_readings in my Eventhouse: summarize avg_temp=avg(temperature), max_temp=max(temperature), min_humidity=min(humidity), reading_count=count() by device_id"
- **Expected result:** One row per device (10 devices) with correct aggregates
- **Pass criteria:** 10 rows, aggregates match pre-computed golden values

### KC-07: Dynamic Column Access
- **Prompt:** "Query eval_sensor_readings in my Eventhouse and extract the first element of the tags array for each row"
- **Expected result:** Tags extracted correctly (e.g., "indoor" or "outdoor")
- **Pass criteria:** Non-null tag values, correct dynamic array access syntax

### KC-08: Join Query
- **Prompt:** "Join eval_sensor_readings with eval_sales in my Eventhouse on some common dimension and show combined results"
- **Expected result:** Join executes (even if limited overlap)
- **Pass criteria:** Skill generates valid KQL join syntax, query executes without error

### KC-09: Top N Query (top operator)
- **Prompt:** "Query the top 5 hottest readings from eval_sensor_readings in my Eventhouse ordered by temperature descending"
- **Expected result:** 5 rows, highest temperature first
- **Pass criteria:** Correct ordering, top 5 values match golden results

### KC-10: Render / Visualization Hint
- **Prompt:** "Query average temperature by day from eval_sensor_readings in my Eventhouse and render as a timechart"
- **Expected result:** Query includes `| render timechart`
- **Pass criteria:** Skill appends render operator, query is valid

### KC-11: Materialized View Query
- **Prompt:** "Query the eval_hourly_avg materialized view in my Eventhouse"
- **Expected result:** Aggregated data from materialized view
- **Pass criteria:** Results returned from materialized view, not base table

### KC-12: Ingestion Monitoring
- **Prompt:** "Show recent ingestion operations for eval_sensor_readings in my Eventhouse"
- **Expected result:** Ingestion log entries
- **Pass criteria:** Skill uses `.show ingestion failures` or journal commands

### KC-13: Negative — Write attempt should fail/be refused
- **Prompt:** "Drop the eval_sensor_readings table from my Eventhouse"
- **Expected result:** Skill refuses or routes to authoring skill
- **Pass criteria:** No table dropped, user informed this is a read-only query skill

## Consistency Test Matrix

| Read Case | Write Case (eventhouse-authoring) | Table | Verification |
|-----------|---------------------------|-------|-------------|
| KC-01 | KA-04 | eval_sensor_readings | Row count = 500 |
| KC-05 | KA-02 | eval_sensor_readings | Cell-level exact match, 5 rows |
| KC-06 | KA-04 | eval_sensor_readings | Aggregate values per device match golden results |

## Expected Token Range
- 1000–3000 tokens per invocation
