---
name: spark-authoring-cli
description: >
  Develop Microsoft Fabric Spark/data engineering workflows with intelligent routing to specialized resources.
  Provides core workspace/lakehouse management and routes to: data engineering patterns, development workflow,
  infrastructure orchestration, or medallion architecture examples. Use when the user wants to: (1) manage Fabric 
  workspaces and resources, (2) develop notebooks and PySpark applications, (3) design data pipelines and orchestration,
  (4) provision infrastructure as code, (5) implement medallion architecture. Triggers: "develop notebook", "data engineering",
  "medallion architecture", "bronze silver gold", "workspace setup", "pipeline design", "infrastructure provisioning",
  "Delta Lake patterns", "Spark development", "lakehouse configuration".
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

### **🎯 Medallion Architecture Example (START HERE)**
👉 **Read**: [medallion-architecture-example.md](resources/medallion-architecture-example.md)

**Triggers**: 
- "medallion architecture", "bronze silver gold", "lakehouse layers"
- "end-to-end example", "NYC taxi", "data engineering workflow"
- "setup workspace", "automated ingestion", "layer transformation"

**Use for**: Complete end-to-end example showing Bronze/Silver/Gold lakehouse setup, automated data ingestion, transformation patterns, and optimization guidance. **Start here for practical demonstrations.**

### **📊 Data Engineering Patterns**
👉 **Read**: [data-engineering-patterns.md](resources/data-engineering-patterns.md)

**Triggers**: 
- "data ingestion", "transformation pattern", "Delta Lake best practices"
- "data quality", "validation rules", "MERGE operations"
- "schema management", "aggregation patterns", "window functions"

**Use for**: Core principles and patterns for PySpark data engineering — ingestion strategies, transformation approaches, Delta Lake optimization, and quality assurance.

### **💻 Development Workflow**
👉 **Read**: [development-workflow.md](resources/development-workflow.md)

**Triggers**:
- "notebook lifecycle", "local testing", "debugging"
- "parameterization", "deployment workflow", "Livy debugging"
- "development best practices", "notebook validation"

**Use for**: Notebook development workflow guidance — local-to-Fabric deployment, parameterization strategies, testing approaches, and debugging patterns.

### **🏗️ Infrastructure & Orchestration**
👉 **Read**: [infrastructure-orchestration.md](resources/infrastructure-orchestration.md) 

**Triggers**:
- "workspace provisioning", "lakehouse configuration", "pipeline design"
- "infrastructure as code", "CI/CD strategy", "environment isolation"
- "RBAC", "orchestration patterns", "deployment automation"

**Use for**: Infrastructure provisioning principles, lakehouse configuration guidance, pipeline design patterns, and CI/CD integration strategies.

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
> **Rule 2 — Reference COMMON-* files for standard patterns.**
> - COMMON-CORE.md for API patterns, authentication, item discovery
> - COMMON-CLI.md for `az rest` usage, token acquisition
> - SPARK-AUTHORING-CORE.md for deployment patterns
>
> **Rule 3 — Validate resources before operations.**
> Always verify workspace and lakehouse IDs exist before attempting operations.

---

## Quick Start Examples

For detailed patterns, authentication, and comprehensive API usage, see:
- **COMMON-CORE.md** — Fabric REST API patterns, authentication, item discovery
- **COMMON-CLI.md** — `az rest` usage, environment detection, token acquisition
- **SPARK-AUTHORING-CORE.md** — Notebook deployment, lakehouse creation, pipeline orchestration

Below are minimal quick-start examples. **Always reference the COMMON-* files for production use.**

### Create Workspace & Lakehouse
```bash
# See COMMON-CORE.md §2 and SPARK-AUTHORING-CORE.md for full patterns
workspace_id=$(az rest --method post --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces" \
  --body '{"displayName": "DataEng-Dev"}' --query "id" --output tsv)

lakehouse_id=$(az rest --method post --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$workspace_id/items" \
  --body '{"displayName": "DevLakehouse", "type": "Lakehouse"}' --query "id" --output tsv)
```

### Create Livy Session
```bash
# See SPARK-AUTHORING-CORE.md for session configuration and management
az rest --method post --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$workspace_id/lakehouses/$lakehouse_id/livyapi/versions/2023-12-01/sessions" \
  --body '{"name": "dev-session", "driverMemory": "4g", "numExecutors": 2}'
```

### Spark Performance Configs
**For detailed workload-specific configurations, see data-engineering-patterns.md §3.**

Quick reference:
```python
# Write-heavy (Bronze): Disable V-Order, enable autoCompact
# Balanced (Silver): Enable V-Order, adaptive execution  
# Read-heavy (Gold): Vectorized reads, optimal parallelism
# See data-engineering-patterns.md for complete config tables
```

---

**Focus**: Essential CLI patterns for Spark/data engineering development with intelligent routing to specialized resources. For comprehensive patterns, always reference COMMON-* files and resource documents.
