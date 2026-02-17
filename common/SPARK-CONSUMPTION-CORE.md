# SPARK-CONSUMPTION-CORE.md

> **Scope**: Consumption-oriented patterns for Microsoft Fabric data engineering — Livy session management, interactive data exploration, analytical queries, and monitoring via REST APIs and CLI tools. This document is *language-agnostic* — no specific CLI, SDK, or tool references.
>
> **Companion files**:
> - `SPARK-AUTHORING-CORE.md` — Authoring patterns: notebook deployment, lakehouse creation, job execution
> - `COMMON-CORE.md` — Fabric REST API patterns, authentication, token audiences  
> - `COMMON-CLI.md` — CLI invocation patterns for cross-platform tools

---

## Relationship to SPARK-AUTHORING-CORE.md

Consumption and authoring workflows often overlap. This document covers what is **exclusive to consumption**:

| Topic | Where Documented |
|---|---|
| Lakehouse creation and deployment | `SPARK-AUTHORING-CORE.md` Lakehouse Management |
| Notebook deployment and job execution | `SPARK-AUTHORING-CORE.md` Notebook Management, Notebook Execution & Job Management |
| CI/CD and infrastructure automation | `SPARK-AUTHORING-CORE.md` CI/CD & Automation Patterns, Infrastructure-as-Code |
| **Livy session management and configuration** | **This document — OneLake Table APIs** |
| **Interactive data exploration via Livy** | **This document — Interactive Data Exploration** |
| **PySpark analytics patterns** | **This document — PySpark Analytics Patterns** |
| **Business intelligence consumption** | **This document — Business Intelligence Consumption** |
| **Data monitoring and observability** | **This document — Data Monitoring & Observability** |
| **Performance monitoring and optimization** | **This document — Advanced Analytics Patterns** |

---

## Data Engineering Consumption Capability Matrix

| Capability | Livy Session | Direct SQL | Notebook Output | Data Pipeline |
|---|---|---|---|---|
| Interactive queries | ✅ | ✅ | ❌ | ❌ |
| Real-time exploration | ✅ | ✅ | ❌ | ❌ |
| Historical analysis | ✅ | ✅ | ✅ | ✅ |
| Parameterized queries | ✅ | ✅ | ❌ | ✅ |
| Session state management | ✅ | ❌ | ❌ | ❌ |
| Cross-lakehouse queries | ✅ | ✅ | ✅ | ✅ |

---

## OneLake Table APIs (Schema-enabled Lakehouses)

### Overview

OneLake Table APIs provide Unity Catalog-compatible metadata operations for **schema-enabled lakehouses**. These APIs are essential for:
- Schema discovery in schema-enabled lakehouses
- Table metadata retrieval (columns, data types, constraints)
- Catalog browsing when Fabric Tables APIs return "UnsupportedOperationForSchemasEnabledLakehouse"

**Base URL**: `https://onelake.table.fabric.microsoft.com`
**API Version**: Unity Catalog API v2.1
**Authentication**: **Storage token** with audience `https://storage.azure.com` (NOT Fabric API tokens)

> **Critical**: OneLake Table APIs only work with **schema-enabled lakehouses**. For non-schema lakehouses, use Fabric Tables APIs (COMMON-CORE.md Long-Running Operations).

### Schema Discovery

**List Schemas**:
```
GET https://onelake.table.fabric.microsoft.com/delta/{workspaceId}/{lakehouseId}/api/2.1/unity-catalog/schemas?catalog_name={lakehouseName}.Lakehouse
```

**Response**:
```json
{
  "schemas": [
    {
      "name": "dbo",
      "catalog_name": "MyLakehouse.Lakehouse",
      "comment": "Default schema",
      "full_name": "MyLakehouse.Lakehouse.dbo",
      "schema_type": "MANAGED_SCHEMA"
    }
  ]
}
```

### Table Discovery

**List Tables**:
```
GET https://onelake.table.fabric.microsoft.com/delta/{workspaceId}/{lakehouseId}/api/2.1/unity-catalog/tables?catalog_name={lakehouseName}.Lakehouse&schema_name=dbo
```

**Response**:
```json
{
  "tables": [
    {
      "name": "sales_data",
      "catalog_name": "MyLakehouse.Lakehouse",
      "schema_name": "dbo",
      "table_type": null,
      "data_source_format": "DELTA",
      "columns": null,
      "storage_location": "https://onelake.dfs.fabric.microsoft.com/{workspaceId}/{lakehouseId}/Tables/dbo/sales_data",
      "comment": null,
      "properties": null,
      "owner": null,
      "created_at": null,
      "created_by": null,
      "updated_at": null,
      "updated_by": null,
      "table_id": null
    }
  ],
  "next_page_token": null
}
```

### Table Schema Details

**Get Table Schema**:
```
GET https://onelake.table.fabric.microsoft.com/delta/{workspaceId}/{lakehouseId}/api/2.1/unity-catalog/tables/{lakehouseName}.Lakehouse.dbo.{tableName}
```

**Response includes**:
- Complete column metadata (types, constraints, comments)
- Storage location and format
- Table properties and statistics
- Partitioning information

### Error Handling

**URL Format**: Use `{workspaceId}/{lakehouseId}` in path:
```
https://onelake.table.fabric.microsoft.com/delta/{workspaceId}/{lakehouseId}/api/2.1/...
```

**Common HTTP Status Codes**:

| HTTP Status | Error | Solution |
|---|---|------|
| 401 | Unauthorized | Verify workspace ID and lakehouse ID in URL path |
| 403 | Forbidden | User needs read access to lakehouse |
| 404 | Not Found | Check workspace ID and lakehouse ID are correct |
| 400 | Bad Request | Lakehouse is not schema-enabled, use Fabric Tables APIs instead |

**Fallback Pattern**:
```
1. Try OneLake Table APIs with workspace ID/lakehouse ID format
2. If 400: Use Fabric Tables API (lakehouse not schema-enabled)
3. If 403: Check permissions
4. Final fallback: SQL Endpoint (TDS connection)
```

---

## Livy Session Management

### Session Creation

**Endpoint**: `POST /workspaces/{workspaceId}/lakehouses/{lakehouseId}/sessions`

**Session Configuration**:
```json
{
  "name": "analytical_session",
  "driverMemory": "4g",
  "driverCores": 2,
  "executorMemory": "4g", 
  "executorCores": 2,
  "numExecutors": 2
}
```

**Session Properties**:
- **Session Name**: Unique identifier for the session
- **Driver Configuration**: Memory and CPU allocation for driver
- **Executor Configuration**: Worker node resource allocation
- **Auto-scaling**: Dynamic executor scaling based on workload

**Response Pattern**:
```json
{
  "id": 123,
  "name": "analytical_session",
  "appId": "application_1234567890_0001",
  "state": "starting",
  "kind": "pyspark",
  "sparkUiUrl": "https://spark-ui-url",
  "log": []
}
```

### Session States and Lifecycle

**Session State Transitions**:
- `not_started` → `starting` → `idle` → `busy` → `idle`
- Terminal states: `dead`, `killed`, `success`, `error`

**State Management**:
- **Active Session**: Maximum 1 active session per lakehouse per user
- **Session Timeout**: Automatic termination after inactivity period
- **Resource Cleanup**: Sessions automatically cleaned up on termination

### Session Information Retrieval

**List Sessions**: `GET /workspaces/{workspaceId}/lakehouses/{lakehouseId}/sessions`

**Get Session Details**: `GET /workspaces/{workspaceId}/lakehouses/{lakehouseId}/sessions/{sessionId}`

**Session Details Response**:
```json
{
  "id": 123,
  "name": "analytical_session", 
  "state": "idle",
  "kind": "pyspark",
  "sparkUiUrl": "https://spark-ui-url",
  "driverMemory": "8g",
  "executorMemory": "8g",
  "startTime": "2026-02-08T10:00:00Z",
  "lastActivity": "2026-02-08T10:30:00Z"
}
```

### Session Termination

**Delete Session**: `DELETE /workspaces/{workspaceId}/lakehouses/{lakehouseId}/sessions/{sessionId}`

**Termination Scenarios**:
- **Manual Termination**: Explicit DELETE request
- **Timeout Termination**: Automatic after inactivity period
- **Error Termination**: Session failure due to resource issues
- **Resource Cleanup**: All temporary data cleared on termination

---

## Interactive Data Exploration

### Statement Execution

**Execute Code**: `POST /workspaces/{workspaceId}/lakehouses/{lakehouseId}/sessions/{sessionId}/statements`

**Request Pattern**:
```json
{
  "code": "df = spark.sql('SELECT * FROM table_name LIMIT 10')\ndf.show()"
}
```

**Statement Response**:
```json
{
  "id": 1,
  "code": "df = spark.sql('SELECT * FROM table_name LIMIT 10')\ndf.show()",
  "state": "running",
  "output": null,
  "started_at": "2026-02-08T10:00:00Z",
  "completed_at": null
}
```

### Output Retrieval

**Statement Status**: `GET /workspaces/{workspaceId}/lakehouses/{lakehouseId}/sessions/{sessionId}/statements/{statementId}`

**Completed Statement Response**:
```json
{
  "id": 1,
  "state": "available",
  "output": {
    "status": "ok",
    "execution_count": 1,
    "data": {
      "text/plain": ["+-----+--------+\n|  id |   name |\n+-----+--------+\n|   1 |  Alice |\n|   2 |    Bob |\n+-----+--------+"]
    }
  },
  "started_at": "2026-02-08T10:00:00Z",
  "completed_at": "2026-02-08T10:00:15Z"
}
```

### Data Discovery Patterns

**Schema Exploration**:
```python
# List available tables
spark.sql("SHOW TABLES").show()

# Describe table structure  
spark.sql("DESCRIBE EXTENDED table_name").show()

# Sample data exploration
df = spark.table("table_name")
df.printSchema()
df.describe().show()
df.sample(0.1).show()
```

**Data Quality Assessment**:
```python
# Check row counts
spark.sql("SELECT COUNT(*) FROM table_name").show()

# Null value analysis
df.select([count(when(col(c).isNull(), c)).alias(c) for c in df.columns]).show()

# Duplicate detection
df.groupBy(df.columns).count().filter("count > 1").show()
```

---

## PySpark Analytics Patterns

### Data Filtering and Aggregation

**Filtering Patterns**:
```python
# Date-based filtering
recent_data = df.filter(col("date") >= "2026-01-01")

# Categorical filtering
filtered_data = df.filter(col("category").isin(["A", "B", "C"]))

# Complex conditions
complex_filter = df.filter(
    (col("amount") > 100) & 
    (col("status") == "active") & 
    col("date").between("2026-01-01", "2026-12-31")
)
```

**Aggregation Patterns**:
```python
# Group by aggregations
summary = df.groupBy("category") \
    .agg(
        count("*").alias("record_count"),
        sum("amount").alias("total_amount"),
        avg("amount").alias("avg_amount"),
        max("date").alias("latest_date")
    )

# Window functions
from pyspark.sql.window import Window
window = Window.partitionBy("category").orderBy("date")
ranked_data = df.withColumn("rank", row_number().over(window))
```

### Cross-Lakehouse Analytics

**Multi-Lakehouse Queries**:
```python
# Query from different lakehouses using 3-part names
bronze_data = spark.sql("SELECT * FROM bronze_lakehouse.default.raw_transactions")
silver_data = spark.sql("SELECT * FROM silver_lakehouse.default.cleaned_transactions")

# Join across lakehouses
joined_data = bronze_data.alias("b").join(
    silver_data.alias("s"),
    col("b.transaction_id") == col("s.transaction_id"),
    "inner"
)
```

**Data Movement Patterns**:
```python
# Copy data between lakehouses
source_df = spark.table("source_lakehouse.default.table_name")
source_df.write.mode("overwrite").saveAsTable("target_lakehouse.default.table_name")

# Incremental data sync
new_data = spark.sql("""
    SELECT * FROM source_lakehouse.default.table_name 
    WHERE date > (SELECT MAX(date) FROM target_lakehouse.default.table_name)
""")
new_data.write.mode("append").saveAsTable("target_lakehouse.default.table_name")
```

### Performance Optimization for Consumption

**Caching Strategies**:
```python
# Cache frequently accessed data
df.cache()
df.count()  # Trigger caching

# Persist with storage level
from pyspark.storage import StorageLevel
df.persist(StorageLevel.MEMORY_AND_DISK)
```

**Query Optimization**:
```python
# Predicate pushdown
filtered_df = spark.table("large_table").filter(col("partition_date") == "2026-02-08")

# Column projection
selected_df = spark.table("wide_table").select("id", "name", "amount")

# Broadcast join for small tables
from pyspark.sql.functions import broadcast
result = large_df.join(broadcast(small_df), "key")
```

---

## Business Intelligence Consumption

### Analytical Query Patterns

**Business Metrics Calculations**:
```python
# Revenue analysis
revenue_metrics = spark.sql("""
    SELECT 
        DATE_TRUNC('month', order_date) as month,
        SUM(order_amount) as total_revenue,
        COUNT(DISTINCT customer_id) as unique_customers,
        AVG(order_amount) as avg_order_value
    FROM orders 
    WHERE order_date >= '2026-01-01'
    GROUP BY DATE_TRUNC('month', order_date)
    ORDER BY month
""")
```

**Customer Analytics**:
```python
# Customer segmentation
customer_segments = spark.sql("""
    SELECT 
        customer_id,
        CASE 
            WHEN total_orders > 10 AND total_spent > 1000 THEN 'VIP'
            WHEN total_orders > 5 OR total_spent > 500 THEN 'Premium'
            ELSE 'Standard'
        END as segment,
        total_orders,
        total_spent,
        last_order_date
    FROM customer_summary
""")
```

### Time-Series Analysis

**Trend Analysis**:
```python
# Daily trends with moving averages
daily_trends = spark.sql("""
    SELECT 
        date,
        daily_sales,
        AVG(daily_sales) OVER (
            ORDER BY date 
            ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
        ) as moving_avg_7_day
    FROM daily_sales_summary
    ORDER BY date
""")
```

**Seasonal Patterns**:
```python
# Seasonal analysis
seasonal_analysis = spark.sql("""
    SELECT 
        EXTRACT(quarter FROM date) as quarter,
        EXTRACT(month FROM date) as month,
        AVG(sales_amount) as avg_sales,
        COUNT(*) as transaction_count
    FROM sales_data
    WHERE YEAR(date) = 2026
    GROUP BY EXTRACT(quarter FROM date), EXTRACT(month FROM date)
    ORDER BY quarter, month
""")
```

### Cohort Analysis

**User Retention Analysis**:
```python
# Cohort retention calculation
cohort_analysis = spark.sql("""
    WITH user_cohorts AS (
        SELECT 
            user_id,
            DATE_TRUNC('month', first_purchase_date) as cohort_month,
            DATE_TRUNC('month', purchase_date) as purchase_month
        FROM user_purchases
    ),
    cohort_sizes AS (
        SELECT 
            cohort_month,
            COUNT(DISTINCT user_id) as cohort_size
        FROM user_cohorts
        GROUP BY cohort_month
    )
    SELECT 
        c.cohort_month,
        c.purchase_month,
        COUNT(DISTINCT c.user_id) as active_users,
        s.cohort_size,
        ROUND(COUNT(DISTINCT c.user_id) * 100.0 / s.cohort_size, 2) as retention_rate
    FROM user_cohorts c
    JOIN cohort_sizes s ON c.cohort_month = s.cohort_month
    GROUP BY c.cohort_month, c.purchase_month, s.cohort_size
    ORDER BY c.cohort_month, c.purchase_month
""")
```

---

## Data Monitoring & Observability

### Data Quality Monitoring

**Automated Data Quality Checks**:
```python
# Data completeness check
completeness_check = spark.sql("""
    SELECT 
        table_name,
        column_name,
        COUNT(*) as total_records,
        COUNT(column_value) as non_null_records,
        ROUND((COUNT(column_value) * 100.0 / COUNT(*)), 2) as completeness_pct
    FROM (
        SELECT 'customers' as table_name, 'email' as column_name, email as column_value FROM customers
        UNION ALL
        SELECT 'orders' as table_name, 'customer_id' as column_name, customer_id as column_value FROM orders
    )
    GROUP BY table_name, column_name
""")
```

**Data Freshness Monitoring**:
```python
# Check data recency
freshness_check = spark.sql("""
    SELECT 
        table_name,
        MAX(updated_date) as last_update,
        DATEDIFF(CURRENT_DATE(), MAX(updated_date)) as days_since_update,
        CASE 
            WHEN DATEDIFF(CURRENT_DATE(), MAX(updated_date)) > 7 THEN 'STALE'
            WHEN DATEDIFF(CURRENT_DATE(), MAX(updated_date)) > 3 THEN 'WARNING'
            ELSE 'FRESH'
        END as freshness_status
    FROM (
        SELECT 'customers' as table_name, updated_date FROM customers
        UNION ALL
        SELECT 'orders' as table_name, order_date as updated_date FROM orders
    )
    GROUP BY table_name
""")
```

### Schema Drift Detection

**Schema Comparison**:
```python
# Compare current schema with expected schema
def compare_schemas(expected_schema, actual_df):
    actual_schema = {field.name: field.dataType for field in actual_df.schema.fields}
    
    schema_diffs = []
    for col_name, expected_type in expected_schema.items():
        if col_name not in actual_schema:
            schema_diffs.append(f"Missing column: {col_name}")
        elif str(actual_schema[col_name]) != str(expected_type):
            schema_diffs.append(f"Type mismatch in {col_name}: expected {expected_type}, got {actual_schema[col_name]}")
    
    return schema_diffs

# Usage example
expected_schema = {
    "customer_id": "string",
    "email": "string", 
    "created_date": "date"
}
schema_issues = compare_schemas(expected_schema, customers_df)
```

### Performance Monitoring

**Query Performance Tracking**:
```python
# Track query execution times
import time

start_time = time.time()
result_df = spark.sql("SELECT * FROM large_table WHERE condition = 'value'")
result_count = result_df.count()
end_time = time.time()

execution_time = end_time - start_time
print(f"Query executed in {execution_time:.2f} seconds, returned {result_count} rows")
```

**Resource Usage Monitoring**:
```python
# Monitor Spark application metrics
def get_spark_metrics():
    spark_context = spark.sparkContext
    status_tracker = spark_context.statusTracker()
    
    return {
        "application_id": spark_context.applicationId,
        "active_jobs": len(status_tracker.getActiveJobIds()),
        "active_stages": len(status_tracker.getActiveStageIds()),
        "executors": len(status_tracker.getExecutorInfos())
    }

metrics = get_spark_metrics()
print(f"Active jobs: {metrics['active_jobs']}, Executors: {metrics['executors']}")
```

---

## Advanced Analytics Patterns

### Statistical Analysis

**Descriptive Statistics**:
```python
# Statistical summary
stats_summary = df.select([
    count(col_name).alias(f"{col_name}_count"),
    mean(col_name).alias(f"{col_name}_mean"),
    stddev(col_name).alias(f"{col_name}_stddev"),
    min(col_name).alias(f"{col_name}_min"),
    max(col_name).alias(f"{col_name}_max")
    for col_name in numeric_columns
])
```

**Correlation Analysis**:
```python
# Correlation matrix
from pyspark.ml.stat import Correlation
from pyspark.ml.feature import VectorAssembler

# Prepare feature vector
assembler = VectorAssembler(
    inputCols=numeric_columns,
    outputCol="features"
)
feature_df = assembler.transform(df)

# Calculate correlation matrix
correlation_matrix = Correlation.corr(feature_df, "features").head()[0]
correlation_array = correlation_matrix.toArray()
```

### Data Profiling

**Comprehensive Data Profiling**:
```python
def profile_dataframe(df):
    profile = {
        "row_count": df.count(),
        "column_count": len(df.columns),
        "columns": {}
    }
    
    for column in df.columns:
        col_stats = {
            "data_type": dict(df.dtypes)[column],
            "null_count": df.filter(col(column).isNull()).count(),
            "distinct_count": df.select(column).distinct().count()
        }
        
        # Additional stats for numeric columns
        if dict(df.dtypes)[column] in ['int', 'double', 'float', 'long']:
            stats = df.agg(
                min(column).alias("min"),
                max(column).alias("max"),
                mean(column).alias("mean"),
                stddev(column).alias("stddev")
            ).collect()[0]
            col_stats.update(stats.asDict())
        
        profile["columns"][column] = col_stats
    
    return profile
```

### Anomaly Detection

**Statistical Anomaly Detection**:
```python
# Z-score based anomaly detection
from pyspark.sql.functions import abs, stddev, mean

stats = df.select(
    mean(col("value")).alias("mean_val"),
    stddev(col("value")).alias("stddev_val")
).collect()[0]

anomalies = df.withColumn(
    "z_score", 
    abs(col("value") - stats["mean_val"]) / stats["stddev_val"]
).filter(col("z_score") > 3)  # 3 standard deviations
```

**Time-Series Anomalies**:
```python
# Rolling statistics for time-series anomaly detection
from pyspark.sql.window import Window

window_spec = Window.orderBy("timestamp").rowsBetween(-10, 0)

time_series_with_stats = df.withColumn(
    "rolling_mean",
    avg("value").over(window_spec)
).withColumn(
    "rolling_stddev",
    stddev("value").over(window_spec)
).withColumn(
    "anomaly_score",
    abs(col("value") - col("rolling_mean")) / col("rolling_stddev")
)

anomalies = time_series_with_stats.filter(col("anomaly_score") > 2.5)
```

---

This document provides the core patterns for Microsoft Fabric data engineering consumption workflows. For authoring patterns (notebook deployment, lakehouse creation), refer to `SPARK-AUTHORING-CORE.md`.