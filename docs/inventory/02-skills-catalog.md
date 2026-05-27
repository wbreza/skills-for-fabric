# Skills Catalog — microsoft/skills-for-fabric

**Inventory date:** 2026-05-27 | **Package version:** 0.3.1 | **Total skills:** 23 | **Total agents:** 4

---

## Table of Contents

1. [Master Skills Table](#1-master-skills-table)
2. [Category: Authoring Skills](#2-category-authoring-skills)
   - [spark-authoring-cli](#21-spark-authoring-cli)
   - [sqldw-authoring-cli](#22-sqldw-authoring-cli)
   - [dataflows-authoring-cli](#23-dataflows-authoring-cli)
   - [dataflows-save-as-authoring-cli](#24-dataflows-save-as-authoring-cli)
   - [eventhouse-authoring-cli](#25-eventhouse-authoring-cli)
   - [eventstream-authoring-cli](#26-eventstream-authoring-cli)
   - [activator-authoring-cli](#27-activator-authoring-cli)
   - [powerbi-authoring-cli](#28-powerbi-authoring-cli)
3. [Category: Consumption Skills](#3-category-consumption-skills)
   - [spark-consumption-cli](#31-spark-consumption-cli)
   - [sqldw-consumption-cli](#32-sqldw-consumption-cli)
   - [dataflows-consumption-cli](#33-dataflows-consumption-cli)
   - [eventhouse-consumption-cli](#34-eventhouse-consumption-cli)
   - [eventstream-consumption-cli](#35-eventstream-consumption-cli)
   - [activator-consumption-cli](#36-activator-consumption-cli)
   - [powerbi-consumption-cli](#37-powerbi-consumption-cli)
   - [search-consumption-cli](#38-search-consumption-cli)
4. [Category: Operations Skills](#4-category-operations-skills)
   - [spark-operations-cli](#41-spark-operations-cli)
   - [sqldw-operations-cli](#42-sqldw-operations-cli)
5. [Category: E2E / Architecture Skills](#5-category-e2e--architecture-skills)
   - [e2e-medallion-architecture](#51-e2e-medallion-architecture)
6. [Category: Migration Skills](#6-category-migration-skills)
   - [synapse-migration](#61-synapse-migration)
   - [hdinsight-migration](#62-hdinsight-migration)
   - [databricks-migration](#63-databricks-migration)
7. [Category: Meta / Utility Skills](#7-category-meta--utility-skills)
   - [check-updates](#71-check-updates)
8. [Agents](#8-agents)
   - [FabricDataEngineer](#81-fabricdataengineer)
   - [FabricAdmin](#82-fabricadmin)
   - [FabricAppDev](#83-fabricappdev)
   - [FabricMigrationEngineer](#84-fabricmigrationengineer)

---

## 1. Master Skills Table

| Skill | Category | Fabric Workload | Bundle(s) |
|-------|----------|-----------------|-----------|
| `spark-authoring-cli` | Authoring | Data Engineering (Lakehouse, Notebooks, Spark Jobs) | fabric-skills, fabric-authoring |
| `sqldw-authoring-cli` | Authoring | Data Warehouse (Warehouse, SQL Endpoint) | fabric-skills, fabric-authoring |
| `dataflows-authoring-cli` | Authoring | Data Factory (Dataflows Gen2) | fabric-skills, fabric-authoring |
| `dataflows-save-as-authoring-cli` | Authoring | Data Factory (Gen1→Gen2 upgrade) | fabric-skills, fabric-authoring |
| `eventhouse-authoring-cli` | Authoring | Real-Time Intelligence (Eventhouse/KQL DB) | fabric-skills, fabric-authoring |
| `eventstream-authoring-cli` | Authoring | Real-Time Intelligence (Eventstream) | fabric-skills, fabric-authoring |
| `activator-authoring-cli` | Authoring | Real-Time Intelligence (Activator/Reflex) | fabric-skills, fabric-authoring |
| `powerbi-authoring-cli` | Authoring | Business Intelligence (Semantic Models) | fabric-skills, fabric-authoring |
| `spark-consumption-cli` | Consumption | Data Engineering (Lakehouse, Livy) | fabric-skills, fabric-consumption |
| `sqldw-consumption-cli` | Consumption | Data Warehouse (Warehouse, SQL Endpoint) | fabric-skills, fabric-consumption |
| `dataflows-consumption-cli` | Consumption | Data Factory (Dataflows Gen2) | fabric-skills, fabric-consumption |
| `eventhouse-consumption-cli` | Consumption | Real-Time Intelligence (Eventhouse/KQL DB) | fabric-skills, fabric-consumption |
| `eventstream-consumption-cli` | Consumption | Real-Time Intelligence (Eventstream) | fabric-skills, fabric-consumption |
| `activator-consumption-cli` | Consumption | Real-Time Intelligence (Activator/Reflex) | fabric-skills, fabric-consumption |
| `powerbi-consumption-cli` | Consumption | Business Intelligence (Semantic Models) | fabric-skills, fabric-consumption |
| `search-consumption-cli` | Consumption | OneLake (Catalog Search) | fabric-skills, fabric-consumption |
| `spark-operations-cli` | Operations | Data Engineering (Spark Jobs, Livy) | fabric-skills, fabric-operations |
| `sqldw-operations-cli` | Operations | Data Warehouse (Warehouse) | fabric-skills, fabric-operations |
| `e2e-medallion-architecture` | E2E / Architecture | Data Engineering, Data Warehouse, Data Factory | fabric-skills, fabric-authoring |
| `synapse-migration` | Migration | Data Engineering, Data Warehouse | fabric-skills |
| `hdinsight-migration` | Migration | Data Engineering | fabric-skills |
| `databricks-migration` | Migration | Data Engineering | fabric-skills |
| `check-updates` | Meta / Utility | (all workloads — bootstrap only) | fabric-skills, fabric-authoring, fabric-consumption, fabric-operations |

---

## 2. Category: Authoring Skills

Authoring skills (`-authoring-cli`) target the **Developer persona** — engineers who create and manage Fabric items through REST APIs, CLI automation, notebooks, T-SQL, KQL, and other write-path operations. All 8 authoring skills are included in both `fabric-skills` (complete bundle) and `fabric-authoring` (developer bundle).

### 2.1 spark-authoring-cli

| Attribute | Value |
|-----------|-------|
| **Path** | `skills/spark-authoring-cli/SKILL.md` |
| **Category** | Authoring |
| **Fabric Workload** | Data Engineering: Lakehouse, Notebooks, Spark Job Definitions (SJD), Spark Environments |
| **Access Method** | Fabric REST API (`https://api.fabric.microsoft.com`); OneLake ADLS (`storage.azure.com` via `curl`) |
| **Bundle(s)** | `fabric-skills`, `fabric-authoring` |

**Description:**  
`spark-authoring-cli` is the primary developer skill for the Data Engineering workload in Microsoft Fabric. It enables an AI assistant to create and manage Lakehouses (including workspace provisioning), author and deploy Notebooks (cell content encoded as base64 definition parts), define and trigger Spark Job Definitions (SJD) with parameterized configurations, set up Spark Environments with custom libraries and runtime settings, and perform workspace-level infrastructure-as-code operations. The skill handles the full Notebook lifecycle: create, update cell content, run via LRO, and inspect run status. It also covers Lakehouse metadata management (tables, schemas) and OneLake file operations via the ADLS Gen2 endpoint. Notebook cell content is encoded as base64 when submitting definition payloads to the REST API. The skill uses `az rest` as the primary CLI tool and `curl` for direct ADLS/OneLake file uploads requiring the `storage.azure.com` token audience.

### 2.2 sqldw-authoring-cli

| Attribute | Value |
|-----------|-------|
| **Path** | `skills/sqldw-authoring-cli/SKILL.md` |
| **Category** | Authoring |
| **Fabric Workload** | Data Warehouse: Fabric Warehouse, Lakehouse SQL Endpoint |
| **Access Method** | Fabric REST API (workspace/item management); SQL/TDS (`sqlcmd`, port 1433, Entra auth) |
| **Bundle(s)** | `fabric-skills`, `fabric-authoring` |

**Description:**  
`sqldw-authoring-cli` covers the write path for the Fabric Warehouse (and the SQL Analytical Endpoint of a Lakehouse). This skill guides an AI assistant through T-SQL DDL operations — creating, altering, and dropping tables; managing schemas; defining views and stored procedures; and evolving schema over time. It covers bulk data loading using `COPY INTO` from Azure Data Lake Storage paths and Delta table registration. The skill includes guidance on supported T-SQL surface area (Fabric Warehouse has a limited T-SQL feature set compared to SQL Server or Azure Synapse Dedicated Pool), and explicitly calls out unsupported constructs (e.g., no `DISTRIBUTION` hints, no `columnstore_archive` compression). Authentication uses Entra token for TDS connections (`az account get-access-token --resource https://database.windows.net`), and the Go-based `sqlcmd` tool for executing T-SQL. REST API operations (workspace and item creation) use the Fabric control-plane token.

### 2.3 dataflows-authoring-cli

| Attribute | Value |
|-----------|-------|
| **Path** | `skills/dataflows-authoring-cli/SKILL.md` |
| **Category** | Authoring |
| **Fabric Workload** | Data Factory: Dataflows Gen2 |
| **Access Method** | Fabric REST API (`https://api.fabric.microsoft.com`); Power Query M mashup authoring |
| **Bundle(s)** | `fabric-skills`, `fabric-authoring` |

**Description:**  
`dataflows-authoring-cli` is the specialist for creating and modifying Dataflows Gen2 in Microsoft Fabric. It guides an AI assistant through the full Dataflow lifecycle: creating a new Dataflow item in a workspace, authoring and updating the Power Query M mashup definition (the `.pq` expression that defines the transformation logic), triggering manual refreshes, binding connections to data sources, and implementing CI/CD workflows for Dataflow definitions. The skill understands the definition payload structure used by the Fabric REST API, including how to encode and decode the `mashup.pq` content (base64). It also covers refresh scheduling configuration and error handling for refresh failures. The `dataflows-authoring-cli` skill is a companion to `dataflows-consumption-cli` (read-only monitoring) and `dataflows-save-as-authoring-cli` (Gen1→Gen2 migration).

### 2.4 dataflows-save-as-authoring-cli

| Attribute | Value |
|-----------|-------|
| **Path** | `skills/dataflows-save-as-authoring-cli/SKILL.md` |
| **Category** | Authoring (Migration variant) |
| **Fabric Workload** | Data Factory: Dataflow Gen1 → Gen2 upgrade |
| **Access Method** | Fabric REST API (`https://api.fabric.microsoft.com`) |
| **Bundle(s)** | `fabric-skills`, `fabric-authoring` |

**Description:**  
`dataflows-save-as-authoring-cli` addresses the specific workflow of upgrading Dataflow Gen1 instances to Dataflow Gen2 using the Fabric REST API's "save as" capability. Unlike `dataflows-authoring-cli` (which operates on already-Gen2 Dataflows), this skill performs a readiness assessment before any migration action: it identifies Dataflow Gen1 items in a workspace, checks for upgrade-blocking signals (incremental refresh with BYOSA, DirectQuery sources, non-migratable connection types), and reports risk signals to the user. For compatible Dataflows, it guides the save-as API call that creates a Gen2 copy. The skill also supports tenant-wide scanning — iterating over multiple workspaces to inventory all Gen1 Dataflows and their upgrade status. This makes it an essential governance tool for organizations moving their entire Dataflow estate from Gen1 to Gen2.

### 2.5 eventhouse-authoring-cli

| Attribute | Value |
|-----------|-------|
| **Path** | `skills/eventhouse-authoring-cli/SKILL.md` |
| **Category** | Authoring |
| **Fabric Workload** | Real-Time Intelligence: Eventhouse, KQL Database |
| **Access Method** | Fabric REST API (Eventhouse/KQL DB CRUD); KQL Management API (`/v1/rest/mgmt`, audience: `kusto.kusto.windows.net`) |
| **Bundle(s)** | `fabric-skills`, `fabric-authoring` |

**Description:**  
`eventhouse-authoring-cli` covers the schema and infrastructure management layer of the Real-Time Intelligence workload in Fabric. It guides an AI assistant through creating Eventhouses and KQL Databases, and then managing their schema and policies: creating and altering tables (using `.create-merge table` for idempotency), defining data mappings for ingestion formats (JSON, CSV, Avro), setting retention and caching policies, configuring hot-tier sizes, defining materialized views, creating reusable KQL functions (`.create-or-alter function`), and setting up ingestion from Eventstreams or Blob Storage. A critical workflow covered by this skill is KQL Database Query URI discovery — the KQL endpoint URL must be fetched from the Fabric REST API dynamically before any KQL management command can be issued. The skill uses `.create-merge` and `.create-or-alter` KQL commands throughout to ensure all operations are idempotent.

### 2.6 eventstream-authoring-cli

| Attribute | Value |
|-----------|-------|
| **Path** | `skills/eventstream-authoring-cli/SKILL.md` |
| **Category** | Authoring |
| **Fabric Workload** | Real-Time Intelligence: Eventstream |
| **Access Method** | Fabric REST API (`https://api.fabric.microsoft.com`); base64-encoded topology definition |
| **Bundle(s)** | `fabric-skills`, `fabric-authoring` |

**Description:**  
`eventstream-authoring-cli` is the specialist for designing and deploying Eventstream topologies in Microsoft Fabric. An Eventstream is a graph-based real-time data pipeline connecting sources, operators (transformations), and destinations. This skill covers the full range of Eventstream capabilities: 25+ source types (Azure Event Hubs, IoT Hub, CDC via Debezium, Apache Kafka, Sample Data, and others), 8 transformation operator types (Filter, GroupBy, Union, Expand, Manage Fields, Aggregate, Windowed Aggregate, SQL), and 4 destination types (KQL Database, Lakehouse, Custom App / Event Hub, Activator). The skill guides node naming conventions (alphanumeric PascalCase, 3–63 characters), routing configuration (DefaultStream vs. DerivedStream), and the API payload structure for Eventstream definitions (which are base64-encoded JSON topology graphs submitted to the Fabric REST API). The skill explicitly calls out the SQL operator as the recommended tool for flattening CDC Debezium payloads.

### 2.7 activator-authoring-cli

| Attribute | Value |
|-----------|-------|
| **Path** | `skills/activator-authoring-cli/SKILL.md` |
| **Category** | Authoring |
| **Fabric Workload** | Real-Time Intelligence: Activator (formerly Reflex) |
| **Access Method** | Fabric REST API (`https://api.fabric.microsoft.com`); base64-encoded `ReflexEntities.json` definition |
| **Bundle(s)** | `fabric-skills`, `fabric-authoring` |

**Description:**  
`activator-authoring-cli` covers the creation and configuration of Activator items in Microsoft Fabric (Activator was previously branded "Reflex"). Activator is the alert-and-action engine within Real-Time Intelligence — it monitors Fabric data streams and triggers configurable actions when conditions are met. This skill guides an AI assistant through creating Activator items, defining alert sources (connected to Eventstreams or KQL Databases), authoring rule conditions (threshold-based, pattern-based), and configuring action targets (Microsoft Teams notifications, email, Fabric item invocations such as triggering a Pipeline or Notebook). A critical implementation note: the `ReflexEntities.json` definition file that encodes the Activator configuration must be generated using Python's `json.dumps` (not shell string interpolation) to correctly handle nested JSON escaping — this is explicitly called out in the skill as a mandatory pattern. The definition is then base64-encoded before submission to the REST API.

### 2.8 powerbi-authoring-cli

| Attribute | Value |
|-----------|-------|
| **Path** | `skills/powerbi-authoring-cli/SKILL.md` |
| **Category** | Authoring |
| **Fabric Workload** | Business Intelligence: Power BI Semantic Models |
| **Access Method** | Fabric REST API and Power BI REST API (`https://analysis.windows.net/powerbi/api`); TMDL definition files |
| **Bundle(s)** | `fabric-skills`, `fabric-authoring` |

**Description:**  
`powerbi-authoring-cli` is the skill for programmatically creating and managing Power BI Semantic Models in Microsoft Fabric. It covers Semantic Model creation from TMDL (Tabular Model Definition Language) definition files, model deployment via the Fabric REST API, triggering dataset refreshes, binding data sources, and managing permissions and role-level security. The skill handles the definition payload structure for Semantic Models (TMDL parts encoded as base64), and covers model lifecycle operations including clone, publish, and unpublish. It also includes guidance on the XMLA endpoint for advanced SSAS-compatible operations. Authentication uses the Power BI-specific token audience (`https://analysis.windows.net/powerbi/api`), distinct from the general Fabric control-plane audience. The `powerbi-authoring-cli` skill pairs with `powerbi-consumption-cli` for read-side DAX query and metadata operations.

---

## 3. Category: Consumption Skills

Consumption skills (`-consumption-cli`) target the **Consumer/Analyst persona** — data analysts, business users, and developers who need to explore, query, and monitor existing Fabric items without modifying them. All 8 consumption skills are included in both `fabric-skills` (complete bundle) and `fabric-consumption` (consumer bundle).

### 3.1 spark-consumption-cli

| Attribute | Value |
|-----------|-------|
| **Path** | `skills/spark-consumption-cli/SKILL.md` |
| **Category** | Consumption |
| **Fabric Workload** | Data Engineering: Lakehouse (data access), Livy API (interactive sessions) |
| **Access Method** | Fabric Livy REST API (interactive Spark sessions); Fabric REST API for metadata |
| **Bundle(s)** | `fabric-skills`, `fabric-consumption` |

**Description:**  
`spark-consumption-cli` enables interactive data exploration and analysis against Fabric Lakehouses through Livy REST API sessions. Unlike `spark-authoring-cli` (which creates persistent notebooks and infrastructure via REST), this skill focuses on ad-hoc, interactive PySpark analysis: opening Livy sessions, submitting PySpark code statements, reading results, and closing sessions. Key use cases include cross-Lakehouse joins, Delta time-travel queries (reading historical table versions), schema exploration, unstructured and JSON data analysis, and exploratory data science workflows. The skill is strictly read-oriented — no DDL or DML that modifies table content. Livy sessions are stateful and must be explicitly opened and closed; the skill covers session lifecycle management including timeout handling and result polling.

### 3.2 sqldw-consumption-cli

| Attribute | Value |
|-----------|-------|
| **Path** | `skills/sqldw-consumption-cli/SKILL.md` |
| **Category** | Consumption |
| **Fabric Workload** | Data Warehouse: Fabric Warehouse, Lakehouse SQL Analytical Endpoint |
| **Access Method** | SQL/TDS (`sqlcmd`, port 1433, Entra auth; `https://database.windows.net` audience) |
| **Bundle(s)** | `fabric-skills`, `fabric-consumption` |

**Description:**  
`sqldw-consumption-cli` covers read-only T-SQL operations against a Fabric Warehouse or the SQL Analytical Endpoint of a Lakehouse. It guides an AI assistant through formulating SELECT queries, exploring schema (listing tables, columns, data types, row counts, statistics), running exploratory analytics (aggregations, window functions, CTEs), and discovering relationships between tables. The skill emphasizes safe, non-mutating patterns: no INSERT, UPDATE, DELETE, or DDL. It also covers performance monitoring queries using Fabric DMVs (dynamic management views) such as `sys.dm_exec_requests` and `sys.dm_exec_sessions`. The SQL Analytical Endpoint of a Lakehouse is surfaced via the same T-SQL connection string format as a Warehouse, making this skill usable for both item types. Connection strings use Entra token authentication via the `sqlcmd` Go-based CLI tool.

### 3.3 dataflows-consumption-cli

| Attribute | Value |
|-----------|-------|
| **Path** | `skills/dataflows-consumption-cli/SKILL.md` |
| **Category** | Consumption |
| **Fabric Workload** | Data Factory: Dataflows Gen2 |
| **Access Method** | Fabric REST API (`https://api.fabric.microsoft.com`) |
| **Bundle(s)** | `fabric-skills`, `fabric-consumption` |

**Description:**  
`dataflows-consumption-cli` is the read-only companion to `dataflows-authoring-cli`. It enables an AI assistant to explore and monitor Dataflows Gen2 without modifying them. Key capabilities: listing all Dataflows in a workspace, retrieving and decoding Dataflow definitions (base64-decoding the `mashup.pq` Power Query M expression to inspect transformation logic), discovering source and destination connections, checking refresh status and job history, and analyzing staging configuration. The skill is useful for both analysts who want to understand an existing Dataflow's logic and for operations teams monitoring refresh reliability. Refresh history and run metadata are accessible via the Fabric REST API, and the skill covers pagination and continuation token handling for large workspaces.

### 3.4 eventhouse-consumption-cli

| Attribute | Value |
|-----------|-------|
| **Path** | `skills/eventhouse-consumption-cli/SKILL.md` |
| **Category** | Consumption |
| **Fabric Workload** | Real-Time Intelligence: Eventhouse, KQL Database |
| **Access Method** | KQL Query API (`/v1/rest/query`, audience: `kusto.kusto.windows.net`) |
| **Bundle(s)** | `fabric-skills`, `fabric-consumption` |

**Description:**  
`eventhouse-consumption-cli` covers read-only KQL (Kusto Query Language) operations against an Eventhouse KQL Database. It guides an AI assistant through schema discovery (`.show tables`, `.show table schema`), writing and executing KQL queries for real-time and time-series analysis, using standard KQL operators (`where`, `summarize`, `join`, `extend`, `render`, `top`), monitoring ingestion health and latency, and debugging data availability issues. A mandatory pattern enforced by this skill is including time filters in every query (`where Timestamp > ago(...)`) to avoid full-scan cost on large time-series tables. The skill also mandates using `has` over `contains` for string searching to leverage KQL's inverted-index optimization. As with the authoring counterpart, the KQL Database Query URI must be discovered dynamically via the Fabric REST API before any query can be submitted.

### 3.5 eventstream-consumption-cli

| Attribute | Value |
|-----------|-------|
| **Path** | `skills/eventstream-consumption-cli/SKILL.md` |
| **Category** | Consumption |
| **Fabric Workload** | Real-Time Intelligence: Eventstream |
| **Access Method** | Fabric REST API (`https://api.fabric.microsoft.com`); base64 decode for topology inspection |
| **Bundle(s)** | `fabric-skills`, `fabric-consumption` |

**Description:**  
`eventstream-consumption-cli` is the read-only companion to `eventstream-authoring-cli`. It provides an AI assistant with the ability to discover, inspect, and validate deployed Eventstream topologies without modifying them. Key operations include: listing Eventstreams in a workspace, retrieving topology definitions (which are base64-encoded JSON graphs), decoding and parsing the graph to enumerate sources, operators, and destinations, validating node connectivity (that all expected source → transform → destination paths are wired correctly), checking retention and throughput settings, and monitoring general health status. This skill is useful for auditing deployed streaming pipelines, troubleshooting connectivity issues, and documenting the current state of real-time data flows across a Fabric workspace.

### 3.6 activator-consumption-cli

| Attribute | Value |
|-----------|-------|
| **Path** | `skills/activator-consumption-cli/SKILL.md` |
| **Category** | Consumption |
| **Fabric Workload** | Real-Time Intelligence: Activator (formerly Reflex) |
| **Access Method** | Fabric REST API (`https://api.fabric.microsoft.com`); base64 decode for `ReflexEntities.json` inspection |
| **Bundle(s)** | `fabric-skills`, `fabric-consumption` |

**Description:**  
`activator-consumption-cli` provides read-only access to Activator (Reflex) items for inspection and auditing. It enables an AI assistant to list all Activator items in a workspace, retrieve their definitions (which are encoded as base64 `ReflexEntities.json` payloads), decode and parse the entities to enumerate alert sources, rule conditions, and action targets, and report on the current configuration. This skill is useful for compliance audits (confirming which alerts are active and what actions they trigger), debugging inactive alerts (checking rule condition logic), and documenting the alert estate across a Fabric workspace. Unlike `activator-authoring-cli`, this skill never modifies any definition — it is strictly a discovery and inspection tool.

### 3.7 powerbi-consumption-cli

| Attribute | Value |
|-----------|-------|
| **Path** | `skills/powerbi-consumption-cli/SKILL.md` |
| **Category** | Consumption |
| **Fabric Workload** | Business Intelligence: Power BI Semantic Models |
| **Access Method** | Power BI REST API and MCP `PowerBIQuery` server (DAX `ExecuteQuery` tool); audience: `https://analysis.windows.net/powerbi/api` |
| **Bundle(s)** | `fabric-skills`, `fabric-consumption` |

**Description:**  
`powerbi-consumption-cli` is the read-only access skill for Power BI Semantic Models. It enables an AI assistant to discover Semantic Model metadata (tables, columns, measures, hierarchies, relationships) using `INFO.VIEW.*` DAX functions, execute DAX queries via the Power BI REST API or the `PowerBIQuery` MCP server, and explore report-facing data without modifying any model definition. The skill is carefully scoped to read-only operations — no model modifications, no schema changes. The `PowerBIQuery` MCP server (registered via the `fabric-consumption` and `fabric-skills` bundle configs) enables live DAX query execution through an MCP `ExecuteQuery` tool, which allows a conversational AI to query a Semantic Model interactively using natural-language-to-DAX translation.

### 3.8 search-consumption-cli

| Attribute | Value |
|-----------|-------|
| **Path** | `skills/search-consumption-cli/SKILL.md` |
| **Category** | Consumption |
| **Fabric Workload** | OneLake: Catalog Search API |
| **Access Method** | Fabric REST API (`POST /v1/catalog/search`; audience: `https://api.fabric.microsoft.com`) |
| **Bundle(s)** | `fabric-skills`, `fabric-consumption` |

**Description:**  
`search-consumption-cli` is the cross-workspace discovery skill. It uses the OneLake Catalog Search API to find Fabric items by name, description, workspace name, or item type across all workspaces the user has access to. This skill is unique in that it does not target a specific Fabric workload — it operates at the platform level, helping users find items when they know what they're looking for but don't know which workspace it lives in. Key features include: full-text search across item names and descriptions, item type filtering (search only Warehouses, only Lakehouses, etc.), workspace-name filtering, and continuation token pagination for large result sets. This skill is typically used as a precursor to other skills — find the item and its workspace ID first, then hand off to the appropriate authoring/consumption/operations skill.

---

## 4. Category: Operations Skills

Operations skills (`-operations-cli`) target the **Operations/SRE persona** — platform engineers, data operations teams, and on-call engineers who diagnose performance issues, investigate failures, and ensure Fabric workload health. Operations skills are read-only (they investigate but do not remediate). Both are included in `fabric-skills` (complete bundle) and `fabric-operations` (diagnostics bundle).

### 4.1 spark-operations-cli

| Attribute | Value |
|-----------|-------|
| **Path** | `skills/spark-operations-cli/SKILL.md` |
| **Category** | Operations |
| **Fabric Workload** | Data Engineering: Spark Job Definitions, Livy Sessions, Notebooks (execution health) |
| **Access Method** | Fabric REST API (job history, session status); Fabric Livy API (session diagnostics) |
| **Bundle(s)** | `fabric-skills`, `fabric-operations` |

**Description:**  
`spark-operations-cli` provides read-only triage and diagnostics for the Data Engineering workload in Fabric. It guides an AI assistant through investigating failed Spark jobs (retrieving run history, examining error logs and stack traces), diagnosing unhealthy Livy sessions (checking session state, examining executor and driver logs), identifying out-of-memory (OOM) errors, shuffle-spill bottlenecks, and data-skew issues, and surfacing Spark Advisor findings (Fabric's built-in performance recommendations). The skill was previously named `spark-diagnostics-cli` (renamed in v0.2.5 to align with the three-category naming convention). It is strictly non-mutating — it never modifies jobs, sessions, or notebook definitions. Remediation guidance (e.g., increase executor memory, rewrite shuffle operation) is out-of-scope; the skill identifies the problem and surfaces evidence.

### 4.2 sqldw-operations-cli

| Attribute | Value |
|-----------|-------|
| **Path** | `skills/sqldw-operations-cli/SKILL.md` |
| **Category** | Operations |
| **Fabric Workload** | Data Warehouse: Fabric Warehouse |
| **Access Method** | SQL/TDS (`sqlcmd`; `https://database.windows.net` audience); Query Insights DMVs |
| **Bundle(s)** | `fabric-skills`, `fabric-operations` |

**Description:**  
`sqldw-operations-cli` is the performance and health diagnostics skill for Fabric Warehouse. It guides an AI assistant through systematic investigation of slow queries, high-concurrency contention, failed or long-running operations, and general warehouse health. The skill uses Fabric-specific Query Insights DMVs (`queryinsights.exec_requests_history`, `queryinsights.long_running_queries`, `queryinsights.frequently_run_queries`) alongside standard SQL DMVs (`sys.dm_exec_requests`, `sys.dm_exec_sessions`) to surface performance data. Workflows include: identifying the slowest queries over a time period, examining query plans for inefficiencies, checking for blocking chains, and cross-referencing query history with scheduled refresh windows. Like `spark-operations-cli`, this skill is strictly read-only — it diagnoses but does not modify queries, indexes, or warehouse configuration. It was previously named `sqldw-monitoring-cli` (renamed in v0.2.0).

---

## 5. Category: E2E / Architecture Skills

End-to-end skills (`e2e-*`) span multiple Fabric workloads and guide multi-phase architecture patterns. They are included in both `fabric-skills` and `fabric-authoring`.

### 5.1 e2e-medallion-architecture

| Attribute | Value |
|-----------|-------|
| **Path** | `skills/e2e-medallion-architecture/SKILL.md` |
| **Category** | E2E / Architecture |
| **Fabric Workloads** | Data Engineering (Lakehouse), Data Warehouse, Data Factory (Pipelines ref), Power BI |
| **Access Method** | Fabric REST API; orchestrates multiple skill patterns |
| **Bundle(s)** | `fabric-skills`, `fabric-authoring` |

**Description:**  
`e2e-medallion-architecture` is the flagship multi-workload skill in the repository. It guides an AI assistant through designing and implementing a full Medallion (Bronze/Silver/Gold) architecture on Microsoft Fabric from scratch. The skill covers the complete lifecycle: workspace topology design (dedicated workspaces per layer vs. shared workspace with schema separation), Bronze layer setup (raw ingestion Lakehouse, incremental load patterns, schema-on-read), Silver layer design (data quality enforcement, Delta Lake MERGE for deduplication, PySpark transformation notebooks), Gold layer construction (aggregated Lakehouse tables, Fabric Warehouse for SQL analytics, Power BI Semantic Model on top), notebook orchestration patterns (chaining Bronze→Silver→Gold via Pipelines references), and Spark optimization guidance per tier (partition strategies, caching, Z-order). This skill serves as the architectural blueprint that the `FabricDataEngineer` and `FabricAdmin` agents reference for greenfield Fabric environments.

---

## 6. Category: Migration Skills

Migration skills (`*-migration`) guide the porting of existing data workloads from external platforms to Microsoft Fabric. All three are included only in `fabric-skills` (not in the persona-scoped bundles). They are orchestrated by the `FabricMigrationEngineer` agent.

### 6.1 synapse-migration

| Attribute | Value |
|-----------|-------|
| **Path** | `skills/synapse-migration/SKILL.md` |
| **Category** | Migration |
| **Fabric Workload** | Data Engineering, Data Warehouse |
| **Source Platform** | Azure Synapse Analytics |
| **Bundle(s)** | `fabric-skills` only |

**Description:**  
`synapse-migration` guides the end-to-end migration of Azure Synapse Analytics workloads to Microsoft Fabric. It covers four major migration areas: (1) **Spark/Notebook migration** — porting `mssparkutils` calls to Fabric's `notebookutils` API (which has the same interface but different import paths), mapping Synapse Linked Services to Fabric Data Connections and OneLake Shortcuts; (2) **Dedicated SQL Pool migration** — rewriting Synapse DDL to Fabric Warehouse-compatible T-SQL (removing `DISTRIBUTION BY HASH/ROUND_ROBIN`, columnstore compression hints, and other Synapse-specific constructs), replacing `PolyBase EXTERNAL TABLE` patterns with `COPY INTO` from OneLake paths; (3) **Pipeline migration** — mapping Synapse Pipeline activities to equivalent Fabric Pipeline activities; (4) **Assessment phase** — identifying migration-blocking constructs before starting. The skill follows a structured 6-phase migration framework also used by `hdinsight-migration` and `databricks-migration`.

### 6.2 hdinsight-migration

| Attribute | Value |
|-----------|-------|
| **Path** | `skills/hdinsight-migration/SKILL.md` |
| **Category** | Migration |
| **Fabric Workload** | Data Engineering |
| **Source Platform** | Azure HDInsight (Spark, Hive) |
| **Bundle(s)** | `fabric-skills` only |

**Description:**  
`hdinsight-migration` guides the migration of Azure HDInsight Spark and Hive workloads to Microsoft Fabric. Key migration mappings covered by this skill: (1) **Spark API modernization** — replacing deprecated `HiveContext` and `SparkContext` API calls with the unified `SparkSession` entry point; (2) **Storage path migration** — converting WASB (`wasb://`) and ABFS (`abfss://`) paths pointing to external ADLS Gen2 to OneLake `abfss://` paths; (3) **Hive DDL migration** — translating Hive-style `CREATE TABLE ... STORED AS ORC/Parquet` DDL to Delta Lake `CREATE TABLE ... USING DELTA`; (4) **Orchestration migration** — replacing Apache Oozie coordinator workflows and DAG definitions with Fabric Pipeline equivalents. The skill also covers the assessment phase (profiling HDInsight cluster usage, identifying Hive tables to migrate) and the post-migration validation phase (comparing row counts, query results between source and target).

### 6.3 databricks-migration

| Attribute | Value |
|-----------|-------|
| **Path** | `skills/databricks-migration/SKILL.md` |
| **Category** | Migration |
| **Fabric Workload** | Data Engineering |
| **Source Platform** | Azure Databricks |
| **Bundle(s)** | `fabric-skills` only |

**Description:**  
`databricks-migration` guides the migration of Azure Databricks workloads to Microsoft Fabric. It is the most comprehensive migration skill due to the breadth of Databricks-specific APIs that require remapping. Key areas covered: (1) **Notebook migration** — replacing `dbutils` (filesystem, secrets, widgets, jobs) with Fabric's `notebookutils` equivalents; (2) **Catalog migration** — Unity Catalog three-level namespace (`catalog.schema.table`) to Fabric's two-level Lakehouse schema (`schema.table`), dropping the catalog tier; (3) **Storage migration** — DBFS paths (`/mnt/...`) to OneLake `abfss://` paths; (4) **Job migration** — Databricks Jobs (multi-task job definitions) to Fabric Spark Job Definitions and Pipeline orchestration; (5) **ML migration** — MLflow experiment tracking and model registry patterns to Fabric MLflow-compatible equivalents; (6) **Performance** — Photon execution engine optimizations to Fabric Native Execution Engine equivalents. The skill follows the same 6-phase assessment-then-migrate framework used across all migration skills.

---

## 7. Category: Meta / Utility Skills

### 7.1 check-updates

| Attribute | Value |
|-----------|-------|
| **Path** | `skills/check-updates/SKILL.md` |
| **Category** | Meta / Utility |
| **Fabric Workload** | N/A — cross-cutting utility |
| **Bundle(s)** | All four bundles: `fabric-skills`, `fabric-authoring`, `fabric-consumption`, `fabric-operations` |

**Description:**  
`check-updates` is a bootstrap utility skill that every other skill invokes at the start of each user session (once per session, not on every invocation). Its purpose is to detect whether the installed plugin bundle is out of date compared to the latest published version in the marketplace. When invoked, it reads the local `package.json` version, compares it against the remote version (via `git fetch origin main --quiet && git show origin/main:package.json` or GitHub API), and if a newer version is available, displays the relevant CHANGELOG entries and prompts the user with update instructions. This prevents users from operating on stale skill knowledge when the repository has been updated. The check is scoped once per UTC week per session to avoid unnecessary network overhead. The skill's behavior varies slightly by AI tool: GitHub Copilot CLI and VS Code use the plugin install command; Claude Code, Cursor, Windsurf, and Codex compare versions directly from git or the GitHub API.

---

## 8. Agents

Agents are cross-workload orchestrators. Unlike skills (which are deep specialists), agents understand when to invoke which skill and how to chain multiple skills together for complex multi-step scenarios. All 4 agents are included in all 4 bundles. Agent files are located in `agents/` and use the `.agent.md` extension.

### 8.1 FabricDataEngineer

| Attribute | Value |
|-----------|-------|
| **Path** | `agents/FabricDataEngineer.agent.md` |
| **Purpose** | Cross-workload data engineering orchestration |
| **Persona** | Senior Data Engineer on Fabric |

**Description:**  
`FabricDataEngineer` is the primary orchestration agent for data engineering workflows on Microsoft Fabric. It handles complex multi-step scenarios that span multiple Fabric workloads: setting up a complete Lakehouse with Medallion architecture, migrating an entire data platform from Synapse, building end-to-end streaming pipelines from Eventstream to KQL to Power BI, or diagnosing a multi-component data quality issue. The agent examines the user's request, determines which workloads and operations are involved, and delegates to the appropriate specialist skills in the correct sequence.

**Full Delegation Map:**

| Delegated Skill | When Used |
|-----------------|-----------|
| `spark-authoring-cli` | Notebook/Lakehouse/SJD creation and management |
| `spark-consumption-cli` | Interactive PySpark analysis sessions |
| `spark-operations-cli` | Spark job diagnostics |
| `sqldw-authoring-cli` | T-SQL schema authoring and DDL |
| `sqldw-consumption-cli` | T-SQL queries and schema exploration |
| `sqldw-operations-cli` | Warehouse performance investigation |
| `eventhouse-authoring-cli` | KQL Database schema and table management |
| `eventhouse-consumption-cli` | KQL queries and time-series analysis |
| `eventstream-authoring-cli` | Eventstream topology design and deployment |
| `eventstream-consumption-cli` | Eventstream inspection and validation |
| `powerbi-authoring-cli` | Semantic Model creation and deployment |
| `powerbi-consumption-cli` | DAX queries and metadata exploration |
| `dataflows-authoring-cli` | Dataflows Gen2 authoring and CI/CD |
| `dataflows-consumption-cli` | Dataflows monitoring and definition inspection |
| `dataflows-save-as-authoring-cli` | Gen1→Gen2 Dataflow upgrade |
| `e2e-medallion-architecture` | Architecture patterns and multi-tier setup |
| `FabricMigrationEngineer` | Complex migration scenarios (sub-agent delegation) |

### 8.2 FabricAdmin

| Attribute | Value |
|-----------|-------|
| **Path** | `agents/FabricAdmin.agent.md` |
| **Purpose** | Capacity, governance, security, cost optimization, observability, workspace administration |
| **Persona** | Fabric Platform Administrator |

**Description:**  
`FabricAdmin` handles workspace administration, capacity planning, governance, and security tasks across all Fabric workloads. It is the agent for questions like "audit all Lakehouses across our tenant", "show me which workspaces are consuming the most capacity", "review security settings for our Gold workspace", or "document the architecture of our production Fabric environment." The agent delegates broadly across nearly all skills to gather information across workloads, then synthesizes it into administrative views.

**Delegation Map (subset):**

| Delegated Skills |
|-----------------|
| `spark-authoring-cli`, `spark-consumption-cli` |
| `sqldw-authoring-cli`, `sqldw-consumption-cli`, `sqldw-operations-cli` |
| `eventhouse-authoring-cli`, `eventhouse-consumption-cli` |
| `eventstream-authoring-cli`, `eventstream-consumption-cli` |
| `powerbi-authoring-cli`, `powerbi-consumption-cli` |
| `dataflows-authoring-cli`, `dataflows-consumption-cli`, `dataflows-save-as-authoring-cli` |
| `e2e-medallion-architecture` |

### 8.3 FabricAppDev

| Attribute | Value |
|-----------|-------|
| **Path** | `agents/FabricAppDev.agent.md` |
| **Purpose** | Full-stack application development on Fabric using Python, ODBC, XMLA, REST APIs |
| **Persona** | Application Developer integrating with Fabric |

**Description:**  
`FabricAppDev` is scoped to the application developer use case: building external applications (Python apps, web apps, backend services) that connect to and consume data from Microsoft Fabric. It focuses on the connection and integration layer — ODBC/JDBC connections to Warehouse, XMLA connections to Semantic Models, REST API integration patterns. Unlike `FabricDataEngineer` (which operates within Fabric), `FabricAppDev` operates from outside Fabric, guiding developers in building applications that read from or write to Fabric workloads. Its delegation map is narrower than the other agents.

**Delegation Map:**

| Delegated Skill | When Used |
|-----------------|-----------|
| `sqldw-authoring-cli` | Warehouse schema design for app consumption |
| `sqldw-consumption-cli` | SQL queries from app code |

### 8.4 FabricMigrationEngineer

| Attribute | Value |
|-----------|-------|
| **Path** | `agents/FabricMigrationEngineer.agent.md` |
| **Purpose** | End-to-end migration orchestration (Synapse, HDInsight, Databricks → Fabric) |
| **Persona** | Migration Specialist |

**Description:**  
`FabricMigrationEngineer` is a specialized orchestration agent for large-scale platform migrations to Microsoft Fabric. It follows a structured 6-phase migration framework: (1) Assessment, (2) Architecture design, (3) Environment setup, (4) Migration execution, (5) Validation, (6) Cutover. The agent selects the appropriate source-platform migration skill (Synapse, HDInsight, or Databricks), orchestrates the assessment phase to identify migration blockers and complexity, designs the target Fabric architecture, and then delegates execution to the relevant skills. It also coordinates with `spark-authoring-cli` and `sqldw-authoring-cli` for infrastructure provisioning on the Fabric side, and references `e2e-medallion-architecture` for target state design.

**Delegation Map:**

| Delegated Skill | When Used |
|-----------------|-----------|
| `synapse-migration` | Azure Synapse Analytics source |
| `hdinsight-migration` | Azure HDInsight source |
| `databricks-migration` | Azure Databricks source |
| `spark-authoring-cli` | Fabric workspace and Lakehouse provisioning |
| `sqldw-authoring-cli` | Fabric Warehouse DDL setup |
| `e2e-medallion-architecture` | Target architecture design |
