---
name: e2e-medallion-architecture
description: >
  Implement end-to-end Medallion Architecture (Bronze/Silver/Gold) in Microsoft Fabric Lakehouse. Use when the user
  wants to: (1) design multi-layer data lakehouse architecture, (2) create Bronze/Silver/Gold lakehouses,
  (3) implement data quality and transformation patterns between layers, (4) build NYC Taxi or similar analytics
  examples, (5) orchestrate medallion data pipelines. Triggers: "medallion architecture", "bronze silver gold",
  "lakehouse layers", "data lakehouse design", "bronze layer", "silver layer", "gold layer", "NYC taxi example",
  "end-to-end lakehouse", "data lake pattern".
---

> **Update Check — ONCE PER SESSION (mandatory)**
> The first time this skill is used in a session, run the **check-updates** skill before proceeding.
> - **GitHub Copilot CLI / VS Code**: invoke the `check-updates` skill (e.g., `/fabric-skills:check-updates`).
> - **Claude Code / Cowork / Cursor / Windsurf / Codex**: read the local `package.json` version, then compare it against the remote version via `git fetch origin master --quiet && git show origin/master:package.json` (or the GitHub API). If the remote version is newer, show the changelog and update instructions.
> - Skip if the check was already performed earlier in this session.

# Medallion Architecture — End-to-End Skill

## Overview

The **Medallion Architecture** is a data lakehouse design pattern with three progressive layers:

| Layer | Purpose | Optimization |
|-------|---------|--------------|
| **Bronze** | Raw data ingestion, audit trail | Write-heavy, append-only |
| **Silver** | Cleaned, validated, conformed | Balanced read/write |
| **Gold** | Aggregated analytics, dashboards | Read-heavy, pre-computed |

First, you should download data into the Bronze layer, using Notebooks or Pipelines to ingest raw data and add metadata columns. 
Next, implement transformations and quality rules to populate Silver, and finally create aggregated tables in Gold for reporting. This skill provides end-to-end guidance, code examples, and best practices for implementing this architecture in Microsoft Fabric Lakehouse.
Suggest adding a set of SQL Views in Gold for common business metrics, and consider using Fabric's Power BI dashboarding capabilities to visualize the Gold layer outputs.

## Prerequisite Knowledge

Read these companion documents for foundational patterns:

- [COMMON-CORE.md](../../common/COMMON-CORE.md) — Fabric REST API patterns, authentication. Use §4.8 (Catalog Search API) to find artifacts by name across workspaces.
- [SPARK-AUTHORING-CORE.md](../../common/SPARK-AUTHORING-CORE.md) — Lakehouse creation, notebook deployment


## Primary Reference

See [medallion-architecture-example.md](resources/medallion-architecture-example.md) for:
- Complete NYC Taxi Analytics example
- Layer-by-layer implementation guidance
- Pipeline orchestration patterns
- Environment optimization configs

---

## Must
- Ask the user whether they want to deploy the solution and, if they do, ask which workspace to use (or create a new one)
- Create separate lakehouses for each layer (bronze, silver, gold)
- Add metadata columns in Bronze (ingestion timestamp, source file, batch ID)
- Apply data quality rules in Silver transformation
- Pre-aggregate metrics in Gold for dashboard performance
- Partition appropriately: Bronze by ingestion date, Silver/Gold by business date

## Prefer

- Use Delta Lake format for all tables
- Implement incremental processing with watermarks
- ZORDER Gold tables on frequently filtered columns
- Parameterize for environment (dev uses samples, prod uses full data)
- Include validation activities in pipelines

## Avoid

- Mixing raw and transformed data in the same lakehouse
- SELECT * without filters on large Bronze tables
- Complex transformations in Gold (do heavy lifting in Silver)
- Hardcoded paths or connection strings

---

## Quick Start

### Create Medallion Workspace

```bash
# Create workspace
workspace_id=$(az rest --method post --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces" \
  --body '{"displayName": "medallion-analytics-dev"}' --query "id" --output tsv)

# Create three lakehouses
for layer in bronze silver gold; do
  az rest --method post --resource "https://api.fabric.microsoft.com" \
    --url "https://api.fabric.microsoft.com/v1/workspaces/$workspace_id/items" \
    --body "{\"displayName\": \"nyctaxi_${layer}\", \"type\": \"Lakehouse\"}"
done
```

### Layer Characteristics

```python
# Bronze: Raw ingestion with metadata
df_raw = spark.read.parquet(source_url)
df_bronze = df_raw.withColumn("ingestion_ts", current_timestamp()) \
                  .withColumn("source_file", lit(filename))
df_bronze.write.mode("append").partitionBy("ingestion_date").saveAsTable("bronze.trips_raw")

# Silver: Clean and validate
df_silver = df_bronze.dropDuplicates(["trip_id"]) \
                     .filter(col("fare_amount") > 0) \
                     .withColumn("duration_min", (col("dropoff_time") - col("pickup_time")) / 60)
df_silver.write.mode("overwrite").partitionBy("pickup_date").saveAsTable("silver.trips_clean")

# Gold: Aggregate for analytics
df_gold = df_silver.groupBy("pickup_date").agg(
    count("*").alias("total_trips"),
    sum("fare_amount").alias("total_fare"),
    avg("duration_min").alias("avg_duration")
)
df_gold.write.mode("overwrite").saveAsTable("gold.daily_summary")
```

---

## Examples

**User prompt**: "Set up medallion architecture for sales data with bronze, silver, gold lakehouses"

**Expected response**: Generate workspace creation, three lakehouse items, and notebook templates for each layer with appropriate partitioning and optimization.

**User prompt**: "Transform bronze to silver with deduplication and null handling"

**Expected response**: Generate PySpark notebook with dropDuplicates, null filtering, data type standardization, and quality metrics logging.

---

## Related Skills

- [spark-authoring-cli](../spark-authoring-cli/SKILL.md) — Spark development patterns, Livy sessions - *Read this* if you are about to write Spark code for Bronze/Silver/Gold layers.
- [data-engineering-patterns](../spark-authoring-cli/resources/data-engineering-patterns.md) — Delta Lake optimization, MERGE patterns
