# SPARK-AUTHORING-CORE.md

> **Scope**: Authoring-oriented patterns for Microsoft Fabric data engineering — Spark job development, notebook deployment, lakehouse creation, pipeline automation, and workspace management via REST APIs and CLI tools. This document is *language-agnostic* — no specific CLI, SDK, or tool references.
>
> **Companion files**:
> - `SPARK-CONSUMPTION-CORE.md` — Consumption patterns: Livy sessions, data exploration, analytics workflows
> - `COMMON-CORE.md` — Fabric REST API patterns, authentication, token audiences  
> - `COMMON-CLI.md` — CLI invocation patterns for cross-platform tools

---

## Relationship to SPARK-CONSUMPTION-CORE.md

Authoring and consumption workflows often overlap. This document covers what is **exclusive to authoring**:

| Topic | Where Documented |
|---|---|
| Livy session management, data queries, exploration | `SPARK-CONSUMPTION-CORE.md` Livy Session Management, Interactive Data Exploration |
| PySpark analytics patterns, SQL via Livy | `SPARK-CONSUMPTION-CORE.md` PySpark Analytics Patterns |
| Workspace and lakehouse discovery | `COMMON-CORE.md` Authentication & Token Acquisition, `COMMON-CLI.md` Fabric Control-Plane API |
| **Lakehouse creation and configuration** | **This document — Lakehouse Management** |
| **Lakehouse schema organization** | **This document — Lakehouse Schema Organization** |
| **Notebook deployment and management** | **This document — Notebook Management** |
| **Notebook execution and job scheduling** | **This document — Notebook Execution & Job Management** |
| **CI/CD and automation patterns** | **This document — CI/CD & Automation Patterns** |
| **Infrastructure-as-code for data engineering** | **This document — Infrastructure-as-Code** |
| **Performance optimization and resource management** | **This document — Performance Optimization & Resource Management** |

---

## Data Engineering Authoring Capability Matrix

| Capability | Lakehouse | Notebook | Data Pipeline | Spark Job Definition |
|---|---|---|---|---|
| Create via REST API | ✅ | ✅ | ✅ | ✅ |
| Deploy content | ✅ | ✅ | ✅ | ✅ |
| Schema organization | ✅ | ❌ | ❌ | ❌ |
| Execute/Schedule | ❌ | ✅ | ✅ | ✅ |
| Parameter passing | ❌ | ✅ | ✅ | ✅ |
| Monitoring & status | ❌ | ✅ | ✅ | ✅ |
| Version control integration | ✅ | ✅ | ✅ | ✅ |

---

## Lakehouse Management

### Lakehouse Creation

**Endpoint**: `POST /workspaces/{workspaceId}/items`

**Request Pattern**:
```json
{
  "displayName": "MyLakehouse",
  "type": "Lakehouse", 
  "description": "Data lakehouse for analytics workloads",
  "creationPayload": {
    "enableSchemas": true
  }
}
```

**Response**:
```json
{
  "id": "12345678-1234-1234-1234-123456789012",
  "displayName": "MyLakehouse",
  "type": "Lakehouse",
  "workspaceId": "87654321-4321-4321-4321-210987654321"
}
```

**Schema Support**:
- Set `enableSchemas: true` in `creationPayload` to enable multi-schema support (recommended)
- Without this property, lakehouse only supports the default `dbo` schema
- Schemas can be created post-creation via Spark SQL or SQL Endpoint (see Lakehouse Schema Organization)

### Lakehouse Configuration

**Lakehouse Properties**:
- **OneLake Integration**: Automatic OneLake endpoint generation
- **Delta Lake Support**: Built-in Delta table support with ACID transactions
- **Spark Integration**: Native PySpark and Spark SQL access
- **SQL Endpoint**: Auto-generated SQL analytics endpoint for T-SQL queries

**Default Schema Structure**:
```
Tables/          # Managed Delta tables
Files/           # Unmanaged files (Parquet, CSV, JSON)
  Raw/           # Raw data ingestion
  Processed/     # Transformed data
  Archive/       # Historical data
```

### Lakehouse Update Operations

**Update Lakehouse Metadata**:
```json
PATCH /workspaces/{workspaceId}/items/{lakehouseId}
{
  "displayName": "Updated Lakehouse Name",
  "description": "Updated lakehouse description"
}
```

**Response includes connection properties**:
```json
{
  "id": "12345678-1234-1234-1234-123456789012",
  "displayName": "Updated Lakehouse Name",
  "type": "Lakehouse",
  "workspaceId": "87654321-4321-4321-4321-210987654321",
  "properties": {
    "sqlEndpointProperties": {
      "connectionString": "server.database.windows.net;Database=lakehouse_name",
      "id": "sql-endpoint-id",
      "provisioningStatus": "Success"
    },
    "oneLakeFilesPath": "https://onelake.dfs.fabric.microsoft.com/workspace/lakehouse.Lakehouse/Files",
    "oneLakeTablesPath": "https://onelake.dfs.fabric.microsoft.com/workspace/lakehouse.Lakehouse/Tables"
  }
}
```

### Lakehouse Deletion

**Delete Lakehouse**:
```json
DELETE /workspaces/{workspaceId}/items/{lakehouseId}
```

**Cascading Effects**:
- **SQL Endpoint**: Automatically deleted with the lakehouse
- **OneLake Data**: All data in Tables/ and Files/ permanently removed
- **Shortcuts**: External shortcuts remain, but become inaccessible
- **Notebook Dependencies**: Notebooks referencing this lakehouse will fail at runtime

### Lakehouse Schema Organization

**Schemas** (databases/namespaces) provide logical organization for tables within a lakehouse. Common use cases: medallion architecture (bronze/silver/gold), domain separation, access control.

**Creating Schemas**:
```python
# Via Spark SQL (recommended)
spark.sql("CREATE SCHEMA IF NOT EXISTS bronze COMMENT 'Raw data layer'")
spark.sql("CREATE SCHEMA IF NOT EXISTS silver")
spark.sql("CREATE SCHEMA IF NOT EXISTS gold")

# Verify
spark.sql("SHOW SCHEMAS").show()
```

**Via SQL Endpoint** (T-SQL):
```sql
CREATE SCHEMA bronze;
CREATE SCHEMA silver;
CREATE SCHEMA gold;
```

**Using Schemas**:
```python
# Create table in schema
spark.sql("CREATE TABLE bronze.raw_data (...) USING DELTA")

# DataFrame API
df.write.format("delta").saveAsTable("silver.cleansed_data")

# Query across schemas
spark.sql("SELECT * FROM bronze.raw JOIN silver.cleansed ON ...")

# Set default schema
spark.sql("USE silver")
```

**Best Practices**:
- Use lowercase names for consistency
- Default schema is `dbo`; tables without prefix go here
- Schema deletion: `DROP SCHEMA name` (empty) or `DROP SCHEMA name CASCADE` (with tables)
- Permissions via SQL Endpoint: `GRANT SELECT ON SCHEMA::gold TO [user@domain.com]`

---

## Notebook Management

### Notebook Creation Workflows

**Two Primary Patterns**:

1. **Empty Notebook Creation**: Create placeholder notebook, deploy content separately
2. **Notebook with Content Creation**: Create and populate notebook in single operation

### Empty Notebook Creation

**Step 1 - Create Empty Notebook**:
```json
POST /workspaces/{workspaceId}/items
{
  "displayName": "DataProcessingNotebook",
  "type": "Notebook",
  "description": "PySpark notebook for data processing"
}
```

**Step 2 - Deploy Content** (separate operation):
```json
PATCH /workspaces/{workspaceId}/items/{itemId}/definition
{
  "definition": {
    "format": "ipynb",
    "parts": [
      {
        "path": "notebook-content.ipynb",
        "payload": "<base64-encoded-notebook-content>",
        "payloadType": "InlineBase64"
      }
    ]
  }
}
```

### Notebook with Content Creation

**Single Operation** (create + deploy):
```json
POST /workspaces/{workspaceId}/items
{
  "displayName": "DataProcessingNotebook",
  "type": "Notebook",
  "description": "PySpark notebook for data processing",
  "definition": {
    "format": "ipynb",
    "parts": [
      {
        "path": "notebook-content.ipynb",
        "payload": "<base64-encoded-notebook-content>",
        "payloadType": "InlineBase64"
      }
    ]
  }
}
```

**Base64 Encoding Pattern**:
The `payload` must be base64-encoded Jupyter notebook JSON. The content structure follows standard .ipynb format with Fabric-specific metadata.

### Notebook Content Format

**Standard Jupyter Notebook Format** (`.ipynb`):
```json
{
  "nbformat": 4,
  "nbformat_minor": 5,
  "cells": [
    {
      "cell_type": "markdown",
      "source": ["# Data Processing Notebook"],
      "metadata": {}
    },
    {
      "cell_type": "code", 
      "source": [
        "from pyspark.sql import SparkSession",
        "spark = SparkSession.builder.appName('DataProcessing').getOrCreate()"
      ],
      "execution_count": null,
      "outputs": [],
      "metadata": {}
    }
  ],
  "metadata": {
    "language_info": {"name": "python"},
    "dependencies": {
      "lakehouse": {
        "default_lakehouse": "<lakehouse-id>",
        "default_lakehouse_workspace_id": "<workspace-id>",
        "default_lakehouse_name": "<lakehouse-name>"
      }
    }
  }
}
```

### Lakehouse Dependencies

**Notebook-Lakehouse Binding**:
- **Single Default Lakehouse**: One primary lakehouse per notebook
- **Cross-Lakehouse Access**: Additional lakehouses via SparkSQL 3-part names
- **Automatic Mount**: Default lakehouse mounted at runtime

**Dependency Configuration**:
```json
{
  "metadata": {
    "dependencies": {
      "lakehouse": {
        "default_lakehouse": "12345678-1234-1234-1234-123456789012",
        "default_lakehouse_workspace_id": "87654321-4321-4321-4321-210987654321", 
        "default_lakehouse_name": "DataLakehouse"
      }
    }
  }
}
```

### Notebook Update Patterns

**Content Update**:
```json
PATCH /workspaces/{workspaceId}/items/{itemId}/definition
{
  "definition": {
    "format": "ipynb", 
    "parts": [
      {
        "path": "notebook-content.ipynb",
        "payload": "<updated-base64-encoded-content>",
        "payloadType": "InlineBase64"
      }
    ]
  }
}
```

**Metadata Update** (name, description):
```json
PATCH /workspaces/{workspaceId}/items/{itemId}
{
  "displayName": "Updated Notebook Name",
  "description": "Updated description"
}
```

### Notebook Deletion

**Delete Notebook**:
```json
DELETE /workspaces/{workspaceId}/items/{itemId}
```

**Cascading Effects**:
- **Job History**: All associated job instances remain in history
- **Lakehouse Dependencies**: Lakehouse remains unaffected  
- **Shared Content**: No impact on other notebooks referencing same lakehouses

---

## Notebook Execution & Job Management

### On-Demand Execution

**Endpoint**: `POST /workspaces/{workspaceId}/items/{itemId}/jobs/instances?jobType=RunNotebook`

**Execution Configuration**:
```json
{
  "executionData": {
    "configuration": {
      "useStarterPool": false,
      "useWorkspacePool": true,
      "defaultLakehouse": {
        "id": "12345678-1234-1234-1234-123456789012",
        "name": "DataLakehouse"
      }
    }
  }
}
```

**Pool Configuration Options**:
- **Workspace Pool** (`useWorkspacePool: true`): Use workspace default compute pool for better resource management
- **Starter Pool** (`useStarterPool: true`): Use shared starter pool for development/testing
- **Custom Pool**: Specify specific pool configuration (enterprise scenarios)

### Job Monitoring

**Status Check**: `GET /workspaces/{workspaceId}/items/{itemId}/jobs/instances/{jobInstanceId}`

**Job States**:
- `NotStarted`: Job queued but not yet executing
- `Running`: Job actively executing
- `Completed`: Job finished successfully  
- `Failed`: Job terminated with error
- `Cancelled`: Job manually cancelled

**Response Example**:
```json
{
  "id": "job-instance-id",
  "itemId": "notebook-item-id", 
  "jobType": "RunNotebook",
  "invokeType": "Manual",
  "status": "Completed",
  "startTimeUtc": "2026-02-08T10:00:00Z",
  "endTimeUtc": "2026-02-08T10:05:30Z",
  "failureReason": null
}
```

### Error Handling

**Common Failure Reasons**:
- **DefaultLakehouse: missing name**: Both `id` and `name` required for lakehouse attachment
- **Pool unavailable**: Workspace pool not configured or at capacity
- **Authentication failure**: Invalid or expired token
- **Resource limits**: Notebook exceeds memory/compute limits

**Troubleshooting Patterns**:
1. **Validate lakehouse configuration**: Ensure both ID and name provided
2. **Check pool availability**: Verify workspace pool configuration
3. **Monitor resource usage**: Use appropriate pool for workload size
4. **Implement retry logic**: Handle transient failures gracefully

---

## CI/CD & Automation Patterns

### Deployment Pipeline Structure

**Typical CI/CD Flow**:
1. **Source Control**: Notebooks stored as `.ipynb` files in Git
2. **Build Stage**: Validate notebook format, lint PySpark code
3. **Deploy Stage**: Upload to Fabric workspace via REST API
4. **Test Stage**: Execute notebooks with test data
5. **Production Stage**: Deploy to production workspace

### Environment Management

**Multi-Environment Strategy**:
- **Development**: Individual developer workspaces
- **Testing**: Shared testing workspace with test data
- **Production**: Production workspace with live data

**Environment-Specific Configuration**:
```json
{
  "environments": {
    "dev": {
      "workspaceId": "dev-workspace-id",
      "lakehouseId": "dev-lakehouse-id"
    },
    "test": {
      "workspaceId": "test-workspace-id", 
      "lakehouseId": "test-lakehouse-id"
    },
    "prod": {
      "workspaceId": "prod-workspace-id",
      "lakehouseId": "prod-lakehouse-id"
    }
  }
}
```

### Version Control Integration

**Notebook Version Control Best Practices**:
- **Clear outputs before commit**: Prevent noise in diffs
- **Parameterize environment-specific values**: Use notebook parameters
- **Modular design**: Split complex logic into multiple notebooks
- **Documentation**: Markdown cells explaining business logic

---

## Infrastructure-as-Code

### Workspace Provisioning

**Workspace Creation Pattern**:
```json
{
  "displayName": "DataEngineering-Production",
  "description": "Production data engineering workspace",
  "capacityId": "12345678-1234-1234-1234-123456789012"
}
```

**Workspace Configuration**:
- **Capacity Assignment**: Link to appropriate Fabric capacity
- **Security**: Configure workspace access controls
- **Git Integration**: Enable Git sync for source control
- **Data Pipeline**: Set up data pipeline configurations

### Resource Templates

**Lakehouse Template**:
```json
{
  "lakehouses": [
    {
      "name": "Bronze",
      "description": "Raw data ingestion layer"
    },
    {
      "name": "Silver", 
      "description": "Cleaned and validated data"
    },
    {
      "name": "Gold",
      "description": "Business-ready analytical data"
    }
  ]
}
```

**Notebook Template Structure**:
```
notebooks/
  01_ingestion/
    raw_data_loader.ipynb
    data_validator.ipynb  
  02_transformation/
    bronze_to_silver.ipynb
    silver_to_gold.ipynb
  03_analytics/
    business_metrics.ipynb
    data_quality_checks.ipynb
```

---

## Performance Optimization & Resource Management

### Compute Pool Strategy

**Pool Selection Guidelines**:
- **Starter Pool**: Development, small datasets, prototyping
- **Workspace Pool**: Production workloads, consistent performance
- **Custom Pools**: High-memory workloads, GPU requirements, specific VM types

**Resource Sizing Recommendations**:
- **Small workloads** (< 1 GB): Starter pool sufficient
- **Medium workloads** (1-10 GB): Workspace pool with default settings
- **Large workloads** (> 10 GB): Custom pool with increased memory/cores

### Spark Optimization

**Configuration Best Practices**:
```python
spark.conf.set("spark.sql.adaptive.enabled", "true")
spark.conf.set("spark.sql.adaptive.coalescePartitions.enabled", "true") 
spark.conf.set("spark.serializer", "org.apache.spark.serializer.KryoSerializer")
```

**Data Processing Patterns**:
- **Partition Strategy**: Partition by date/region for analytical queries
- **File Formats**: Use Delta Lake for ACID compliance, Parquet for archival
- **Caching**: Cache frequently accessed DataFrames
- **Broadcasting**: Broadcast small lookup tables for joins

### Monitoring & Alerting

**Job Monitoring Patterns**:
- **Status Polling**: Regular checks of job instance status
- **Failure Notifications**: Alert on job failures with error details
- **Performance Tracking**: Monitor execution time trends
- **Resource Usage**: Track compute and memory utilization

**Alerting Configuration**:
```json
{
  "monitoring": {
    "jobFailureAlert": true,
    "longRunningJobThreshold": "30 minutes",
    "resourceUsageAlert": "80% threshold"
  }
}
```

---

This document provides the core patterns for Microsoft Fabric data engineering authoring workflows. For consumption patterns (data exploration, analytics), refer to `SPARK-CONSUMPTION-CORE.md`.