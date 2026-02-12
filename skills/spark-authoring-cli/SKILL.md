---
name: spark-authoring-cli
description: >
  Develop Microsoft Fabric Spark/data engineering workflows with intelligent routing to specialized resources.
  Provides core workspace/lakehouse management and routes to: notebook development, 
  pipeline automation, or infrastructure provisioning. Use when the user wants to: (1) manage Fabric workspaces 
  and resources, (2) develop notebooks and Spark applications, (3) automate data pipelines and CI/CD, 
  (4) provision infrastructure as code. Triggers: "develop notebook", "create pipeline", "provision infrastructure", 
  "workspace management", "manage Livy sessions", "Spark development", "CI/CD automation", "deploy Spark jobs".
---

> **Update Check**: Run the **check-updates** skill once per session before proceeding.

# Spark Authoring — CLI Skill

## Prerequisite Knowledge

Read these companion documents — they contain the foundational context this skill depends on:

- [COMMON-CORE.md](../../common/COMMON-CORE.md) — Fabric REST API patterns, authentication, token audiences, item discovery.
- [COMMON-CLI.md](../../common/COMMON-CLI.md) — `az rest`, `az login`, token acquisition, Fabric REST via CLI.
- [SPARK-AUTHORING-CORE.md](../../common/SPARK-AUTHORING-CORE.md) — Authoring-specific patterns for Spark development, notebook deployment, lakehouse creation, job execution, and CI/CD automation.

---

## 🧭 **Decision Tree — Which Resource Do You Need?**

**Start Here**: Based on your request, I'll route you to the most relevant specialized resource:

### **📱 Notebook Development & Testing**
👉 **Read**: [notebook-development.md](resources/notebook-development.md)

**Triggers**: 
- "develop notebook", "test notebook", "debug Spark code"
- "local development", "notebook validation", "interactive development"  
- "PySpark development", "notebook deployment", "code testing"

**Use for**: Creating, testing, and deploying Spark notebooks with local development workflows, validation frameworks, and debugging patterns.

### **🔄 Pipeline Automation & CI/CD** 
👉 **Read**: [pipeline-automation.md](resources/pipeline-automation.md)

**Triggers**:
- "create pipeline", "automate workflow", "CI/CD setup"
- "orchestration", "scheduling", "GitHub Actions", "deployment automation"
- "multi-stage pipeline", "workflow automation", "release pipeline"

**Use for**: Building automated data pipelines, CI/CD workflows, orchestration patterns, and deployment automation.

### **🏗️ Infrastructure Provisioning**
👉 **Read**: [infrastructure-provisioning.md](resources/infrastructure-provisioning.md) 

**Triggers**:
- "provision infrastructure", "create workspace", "ARM template"
- "infrastructure as code", "environment setup", "resource deployment"
- "workspace automation", "lakehouse creation", "resource management"

**Use for**: Infrastructure as Code, workspace/lakehouse provisioning, ARM templates, and environment automation.

### **🚀 Advanced PySpark Patterns**
👉 **Read**: [advanced-patterns.md](resources/advanced-patterns.md)

**Triggers**:
- "advanced PySpark", "data ingestion pattern", "transformation pipeline"
- "Delta Lake merge", "customer analytics", "product analytics"
- "data quality checks", "ACID transactions"

**Use for**: Advanced PySpark development patterns including data ingestion, transformation pipelines, and analytics implementations.

### **🧪 Testing & Quality Assurance**
👉 **Read**: [testing-quality.md](resources/testing-quality.md)

**Triggers**:
- "unit test", "integration test", "pytest", "test framework"
- "quality assurance", "test Spark code", "validation"

**Use for**: Comprehensive testing frameworks, unit tests, integration tests, and quality assurance patterns for Spark pipelines.

### **🔧 Core Operations (This Document)**
**Continue reading below for**:
- Basic workspace and lakehouse management
- Livy session creation and management  
- Essential CLI patterns and authentication
- Quick operations and troubleshooting

---

## RULES — Read these first, follow them always

> **Rule 1 — Follow the decision tree above.**
> Route to specialized resources based on user intent. Only use core operations for basic workspace/session management.
>
> **Rule 2 — Use COMMON-CLI.md patterns for all API calls.**
> ```bash
> az rest --method <METHOD> --resource "$FABRIC_RESOURCE_SCOPE" --url "$FABRIC_API_URL/..." --body '{}'
> ```
>
> **Rule 3 — Validate resources before operations.**
> Always verify workspace and lakehouse IDs exist before attempting operations.

## API Configuration

**Environment Setup**: Apply patterns from supporting documents:
- **COMMON-CORE.md §2.4** — Environment detection (MSIT vs Public endpoints)
- **COMMON-CLI.md §1.5** — Authentication and token acquisition  
- **SPARK-AUTHORING-CORE.md** — Authoring-specific patterns

This establishes: `$FABRIC_API_URL`, `$LIVY_API_PATH`, and `$FABRIC_RESOURCE_SCOPE` for all operations.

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
# Apply environment detection (COMMON-CORE.md §2.4) to set $FABRIC_API_URL
workspaceId="4bbf89a8-66bb-443f-91af-df31e6a7560b"
lakehouseId="d8faa650-1343-496b-b9cc-d4168a676f90"

# List all Livy sessions in lakehouse
az rest --method get \
  --resource "$FABRIC_RESOURCE_SCOPE" \
  --url "$FABRIC_API_URL/workspaces/$workspaceId/lakehouses/$lakehouseId/$LIVY_API_PATH/sessions"

# Create new development session
az rest --method post \
  --resource "$FABRIC_RESOURCE_SCOPE" \
  --url "$FABRIC_API_URL/workspaces/$workspaceId/lakehouses/$lakehouseId/$LIVY_API_PATH/sessions" \
  --body '{"name": "dev-session", "driverMemory": "4g", "executorMemory": "4g", "numExecutors": 2}'

# Delete session when done
sessionId="session123"
az rest --method delete \
  --resource "$resourceScope" \
  --url "$fabricEndpoint/v1/workspaces/$workspaceId/lakehouses/$lakehouseId/livyapi/versions/2023-12-01/sessions/$sessionId"
```

---

## 3. Development Workflow Example

```bash
# Quick setup: workspace, lakehouse, notebook deployment, and Livy session
workspaceId=$(az rest --method post --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces" \
  --body '{"displayName": "DataEng-Dev"}' --query "id" --output tsv)

lakehouseId=$(az rest --method post --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$workspaceId/items" \
  --body '{"displayName": "DevLakehouse", "type": "Lakehouse"}' --query "id" --output tsv)

# Deploy notebook (see notebook-development.md for details)
CONTENT=$(base64 -w 0 < "./notebook.ipynb")
az rest --method post --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$workspaceId/items" \
  --body "{\"displayName\": \"MyNotebook\", \"type\": \"Notebook\", \"definition\": {\"format\": \"ipynb\", \"parts\": [{\"path\": \"notebook-content.ipynb\", \"payload\": \"$CONTENT\", \"payloadType\": \"InlineBase64\"}]}}"

# Create Livy session
sessionId=$(az rest --method post --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$workspaceId/lakehouses/$lakehouseId/livyapi/versions/2023-12-01/sessions" \
  --body '{"name": "dev-session"}' --query "id" --output tsv)
```

---
## Best Practices & Performance Optimization

### Key Configurations

```python
# Essential Spark configs for Fabric
spark_config = {
    "spark.sql.adaptive.enabled": "true",
    "spark.sql.adaptive.coalescePartitions.enabled": "true",
    "spark.databricks.delta.schema.autoMerge.enabled": "true",
    "spark.sql.parquet.enableVectorizedReader": "true"
}

spark = SparkSession.builder.appName("DataPipeline").config(map=spark_config).getOrCreate()
```

### Partitioning Best Practices
- Partition by date/time columns for time-series data
- Use 128MB as target partition size
- Run `OPTIMIZE` and `VACUUM` regularly on Delta tables

---

## Examples

```python
# Simple ETL: Read, transform, write to Delta
from pyspark.sql import SparkSession
from pyspark.sql.functions import *

spark = SparkSession.builder.appName("ETL").getOrCreate()

# Read and transform
df = spark.read.csv("abfss://lakehouse@onelake/Files/data.csv", header=True) \
    .filter(col("amount").isNotNull()) \
    .withColumn("total", col("qty") * col("price"))

# Write to Delta
df.write.format("delta").mode("overwrite").saveAsTable("sales")
```

---


---

**Focus**: Essential CLI patterns for Spark/data engineering development with intelligent routing to specialized resources. For complex implementations, agents should generate detailed code on-demand using these foundational patterns.
