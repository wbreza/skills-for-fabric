# Fabric Coverage Matrix — microsoft/skills-for-fabric

**Inventory date:** 2026-05-27 | **Package version:** 0.3.1

This document maps every Microsoft Fabric component to the skills and agents that cover it. Cells are filled with the relevant skill name, `GAP` (no coverage), or `—` (not applicable for that type). Analyst notes from the fabric-mapping source report are included below each section.

---

## Table of Contents

1. [How to Read This Matrix](#1-how-to-read-this-matrix)
2. [Data Warehouse](#2-data-warehouse)
3. [Data Engineering](#3-data-engineering)
4. [Data Factory](#4-data-factory)
5. [Real-Time Intelligence](#5-real-time-intelligence)
6. [Power BI / Business Intelligence](#6-power-bi--business-intelligence)
7. [OneLake](#7-onelake)
8. [Platform Services](#8-platform-services)
9. [Data Science](#9-data-science)
10. [Migration Workloads](#10-migration-workloads)
11. [Cross-Cutting Services](#11-cross-cutting-services)
12. [Coverage Summary by Workload](#12-coverage-summary-by-workload)

---

## 1. How to Read This Matrix

**Column definitions:**

| Column | Meaning |
|--------|---------|
| **Authoring** | Skills for creating, modifying, deploying, or configuring items |
| **Consumption** | Skills for reading, querying, exploring, or monitoring items |
| **Operations** | Skills for diagnosing performance issues or health failures |
| **E2E / Migration** | End-to-end architecture or cross-platform migration skills |
| **Agent** | Agents that orchestrate this workload |

**Cell values:**

| Value | Meaning |
|-------|---------|
| `skill-name` | A skill with this name covers this cell |
| `GAP` | No skill covers this cell — identified gap |
| `—` | Not applicable for this type (e.g., a migration workload has no "consumption" pattern) |
| `(ref)` | Referenced but not fully covered — the skill mentions this component but does not provide deep CLI guidance |

---

## 2. Data Warehouse

The Fabric Warehouse is one of the most completely covered workloads, with dedicated authoring, consumption, and operations skills.

| Component | Authoring | Consumption | Operations | E2E / Migration | Agent |
|-----------|-----------|-------------|------------|-----------------|-------|
| **Warehouse (T-SQL DDL, DML, COPY INTO)** | `sqldw-authoring-cli` | `sqldw-consumption-cli` | `sqldw-operations-cli` | — | `FabricDataEngineer` |
| **Warehouse (COPY INTO from ADLS/OneLake)** | `sqldw-authoring-cli` | — | — | — | `FabricDataEngineer` |
| **Warehouse (Stored Procedures, Views)** | `sqldw-authoring-cli` | `sqldw-consumption-cli` | — | — | `FabricDataEngineer` |
| **Warehouse (Query Insights DMVs)** | — | `sqldw-consumption-cli` | `sqldw-operations-cli` | — | `FabricDataEngineer` |
| **Warehouse (Active Query Monitoring)** | — | — | `sqldw-operations-cli` | — | `FabricDataEngineer` |
| **Lakehouse SQL Analytical Endpoint** | `sqldw-authoring-cli` | `sqldw-consumption-cli` | — | — | `FabricDataEngineer` |
| **Warehouse (Performance / Slow Queries)** | — | — | `sqldw-operations-cli` | — | `FabricDataEngineer` |
| **Warehouse (Permissions / RLS)** | `sqldw-authoring-cli` | — | — | — | `FabricDataEngineer` |

**Analyst Notes:**  
The Warehouse workload has complete three-tier skill coverage (authoring, consumption, operations). The `sqldw-authoring-cli` skill explicitly handles the limited T-SQL surface area of Fabric Warehouse compared to Synapse Dedicated Pool or SQL Server — it calls out unsupported constructs (e.g., no `DISTRIBUTION BY HASH`, no columnstore archive compression). The `sqldw-operations-cli` skill uses Fabric-specific Query Insights DMVs (`queryinsights.exec_requests_history`, `queryinsights.long_running_queries`) which are unique to Fabric Warehouse and not present in other SQL platforms.

---

## 3. Data Engineering

The Data Engineering workload (Lakehouses, Notebooks, Spark Jobs, Environments) has strong coverage for the most common operations, with some gaps in consumption and environment management.

| Component | Authoring | Consumption | Operations | E2E / Migration | Agent |
|-----------|-----------|-------------|------------|-----------------|-------|
| **Lakehouse (Create, manage, schemas)** | `spark-authoring-cli` | `spark-consumption-cli` | — | `e2e-medallion-architecture` | `FabricDataEngineer` |
| **Lakehouse (Delta tables, MERGE, time-travel)** | `spark-authoring-cli` | `spark-consumption-cli` | — | `e2e-medallion-architecture` | `FabricDataEngineer` |
| **Lakehouse (File operations, OneLake upload)** | `spark-authoring-cli` | — | — | — | `FabricDataEngineer` |
| **Lakehouse (Storage quota, retention mgmt)** | **GAP** | — | — | — | — |
| **Notebooks (Create, deploy, update cells)** | `spark-authoring-cli` | — | — | `e2e-medallion-architecture` | `FabricDataEngineer` |
| **Notebooks (Interactive read/analysis)** | — | `spark-consumption-cli` | — | — | `FabricDataEngineer` |
| **Notebooks (Run status, execution results)** | `spark-authoring-cli` | — | `spark-operations-cli` | — | `FabricDataEngineer` |
| **Spark Job Definitions (SJD)** | `spark-authoring-cli` | — | `spark-operations-cli` | `e2e-medallion-architecture` | `FabricDataEngineer` |
| **Spark Job Definitions (Failure diagnosis)** | — | — | `spark-operations-cli` | — | `FabricDataEngineer` |
| **Spark Job Definitions (OOM / Skew)** | — | — | `spark-operations-cli` | — | `FabricDataEngineer` |
| **Spark Environments (Libraries, runtime)** | `spark-authoring-cli` | — | — | — | `FabricDataEngineer` |
| **Spark Configuration (Cluster tuning, pools)** | **GAP** (partial in notebooks) | — | — | — | — |
| **Livy API (Interactive sessions)** | — | `spark-consumption-cli` | `spark-operations-cli` | — | `FabricDataEngineer` |

**Analyst Notes:**  
The Data Engineering workload has good authoring coverage through `spark-authoring-cli`, which handles the full Notebook lifecycle (create, update cells, run, check status) and Spark Job Definitions. `spark-consumption-cli` covers interactive Livy sessions for ad-hoc analysis. `spark-operations-cli` covers the critical failure-investigation scenarios. The notable gap is **Lakehouse storage management** (quotas, retention, cleanup) — the skill creates Lakehouses but does not have dedicated guidance for storage lifecycle management. There is also no operations skill for tracking Notebook execution history at scale (only individual run status).

---

## 4. Data Factory

The Data Factory workload in Fabric covers Pipelines, Dataflows Gen2, and Copy Jobs. Dataflows have excellent coverage; Pipelines and Copy Jobs are significant gaps.

| Component | Authoring | Consumption | Operations | E2E / Migration | Agent |
|-----------|-----------|-------------|------------|-----------------|-------|
| **Dataflows Gen2 (Create, update definition)** | `dataflows-authoring-cli` | `dataflows-consumption-cli` | — | — | `FabricDataEngineer` |
| **Dataflows Gen2 (Power Query M mashup)** | `dataflows-authoring-cli` | `dataflows-consumption-cli` | — | — | `FabricDataEngineer` |
| **Dataflows Gen2 (Refresh trigger, history)** | `dataflows-authoring-cli` | `dataflows-consumption-cli` | — | — | `FabricDataEngineer` |
| **Dataflows Gen2 (Connection binding)** | `dataflows-authoring-cli` | — | — | — | `FabricDataEngineer` |
| **Dataflows Gen2 (Staging analysis)** | — | `dataflows-consumption-cli` | — | — | `FabricDataEngineer` |
| **Dataflows Gen2 (Refresh failures / ops)** | — | — | **GAP** | — | — |
| **Dataflows Gen1 → Gen2 upgrade** | `dataflows-save-as-authoring-cli` | — | — | — | `FabricDataEngineer` |
| **Pipelines (Create, manage, activities)** | **GAP** | — | — | `e2e-medallion-architecture` (ref) | `FabricDataEngineer` |
| **Pipelines (Monitor runs, activity logs)** | — | **GAP** | — | — | — |
| **Pipelines (Failure triage)** | — | — | **GAP** | — | — |
| **Copy Job (Create, manage)** | **GAP** | — | — | — | — |
| **Copy Job (Monitor)** | — | **GAP** | — | — | — |

**Analyst Notes:**  
Dataflows Gen2 has complete authoring and consumption coverage — the only gap is an operations skill for diagnosing refresh failures at scale. The **Pipelines gap is the most significant gap in the entire repository** (see `05-gaps-and-overlaps.md`). Pipelines are the primary orchestration mechanism for Fabric data workflows — Bronze→Silver→Gold notebook chaining, scheduled refreshes, cross-workspace data movement — yet there is no CLI skill for creating or managing them. The `e2e-medallion-architecture` skill references Pipelines as the orchestration layer but does not provide Pipeline-specific CRUD guidance. Users must use the Fabric portal or call REST APIs directly without skill-level guidance. The **Copy Job** gap is smaller (Copy Jobs are simpler than Pipelines) but still notable.

---

## 5. Real-Time Intelligence

The Real-Time Intelligence workload (Eventhouse/KQL Database, Eventstream, Activator/Reflex) has excellent coverage for all three sub-components, with the notable exception of Real-Time Dashboards.

| Component | Authoring | Consumption | Operations | E2E / Migration | Agent |
|-----------|-----------|-------------|------------|-----------------|-------|
| **Eventhouse (Create, manage)** | `eventhouse-authoring-cli` | `eventhouse-consumption-cli` | — | — | `FabricDataEngineer` |
| **KQL Database (Schema, tables, policies)** | `eventhouse-authoring-cli` | `eventhouse-consumption-cli` | — | — | `FabricDataEngineer` |
| **KQL Database (Ingestion setup, mappings)** | `eventhouse-authoring-cli` | — | — | — | `FabricDataEngineer` |
| **KQL Database (Queries, time-series analysis)** | — | `eventhouse-consumption-cli` | — | — | `FabricDataEngineer` |
| **KQL Database (Materialized views, functions)** | `eventhouse-authoring-cli` | — | — | — | `FabricDataEngineer` |
| **KQL Database (Retention/caching policies)** | `eventhouse-authoring-cli` | — | — | — | `FabricDataEngineer` |
| **KQL Database (Ingestion health)** | — | `eventhouse-consumption-cli` | **GAP** | — | — |
| **Eventstream (Topology design, sources, ops)** | `eventstream-authoring-cli` | `eventstream-consumption-cli` | — | — | `FabricDataEngineer` |
| **Eventstream (25+ source types)** | `eventstream-authoring-cli` | `eventstream-consumption-cli` | — | — | `FabricDataEngineer` |
| **Eventstream (8 transform operators)** | `eventstream-authoring-cli` | — | — | — | `FabricDataEngineer` |
| **Eventstream (Throughput, health monitoring)** | — | `eventstream-consumption-cli` | **GAP** | — | — |
| **Activator/Reflex (Rules, conditions, actions)** | `activator-authoring-cli` | `activator-consumption-cli` | — | — | `FabricDataEngineer` |
| **Activator (Teams/email notifications)** | `activator-authoring-cli` | — | — | — | `FabricDataEngineer` |
| **Activator (Fabric item invocations)** | `activator-authoring-cli` | — | — | — | `FabricDataEngineer` |
| **Real-Time Dashboards (Create, manage)** | **GAP** | — | — | — | — |
| **Real-Time Dashboards (Query, monitor)** | — | **GAP** | — | — | — |

**Analyst Notes:**  
The three core Real-Time Intelligence components (Eventhouse/KQL, Eventstream, Activator) each have paired authoring and consumption skills, making this one of the better-covered workloads. The only real gap is **Real-Time Dashboards** — a visual layer on top of KQL databases that is distinct from the underlying data tier. Real-Time Dashboards have their own REST API surface and visual configuration, which is not covered by the Eventhouse skills. There are also partial operations gaps: neither Eventhouse ingestion health nor Eventstream throughput health has a dedicated operations skill (the consumption skills surface some health information, but there is no systematic performance triage skill for either).

---

## 6. Power BI / Business Intelligence

Semantic Models are well-covered. Reports (standard and paginated) have no coverage.

| Component | Authoring | Consumption | Operations | E2E / Migration | Agent |
|-----------|-----------|-------------|------------|-----------------|-------|
| **Semantic Models (Create, deploy, TMDL)** | `powerbi-authoring-cli` | `powerbi-consumption-cli` | — | — | `FabricDataEngineer`, `FabricAppDev` |
| **Semantic Models (Refresh trigger)** | `powerbi-authoring-cli` | `powerbi-consumption-cli` | — | — | `FabricDataEngineer` |
| **Semantic Models (DAX queries)** | — | `powerbi-consumption-cli` | — | — | `FabricDataEngineer` |
| **Semantic Models (Metadata: tables, measures)** | — | `powerbi-consumption-cli` | — | — | `FabricDataEngineer` |
| **Semantic Models (XMLA endpoint)** | `powerbi-authoring-cli` | `powerbi-consumption-cli` | — | — | `FabricDataEngineer` |
| **Semantic Models (Permissions, RLS)** | `powerbi-authoring-cli` | — | — | — | `FabricDataEngineer` |
| **Semantic Models (Refresh performance)** | — | — | **GAP** | — | — |
| **Reports (Create, layout, visuals)** | **GAP** | — | — | — | — |
| **Reports (Read, embed, export)** | — | **GAP** | — | — | — |
| **Paginated Reports** | **GAP** | **GAP** | — | — | — |

**Analyst Notes:**  
Power BI Semantic Models are well served with paired authoring and consumption skills plus MCP-based live DAX execution via the `PowerBIQuery` server. The gap is the **report layer**: creating, modifying, and embedding Power BI Reports (`.pbix`, Report Definition files via REST API) has no dedicated skill. For many users, "Power BI" means reports, not semantic models — this is a user-visible gap. Paginated Reports are a niche but significant enterprise scenario (especially for operational reporting) with no coverage at all.

---

## 7. OneLake

OneLake catalog search has consumption coverage. Shortcuts and Mirroring are gaps.

| Component | Authoring | Consumption | Operations | E2E / Migration | Agent |
|-----------|-----------|-------------|------------|-----------------|-------|
| **OneLake Catalog Search (item discovery)** | — | `search-consumption-cli` | — | — | `FabricDataEngineer`, `FabricAdmin` |
| **OneLake File Storage (upload, download)** | `spark-authoring-cli` (partial) | — | — | — | — |
| **OneLake Shortcuts (Create, manage)** | **GAP** | — | — | — | — |
| **OneLake Shortcuts (Validate, monitor)** | — | **GAP** | — | — | — |
| **OneLake Mirroring (Setup, sync)** | **GAP** | — | — | — | — |
| **OneLake Mirroring (Sync monitoring)** | — | **GAP** | — | — | — |
| **OneLake Mirroring (Failover, health)** | — | — | **GAP** | — | — |

**Analyst Notes:**  
The OneLake Catalog Search API is covered well by `search-consumption-cli` — it is one of the most useful utility skills for discovering items across a large tenant. However, **OneLake Shortcuts** (a critical feature for zero-copy data access across Lakehouses and external storage) and **Mirroring** (continuous replication from external databases into OneLake-backed Delta tables) have no dedicated skills. Shortcuts are referenced in several skills' documentation as a recommended pattern, but there is no CLI skill that guides the Shortcuts CRUD lifecycle (create, list, validate, delete). Mirroring is entirely unaddressed.

---

## 8. Platform Services

Platform-level services (workspaces, capacities, domains, deployment pipelines, Git integration, Monitoring Hub) are mostly gaps. Workspace management is partially covered by authoring skills.

| Component | Authoring | Consumption | Operations | E2E / Migration | Agent |
|-----------|-----------|-------------|------------|-----------------|-------|
| **Workspaces (Create, manage, permissions)** | `spark-authoring-cli` (partial) | — | — | — | `FabricAdmin`, `FabricDataEngineer` |
| **Workspaces (List, discover)** | — | `search-consumption-cli` (partial) | — | — | `FabricAdmin` |
| **Capacities (Provision, SKU selection)** | **GAP** | — | — | — | `FabricAdmin` |
| **Capacities (Metrics, auto-scale)** | — | **GAP** | **GAP** | — | `FabricAdmin` |
| **Domains (Create, assign workspaces)** | **GAP** | — | — | — | `FabricAdmin` |
| **Domains (Governance, lifecycle)** | — | **GAP** | — | — | `FabricAdmin` |
| **Deployment Pipelines (Setup, stages)** | **GAP** | — | — | `e2e-medallion-architecture` (ref) | — |
| **Deployment Pipelines (Promote, validate)** | — | **GAP** | — | — | — |
| **Git Integration (Repo binding, sync)** | **GAP** | — | — | — | — |
| **Git Integration (Branch management)** | — | **GAP** | — | — | — |
| **Monitoring Hub (Workspace health)** | — | — | **GAP** | — | `FabricAdmin` |
| **Monitoring Hub (Capacity utilization)** | — | — | **GAP** | — | `FabricAdmin` |

**Analyst Notes:**  
Platform services are the most underserved tier in the repository. The `FabricAdmin` agent is explicitly designed to handle governance, capacity, and platform administration scenarios — but without corresponding skills, the agent can only provide general guidance rather than specific CLI workflows. Workspace management is partially covered by `spark-authoring-cli` (which creates workspaces as a side effect of Lakehouse provisioning), but there is no dedicated workspace management skill. Capacity management, Domains, Deployment Pipelines, and Git Integration all have zero coverage. The **Monitoring Hub** gap is particularly significant for operations teams: there is no unified skill for investigating capacity-level health or cross-workspace incident investigation.

---

## 9. Data Science

The Data Science workload (ML experiments, model registry, Data Agents) is mentioned in the repository's documentation but has no dedicated skills.

| Component | Authoring | Consumption | Operations | E2E / Migration | Agent |
|-----------|-----------|-------------|------------|-----------------|-------|
| **ML Experiments (Create, track, compare)** | **GAP** | **GAP** | — | — | — |
| **ML Models (Register, version, deploy)** | **GAP** | **GAP** | — | — | — |
| **MLflow Integration** | **GAP** | **GAP** | — | — | — |
| **Data Agents (Create, configure, RAG)** | **GAP** | **GAP** | — | — | — |
| **Data Agent Evaluation** | — | **GAP** | — | — | — |
| **Feature Store** | **GAP** | — | — | — | — |

**Analyst Notes:**  
Data Science is the only major Fabric workload with **zero dedicated skill coverage**. The repository's `AGENTS.md` and `CLAUDE.md` compatibility files reference Data Agents and the Fabric Data Agent SDK, indicating awareness of this workload, but no SKILL.md files exist for it. The `databricks-migration` skill briefly covers MLflow-to-Fabric patterns as part of the migration workflow, but this is migration-specific rather than a standalone authoring skill. Data Agents in particular are a high-growth area as AI-native data access patterns become more common on Fabric.

---

## 10. Migration Workloads

Migration skills are unique: they span both the source platform and the Fabric target. The three migration skills follow a consistent 6-phase framework, orchestrated by the `FabricMigrationEngineer` agent.

| Migration | Assessment | Mapping | Execution | Validation | Agent |
|-----------|-----------|---------|-----------|------------|-------|
| **Synapse Analytics → Fabric** | `synapse-migration` | `synapse-migration` | `synapse-migration` | `synapse-migration` | `FabricMigrationEngineer` |
| **HDInsight Spark → Fabric** | `hdinsight-migration` | `hdinsight-migration` | `hdinsight-migration` | `hdinsight-migration` | `FabricMigrationEngineer` |
| **Databricks → Fabric** | `databricks-migration` | `databricks-migration` | `databricks-migration` | `databricks-migration` | `FabricMigrationEngineer` |
| **Azure Data Factory → Fabric Pipelines** | **GAP** | — | — | — | — |
| **SQL Server / Azure SQL → Fabric** | **GAP** | — | — | — | — |
| **Snowflake → Fabric** | **GAP** | — | — | — | — |

**Analyst Notes:**  
The three implemented migration skills provide comprehensive coverage for the three most common Fabric migration scenarios (from Microsoft's own platform portfolio: Synapse and HDInsight, plus the popular Databricks ecosystem). Each migration skill covers all phases internally — there are no separate assessment-only or validation-only skills. An interesting gap is the lack of a migration skill for **Azure Data Factory to Fabric Pipelines** — since both Synapse and HDInsight migrations involve pipeline migration, a dedicated ADF-to-Fabric Pipelines migration skill would complement the existing coverage and also address the Pipelines gap (see Data Factory section above).

---

## 11. Cross-Cutting Services

Cross-cutting concerns (authentication, REST APIs, CLI tooling) are addressed globally by all skills.

| Service | Coverage | Notes |
|---------|----------|-------|
| **Azure AD / Entra ID authentication** | All skills | Every skill uses `az account get-access-token`; audiences documented per skill |
| **Fabric REST API** | All authoring, consumption, migration skills | `az rest` is the primary tool; LRO pattern documented |
| **Azure CLI (`az`)** | All skills | Universal tool stack; `az rest` for Fabric API calls |
| **Entra ID governance (MFA, policies, SPs)** | **GAP** | Skills assume `az login` works; no centralized auth governance skill |
| **Service Principal auth** | Partial | Referenced in some skills; no dedicated SP-setup skill |

---

## 12. Coverage Summary by Workload

| Workload | Coverage Rating | Authoring | Consumption | Operations | Notes |
|----------|----------------|-----------|-------------|------------|-------|
| Data Warehouse | ⭐⭐⭐⭐⭐ Excellent | ✓ | ✓ | ✓ | Complete three-tier coverage |
| Data Engineering (Spark/Lakehouse) | ⭐⭐⭐⭐ Good | ✓ | ✓ | ✓ | Minor gaps in storage mgmt, cluster tuning |
| Data Factory (Dataflows Gen2) | ⭐⭐⭐⭐ Good | ✓ | ✓ | Partial | Missing ops skill for refresh failures |
| Data Factory (Pipelines) | ⭐ Critical Gap | GAP | GAP | GAP | Highest-priority gap in repository |
| RTI — Eventhouse/KQL | ⭐⭐⭐⭐ Good | ✓ | ✓ | Partial | Missing dedicated ops skill |
| RTI — Eventstream | ⭐⭐⭐⭐ Good | ✓ | ✓ | Partial | Missing dedicated ops skill |
| RTI — Activator | ⭐⭐⭐⭐ Good | ✓ | ✓ | — | No operations skill yet |
| RTI — Real-Time Dashboards | ⭐ Critical Gap | GAP | GAP | GAP | Entire workload uncovered |
| Power BI — Semantic Models | ⭐⭐⭐⭐ Good | ✓ | ✓ | Partial | MCP-enabled DAX execution |
| Power BI — Reports | ⭐ Critical Gap | GAP | GAP | GAP | No report CRUD skills |
| OneLake — Catalog Search | ⭐⭐⭐⭐ Good | — | ✓ | — | Strong cross-workspace discovery |
| OneLake — Shortcuts | ⭐ Critical Gap | GAP | GAP | GAP | Referenced but not skill-covered |
| OneLake — Mirroring | ⭐ Critical Gap | GAP | GAP | GAP | Entirely uncovered |
| Platform — Workspaces | ⭐⭐ Partial | Partial | — | — | Partially via spark-authoring |
| Platform — Capacities | ⭐ Critical Gap | GAP | GAP | GAP | FabricAdmin references but can't execute |
| Platform — Domains | ⭐ Critical Gap | GAP | GAP | GAP | Entirely uncovered |
| Platform — Deployment Pipelines | ⭐ Critical Gap | GAP | GAP | GAP | Only referenced in e2e skill |
| Platform — Git Integration | ⭐ Critical Gap | GAP | GAP | GAP | Entirely uncovered |
| Platform — Monitoring Hub | ⭐ Critical Gap | — | — | GAP | Partially covered by workload ops skills |
| Data Science | ⭐ Critical Gap | GAP | GAP | GAP | Zero dedicated skills |
| Migration — Synapse | ⭐⭐⭐⭐⭐ Excellent | ✓ | — | — | All 6 phases covered |
| Migration — HDInsight | ⭐⭐⭐⭐⭐ Excellent | ✓ | — | — | All 6 phases covered |
| Migration — Databricks | ⭐⭐⭐⭐⭐ Excellent | ✓ | — | — | All 6 phases covered; most detailed |
