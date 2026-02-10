# Skill Catalog

This catalog lists all available FabricSkills with their purpose and triggers.

## Overview

| Skill | Type | Purpose |
|-------|------|---------|
| [check-updates](#check-updates) | Utility | Version checking |
| [spark-authoring-cli](#spark-authoring-cli) | Authoring | Spark development |
| [spark-consumption-cli](#spark-consumption-cli) | Consumption | Interactive Spark |
| [sqldw-authoring-cli](#sqldw-authoring-cli) | Authoring | T-SQL DDL/DML |
| [sqldw-consumption-cli](#sqldw-consumption-cli) | Consumption | T-SQL queries |

---

## check-updates

**Type:** Utility

**Purpose:** Automatically checks for FabricSkills marketplace updates at the start of each session. Compares local version against GitHub releases and displays changelog if updates are available.

**When to use:**
- First skill invocation in a session (automatic)
- Manually check for updates
- Verify current installed version

**Triggers:**
- "check for updates"
- "am I up to date"
- "what version"
- "update skills"
- "show changelog"

**Location:** `skills/check-updates/`

---

## spark-authoring-cli

**Type:** Authoring (Developer)

**Purpose:** Comprehensive development assistant for Microsoft Fabric data engineering. Covers Spark job development, notebook creation, pipeline automation, infrastructure-as-code, and CI/CD integration.

**When to use:**
- Develop PySpark applications and notebooks
- Create and deploy data pipelines via CLI
- Automate Fabric workspace and lakehouse provisioning
- Implement CI/CD for data engineering workloads
- Optimize Spark performance and resource usage
- Implement data quality frameworks

**Triggers:**
- "create Spark job"
- "deploy data pipeline"
- "automate provisioning"
- "CI/CD setup"
- "develop notebook"
- "infrastructure as code"
- "performance optimization"
- "data quality testing"
- "ETL development"

**Prerequisites:** COMMON-CORE.md, COMMON-CLI.md, SPARK-AUTHORING-CORE.md

**Location:** `skills/spark-authoring-cli/`

---

## spark-consumption-cli

**Type:** Consumption (Interactive)

**Purpose:** Interactive data exploration using Fabric Livy sessions and REST APIs. Enables ad-hoc Spark queries, data analysis, and exploration without writing full applications.

**When to use:**
- Explore lakehouse data with Spark
- Run PySpark or Spark SQL queries interactively
- Analyze data with Python DataFrames
- Perform data quality checks
- Manage Livy sessions

**Triggers:**
- "explore my lakehouse with Spark"
- "run PySpark query"
- "Spark SQL query"
- "analyze data with Python"
- "show Spark tables"
- "data quality check with Spark"
- "Livy session"
- "Spark DataFrame"
- "Python data analysis"
- "run Spark SQL"

**Prerequisites:** COMMON-CLI.md, SPARK-CONSUMPTION-CORE.md

**Location:** `skills/spark-consumption-cli/`

---

## sqldw-authoring-cli

**Type:** Authoring (Developer)

**Purpose:** Execute authoring T-SQL (DDL, DML, data ingestion, transactions, schema changes) against Microsoft Fabric Data Warehouse and SQL endpoints from CLI environments.

**When to use:**
- Create, alter, or drop tables
- Insert, update, delete, or merge data
- Run COPY INTO or OPENROWSET ingestion
- Manage transactions or stored procedures
- Perform schema evolution
- Use time travel or snapshots
- Generate ETL/ELT shell scripts
- Create views, functions, procedures on Lakehouse SQL Endpoint

**Triggers:**
- "create table in warehouse"
- "insert data via T-SQL"
- "load from ADLS"
- "COPY INTO"
- "run ETL with T-SQL"
- "alter warehouse table"
- "upsert with T-SQL"
- "merge into warehouse"
- "create T-SQL procedure"
- "warehouse time travel"
- "recover deleted warehouse data"
- "warehouse schema migration"
- "deploy warehouse"
- "transaction conflict"
- "snapshot isolation error"

**Prerequisites:** COMMON-CORE.md, COMMON-CLI.md, SQLEP-AUTHORING-CORE.md

**Location:** `skills/sqldw-authoring-cli/`

---

## sqldw-consumption-cli

**Type:** Consumption (Interactive)

**Purpose:** Execute read-only T-SQL queries against Microsoft Fabric SQL analytics endpoints (Lakehouse, Mirrored Database) and Fabric Data Warehouse from CLI environments.

**When to use:**
- Explore or query Fabric warehouse/lakehouse data from terminal
- Generate shell scripts that run T-SQL against Fabric SQL endpoints
- Monitor query performance or investigate slow queries
- Discover schemas, tables, columns, views, or stored procedures
- Export query results to files (CSV, TSV, JSON)
- "Chat with my data" interactions against Fabric SQL endpoints

**Triggers:**
- "query my warehouse with T-SQL"
- "explore warehouse data"
- "run T-SQL against Fabric"
- "show me warehouse tables"
- "what's in my SQL endpoint"
- "describe warehouse schema"
- "generate T-SQL script"
- "check T-SQL query performance"
- "monitor my warehouse"
- "export T-SQL data from Fabric"
- "sqlcmd fabric"
- "connect to my Fabric warehouse"

**Prerequisites:** COMMON-CORE.md, COMMON-CLI.md, SQLEP-CONSUMPTION-CORE.md

**Location:** `skills/sqldw-consumption-cli/`

---

## Skill Categories

### By Fabric Engine

| Engine | Authoring Skill | Consumption Skill |
|--------|-----------------|-------------------|
| Spark (Lakehouse) | spark-authoring-cli | spark-consumption-cli |
| SQL (Warehouse/SQLEP) | sqldw-authoring-cli | sqldw-consumption-cli |

### By User Persona

| Persona | Skills | Focus |
|---------|--------|-------|
| Developer | `*-authoring-*` | DDL, DML, CI/CD, automation |
| Analyst/Consumer | `*-consumption-*` | Queries, exploration, monitoring |

## Adding Your Skill to This Catalog

When you create a new skill:

1. Add an entry to this catalog following the template above
2. Include: Type, Purpose, When to use, Triggers, Prerequisites, Location
3. Update the Overview table at the top
4. Update the category tables at the bottom

## Next Steps

- [Skill Authoring Guide](skill-authoring-guide.md) — Create a new skill
- [Architecture Overview](architecture-overview.md) — Understand the repo structure
