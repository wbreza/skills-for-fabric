# Gaps and Overlaps — microsoft/skills-for-fabric

**Inventory date:** 2026-05-27 | **Package version:** 0.3.1

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Critical Gaps (No Coverage)](#2-critical-gaps-no-coverage)
3. [Partial Gaps (Incomplete Coverage)](#3-partial-gaps-incomplete-coverage)
4. [Overlaps (By Design)](#4-overlaps-by-design)
5. [Potential Consolidation Candidates](#5-potential-consolidation-candidates)
6. [Recommended New Skills by Priority](#6-recommended-new-skills-by-priority)

---

## 1. Executive Summary

The `microsoft/skills-for-fabric` repository at v0.3.1 has **strong, well-structured coverage** for the core Fabric data engineering and analytics workloads — Data Warehouse, Data Engineering (Spark/Lakehouse), Dataflows Gen2, Real-Time Intelligence (Eventhouse, Eventstream, Activator), and Power BI Semantic Models. The authoring/consumption/operations split is clean and orthogonal with no meaningful redundancy.

However, significant coverage gaps exist across three tiers:

**Tier 1 — Platform orchestration:** Fabric Pipelines (the primary orchestration mechanism for all data workflows) has zero skill coverage. This is the highest-priority gap because Pipelines are referenced by nearly every other workload but cannot be created, monitored, or diagnosed via any skill.

**Tier 2 — Platform services:** Capacities, Domains, Deployment Pipelines, Git Integration, and the Monitoring Hub have no dedicated skills. The `FabricAdmin` agent is designed for these scenarios but cannot delegate to specific skills — it can only provide general guidance.

**Tier 3 — Emerging workloads:** Data Science (ML experiments, models, Data Agents), Real-Time Dashboards, OneLake Shortcuts, and Mirroring have zero coverage.

**Overlaps are minimal and intentional.** The three-persona split (authoring/consumption/operations) is orthogonal by design. The few apparent overlaps between paired skills (e.g., `eventhouse-authoring-cli` and `eventhouse-consumption-cli`) are not redundancies — they address different access patterns and user personas.

**Recommended new skills:** The fabric-mapping analysis identified 14 candidate skills, grouped into three priority tiers.

---

## 2. Critical Gaps (No Coverage)

The following Fabric components have **no dedicated skill** covering any access pattern (authoring, consumption, or operations). These are complete gaps.

### Gap 1: Pipelines (Data Factory) — SEVERITY: HIGH

| Attribute | Detail |
|-----------|--------|
| **Missing skills** | `pipelines-authoring-cli`, `pipelines-consumption-cli`, `pipelines-operations-cli` |
| **Impact** | HIGH — Pipelines are the primary orchestration layer for all Fabric data workflows |
| **Current state** | `e2e-medallion-architecture` references Pipelines as the Bronze→Silver→Gold orchestration mechanism but provides no Pipeline CRUD or monitoring guidance. Users must use the Fabric portal or construct REST API calls without skill-level guidance. |

Fabric Pipelines support 40+ activity types, scheduling, triggers, parameterization, monitoring via the Monitoring Hub, and lineage tracking. Creating and managing Pipelines is one of the most common Fabric development tasks, and the absence of authoring, consumption, and operations skills for this component is the most significant gap in the entire repository.

**Scope of missing coverage:**
- Pipeline creation (REST API: `POST /workspaces/{id}/items` with type `DataPipeline`)
- Activity configuration (Copy Activity, Notebook Activity, Dataflow Activity, Stored Procedure, etc.)
- Trigger management (scheduled, tumbling window, event-based)
- Parameter bindings and pipeline expressions
- Run monitoring (run history, activity logs, success/failure status)
- Failure triage (diagnose failed activity runs, retry patterns)
- Parameterization and CI/CD patterns for pipeline definitions

### Gap 2: Copy Job — SEVERITY: MEDIUM

| Attribute | Detail |
|-----------|--------|
| **Missing skills** | `copyjob-authoring-cli`, `copyjob-consumption-cli` |
| **Impact** | MEDIUM — Copy Jobs are simplified one-time or scheduled data movement items |
| **Current state** | No coverage. Copy Jobs are distinct from Copy Activities in Pipelines. |

Copy Jobs provide a simplified interface for moving data between sources and destinations without building a full Pipeline. They are commonly used for one-off data loads and simple scheduled transfers.

### Gap 3: Real-Time Dashboards — SEVERITY: MEDIUM

| Attribute | Detail |
|-----------|--------|
| **Missing skills** | `rtdashboard-authoring-cli`, `rtdashboard-consumption-cli` |
| **Impact** | MEDIUM — Real-Time Dashboards are the visualization layer for Eventhouse/KQL data |
| **Current state** | `eventhouse-authoring-cli` and `eventhouse-consumption-cli` cover the underlying data tier (KQL tables, queries) but not the dashboard layer. |

Real-Time Dashboards have their own item type in the Fabric REST API with a distinct definition schema (JSON dashboard configuration, visual tiles, KQL query bindings). Creating and managing Real-Time Dashboards requires knowledge of this schema and the dashboard REST API endpoints, which are not covered by the existing Eventhouse skills.

### Gap 4: Power BI Reports — SEVERITY: MEDIUM

| Attribute | Detail |
|-----------|--------|
| **Missing skills** | `reports-authoring-cli`, `reports-consumption-cli` |
| **Impact** | MEDIUM — For many users, "Power BI" means reports, not semantic models |
| **Current state** | `powerbi-authoring-cli` and `powerbi-consumption-cli` cover Semantic Models only. |

Power BI Reports (both standard `.pbix` interactive reports and programmatically managed reports via the Power BI REST API) are the end-user-facing layer of the BI stack. Operations like creating reports from a Semantic Model, updating report layout, managing report permissions, and embedding reports in applications are common but entirely uncovered.

### Gap 5: Paginated Reports — SEVERITY: LOW

| Attribute | Detail |
|-----------|--------|
| **Missing skills** | `paginated-reports-authoring-cli` |
| **Impact** | LOW — Niche but significant for enterprise operational reporting |
| **Current state** | No coverage. |

Paginated Reports (formerly SQL Server Reporting Services) are critical for pixel-perfect, large-volume data exports. Enterprise customers who migrated from SSRS or PBIRS have no CLI skill guidance for managing paginated report items in Fabric.

### Gap 6: Capacity Management — SEVERITY: MEDIUM

| Attribute | Detail |
|-----------|--------|
| **Missing skills** | `capacity-management-cli` |
| **Impact** | MEDIUM — Capacity is the cost and performance unit for all Fabric workloads |
| **Current state** | `FabricAdmin` agent is designed for capacity scenarios but has no skill to delegate to. |

Fabric Capacity management includes: provisioning capacity (SKU selection, region placement), monitoring capacity utilization (CU seconds consumed per workload), configuring auto-scale policies, pausing/resuming capacity, and understanding capacity throttling behavior. The Fabric REST API has full CRUD support for capacities, but no skill guides these operations.

### Gap 7: Domains — SEVERITY: MEDIUM

| Attribute | Detail |
|-----------|--------|
| **Missing skills** | `domains-authoring-cli` |
| **Impact** | MEDIUM — Domains are the governance hierarchy above workspaces |
| **Current state** | No coverage. Referenced in `FabricAdmin` agent context only. |

Fabric Domains allow organizations to group workspaces by business unit or subject area, enforce governance policies at the domain level, and manage cross-domain access. Creating domains, assigning workspaces to domains, and managing domain-level permissions is an admin workflow with no current skill support.

### Gap 8: Deployment Pipelines — SEVERITY: MEDIUM

| Attribute | Detail |
|-----------|--------|
| **Missing skills** | `deployment-pipelines-authoring-cli`, `deployment-pipelines-consumption-cli` |
| **Impact** | MEDIUM — Deployment Pipelines are the CI/CD mechanism for Fabric items |
| **Current state** | Referenced in `e2e-medallion-architecture` (conceptually) but no REST API guidance provided. |

Fabric Deployment Pipelines enable Dev → Test → Production promotion of Fabric items (Lakehouses, Warehouses, Notebooks, Semantic Models, etc.) with validation gates and rollback. They are essential for enterprise Fabric governance but have no dedicated CLI skill.

### Gap 9: Git Integration — SEVERITY: MEDIUM

| Attribute | Detail |
|-----------|--------|
| **Missing skills** | `git-integration-cli` |
| **Impact** | MEDIUM — Git is the source-control mechanism for Fabric item definitions |
| **Current state** | No coverage. |

Fabric's Git Integration feature allows workspaces to be connected to Azure DevOps or GitHub repositories, with two-way sync of item definitions (Notebooks, Dataflows, Lakehouse schemas, etc.). Setting up Git Integration, syncing workspace changes to Git, resolving conflicts, and managing branch strategies are common developer operations with no CLI skill guidance.

### Gap 10: Monitoring Hub — SEVERITY: MEDIUM

| Attribute | Detail |
|-----------|--------|
| **Missing skills** | `monitoring-hub-cli` |
| **Impact** | MEDIUM — The Monitoring Hub is the unified health dashboard for a workspace |
| **Current state** | `spark-operations-cli` and `sqldw-operations-cli` provide workload-specific diagnostics, but the cross-workload Monitoring Hub view is uncovered. |

The Monitoring Hub surfaces unified activity history, run statuses, and capacity utilization across all Fabric workload types in a workspace. A dedicated CLI skill would enable automated health checks, alerting workflows, and capacity-aware incident investigation that transcend individual workload skills.

### Gap 11: OneLake Shortcuts — SEVERITY: MEDIUM

| Attribute | Detail |
|-----------|--------|
| **Missing skills** | `shortcuts-authoring-cli`, `shortcuts-consumption-cli` |
| **Impact** | MEDIUM — Shortcuts enable zero-copy cross-Lakehouse and external-storage access |
| **Current state** | Shortcuts are referenced as a recommended pattern in migration and authoring skills but have no dedicated CRUD skill. |

OneLake Shortcuts allow a Lakehouse to access data in another Lakehouse, an external ADLS Gen2 account, an S3 bucket, or a Google Cloud Storage bucket without copying data. Creating, managing, validating, and deleting shortcuts via the Fabric REST API is a common infrastructure operation with no dedicated skill.

### Gap 12: OneLake Mirroring — SEVERITY: MEDIUM

| Attribute | Detail |
|-----------|--------|
| **Missing skills** | `mirroring-authoring-cli`, `mirroring-consumption-cli` |
| **Impact** | MEDIUM — Mirroring enables continuous replication from external databases into OneLake-backed Delta tables |
| **Current state** | Entirely uncovered. |

Fabric Mirroring replicates data from Azure SQL Database, Azure Cosmos DB, Snowflake, and other sources into OneLake as Delta Parquet tables, enabling Fabric analytics without data movement. Setting up mirroring, configuring included tables, monitoring sync health, and handling sync failures are important operations with no current skill support.

### Gap 13: Data Agents — SEVERITY: MEDIUM

| Attribute | Detail |
|-----------|--------|
| **Missing skills** | `data-agents-authoring-cli`, `data-agents-consumption-cli` |
| **Impact** | MEDIUM — Data Agents are the AI-native access layer for Fabric data |
| **Current state** | Mentioned in compatibility files (`AGENTS.md`, `CLAUDE.md`) but no dedicated skills. |

Fabric Data Agents are conversational AI interfaces over Fabric data sources (Warehouses, Lakehouses, KQL Databases, Semantic Models). Creating a Data Agent involves configuring data source connections, defining the agent's schema context, and evaluating agent quality with the Data Agent Evaluation SDK. As AI-native data access becomes a primary Fabric usage pattern, this gap becomes increasingly significant.

### Gap 14: ML Models and Experiments — SEVERITY: MEDIUM

| Attribute | Detail |
|-----------|--------|
| **Missing skills** | `ml-models-authoring-cli`, `ml-experiments-cli` |
| **Impact** | MEDIUM — The Data Science workload is entirely uncovered |
| **Current state** | `databricks-migration` briefly covers MLflow→Fabric patterns in migration context, but no standalone Data Science skills exist. |

Fabric Data Science includes MLflow-compatible experiment tracking, model versioning and registration, and model scoring via Spark. For organizations using Fabric for machine learning alongside data engineering, there is no CLI skill guidance for the Data Science workload.

---

## 3. Partial Gaps (Incomplete Coverage)

These components have some coverage but are missing one or more tiers.

### Partial Gap 1: Lakehouse Storage Management

| Current Coverage | `spark-authoring-cli` (creation only) |
|---|---|
| **Missing** | No consumption/monitoring skill for storage quotas, retention, or cleanup |

`spark-authoring-cli` can create Lakehouses and upload files, but there is no guidance for storage lifecycle management: monitoring storage consumption, setting retention policies for Delta tables, cleaning up orphaned Delta log files, or managing VACUUM operations. These operations use a combination of Spark SQL (`VACUUM`, `DESCRIBE DETAIL`) and the Fabric REST API.

### Partial Gap 2: Spark Configuration and Pool Management

| Current Coverage | `spark-authoring-cli` (per-notebook Spark config in cells) |
|---|---|
| **Missing** | No skill for workspace-level Spark pool sizing, custom pool creation, SKU selection |

Spark notebooks can include `%%configure` magic cells to set per-session Spark configuration. However, workspace-level Spark pool management (creating custom pools, configuring pool sizes, managing Spark environments at scale) is not covered by any skill.

### Partial Gap 3: Authentication Governance

| Current Coverage | All skills include `az login` prerequisites |
|---|---|
| **Missing** | No centralized Entra ID governance skill: service principal setup, MFA policy, conditional access |

All skills assume that `az login` succeeds and produces a valid token. There is no skill for setting up Service Principal authentication for CI/CD pipelines, configuring Managed Identity for Fabric items, or troubleshooting Entra ID policy issues that block token acquisition.

### Partial Gap 4: Cross-Workload Observability

| Current Coverage | `spark-operations-cli` (Spark), `sqldw-operations-cli` (Warehouse) |
|---|---|
| **Missing** | No unified monitoring skill; no ops skills for Eventhouse, Eventstream, Dataflows, Power BI |

The two existing operations skills provide workload-specific diagnostics for Spark and Warehouse. However, there is no cross-workload observability skill that provides a unified health view, and the majority of workloads (Eventhouse, Eventstream, Activator, Dataflows, Power BI) lack dedicated operations skills.

### Partial Gap 5: Dataflows Gen2 Operations

| Current Coverage | `dataflows-consumption-cli` (refresh status and history) |
|---|---|
| **Missing** | No dedicated operations skill for systematic refresh failure diagnosis, retry strategies |

The consumption skill surfaces refresh history and status, but systematic operations workflows (e.g., "find all Dataflows that failed in the last 7 days, categorize failure reasons, recommend retry strategies") are not covered.

---

## 4. Overlaps (By Design)

The fabric-mapping analysis found **no meaningful redundancies** in the current skill catalog. The apparent overlaps between paired authoring/consumption skills are intentional and orthogonal:

| Skill Pair | Apparent Overlap | Why It Is Intentional |
|-----------|-----------------|----------------------|
| `sqldw-authoring-cli` / `sqldw-consumption-cli` | Both use T-SQL against Warehouse/SQL Endpoint | Different personas and verbs: schema design vs. ad-hoc analytics. Authoring allows DDL+DML; consumption is SELECT-only. |
| `eventhouse-authoring-cli` / `eventhouse-consumption-cli` | Both interact with KQL Database | Schema management + ingestion setup vs. KQL queries + time-series analysis. Different API endpoints (mgmt vs. query). |
| `eventstream-authoring-cli` / `eventstream-consumption-cli` | Both handle Eventstream topology | Create/deploy graph topology vs. decode/inspect deployed topology. Different verbs (POST vs. GET + decode). |
| `spark-authoring-cli` / `spark-consumption-cli` | Both work with Lakehouses and Spark | Persistent REST-managed notebooks vs. ad-hoc Livy interactive sessions. Different access patterns and APIs. |
| `activator-authoring-cli` / `activator-consumption-cli` | Both touch ReflexEntities.json | Create/configure alert rules vs. read/audit alert rules. Write path vs. read path. |
| `dataflows-authoring-cli` / `dataflows-consumption-cli` | Both access Dataflow definitions | Update mashup + trigger refresh vs. decode + inspect definition + monitor history. Different intents. |

**Quote from fabric-mapping report:**
> "The three-persona split (authoring/consumption/operations) is orthogonal by design — no redundancy. The apparent pairings are not overlaps; they address different access patterns and user personas."

---

## 5. Potential Consolidation Candidates

The fabric-mapping analysis identified three skills that could theoretically be consolidated but are intentionally kept separate:

### `search-consumption-cli` — Could be folded into other consumption skills

`search-consumption-cli` searches for items across all workloads and workspaces. It could theoretically be merged into each workload's consumption skill (e.g., "find Warehouses" as part of `sqldw-consumption-cli`). 

**Why it should remain standalone:** Cross-workspace discovery is a distinct UX pattern — the user does not yet know which workspace to look in. A standalone search skill is useful before any workload-specific skill is invoked. Merging it would add noise to every consumption skill.

### `check-updates` — Could be merged into every skill

The update-check logic appears at the top of every skill. It could be inlined rather than a separate skill.

**Why it should remain standalone:** Session-level bootstrap logic is easier to maintain as a single canonical skill. Changes to the update-check behavior need to be made in one place. Inlining would require updating 22+ SKILL.md files for every change.

### Migration skills — Could be merged into one `migration-cli` skill

All three migration skills follow the same 6-phase framework and have similar structures.

**Why they should remain separate:** Source-platform-specific logic is substantial and distinct: `dbutils` vs. `mssparkutils` vs. HiveContext have completely different migration patterns. A single merged skill would be difficult to navigate and would require complex conditional branching. Separate skills allow each to be installed independently and keep the context focused on one source platform.

---

## 6. Recommended New Skills by Priority

The following new skills are recommended based on the gap analysis. Priority is based on: (1) number of users impacted, (2) whether the gap blocks existing agent scenarios, and (3) API surface complexity.

### Priority 1 — High Impact, Frequently Needed

| Skill Name | Description | Gap It Closes |
|------------|-------------|---------------|
| `pipelines-authoring-cli` | Create, update, trigger, and manage Fabric Pipelines (activities, scheduling, parameterization, CI/CD) | Gap 1 (Pipelines authoring) |
| `pipelines-consumption-cli` | Monitor pipeline runs, view activity logs, trace lineage, inspect trigger history | Gap 1 (Pipelines consumption) |
| `pipelines-operations-cli` | Diagnose failed activity runs, investigate retry behavior, triage slow pipeline executions | Gap 1 (Pipelines operations) |
| `capacity-management-cli` | Provision Fabric capacities, select SKUs, monitor CU utilization, configure auto-scale, pause/resume | Gap 6 (Capacity management) |
| `monitoring-hub-cli` | Unified workspace health dashboard, cross-workload run history, capacity-aware incident investigation | Gap 10 (Monitoring Hub) |

### Priority 2 — Medium Impact, Specialized

| Skill Name | Description | Gap It Closes |
|------------|-------------|---------------|
| `reports-authoring-cli` | Create and manage Power BI Reports via REST API; report layout, visuals, embedding | Gap 4 (Power BI Reports authoring) |
| `real-time-dashboards-cli` | Create and manage Real-Time Dashboards (KQL-backed visual tiles, auto-refresh, tile layout) | Gap 3 (Real-Time Dashboards) |
| `mirroring-authoring-cli` | Set up Mirrored databases (Azure SQL, Cosmos DB, Snowflake→Fabric), configure tables, monitor sync health | Gap 12 (OneLake Mirroring) |
| `shortcuts-authoring-cli` | Create, manage, and validate OneLake Shortcuts (cross-Lakehouse, ADLS Gen2, S3, GCS) | Gap 11 (OneLake Shortcuts) |
| `git-integration-cli` | Configure workspace Git binding (Azure DevOps / GitHub), sync changes, resolve conflicts, manage branches | Gap 9 (Git Integration) |

### Priority 3 — Lower Impact, Niche or Emerging

| Skill Name | Description | Gap It Closes |
|------------|-------------|---------------|
| `paginated-reports-authoring-cli` | Create, manage, and deploy Paginated Reports (SSRS-compatible) in Fabric | Gap 5 (Paginated Reports) |
| `domains-authoring-cli` | Create Fabric Domains, assign workspaces to domains, manage domain-level governance policies | Gap 7 (Domains) |
| `ml-models-authoring-cli` | Create and manage MLflow experiments, model registry, scoring runs in Fabric Data Science | Gap 14 (ML models) |
| `data-agents-authoring-cli` | Create and configure Fabric Data Agents with data source bindings, schema context, and RAG patterns | Gap 13 (Data Agents) |
