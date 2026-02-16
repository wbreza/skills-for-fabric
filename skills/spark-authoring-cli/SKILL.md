---
name: spark-authoring-cli
description: >
  Develop Microsoft Fabric Spark/data engineering workflows with intelligent routing to specialized resources.
  Provides core workspace/lakehouse management and routes to: data engineering patterns, development workflow,
  or infrastructure orchestration. Use when the user wants to: (1) manage Fabric workspaces and resources,
  (2) develop notebooks and PySpark applications, (3) design data pipelines and orchestration,
  (4) provision infrastructure as code. Triggers: "develop notebook", "data engineering", "workspace setup",
  "pipeline design", "infrastructure provisioning", "Delta Lake patterns", "Spark development", 
  "lakehouse configuration", "organize lakehouse tables", "create Livy session", "notebook deployment".
---

> **Update Check — ONCE PER SESSION (mandatory)**
> The first time this skill is used in a session, run the **check-updates** skill before proceeding.
> - **GitHub Copilot CLI / VS Code**: invoke the `check-updates` skill.
> - **Claude Code / Cowork / Cursor / Windsurf / Codex**: compare local vs remote package.json version.
> - Skip if the check was already performed earlier in this session.

> **Finding workspaces or items in Fabric (mandatory)**
> Whenever trying to find an item or workspace in Fabric,  **Read prereq knowledge (mandatory) -- do not assume you know the APIs before reading**
> Read these companion documents — they contain the foundational context this skill depends on:
> - [COMMON-CORE.md](../../common/COMMON-CORE.md) — Fabric REST API patterns, authentication, token audiences, item discovery.
> - [COMMON-CLI.md](../../common/COMMON-CLI.md) — `az rest`, `az login`, token acquisition, Fabric REST via CLI.

# Spark Authoring — CLI Skill

## Prerequisite Knowledge

Read these companion documents — they contain the foundational context this skill depends on:

- [COMMON-CORE.md](../../common/COMMON-CORE.md) — Fabric REST API patterns, authentication, token audiences, item discovery. Use Catalog Search API (Cross-Workspace Item Discovery) to find artifacts by name across workspaces.
- [COMMON-CLI.md](../../common/COMMON-CLI.md) — `az rest`, `az login`, token acquisition, Fabric REST via CLI. See Catalog Search (Cross-Workspace Item Discovery) for CLI recipes.
- [SPARK-AUTHORING-CORE.md](../../common/SPARK-AUTHORING-CORE.md) — Authoring-specific patterns for Spark development, notebook deployment, lakehouse creation, job execution, and CI/CD automation.

---

## 🧭 Resource Routing

Route user requests to specialized resources:

| Resource | Key Triggers |
|----------|--------------|
| [data-engineering-patterns.md](resources/data-engineering-patterns.md) | ingestion, transformation, Delta Lake, data quality, MERGE |
| [development-workflow.md](resources/development-workflow.md) | notebook lifecycle, testing, debugging, parameterization, deployment |
| [infrastructure-orchestration.md](resources/infrastructure-orchestration.md) | workspace provisioning, pipeline, CI/CD, infrastructure as code, RBAC |
| (This document) | workspace management, Livy sessions, authentication |

> **For Medallion Architecture** (Bronze/Silver/Gold), use the [e2e-medallion-architecture](../e2e-medallion-architecture/SKILL.md) skill.

---

## RULES — Read these first, follow them always

> **Rule 1 — Follow the decision tree above.**
> Route to specialized resources based on user intent. Only use core operations for basic workspace/session management.
>
> **Rule 2 — Reference COMMON-* files for standard patterns.**
> - COMMON-CORE.md for API patterns, authentication, item discovery (Catalog Search API)
> - COMMON-CLI.md for `az rest` usage, token acquisition, Catalog Search CLI recipes
> - SPARK-AUTHORING-CORE.md for deployment patterns
>
> **Rule 3 — Validate prerequisites before operations.**
> Verify workspace has capacity assigned (see COMMON-CORE.md Create Workspace and Capacity Management) and resource IDs exist before attempting operations.
>
> **Rule 4 — Verify deployments.**
> After notebook content upload or lakehouse attachment, call `getDefinition` to confirm success. See SPARK-AUTHORING-CORE.md Notebook Deletion for verification patterns.
>
> **Rule 5 — Monitor job execution.**
> Capture job instance ID after execution and poll status before starting dependent jobs. See SPARK-AUTHORING-CORE.md Job Monitoring / Error Handling for monitoring patterns.

---

## Quick Start Examples

For detailed patterns, authentication, and comprehensive API usage, see:
- **COMMON-CORE.md** — Fabric REST API patterns, authentication, item discovery
- **COMMON-CLI.md** — `az rest` usage, environment detection, token acquisition
- **SPARK-AUTHORING-CORE.md** — Notebook deployment, lakehouse creation, pipeline orchestration

Below are minimal quick-start examples. **Always reference the COMMON-* files for production use.**

### Create Workspace & Lakehouse
```bash
# See COMMON-CORE.md Environment URLs and SPARK-AUTHORING-CORE.md for full patterns
workspace_id=$(az rest --method post --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces" \
  --body '{"displayName": "DataEng-Dev"}' --query "id" --output tsv)

lakehouse_id=$(az rest --method post --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$workspace_id/items" \
  --body '{"displayName": "DevLakehouse", "type": "Lakehouse", "creationPayload": {"enableSchemas": true}}' --query "id" --output tsv)
```

### Organize Lakehouse Tables with Schemas
```python
# See SPARK-AUTHORING-CORE.md Lakehouse Schema Organization for table organization patterns
# Create schemas for medallion architecture
spark.sql("CREATE SCHEMA IF NOT EXISTS bronze")
spark.sql("CREATE SCHEMA IF NOT EXISTS silver")
spark.sql("CREATE SCHEMA IF NOT EXISTS gold")
```

### Create Livy Session
```bash
# See SPARK-AUTHORING-CORE.md for session configuration and management
az rest --method post --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$workspace_id/lakehouses/$lakehouse_id/livyapi/versions/2023-12-01/sessions" \
  --body '{"name": "dev-session", "driverMemory": "4g", "numExecutors": 2}'
```

### Spark Performance Configs
**For detailed workload-specific configurations, see data-engineering-patterns.md Delta Lake Best Practices.**

Quick reference:
```python
# Write-heavy (Bronze): Disable V-Order, enable autoCompact
# Balanced (Silver): Enable V-Order, adaptive execution  
# Read-heavy (Gold): Vectorized reads, optimal parallelism
# See data-engineering-patterns.md for complete config tables
```

---

**Focus**: Essential CLI patterns for Spark/data engineering development with intelligent routing to specialized resources. For comprehensive patterns, always reference COMMON-* files and resource documents.
