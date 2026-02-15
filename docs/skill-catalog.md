<!-- 
  ⚠️ AUTO-GENERATED FILE - DO NOT EDIT MANUALLY ⚠️
  
  The skills section is automatically generated from skills/*/SKILL.md frontmatter.
  The agents section is manually maintained when new agents are added.
  To regenerate the skills portion, run:
  
    python .github/scripts/generate_skill_catalog.py
  
  Or commit your changes - the pre-commit hook will regenerate it.
  
  Last generated: 2026-02-15 18:58 UTC
-->

# Skills & Agents Catalog

This catalog lists all available FabricSkills and FabricAgents with their purpose and triggers.

> ⚠️ **The skills section is auto-generated.** Do not edit skill entries manually.
>
> To update the skills section:
> 1. Modify the source `skills/*/SKILL.md` files
> 2. Run `python .github/scripts/generate_skill_catalog.py`
> 3. Or simply commit - the pre-commit hook will regenerate it

---

## Agents

Agents orchestrate cross-workload workflows and delegate endpoint-specific depth to skills. See the [Architecture Overview](architecture-overview.md) for the skill-vs-agent decision framework.

| Agent | Purpose |
|-------|---------|
| [FabricSanthosh](#fabricsanthosh) | Orchestrate end-to-end data engineering workflows across Spark, Warehouse, Pipelines, and Lakehouse |
| [FabricAdi](#fabricadi) | Manage capacity planning, governance, security, cost optimization, and observability |

### FabricSanthosh

**Role:** Data Engineering Orchestration

**Purpose:** Orchestrate end-to-end Microsoft Fabric data engineering workflows that span multiple workloads and personas. Use when the request crosses Spark, Warehouse, Pipelines, Lakehouse architecture, migration, or data quality operations.

**Location:** `agents/FabricSanthosh/`

**Delegates to:** spark-authoring-cli, spark-consumption-cli, sqldw-authoring-cli, sqldw-consumption-cli

**Resources:** medallion-architecture.md (Bronze/Silver/Gold end-to-end reference)

---

### FabricAdi

**Role:** Fabric Administration

**Purpose:** Manage Microsoft Fabric operational excellence across capacity planning, governance, security, cost optimization, and observability. Use when the request involves workspace administration, capacity monitoring, access control, compliance policies, cross-workload operational concerns, or workspace documentation and inventory.

**Location:** `agents/FabricAdi/`

**Delegates to:** (no administration-specific skills yet)

**Resources:** workspace-documentation.md (artifact inventory, lineage, business logic extraction, structured report generation)

---

## Skills

### Skills Overview

| Skill | Type | Purpose |
|-------|------|---------|
| [check-updates](#check-updates) | Utility | Check for FabricSkills marketplace updates at session start.... |
| [spark-authoring-cli](#spark-authoring-cli) | Authoring | Develop Microsoft Fabric Spark/data engineering workflows wi... |
| [spark-consumption-cli](#spark-consumption-cli) | Consumption | Analyze lakehouse data interactively using Fabric Livy sessi... |
| [sqldw-authoring-cli](#sqldw-authoring-cli) | Authoring | Execute authoring T-SQL (DDL, DML, data ingestion, transacti... |
| [sqldw-consumption-cli](#sqldw-consumption-cli) | Consumption | Execute read-only T-SQL queries against Microsoft Fabric Dat... |

---

## check-updates

**Type:** Utility

**Purpose:** Check for FabricSkills marketplace updates at session start. Compares local version  against GitHub releases and shows changelog if updates are available.

**Location:** `skills/check-updates/`

---

## spark-authoring-cli

**Type:** Authoring

**Purpose:** Develop Microsoft Fabric Spark/data engineering workflows with intelligent routing to specialized resources. Provides core workspace/lakehouse management and routes to: data engineering patterns, development workflow, or infrastructure orchestration.

**Location:** `skills/spark-authoring-cli/`

---

## spark-consumption-cli

**Type:** Consumption

**Purpose:** Analyze lakehouse data interactively using Fabric Livy sessions and PySpark/Spark SQL.

**Location:** `skills/spark-consumption-cli/`

---

## sqldw-authoring-cli

**Type:** Authoring

**Purpose:** Execute authoring T-SQL (DDL, DML, data ingestion, transactions, schema changes) against Microsoft Fabric Data Warehouse and SQL endpoints from agentic CLI environments.

**Location:** `skills/sqldw-authoring-cli/`

---

## sqldw-consumption-cli

**Type:** Consumption

**Purpose:** Execute read-only T-SQL queries against Microsoft Fabric Data Warehouse, Lakehouse SQL Endpoints, and Mirrored Databases from agentic CLI environments.

**Location:** `skills/sqldw-consumption-cli/`

---

## Skill Categories

### By Type

| Type | Skills |
|------|--------|
| Authoring | spark-authoring-cli, sqldw-authoring-cli |
| Consumption | spark-consumption-cli, sqldw-consumption-cli |
| Utility | check-updates |

### By Agent Affiliation

| Agent | Delegated Skills |
|-------|-----------------|
| FabricSanthosh | spark-authoring-cli, spark-consumption-cli, sqldw-authoring-cli, sqldw-consumption-cli |
| FabricAdi | (none yet) |

---

## Next Steps

- [Skill Authoring Guide](skill-authoring-guide.md) — Create a new skill
- [Architecture Overview](architecture-overview.md) — Understand agents vs skills
