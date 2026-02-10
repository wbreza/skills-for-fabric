---
name: spark-authoring-cli
description: >
  Comprehensive development assistant for Microsoft Fabric data engineering - Spark job development, pipeline 
  automation, infrastructure-as-code, and CI/CD integration using CLI tools and automation. Use when the user wants 
  to: (1) develop PySpark applications and notebooks for Fabric, (2) create and deploy data pipelines via CLI,
  (3) automate Fabric workspace and lakehouse provisioning, (4) implement CI/CD for data engineering workloads,
  (5) create infrastructure-as-code for Fabric resources, (6) develop and test data processing applications,
  (7) optimize Spark performance and resource usage, (8) implement data quality frameworks and testing.
  Triggers: "create Spark job", "deploy data pipeline", "automate provisioning", "CI/CD setup", "develop notebook",
  "infrastructure as code", "performance optimization", "data quality testing", "ETL development".
---

> **Update Check — ONCE PER SESSION (mandatory)**
> The first time this skill is used in a session, run the **check-updates** skill before proceeding.
> - **GitHub Copilot CLI / VS Code**: invoke the `check-updates` skill (e.g., `/fabric-skills:check-updates`).
> - **Claude Code / Cowork / Cursor / Windsurf / Codex**: read the local `package.json` version, then compare it against the remote version via `git fetch origin master --quiet && git show origin/master:package.json` (or the GitHub API). If the remote version is newer, show the changelog and update instructions.
> - Skip if the check was already performed earlier in this session.

# Data Engineering Authoring — CLI Skill

## Prerequisite Knowledge

Read these companion documents — they contain the foundational context this skill depends on:

- [COMMON-CORE.md](../../common/COMMON-CORE.md) — Fabric REST API patterns, authentication, token audiences, item discovery.
- [COMMON-CLI.md](../../common/COMMON-CLI.md) — `az rest`, `az login`, token acquisition, Fabric REST via CLI.
- [SPARK-AUTHORING-CORE.md](../../common/SPARK-AUTHORING-CORE.md) — Authoring-specific patterns for Spark development, notebook deployment, lakehouse creation, job execution, and CI/CD automation.

This skill adds: **how to invoke** all Spark and data engineering development scenarios from an agentic terminal using the lowest-footprint tools.

---

## RULES — Read these first, follow them always

> **Rule 1 — Use core document CLI patterns for Fabric operations.**
> Follow the CLI patterns documented in COMMON-CLI.md and SPARK-AUTHORING-CORE.md using `az rest` with parameterized API versions:
>
> ```bash
> az rest --method <METHOD> --resource "$FABRIC_RESOURCE_SCOPE" --url "$FABRIC_API_URL/..." --body '{}'
> ```
>
> **Rule 2 — Validate workspace/lakehouse IDs before operations.**
> Always verify resources exist before attempting operations on them.
>
> **Rule 3 — Use version control for all code assets.**
> Keep notebooks, scripts, and configurations in Git repositories.

## API Configuration

### Standard API Endpoints and Versions

```bash
# API Base Configuration
FABRIC_API_BASE="https://api.fabric.microsoft.com"
FABRIC_API_VERSION="v1"
LIVY_API_VERSION="2023-12-01"
FABRIC_RESOURCE_SCOPE="https://api.fabric.microsoft.com"

# MSIT Environment Detection (for Microsoft internal users)
if [[ $(az account show --query "user.name" -o tsv) =~ @microsoft\.com$ ]]; then
  FABRIC_API_BASE="https://msitapi.fabric.microsoft.com"
  FABRIC_RESOURCE_SCOPE="https://msitapi.fabric.microsoft.com"
fi

# Derived API URLs
FABRIC_API_URL="$FABRIC_API_BASE/$FABRIC_API_VERSION"
LIVY_API_PATH="livyapi/versions/$LIVY_API_VERSION"
```

```powershell
# API Base Configuration
$FabricApiBase = "https://api.fabric.microsoft.com"
$FabricApiVersion = "v1"
$LivyApiVersion = "2023-12-01"
$FabricResourceScope = "https://api.fabric.microsoft.com"

# MSIT Environment Detection (for Microsoft internal users)
$userEmail = (az account show --query "user.name" -o tsv)
if ($userEmail -like "*@microsoft.com") {
    $FabricApiBase = "https://msitapi.fabric.microsoft.com"
    $FabricResourceScope = "https://msitapi.fabric.microsoft.com"
}

# Derived API URLs
$FabricApiUrl = "$FabricApiBase/$FabricApiVersion"
$LivyApiPath = "livyapi/versions/$LivyApiVersion"
```

---

## 0. Tool Stack and Authoring Scope

| Tool | Role | Install |
|---|---|---|
| `az` CLI | **Primary**: Execute all Fabric REST operations via `az rest`. Auto-refreshes tokens, handles errors consistently. | Pre-installed in most dev environments |
| `bash`/`PowerShell` | Shell for CLI execution, JSON processing via JMESPath queries, pipeline orchestration. **Note**: Examples use bash/PowerShell syntax interchangeably - use appropriate syntax for your platform. | Pre-installed on all platforms |
| `Python` | PySpark development, testing frameworks (pytest), code quality tools, notebook execution. | `python --version` or install from python.org |
| `Git` | Version control, CI/CD integration, code repository management. | Pre-installed or trivial install |

> **Agent check** — verify before first development operation:
> ```bash
> az account show --query "name" --output tsv 2>/dev/null || echo "INSTALL: Run 'az login' to authenticate"
> python --version 2>/dev/null || echo "INSTALL: Install Python for PySpark development" 
> git --version 2>/dev/null || echo "INSTALL: Install Git for version control"
> ```

## Must

1. **Always use existing Azure CLI authentication** - check `az account show` first, never run `az login` unless authentication fails
2. **Use official Microsoft Fabric REST API endpoints** - `https://api.fabric.microsoft.com/v1/`
3. **Follow Spark application best practices** - proper error handling, resource optimization, Delta Lake integration
4. **Implement proper authentication patterns** - Azure CLI token refresh, service principal support
5. **Use infrastructure-as-code approaches** - ARM templates, Terraform, or shell scripts for automation
6. **Follow CI/CD best practices** - automated testing, deployment pipelines, version control
7. **Always validate workspace/lakehouse/pipeline IDs** before operations
8. **Include comprehensive error handling and logging** in all code samples

## Prefer

1. **PySpark over Scala** unless specifically requested - more accessible for data engineers
2. **Delta Lake format** for data storage - ACID transactions, schema evolution, time travel
3. **Structured deployment scripts** over manual operations
4. **Git-based workflow** for code management and version control
5. **Parameterized notebooks and jobs** for reusability across environments
6. **Resource optimization patterns** - appropriate partitioning, caching strategies
7. **Comprehensive testing** - unit tests for business logic, integration tests for pipelines

## Avoid

1. **Don't hardcode connection strings or secrets** - always use secure configuration patterns
2. **Avoid resource-intensive operations without optimization** - implement partitioning and filtering
3. **Don't ignore data quality patterns** - include validation and error handling
4. **Avoid monolithic notebooks** - break down complex workflows into modular components
5. **Don't skip testing** - include sample data and validation logic
6. **Avoid deprecated APIs** - always use the latest stable Fabric API versions

---

## 1. Workspace & Resource Management

**Follow core CLI patterns from COMMON-CLI.md and SPARK-AUTHORING-CORE.md**

### Workspace Operations

**Bash/Linux/macOS:**
```bash
# List all workspaces  
az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces"

# Get workspace by ID
workspaceId="4bbf89a8-66bb-443f-91af-df31e6a7560b"
az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$workspaceId"

# Find workspace by name
workspaceName="DataEngineering-Dev"
az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces" \
  --query "value[?displayName=='$workspaceName'] | [0].id" \
  --output tsv

# Create new workspace
az rest --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces" \
  --body '{"displayName": "New-DataEng-Workspace", "description": "Created via CLI"}'
```

**PowerShell/Windows:**
```powershell
# List all workspaces  
az rest --method get `
  --resource "https://api.fabric.microsoft.com" `
  --url "https://api.fabric.microsoft.com/v1/workspaces"

# Get workspace by ID
$workspaceId="4bbf89a8-66bb-443f-91af-df31e6a7560b"
az rest --method get `
  --resource "https://api.fabric.microsoft.com" `
  --url "https://api.fabric.microsoft.com/v1/workspaces/$workspaceId"

# Find workspace by name  
$workspaceName="DataEngineering-Dev"
az rest --method get `
  --resource "https://api.fabric.microsoft.com" `
  --url "https://api.fabric.microsoft.com/v1/workspaces" `
  --query "value[?displayName=='$workspaceName'] | [0].id" `
  --output tsv

# Create new workspace
az rest --method post `
  --resource "https://api.fabric.microsoft.com" `
  --url "https://api.fabric.microsoft.com/v1/workspaces" `
  --body '{"displayName": "New-DataEng-Workspace", "description": "Created via CLI"}'
```

### Lakehouse Management

```bash
# List all items in workspace
workspaceId="4bbf89a8-66bb-443f-91af-df31e6a7560b"
az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$workspaceId/items"

# List only lakehouses with properties
az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$workspaceId/lakehouses"

# Create new lakehouse
az rest --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$workspaceId/items" \
  --body '{"displayName": "AnalyticsLakehouse", "type": "Lakehouse", "description": "Analytics data lakehouse"}'
```

### Notebook Deployment

```bash
# Deploy notebook from local file (helper function from COMMON-CLI.md)
WS_ID="4bbf89a8-66bb-443f-91af-df31e6a7560b"
NOTEBOOK_PATH="./notebooks/data_processing.ipynb"
ENCODED_CONTENT=$(base64 -w 0 < "$NOTEBOOK_PATH")

az rest --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$workspaceId/items" \
  --body "{
    \"displayName\": \"DataProcessingNotebook\",
    \"type\": \"Notebook\",
    \"definition\": {
      \"format\": \"ipynb\",
      \"parts\": [{
        \"path\": \"notebook-content.ipynb\",
        \"payload\": \"$ENCODED_CONTENT\",
        \"payloadType\": \"InlineBase64\"
      }]
    }
  }"
```

---

## 2. Livy Session Management

### Session Operations

```bash
# Environment detection for Livy endpoints
workspaceId="4bbf89a8-66bb-443f-91af-df31e6a7560b"
lakehouseId="d8faa650-1343-496b-b9cc-d4168a676f90"

if [[ $(az account show --query "user.name" -o tsv) =~ @microsoft\.com$ ]]; then
  fabricEndpoint="https://msitapi.fabric.microsoft.com"
  resourceScope="https://msitapi.fabric.microsoft.com"
else
  fabricEndpoint="https://api.fabric.microsoft.com"
  resourceScope="https://api.fabric.microsoft.com"
fi

# List all Livy sessions in lakehouse
az rest --method get \
  --resource "$resourceScope" \
  --url "$fabricEndpoint/v1/workspaces/$workspaceId/lakehouses/$lakehouseId/livyapi/versions/2023-12-01/sessions"

# Create new development session
az rest --method post \
  --resource "$resourceScope" \
  --url "$fabricEndpoint/v1/workspaces/$workspaceId/lakehouses/$lakehouseId/livyapi/versions/2023-12-01/sessions" \
  --body '{"name": "dev-session", "driverMemory": "4g", "executorMemory": "4g", "numExecutors": 2}'

# Delete session when done
sessionId="session123"
az rest --method delete \
  --resource "$resourceScope" \
  --url "$fabricEndpoint/v1/workspaces/$workspaceId/lakehouses/$lakehouseId/livyapi/versions/2023-12-01/sessions/$sessionId"
```

---

## 3. Development Workflow Examples

### Complete Development Setup

```bash
# 1. Create development workspace
workspaceId=$(az rest --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces" \
  --body '{"displayName": "DataEng-Development", "description": "Development workspace"}' \
  --query "id" --output tsv)
echo "Created workspace: $workspaceId"

# 2. Create lakehouse for development
lakehouseId=$(az rest --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$workspaceId/items" \
  --body '{"displayName": "DevLakehouse", "type": "Lakehouse", "description": "Development lakehouse"}' \
  --query "id" --output tsv)
echo "Created lakehouse: $lakehouseId"

# 3. Deploy development notebooks
# Data ingestion notebook
INGESTION_CONTENT=$(base64 -w 0 < "./src/data_ingestion.ipynb")
az rest --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/items" \
  --body "{\"displayName\": \"DataIngestion\", \"type\": \"Notebook\", \"definition\": {\"format\": \"ipynb\", \"parts\": [{\"path\": \"notebook-content.ipynb\", \"payload\": \"$INGESTION_CONTENT\", \"payloadType\": \"InlineBase64\"}]}}"

# Data transformation notebook
TRANSFORM_CONTENT=$(base64 -w 0 < "./src/data_transformation.ipynb")
az rest --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$workspaceId/items" \
  --body "{\"displayName\": \"DataTransformation\", \"type\": \"Notebook\", \"definition\": {\"format\": \"ipynb\", \"parts\": [{\"path\": \"notebook-content.ipynb\", \"payload\": \"$TRANSFORM_CONTENT\", \"payloadType\": \"InlineBase64\"}]}}"

# 4. Create Livy session for testing
sessionId=$(az rest --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "$fabricEndpoint/v1/workspaces/$workspaceId/lakehouses/$lakehouseId/livyapi/versions/2023-12-01/sessions" \
  --body '{"name": "dev-test-session", "driverMemory": "4g", "executorMemory": "4g", "numExecutors": 2}' \
  --query "id" --output tsv)
echo "Created session: $sessionId"
```

---

## 4. Advanced PySpark Development

#### Data Ingestion Pattern

```python
# Data Ingestion Template
from pyspark.sql import SparkSession
from pyspark.sql.functions import *
from pyspark.sql.types import *
from delta.tables import DeltaTable
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DataIngestionPipeline:
    def __init__(self, spark_session):
        self.spark = spark_session
        self.source_path = "abfss://container@storage.dfs.core.windows.net/raw/"
        self.target_path = "abfss://lakehouse@onelake.dfs.fabric.microsoft.com/Tables/"
        
    def read_source_data(self, file_pattern, schema=None):
        """Read data from source with error handling."""
        try:
            if schema:
                df = self.spark.read.schema(schema).option("header", "true").csv(f"{self.source_path}{file_pattern}")
            else:
                df = self.spark.read.option("header", "true").option("inferSchema", "true").csv(f"{self.source_path}{file_pattern}")
            
            logger.info(f"Successfully read {df.count()} records from {file_pattern}")
            return df
        except Exception as e:
            logger.error(f"Failed to read data from {file_pattern}: {str(e)}")
            raise
    
    def clean_and_validate_data(self, df, required_columns):
        """Apply data quality checks and cleaning."""
        # Check for required columns
        missing_columns = set(required_columns) - set(df.columns)
        if missing_columns:
            raise ValueError(f"Missing required columns: {missing_columns}")
        
        # Add data quality metrics
        total_count = df.count()
        df_cleaned = df.filter(col(required_columns[0]).isNotNull())
        clean_count = df_cleaned.count()
        
        logger.info(f"Data cleaning: {clean_count}/{total_count} records retained")
        
        # Add metadata columns
        df_with_metadata = df_cleaned.withColumn("ingestion_timestamp", current_timestamp()) \
                                   .withColumn("data_source", lit("external_system"))
        
        return df_with_metadata
    
    def write_to_delta(self, df, table_name, mode="merge", merge_key=None):
        """Write data to Delta table with ACID guarantees."""
        target_table_path = f"{self.target_path}{table_name}"
        
        try:
            if mode == "merge" and merge_key:
                # Perform merge operation
                if DeltaTable.isDeltaTable(self.spark, target_table_path):
                    delta_table = DeltaTable.forPath(self.spark, target_table_path)
                    
                    delta_table.alias("target").merge(
                        df.alias("source"),
                        f"target.{merge_key} = source.{merge_key}"
                    ).whenMatchedUpdateAll() \
                     .whenNotMatchedInsertAll() \
                     .execute()
                    
                    logger.info(f"Merged data into {table_name}")
                else:
                    # First time write
                    df.write.format("delta").mode("overwrite").save(target_table_path)
                    logger.info(f"Created new Delta table {table_name}")
            else:
                # Simple write
                df.write.format("delta").mode(mode).save(target_table_path)
                logger.info(f"Written data to {table_name} in {mode} mode")
                
        except Exception as e:
            logger.error(f"Failed to write data to {table_name}: {str(e)}")
            raise

# Usage example
pipeline = DataIngestionPipeline(spark)

# Define schema for better performance
sales_schema = StructType([
    StructField("order_id", StringType(), False),
    StructField("customer_id", StringType(), False),
    StructField("product_id", StringType(), False),
    StructField("quantity", IntegerType(), True),
    StructField("amount", DoubleType(), True),
    StructField("order_date", DateType(), True)
])

# Process sales data
sales_df = pipeline.read_source_data("sales_*.csv", sales_schema)
cleaned_sales = pipeline.clean_and_validate_data(sales_df, ["order_id", "customer_id"])
pipeline.write_to_delta(cleaned_sales, "sales", mode="merge", merge_key="order_id")
```

#### Data Transformation Pattern

```python
# Data Transformation Pipeline
from pyspark.sql import Window
from pyspark.sql.functions import *

class DataTransformationPipeline:
    def __init__(self, spark_session):
        self.spark = spark_session
        
    def create_customer_analytics(self):
        """Create customer analytics from raw transaction data."""
        
        # Read transaction data
        transactions = self.spark.table("sales")
        customers = self.spark.table("customers")
        products = self.spark.table("products")
        
        # Customer segmentation logic
        customer_window = Window.partitionBy("customer_id")
        
        customer_metrics = transactions.join(customers, "customer_id") \
            .join(products, "product_id") \
            .withColumn("total_spent", sum("amount").over(customer_window)) \
            .withColumn("transaction_count", count("*").over(customer_window)) \
            .withColumn("avg_order_value", avg("amount").over(customer_window)) \
            .withColumn("first_purchase_date", min("order_date").over(customer_window)) \
            .withColumn("last_purchase_date", max("order_date").over(customer_window)) \
            .withColumn("days_since_last_purchase", 
                       datediff(current_date(), col("last_purchase_date"))) \
            .select(
                "customer_id", "customer_name", "total_spent", 
                "transaction_count", "avg_order_value", 
                "first_purchase_date", "last_purchase_date", "days_since_last_purchase"
            ).distinct()
        
        # Customer segmentation
        customer_segments = customer_metrics.withColumn(
            "customer_segment",
            when(col("total_spent") > 10000, "Premium")
            .when(col("total_spent") > 5000, "Gold")
            .when(col("total_spent") > 1000, "Silver")
            .otherwise("Bronze")
        ).withColumn(
            "customer_status",
            when(col("days_since_last_purchase") <= 30, "Active")
            .when(col("days_since_last_purchase") <= 90, "At Risk")
            .otherwise("Inactive")
        )
        
        return customer_segments
    
    def create_product_analytics(self):
        """Create product performance analytics."""
        
        transactions = self.spark.table("sales")
        products = self.spark.table("products")
        
        product_metrics = transactions.join(products, "product_id") \
            .groupBy("product_id", "product_name", "category") \
            .agg(
                sum("quantity").alias("total_quantity_sold"),
                sum("amount").alias("total_revenue"),
                count("*").alias("total_orders"),
                avg("amount").alias("avg_order_value"),
                countDistinct("customer_id").alias("unique_customers")
            ) \
            .withColumn("revenue_per_customer", col("total_revenue") / col("unique_customers"))
        
        # Product ranking within category
        category_window = Window.partitionBy("category").orderBy(desc("total_revenue"))
        
        product_ranking = product_metrics.withColumn(
            "category_rank", 
            row_number().over(category_window)
        ).withColumn(
            "category_revenue_percentile",
            percent_rank().over(category_window)
        )
        
        return product_ranking

# Execute transformations
transformer = DataTransformationPipeline(spark)

# Create analytics tables
customer_analytics = transformer.create_customer_analytics()
customer_analytics.write.format("delta").mode("overwrite").saveAsTable("customer_analytics")

product_analytics = transformer.create_product_analytics()
product_analytics.write.format("delta").mode("overwrite").saveAsTable("product_analytics")

# Data quality validation
print("Customer Analytics Summary:")
customer_analytics.groupBy("customer_segment", "customer_status").count().show()

print("Product Analytics Summary:")
product_analytics.groupBy("category").agg(
    sum("total_revenue").alias("category_revenue"),
    avg("avg_order_value").alias("avg_aov")
).show()
```

---

## Pipeline Automation & Orchestration

### Data Factory Integration

```powershell
# Create Data Factory pipeline for Spark job orchestration
$pipelinePayload = @{
    displayName = "DataProcessingPipeline"
    type = "DataPipeline"
    definition = @{
        activities = @(
            @{
                name = "IngestRawData"
                type = "SparkJob"
                properties = @{
                    sparkJobDefinition = @{
                        referenceName = "DataIngestionNotebook"
                        type = "NotebookReference"
                    }
                    parameters = @{
                        source_date = "@pipeline().parameters.ProcessDate"
                        target_table = "@pipeline().parameters.TargetTable"
                    }
                }
            },
            @{
                name = "TransformData"
                type = "SparkJob"
                dependsOn = @(
                    @{
                        activity = "IngestRawData"
                        dependencyConditions = @("Succeeded")
                    }
                )
                properties = @{
                    sparkJobDefinition = @{
                        referenceName = "DataTransformationNotebook"
                        type = "NotebookReference"
                    }
                }
            }
        )
        parameters = @{
            ProcessDate = @{
                type = "String"
                defaultValue = "@utcnow('yyyy-MM-dd')"
            }
            TargetTable = @{
                type = "String"
                defaultValue = "processed_data"
            }
        }
    }
} | ConvertTo-Json -Depth 15

$pipeline = az rest --uri "https://api.fabric.microsoft.com/v1/workspaces/$workspaceId/items" --method POST --body "$pipelinePayload" | ConvertFrom-Json
```

### Scheduled Pipeline Execution

```powershell
# Create pipeline trigger for automated execution
$triggerPayload = @{
    name = "DailyDataProcessing"
    properties = @{
        type = "ScheduleTrigger"
        typeProperties = @{
            recurrence = @{
                frequency = "Day"
                interval = 1
                startTime = "2024-01-01T02:00:00Z"
                timeZone = "UTC"
            }
        }
        pipelines = @(
            @{
                pipelineReference = @{
                    referenceName = $pipeline.id
                    type = "PipelineReference"
                }
                parameters = @{
                    ProcessDate = "@formatDateTime(utcnow(), 'yyyy-MM-dd')"
                }
            }
        )
    }
} | ConvertTo-Json -Depth 10

# Note: Trigger management may require additional API endpoints
```

---

## Infrastructure as Code

### ARM Template for Fabric Workspace

```json
{
    "$schema": "https://schema.management.azure.com/schemas/2019-04-01/deploymentTemplate.json#",
    "contentVersion": "1.0.0.0",
    "parameters": {
        "workspaceName": {
            "type": "string",
            "metadata": {
                "description": "Name of the Fabric workspace"
            }
        },
        "location": {
            "type": "string",
            "defaultValue": "[resourceGroup().location]",
            "metadata": {
                "description": "Location for the workspace"
            }
        }
    },
    "resources": [
        {
            "type": "Microsoft.Fabric/workspaces",
            "apiVersion": "2023-11-01",
            "name": "[parameters('workspaceName')]",
            "location": "[parameters('location')]",
            "properties": {
                "displayName": "[parameters('workspaceName')]",
                "description": "Data engineering workspace created via ARM template"
            }
        }
    ],
    "outputs": {
        "workspaceId": {
            "type": "string",
            "value": "[resourceId('Microsoft.Fabric/workspaces', parameters('workspaceName'))]"
        }
    }
}
```

### PowerShell Deployment Script

```powershell
# Fabric Workspace Deployment Script
param(
    [Parameter(Mandatory=$true)]
    [string]$WorkspaceName,
    
    [Parameter(Mandatory=$true)]
    [string]$ResourceGroupName,
    
    [string]$Location = "East US 2",
    
    [string]$SubscriptionId
)

# Set subscription if provided
if ($SubscriptionId) {
    az account set --subscription $SubscriptionId
}

# Verify authentication
$account = az account show | ConvertFrom-Json
Write-Host "Deploying to subscription: $($account.name)" -ForegroundColor Green

# Deploy ARM template
$deploymentName = "fabric-workspace-$(Get-Date -Format 'yyyyMMdd-HHmmss')"

Write-Host "Starting deployment: $deploymentName" -ForegroundColor Cyan

$deploymentResult = az deployment group create `
    --resource-group $ResourceGroupName `
    --template-file "./templates/fabric-workspace.json" `
    --parameters workspaceName=$WorkspaceName location=$Location `
    --name $deploymentName | ConvertFrom-Json

if ($deploymentResult.properties.provisioningState -eq "Succeeded") {
    Write-Host "✅ Workspace deployment completed successfully" -ForegroundColor Green
    Write-Host "Workspace ID: $($deploymentResult.properties.outputs.workspaceId.value)" -ForegroundColor Yellow
} else {
    Write-Error "❌ Deployment failed: $($deploymentResult.properties.error.message)"
}

# Create lakehouse in the new workspace
$workspaceId = $deploymentResult.properties.outputs.workspaceId.value

$lakehousePayload = @{
    displayName = "MainLakehouse"
    description = "Primary lakehouse for data engineering"
    type = "Lakehouse"
} | ConvertTo-Json

Write-Host "Creating lakehouse..." -ForegroundColor Cyan
$lakehouse = az rest --uri "https://api.fabric.microsoft.com/v1/workspaces/$workspaceId/items" --method POST --body "$lakehousePayload" | ConvertFrom-Json

Write-Host "✅ Lakehouse created: $($lakehouse.displayName) ($($lakehouse.id))" -ForegroundColor Green
```

---

## CI/CD Pipeline Integration

### GitHub Actions Workflow

```yaml
name: Deploy Fabric Data Engineering Pipeline

on:
  push:
    branches: [ main ]
  pull_request:
    branches: [ main ]

env:
  AZURE_CLIENT_ID: ${{ secrets.AZURE_CLIENT_ID }}
  AZURE_CLIENT_SECRET: ${{ secrets.AZURE_CLIENT_SECRET }}
  AZURE_TENANT_ID: ${{ secrets.AZURE_TENANT_ID }}
  FABRIC_WORKSPACE_ID: ${{ secrets.FABRIC_WORKSPACE_ID }}

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v4
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.9'
    
    - name: Install dependencies
      run: |
        pip install pytest pyspark[sql] delta-spark
    
    - name: Run unit tests
      run: |
        python -m pytest tests/ -v
  
  deploy:
    needs: test
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    
    steps:
    - uses: actions/checkout@v4
    
    - name: Azure CLI Login
      uses: azure/login@v1
      with:
        creds: ${{ secrets.AZURE_CREDENTIALS }}
    
    - name: Deploy Notebooks
      run: |
        # Azure login already completed in previous step
        # az rest automatically handles token management
        
        # Deploy notebooks using az rest directly (no PowerShell dependency)
        ./deployment/deploy-notebooks.sh -WorkspaceId $FABRIC_WORKSPACE_ID
    
    - name: Run Integration Tests
      run: |
        pwsh ./tests/integration-tests.ps1 -WorkspaceId $FABRIC_WORKSPACE_ID
```

### Deployment Script for Notebooks

```powershell
# deploy-notebooks.ps1
param(
    [Parameter(Mandatory=$true)]
    [string]$WorkspaceId
)

# Get all notebook files
$notebookFiles = Get-ChildItem -Path "./notebooks" -Filter "*.ipynb" -Recurse

foreach ($notebookFile in $notebookFiles) {
    Write-Host "Deploying notebook: $($notebookFile.Name)" -ForegroundColor Cyan
    
    # Read notebook content
    $notebookContent = Get-Content $notebookFile.FullName -Raw | ConvertFrom-Json
    
    # Create deployment payload
    $deployPayload = @{
        displayName = $notebookFile.BaseName
        type = "Notebook"
        definition = @{
            format = "ipynb"
            parts = @(
                @{
                    path = "notebook-content.json"
                    payload = $notebookContent | ConvertTo-Json -Depth 20 -Compress
                }
            )
        }
    } | ConvertTo-Json -Depth 25
    
    try {
        # Check if notebook already exists
        $existingItems = az rest --uri "https://api.fabric.microsoft.com/v1/workspaces/$WorkspaceId/items?type=Notebook" | ConvertFrom-Json
        $existingNotebook = $existingItems.value | Where-Object { $_.displayName -eq $notebookFile.BaseName }
        
        if ($existingNotebook) {
            # Update existing notebook
            $updateResponse = az rest --uri "https://api.fabric.microsoft.com/v1/workspaces/$WorkspaceId/items/$($existingNotebook.id)" --method PATCH --body "$deployPayload" | ConvertFrom-Json
            Write-Host "✅ Updated notebook: $($notebookFile.BaseName)" -ForegroundColor Green
        } else {
            # Create new notebook
            $createResponse = az rest --uri "https://api.fabric.microsoft.com/v1/workspaces/$WorkspaceId/items" --method POST --body "$deployPayload" | ConvertFrom-Json
            Write-Host "✅ Created notebook: $($notebookFile.BaseName)" -ForegroundColor Green
        }
    }
    catch {
        Write-Error "❌ Failed to deploy notebook $($notebookFile.BaseName): $($_.Exception.Message)"
    }
}
```

---

## Testing & Quality Assurance

### Unit Testing Framework

```python
# test_data_pipelines.py
import pytest
from pyspark.sql import SparkSession
from pyspark.sql.types import StructType, StructField, StringType, IntegerType, DoubleType
import sys
import os

# Add src directory to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from pipelines.data_ingestion import DataIngestionPipeline
from pipelines.data_transformation import DataTransformationPipeline

@pytest.fixture(scope="session")
def spark():
    """Create Spark session for testing."""
    return SparkSession.builder \
        .appName("DataPipelineTests") \
        .config("spark.sql.warehouse.dir", "/tmp/spark-warehouse") \
        .getOrCreate()

@pytest.fixture
def sample_sales_data(spark):
    """Create sample sales data for testing."""
    schema = StructType([
        StructField("order_id", StringType(), False),
        StructField("customer_id", StringType(), False),
        StructField("product_id", StringType(), False),
        StructField("quantity", IntegerType(), True),
        StructField("amount", DoubleType(), True)
    ])
    
    data = [
        ("ORD001", "CUST001", "PROD001", 2, 100.0),
        ("ORD002", "CUST002", "PROD002", 1, 50.0),
        ("ORD003", "CUST001", "PROD003", 3, 150.0),
        ("ORD004", "CUST003", "PROD001", 1, 50.0),
        ("ORD005", None, "PROD002", 2, 100.0)  # Invalid record with null customer_id
    ]
    
    return spark.createDataFrame(data, schema)

class TestDataIngestionPipeline:
    
    def test_data_cleaning_removes_nulls(self, spark, sample_sales_data):
        """Test that data cleaning removes records with null required fields."""
        pipeline = DataIngestionPipeline(spark)
        
        cleaned_df = pipeline.clean_and_validate_data(
            sample_sales_data, 
            required_columns=["order_id", "customer_id"]
        )
        
        # Should remove 1 record with null customer_id
        assert cleaned_df.count() == 4
        assert cleaned_df.filter(col("customer_id").isNull()).count() == 0
    
    def test_metadata_columns_added(self, spark, sample_sales_data):
        """Test that metadata columns are added during cleaning."""
        pipeline = DataIngestionPipeline(spark)
        
        cleaned_df = pipeline.clean_and_validate_data(
            sample_sales_data, 
            required_columns=["order_id", "customer_id"]
        )
        
        # Check metadata columns exist
        assert "ingestion_timestamp" in cleaned_df.columns
        assert "data_source" in cleaned_df.columns
        
        # Check data_source value
        data_source_values = cleaned_df.select("data_source").distinct().collect()
        assert len(data_source_values) == 1
        assert data_source_values[0]["data_source"] == "external_system"

class TestDataTransformationPipeline:
    
    def test_customer_segmentation_logic(self, spark):
        """Test customer segmentation business logic."""
        # Create test customer metrics
        test_data = [
            ("CUST001", "Alice", 15000.0),
            ("CUST002", "Bob", 7500.0),
            ("CUST003", "Charlie", 3000.0),
            ("CUST004", "Diana", 500.0)
        ]
        
        schema = StructType([
            StructField("customer_id", StringType()),
            StructField("customer_name", StringType()),
            StructField("total_spent", DoubleType())
        ])
        
        df = spark.createDataFrame(test_data, schema)
        
        # Apply segmentation logic
        segmented_df = df.withColumn(
            "customer_segment",
            when(col("total_spent") > 10000, "Premium")
            .when(col("total_spent") > 5000, "Gold")
            .when(col("total_spent") > 1000, "Silver")
            .otherwise("Bronze")
        )
        
        # Verify segments
        segments = segmented_df.select("customer_id", "customer_segment").collect()
        segment_dict = {row["customer_id"]: row["customer_segment"] for row in segments}
        
        assert segment_dict["CUST001"] == "Premium"
        assert segment_dict["CUST002"] == "Gold"
        assert segment_dict["CUST003"] == "Silver"
        assert segment_dict["CUST004"] == "Bronze"

def test_data_quality_metrics(spark, sample_sales_data):
    """Test data quality metric calculations."""
    # Calculate quality metrics
    total_records = sample_sales_data.count()
    null_customer_records = sample_sales_data.filter(col("customer_id").isNull()).count()
    
    quality_score = (total_records - null_customer_records) / total_records
    
    assert total_records == 5
    assert null_customer_records == 1
    assert quality_score == 0.8  # 80% quality score

if __name__ == "__main__":
    pytest.main([__file__])
```

### Integration Testing

```powershell
# integration-tests.ps1
param(
    [Parameter(Mandatory=$true)]
    [string]$WorkspaceId
)

Write-Host "🧪 Running integration tests for workspace: $WorkspaceId" -ForegroundColor Cyan

# Environment detection for MSIT vs production
$userEmail = (az account show --query "user.name" -o tsv)
if ($userEmail -like "*@microsoft.com") {
    $fabricEndpoint = "https://msitapi.fabric.microsoft.com"
    $resourceScope = "https://msitapi.fabric.microsoft.com"
} else {
    $fabricEndpoint = "https://api.fabric.microsoft.com"
    $resourceScope = "https://api.fabric.microsoft.com"
}

# Test 1: Verify workspace accessibility
try {
    $workspace = az rest --uri "https://api.fabric.microsoft.com/v1/workspaces/$WorkspaceId" | ConvertFrom-Json
    Write-Host "✅ Workspace accessible: $($workspace.displayName)" -ForegroundColor Green
}
catch {
    Write-Error "❌ Cannot access workspace: $($_.Exception.Message)"
    exit 1
}

# Test 2: Verify lakehouse exists
try {
    $items = az rest --uri "https://api.fabric.microsoft.com/v1/workspaces/$WorkspaceId/items?type=Lakehouse" | ConvertFrom-Json
    if ($items.value.Count -eq 0) {
        Write-Error "❌ No lakehouses found in workspace"
        exit 1
    }
    
    $lakehouse = $items.value[0]
    Write-Host "✅ Lakehouse found: $($lakehouse.displayName)" -ForegroundColor Green
}
catch {
    Write-Error "❌ Cannot list lakehouses: $($_.Exception.Message)"
    exit 1
}

# Test 3: Verify notebooks deployed
try {
    $notebooks = az rest --uri "https://api.fabric.microsoft.com/v1/workspaces/$WorkspaceId/items?type=Notebook" | ConvertFrom-Json
    if ($notebooks.value.Count -eq 0) {
        Write-Warning "⚠️  No notebooks found in workspace"
    } else {
        Write-Host "✅ Found $($notebooks.value.Count) notebooks deployed" -ForegroundColor Green
        $notebooks.value | ForEach-Object { Write-Host "   • $($_.displayName)" -ForegroundColor Yellow }
    }
}
catch {
    Write-Error "❌ Cannot list notebooks: $($_.Exception.Message)"
    exit 1
}

# Test 4: Test Livy session creation
try {
    $sessionPayload = @{
        name = "integration-test-session"
        conf = @{}
    } | ConvertTo-Json
    
    $session = az rest --uri "$fabricEndpoint/v1/workspaces/$WorkspaceId/lakehouses/$($lakehouse.id)/livyapi/versions/2023-12-01/sessions" --resource "$resourceScope" --method POST --body "$sessionPayload" | ConvertFrom-Json
    
    Write-Host "✅ Livy session created: $($session.id)" -ForegroundColor Green
    
    # Clean up session
    Start-Sleep -Seconds 5
    az rest --uri "$fabricEndpoint/v1/workspaces/$WorkspaceId/lakehouses/$($lakehouse.id)/livyapi/versions/2023-12-01/sessions/$($session.id)" --resource "$resourceScope" --method DELETE
    Write-Host "✅ Test session cleaned up" -ForegroundColor Green
}
catch {
    Write-Warning "⚠️  Livy session test failed: $($_.Exception.Message)"
}

Write-Host "🎉 Integration tests completed!" -ForegroundColor Green
```

---

## Best Practices & Performance Optimization

### Spark Configuration Tuning

```python
# Optimized Spark configuration for Fabric
spark_config = {
    # Memory management
    "spark.executor.memory": "4g",
    "spark.executor.memoryFraction": "0.8",
    "spark.sql.adaptive.enabled": "true",
    "spark.sql.adaptive.coalescePartitions.enabled": "true",
    
    # Delta Lake optimizations
    "spark.databricks.delta.retentionDurationCheck.enabled": "false",
    "spark.databricks.delta.schema.autoMerge.enabled": "true",
    
    # Performance tuning
    "spark.sql.adaptive.skewJoin.enabled": "true",
    "spark.sql.adaptive.localShuffleReader.enabled": "true",
    "spark.serializer": "org.apache.spark.serializer.KryoSerializer",
    
    # Fabric-specific optimizations
    "spark.sql.parquet.enableVectorizedReader": "true",
    "spark.sql.parquet.columnarReaderBatchSize": "4096"
}

# Apply configuration to SparkSession
spark = SparkSession.builder \
    .appName("OptimizedDataProcessing") \
    .config(map=spark_config) \
    .getOrCreate()
```

### Data Partitioning Strategy

```python
# Optimal partitioning for time-series data
def optimize_table_partitioning(df, table_name, partition_columns):
    """
    Optimize table partitioning for better query performance.
    """
    
    # Calculate optimal partition count based on data size
    data_size_mb = df.rdd.map(lambda row: len(str(row))).sum() / (1024 * 1024)
    optimal_partitions = max(int(data_size_mb / 128), 1)  # 128MB per partition
    
    print(f"Data size: {data_size_mb:.2f} MB, Optimal partitions: {optimal_partitions}")
    
    # Repartition data
    optimized_df = df.repartition(optimal_partitions, *partition_columns)
    
    # Write with Delta Lake optimization
    optimized_df.write \
        .format("delta") \
        .mode("overwrite") \
        .option("overwriteSchema", "true") \
        .partitionBy(*partition_columns) \
        .saveAsTable(table_name)
    
    # Optimize table after write
    spark.sql(f"OPTIMIZE {table_name}")
    spark.sql(f"VACUUM {table_name} RETAIN 7 HOURS")
    
    return optimized_df

# Usage example
sales_df = spark.table("raw_sales")
optimized_sales = optimize_table_partitioning(
    sales_df, 
    "optimized_sales", 
    ["year", "month"]
)
```

---

## Examples

### Example 1: Complete ETL Pipeline

```python
"""
Complete ETL pipeline example - from raw data ingestion to analytics-ready tables.
"""

from pyspark.sql import SparkSession
from pyspark.sql.functions import *
from pyspark.sql.types import *
from delta.tables import DeltaTable

# Initialize optimized Spark session
spark = SparkSession.builder \
    .appName("CompleteETLPipeline") \
    .config("spark.sql.adaptive.enabled", "true") \
    .config("spark.sql.adaptive.coalescePartitions.enabled", "true") \
    .getOrCreate()

def run_complete_etl_pipeline():
    """Execute complete ETL pipeline."""
    
    # Stage 1: Data Ingestion
    print("Stage 1: Data Ingestion")
    
    # Define schemas for better performance
    sales_schema = StructType([
        StructField("transaction_id", StringType(), False),
        StructField("customer_id", StringType(), False),
        StructField("product_id", StringType(), False),
        StructField("quantity", IntegerType(), True),
        StructField("unit_price", DoubleType(), True),
        StructField("transaction_date", StringType(), True),
        StructField("store_id", StringType(), True)
    ])
    
    # Read raw data
    raw_sales = spark.read \
        .schema(sales_schema) \
        .option("header", "true") \
        .csv("abfss://container@storage.dfs.core.windows.net/raw/sales/")
    
    # Data quality checks and cleaning
    cleaned_sales = raw_sales \
        .filter(col("transaction_id").isNotNull()) \
        .filter(col("customer_id").isNotNull()) \
        .filter(col("quantity") > 0) \
        .filter(col("unit_price") > 0) \
        .withColumn("transaction_date", to_date(col("transaction_date"), "yyyy-MM-dd")) \
        .withColumn("total_amount", col("quantity") * col("unit_price")) \
        .withColumn("ingestion_timestamp", current_timestamp())
    
    print(f"Raw records: {raw_sales.count()}, Clean records: {cleaned_sales.count()}")
    
    # Stage 2: Data Transformation
    print("Stage 2: Data Transformation")
    
    # Customer dimension
    customer_dim = cleaned_sales \
        .select("customer_id") \
        .distinct() \
        .withColumn("customer_key", monotonically_increasing_id()) \
        .withColumn("created_date", current_date())
    
    # Product dimension  
    product_dim = cleaned_sales \
        .select("product_id") \
        .distinct() \
        .withColumn("product_key", monotonically_increasing_id()) \
        .withColumn("created_date", current_date())
    
    # Store dimension
    store_dim = cleaned_sales \
        .select("store_id") \
        .distinct() \
        .withColumn("store_key", monotonically_increasing_id()) \
        .withColumn("created_date", current_date())
    
    # Fact table with surrogate keys
    sales_fact = cleaned_sales \
        .join(customer_dim, "customer_id") \
        .join(product_dim, "product_id") \
        .join(store_dim, "store_id") \
        .select(
            col("transaction_id").alias("transaction_key"),
            "customer_key", "product_key", "store_key",
            "quantity", "unit_price", "total_amount",
            "transaction_date", "ingestion_timestamp"
        )
    
    # Stage 3: Data Loading
    print("Stage 3: Data Loading")
    
    # Write dimensions (SCD Type 1)
    customer_dim.write.format("delta").mode("overwrite").saveAsTable("dim_customer")
    product_dim.write.format("delta").mode("overwrite").saveAsTable("dim_product")
    store_dim.write.format("delta").mode("overwrite").saveAsTable("dim_store")
    
    # Write fact table (partitioned by date)
    sales_fact.write \
        .format("delta") \
        .mode("append") \
        .partitionBy("transaction_date") \
        .saveAsTable("fact_sales")
    
    # Stage 4: Data Marts / Analytics Tables
    print("Stage 4: Creating Analytics Tables")
    
    # Daily sales summary
    daily_sales = spark.sql("""
        SELECT 
            transaction_date,
            COUNT(DISTINCT customer_key) as unique_customers,
            COUNT(transaction_key) as total_transactions,
            SUM(total_amount) as total_revenue,
            AVG(total_amount) as avg_transaction_value
        FROM fact_sales
        GROUP BY transaction_date
        ORDER BY transaction_date
    """)
    
    # Customer analytics
    customer_analytics = spark.sql("""
        SELECT 
            dc.customer_id,
            COUNT(fs.transaction_key) as total_transactions,
            SUM(fs.total_amount) as total_spent,
            AVG(fs.total_amount) as avg_transaction_value,
            MIN(fs.transaction_date) as first_purchase_date,
            MAX(fs.transaction_date) as last_purchase_date,
            CASE 
                WHEN SUM(fs.total_amount) > 10000 THEN 'Premium'
                WHEN SUM(fs.total_amount) > 5000 THEN 'Gold'
                WHEN SUM(fs.total_amount) > 1000 THEN 'Silver'
                ELSE 'Bronze'
            END as customer_segment
        FROM fact_sales fs
        JOIN dim_customer dc ON fs.customer_key = dc.customer_key
        GROUP BY dc.customer_id
    """)
    
    # Write analytics tables
    daily_sales.write.format("delta").mode("overwrite").saveAsTable("mart_daily_sales")
    customer_analytics.write.format("delta").mode("overwrite").saveAsTable("mart_customer_analytics")
    
    # Stage 5: Data Quality Validation
    print("Stage 5: Data Quality Validation")
    
    quality_checks = {
        "fact_sales_count": spark.table("fact_sales").count(),
        "dim_customer_count": spark.table("dim_customer").count(),
        "daily_sales_latest": spark.sql("SELECT MAX(transaction_date) FROM mart_daily_sales").collect()[0][0],
        "customer_segments": spark.sql("SELECT customer_segment, COUNT(*) FROM mart_customer_analytics GROUP BY customer_segment").collect()
    }
    
    print("Quality Check Results:")
    for check, result in quality_checks.items():
        print(f"  {check}: {result}")
    
    # Optimize tables
    print("Stage 6: Table Optimization")
    spark.sql("OPTIMIZE fact_sales")
    spark.sql("OPTIMIZE mart_customer_analytics")
    
    print("✅ ETL Pipeline completed successfully!")

# Execute pipeline
if __name__ == "__main__":
    run_complete_etl_pipeline()
```

---

## Business-Friendly Deployment Scenarios

### Scenario 1: Self-Service Analytics Deployment

**Use Case**: Deploy pre-built analytics templates that business users can execute independently.

```powershell
# Create a business analytics template notebook
$analyticsTemplate = @"
{
    "cells": [
        {
            "cell_type": "markdown",
            "source": ["# Business Analytics Dashboard\n", "This notebook provides automated analytics for business users.\n", "Simply run all cells to generate your reports."]
        },
        {
            "cell_type": "code",
            "source": [
                "# Automated Revenue Analysis\n",
                "def generate_revenue_report(table_name='sales_data'):\n",
                "    from pyspark.sql import functions as F\n",
                "    \n",
                "    df = spark.table(table_name)\n",
                "    \n",
                "    # Key metrics\n",
                "    metrics = df.agg(\n",
                "        F.sum('amount').alias('total_revenue'),\n",
                "        F.count('*').alias('total_transactions'),\n",
                "        F.avg('amount').alias('avg_transaction')\n",
                "    ).collect()[0]\n",
                "    \n",
                "    print(f'💰 Total Revenue: ${metrics.total_revenue:,.2f}')\n",
                "    print(f'📊 Total Transactions: {metrics.total_transactions:,}')\n",
                "    print(f'💳 Average Transaction: ${metrics.avg_transaction:.2f}')\n",
                "    \n",
                "    # Monthly trends\n",
                "    monthly = df.groupBy(\n",
                "        F.month('date').alias('month')\n",
                "    ).agg(F.sum('amount').alias('monthly_revenue')).orderBy('month')\n",
                "    \n",
                "    display(monthly)\n",
                "\n",
                "# Run the analysis\n",
                "generate_revenue_report()"
            ]
        }
    ]
}
"@

# Deploy the template
TEMPLATE_CONTENT=$(echo '$analyticsTemplate' | base64 -w 0)
az rest --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$workspaceId/items" \
  --body "{\"displayName\": \"BusinessAnalyticsTemplate\", \"type\": \"Notebook\", \"definition\": {\"format\": \"ipynb\", \"parts\": [{\"path\": \"notebook-content.ipynb\", \"payload\": \"$TEMPLATE_CONTENT\", \"payloadType\": \"InlineBase64\"}]}}"
```

### Scenario 2: Data Quality Monitoring for Business Users

**Use Case**: Deploy automated data quality monitoring that business users can understand.

```powershell
# Create user-friendly data quality notebook
$qualityNotebook = @"
{
    "cells": [
        {
            "cell_type": "markdown",
            "source": ["# Data Quality Monitor\n", "📊 This report shows the health of your data.\n", "🟢 Green = Good | 🟡 Yellow = Needs Attention | 🔴 Red = Critical Issue"]
        },
        {
            "cell_type": "code", 
            "source": [
                "def check_data_health(table_name):\n",
                "    print(f'📋 DATA HEALTH REPORT FOR: {table_name}')\n",
                "    print('=' * 50)\n",
                "    \n",
                "    df = spark.table(table_name)\n",
                "    total_rows = df.count()\n",
                "    \n",
                "    print(f'📊 Total Records: {total_rows:,}')\n",
                "    \n",
                "    # Check each column\n",
                "    for col in df.columns:\n",
                "        null_count = df.filter(df[col].isNull()).count()\n",
                "        null_pct = (null_count / total_rows * 100) if total_rows > 0 else 0\n",
                "        \n",
                "        # Status indicator\n",
                "        if null_pct <= 5:\n",
                "            status = '🟢'\n",
                "        elif null_pct <= 20:\n",
                "            status = '🟡'\n",
                "        else:\n",
                "            status = '🔴'\n",
                "        \n",
                "        print(f'{status} {col}: {100-null_pct:.1f}% complete')\n",
                "    \n",
                "    # Overall score\n",
                "    avg_completeness = sum([(df.count() - df.filter(df[col].isNull()).count()) / df.count() * 100 for col in df.columns]) / len(df.columns)\n",
                "    print(f'\\n🎯 Overall Data Quality Score: {avg_completeness:.1f}%')\n",
                "\n",
                "# Check your main tables\n",
                "tables_to_check = ['sales_data', 'customer_data', 'product_data']\n",
                "for table in tables_to_check:\n",
                "    try:\n",
                "        check_data_health(table)\n",
                "        print('\\n')\n",
                "    except:\n",
                "        print(f'❌ Table {table} not found or inaccessible\\n')"
            ]
        }
    ]
}
"@

# Deploy quality monitoring
MONITOR_CONTENT=$(echo '$qualityNotebook' | base64 -w 0)
az rest --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$workspaceId/items" \
  --body "{\"displayName\": \"DataQualityMonitor\", \"type\": \"Notebook\", \"definition\": {\"format\": \"ipynb\", \"parts\": [{\"path\": \"notebook-content.ipynb\", \"payload\": \"$MONITOR_CONTENT\", \"payloadType\": \"InlineBase64\"}]}}"
```

### Scenario 3: Business KPI Dashboard Automation

**Use Case**: Deploy automated KPI dashboards that update daily for business stakeholders.

```powershell
# Create KPI dashboard notebook
$kpiNotebook = @"
{
    "cells": [
        {
            "cell_type": "markdown",
            "source": ["# 📊 Business KPI Dashboard\n", "Last Updated: $(Get-Date -Format 'yyyy-MM-dd HH:mm')\n", "## Key Performance Indicators"]
        },
        {
            "cell_type": "code",
            "source": [
                "from pyspark.sql import functions as F\n",
                "from datetime import datetime, timedelta\n",
                "\n",
                "# Date ranges for comparison\n",
                "today = datetime.now().date()\n",
                "last_30_days = today - timedelta(days=30)\n",
                "previous_30_days = today - timedelta(days=60)\n",
                "\n",
                "def calculate_kpis():\n",
                "    sales_df = spark.table('sales_data')\n",
                "    \n",
                "    # Current period KPIs\n",
                "    current_period = sales_df.filter(F.col('date') >= last_30_days)\n",
                "    \n",
                "    current_kpis = current_period.agg(\n",
                "        F.sum('amount').alias('revenue'),\n",
                "        F.count('*').alias('transactions'),\n",
                "        F.countDistinct('customer_id').alias('active_customers'),\n",
                "        F.avg('amount').alias('avg_transaction_value')\n",
                "    ).collect()[0]\n",
                "    \n",
                "    # Previous period for comparison\n",
                "    previous_period = sales_df.filter(\n",
                "        (F.col('date') >= previous_30_days) & \n",
                "        (F.col('date') < last_30_days)\n",
                "    )\n",
                "    \n",
                "    previous_kpis = previous_period.agg(\n",
                "        F.sum('amount').alias('revenue'),\n",
                "        F.count('*').alias('transactions'),\n",
                "        F.countDistinct('customer_id').alias('active_customers')\n",
                "    ).collect()[0]\n",
                "    \n",
                "    # Calculate growth rates\n",
                "    revenue_growth = ((current_kpis.revenue - previous_kpis.revenue) / previous_kpis.revenue * 100) if previous_kpis.revenue > 0 else 0\n",
                "    transaction_growth = ((current_kpis.transactions - previous_kpis.transactions) / previous_kpis.transactions * 100) if previous_kpis.transactions > 0 else 0\n",
                "    customer_growth = ((current_kpis.active_customers - previous_kpis.active_customers) / previous_kpis.active_customers * 100) if previous_kpis.active_customers > 0 else 0\n",
                "    \n",
                "    # Display KPIs with growth indicators\n",
                "    print('🎯 KEY PERFORMANCE INDICATORS (Last 30 Days)')\n",
                "    print('=' * 55)\n",
                "    print(f'💰 Revenue: ${current_kpis.revenue:,.2f} ({revenue_growth:+.1f}%)')\n",
                "    print(f'🛒 Transactions: {current_kpis.transactions:,} ({transaction_growth:+.1f}%)')\n",
                "    print(f'👥 Active Customers: {current_kpis.active_customers:,} ({customer_growth:+.1f}%)')\n",
                "    print(f'💳 Avg Transaction Value: ${current_kpis.avg_transaction_value:.2f}')\n",
                "    \n",
                "    # Top performing products\n",
                "    print('\\n🏆 TOP 5 PRODUCTS (Last 30 Days)')\n",
                "    print('-' * 35)\n",
                "    top_products = current_period.groupBy('product_name').agg(\n",
                "        F.sum('amount').alias('revenue')\n",
                "    ).orderBy(F.desc('revenue')).limit(5)\n",
                "    \n",
                "    display(top_products)\n",
                "\n",
                "calculate_kpis()"
            ]
        }
    ]
}
"@

# Deploy KPI dashboard
KPI_CONTENT=$(echo '$kpiNotebook' | base64 -w 0)
kpiNotebookId=$(az rest --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$workspaceId/items" \
  --body "{\"displayName\": \"BusinessKPIDashboard\", \"type\": \"Notebook\", \"definition\": {\"format\": \"ipynb\", \"parts\": [{\"path\": \"notebook-content.ipynb\", \"payload\": \"$KPI_CONTENT\", \"payloadType\": \"InlineBase64\"}]}}" \
  --query "id" --output tsv)

# Schedule the notebook to run daily (example using job submission)
az rest --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$workspaceId/items/$kpiNotebookId/jobs/instances?jobType=RunNotebook" \
  --body "{\"executionData\": {\"configuration\": {\"useWorkspacePool\": true, \"defaultLakehouse\": {\"id\": \"$lakehouseId\", \"name\": \"$lakehouseName\"}}}}"
```

### Scenario 4: Customer Segmentation for Marketing Teams

**Use Case**: Deploy automated customer segmentation analysis for marketing campaigns.

```powershell
# Create customer segmentation notebook
$segmentationNotebook = @"
{
    "cells": [
        {
            "cell_type": "markdown",
            "source": ["# 🎯 Customer Segmentation Analysis\n", "Automated customer segmentation for marketing campaigns\n", "## Customer Segments Based on Purchase Behavior"]
        },
        {
            "cell_type": "code",
            "source": [
                "def segment_customers():\n",
                "    from pyspark.sql import functions as F\n",
                "    from pyspark.sql.types import IntegerType\n",
                "    \n",
                "    # Load customer transaction data\n",
                "    df = spark.table('customer_transactions')\n",
                "    \n",
                "    # Calculate customer metrics\n",
                "    customer_metrics = df.groupBy('customer_id').agg(\n",
                "        F.sum('amount').alias('total_spent'),\n",
                "        F.count('*').alias('transaction_count'),\n",
                "        F.avg('amount').alias('avg_transaction'),\n",
                "        F.max('transaction_date').alias('last_purchase'),\n",
                "        F.min('transaction_date').alias('first_purchase')\n",
                "    )\n",
                "    \n",
                "    # Calculate days since last purchase\n",
                "    from datetime import datetime\n",
                "    current_date = datetime.now()\n",
                "    \n",
                "    customer_metrics = customer_metrics.withColumn(\n",
                "        'days_since_last_purchase',\n",
                "        F.datediff(F.lit(current_date), F.col('last_purchase'))\n",
                "    )\n",
                "    \n",
                "    # Create segments\n",
                "    segmented_customers = customer_metrics.withColumn(\n",
                "        'segment',\n",
                "        F.when(\n",
                "            (F.col('total_spent') > 5000) & (F.col('days_since_last_purchase') <= 30),\n",
                "            'VIP - High Value Active'\n",
                "        ).when(\n",
                "            (F.col('total_spent') > 2000) & (F.col('days_since_last_purchase') <= 60),\n",
                "            'Premium - Regular Buyers'\n",
                "        ).when(\n",
                "            (F.col('total_spent') > 500) & (F.col('days_since_last_purchase') <= 90),\n",
                "            'Standard - Occasional Buyers'\n",
                "        ).when(\n",
                "            F.col('days_since_last_purchase') > 180,\n",
                "            'At Risk - Need Re-engagement'\n",
                "        ).when(\n",
                "            F.col('transaction_count') == 1,\n",
                "            'New - Single Purchase'\n",
                "        ).otherwise('Developing - Potential Growth')\n",
                "    )\n",
                "    \n",
                "    # Segment summary\n",
                "    segment_summary = segmented_customers.groupBy('segment').agg(\n",
                "        F.count('*').alias('customer_count'),\n",
                "        F.avg('total_spent').alias('avg_total_spent'),\n",
                "        F.sum('total_spent').alias('segment_revenue')\n",
                "    ).orderBy(F.desc('segment_revenue'))\n",
                "    \n",
                "    print('📊 CUSTOMER SEGMENT ANALYSIS')\n",
                "    print('=' * 40)\n",
                "    display(segment_summary)\n",
                "    \n",
                "    # Marketing recommendations\n",
                "    print('\\n💡 MARKETING RECOMMENDATIONS')\n",
                "    print('-' * 35)\n",
                "    \n",
                "    recommendations = {\n",
                "        'VIP - High Value Active': '🌟 Exclusive offers, premium support, loyalty rewards',\n",
                "        'Premium - Regular Buyers': '🎁 Personalized recommendations, early access to sales',\n",
                "        'Standard - Occasional Buyers': '📧 Regular promotions, product education content',\n",
                "        'At Risk - Need Re-engagement': '🚨 Win-back campaigns, special discounts',\n",
                "        'New - Single Purchase': '👋 Welcome series, onboarding content',\n",
                "        'Developing - Potential Growth': '📈 Upselling campaigns, product bundles'\n",
                "    }\n",
                "    \n",
                "    for segment, recommendation in recommendations.items():\n",
                "        print(f'{recommendation}')\n",
                "        print(f'   → Target: {segment}')\n",
                "    \n",
                "    # Save segmentation results\n",
                "    segmented_customers.write.format('delta').mode('overwrite').saveAsTable('customer_segments')\n",
                "    print('\\n✅ Customer segmentation saved to customer_segments table')\n",
                "\n",
                "segment_customers()"
            ]
        }
    ]
}
"@

# Deploy customer segmentation
SEGMENTATION_CONTENT=$(echo '$segmentationNotebook' | base64 -w 0)
az rest --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$workspaceId/items" \
  --body "{\"displayName\": \"CustomerSegmentation\", \"type\": \"Notebook\", \"definition\": {\"format\": \"ipynb\", \"parts\": [{\"path\": \"notebook-content.ipynb\", \"payload\": \"$SEGMENTATION_CONTENT\", \"payloadType\": \"InlineBase64\"}]}}"
```

These comprehensive spark and data-engineering skills provide everything needed for both technical development and business-friendly data democratization in Microsoft Fabric. The skills include practical examples, automated templates, and production-ready patterns that can be immediately deployed to empower business users with self-service analytics capabilities.

This skill provides everything needed for Microsoft Fabric Spark development, from basic operations to advanced CI/CD integration. The skill includes practical examples, testing frameworks, and production-ready patterns that developers can immediately apply to their Fabric workloads.
