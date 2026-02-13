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

## 🧭 Resource Routing

Route user requests to specialized resources:

| Resource | Key Triggers |
|----------|--------------|
| ⭐ [medallion-architecture-example.md](resources/medallion-architecture-example.md) | medallion, bronze/silver/gold, end-to-end, lakehouse layers |
| [data-engineering-patterns.md](resources/data-engineering-patterns.md) | ingestion, transformation, Delta Lake, data quality, MERGE |
| [development-workflow.md](resources/development-workflow.md) | notebook lifecycle, testing, debugging, parameterization, deployment |
| [infrastructure-orchestration.md](resources/infrastructure-orchestration.md) | workspace provisioning, pipeline, CI/CD, infrastructure as code, RBAC |
| (This document) | workspace management, Livy sessions, authentication |

**Read linked resources for details. Start with ⭐ for end-to-end example.**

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
