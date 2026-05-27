# Plugin Bundles — microsoft/skills-for-fabric

**Inventory date:** 2026-05-27 | **Package version:** 0.3.1

---

## Table of Contents

1. [Overview: The Bundle Strategy](#1-overview-the-bundle-strategy)
2. [Bundle: fabric-skills (Complete)](#2-bundle-fabric-skills-complete)
3. [Bundle: fabric-authoring (Developer)](#3-bundle-fabric-authoring-developer)
4. [Bundle: fabric-consumption (Consumer)](#4-bundle-fabric-consumption-consumer)
5. [Bundle: fabric-operations (Diagnostics)](#5-bundle-fabric-operations-diagnostics)
6. [Why Skills Appear in Multiple Bundles](#6-why-skills-appear-in-multiple-bundles)
7. [Compatibility Files](#7-compatibility-files)
8. [MCP Setup](#8-mcp-setup)
9. [Marketplace Files](#9-marketplace-files)

---

## 1. Overview: The Bundle Strategy

The repository ships **four installable plugin bundles** plus cross-tool compatibility files. The bundle strategy exists to solve a practical usability problem: not every user needs every skill.

A data analyst who queries Fabric Warehouses and Power BI Semantic Models does not need 8 authoring skills cluttering their AI tool's context. A DevOps/SRE engineer diagnosing Spark job failures does not need consumption skills for Dataflows Gen2. A developer building a new Lakehouse from scratch does not need read-only consumption skills competing with authoring skills in the AI assistant's context.

The **three-persona split** — introduced in v0.3.0 — codifies this separation:

| Persona | Bundle | Description (from CHANGELOG v0.3.0) |
|---------|--------|-------------------------------------|
| Developer | `fabric-authoring` | "Developer-oriented skills for REST APIs, CLI automation, notebooks, T-SQL, KQL, Eventstreams, Dataflows Gen2, semantic models, and medallion architecture." |
| Consumer / Analyst | `fabric-consumption` | "Read-only and interactive exploration skills for SQL, Spark/Lakehouse, Power BI semantic models, Eventhouse/KQL, Eventstreams, Dataflows Gen2, and catalog search." |
| Operations / SRE | `fabric-operations` | "Diagnostics-focused bundle for warehouse performance investigation." |
| All personas | `fabric-skills` | Complete bundle. All of the above plus migration skills. |

> **Quote from CHANGELOG.md v0.3.0:**  
> "Plugin installation is now bundle-scoped. Installing `fabric-authoring`, `fabric-consumption`, or `fabric-operations` installs only the skills and resources for that bundle instead of copying the entire repository."

Each bundle is defined by a `plugin.json` manifest located at `plugins/<bundle-name>/.github/plugin/plugin.json`.

---

## 2. Bundle: fabric-skills (Complete)

**Manifest:** `plugins/fabric-skills/.github/plugin/plugin.json`  
**Persona:** All users who want the full set  
**Use case:** Teams with mixed personas, architects who need everything, or any user who prefers a single install

### Install Command

```bash
/plugin install fabric-skills@fabric-collection

# Filtered install (example: only SQL skills)
/plugin install fabric-skills@fabric-collection --filter "sqldw-*"
```

### Full Skill List (23 skills)

| Skill | Category |
|-------|----------|
| `check-updates` | Meta |
| `powerbi-consumption-cli` | Consumption |
| `powerbi-authoring-cli` | Authoring |
| `sqldw-consumption-cli` | Consumption |
| `sqldw-authoring-cli` | Authoring |
| `sqldw-operations-cli` | Operations |
| `spark-consumption-cli` | Consumption |
| `spark-authoring-cli` | Authoring |
| `spark-operations-cli` | Operations |
| `eventhouse-consumption-cli` | Consumption |
| `eventhouse-authoring-cli` | Authoring |
| `eventstream-consumption-cli` | Consumption |
| `eventstream-authoring-cli` | Authoring |
| `activator-consumption-cli` | Consumption |
| `activator-authoring-cli` | Authoring |
| `dataflows-consumption-cli` | Consumption |
| `dataflows-authoring-cli` | Authoring |
| `dataflows-save-as-authoring-cli` | Authoring |
| `search-consumption-cli` | Consumption |
| `databricks-migration` | Migration |
| `synapse-migration` | Migration |
| `hdinsight-migration` | Migration |
| `e2e-medallion-architecture` | E2E |

### Agent List (3 agents)

| Agent | Purpose |
|-------|---------|
| `FabricAdmin.agent.md` | Governance, capacity, security administration |
| `FabricDataEngineer.agent.md` | Cross-workload data engineering |
| `FabricAppDev.agent.md` | Application development on Fabric |

> Note: `FabricMigrationEngineer` is a specialized agent included in the fabric-skills bundle and accessible when migration skills are needed.

### MCP Servers

| MCP Server | Tool | Description |
|------------|------|-------------|
| `PowerBIQuery` | `ExecuteQuery` | HTTP endpoint for executing DAX queries against Power BI Semantic Models interactively |

The `PowerBIQuery` MCP server registration is defined in the root `.mcp.json` file and linked by the bundle manifest. This enables the AI assistant to call the `ExecuteQuery` tool to run live DAX queries during a conversation, rather than generating code for the user to run manually.

### Rationale

`fabric-skills` is the "no-decisions-needed" install: users who don't know yet which workloads they'll be working with, teams onboarding a broad AI assistant, or architects doing holistic Fabric design should use this bundle. It is also the only bundle that includes migration skills.

---

## 3. Bundle: fabric-authoring (Developer)

**Manifest:** `plugins/fabric-authoring/.github/plugin/plugin.json`  
**Persona:** Developers, data engineers, platform engineers who create and manage Fabric items  
**Use case:** CI/CD automation, infrastructure-as-code, notebook authoring, schema design, real-time topology deployment

### Install Command

```bash
/plugin install fabric-authoring@fabric-collection
```

### Skill List (10 skills)

| Skill | Category | Fabric Workload |
|-------|----------|-----------------|
| `check-updates` | Meta | — |
| `sqldw-authoring-cli` | Authoring | Warehouse, SQL Endpoint |
| `spark-authoring-cli` | Authoring | Lakehouse, Notebooks, SJD |
| `eventhouse-authoring-cli` | Authoring | Eventhouse/KQL Database |
| `eventstream-authoring-cli` | Authoring | Eventstream |
| `activator-authoring-cli` | Authoring | Activator/Reflex |
| `powerbi-authoring-cli` | Authoring | Semantic Models |
| `dataflows-authoring-cli` | Authoring | Dataflows Gen2 |
| `dataflows-save-as-authoring-cli` | Authoring | Dataflows Gen1→Gen2 upgrade |
| `e2e-medallion-architecture` | E2E | Cross-workload |

### Agent List (3 agents)

Same as `fabric-skills`: `FabricAdmin`, `FabricDataEngineer`, `FabricAppDev`.

### MCP Servers

**None.** The developer bundle does not include MCP servers — developers use the Fabric REST API directly through `az rest` commands, not live query execution via MCP.

### Target Persona Detail

The developer persona covers users who:
- Create new Fabric workspaces and items (Lakehouses, Warehouses, Notebooks)
- Write and deploy PySpark notebooks via REST API
- Define T-SQL schemas and run `COPY INTO` bulk loads
- Build KQL table schemas and ingestion policies
- Design Eventstream topologies with sources, operators, and destinations
- Configure Activator alert rules
- Deploy Semantic Models from TMDL definitions
- Implement Dataflows Gen2 transformation logic in Power Query M
- Build CI/CD pipelines that use Fabric REST API calls
- Implement Medallion architecture patterns

### Why `e2e-medallion-architecture` Is in the Authoring Bundle

The Medallion architecture skill is an authoring-heavy workflow — it guides users through creating workspaces, Lakehouses, Warehouses, Notebooks, and Pipelines. Although it spans multiple workloads, its primary audience is developers building new Fabric environments. It does not belong in the consumption or operations bundles. For users who also need the read-side companion operations, the `fabric-skills` complete bundle is the right choice.

### Why Migration Skills Are NOT in the Authoring Bundle

Migration skills (`synapse-migration`, `hdinsight-migration`, `databricks-migration`) are intentionally excluded from `fabric-authoring`. Migrations are complex, high-risk, multi-phase workflows with distinct assessment and validation phases. Bundling them with day-to-day authoring would add noise for developers who are not running migrations. Users who need migration skills should install `fabric-skills` (complete bundle) or the `FabricMigrationEngineer` agent.

---

## 4. Bundle: fabric-consumption (Consumer)

**Manifest:** `plugins/fabric-consumption/.github/plugin/plugin.json`  
**Persona:** Data analysts, business users, BI developers, and any user who queries and explores data without modifying it  
**Use case:** Interactive SQL queries, KQL analytics, DAX exploration, dataflow monitoring, catalog discovery

### Install Command

```bash
/plugin install fabric-consumption@fabric-collection
```

### Skill List (9 skills)

| Skill | Category | Fabric Workload |
|-------|----------|-----------------|
| `check-updates` | Meta | — |
| `powerbi-consumption-cli` | Consumption | Semantic Models (DAX, metadata) |
| `sqldw-consumption-cli` | Consumption | Warehouse, SQL Endpoint |
| `spark-consumption-cli` | Consumption | Lakehouse (Livy sessions) |
| `eventhouse-consumption-cli` | Consumption | Eventhouse/KQL Database |
| `eventstream-consumption-cli` | Consumption | Eventstream (topology inspection) |
| `activator-consumption-cli` | Consumption | Activator/Reflex (rule inspection) |
| `dataflows-consumption-cli` | Consumption | Dataflows Gen2 (monitoring) |
| `search-consumption-cli` | Consumption | OneLake Catalog Search |

### Agent List (3 agents)

Same as `fabric-skills`: `FabricAdmin`, `FabricDataEngineer`, `FabricAppDev`.

### MCP Servers

| MCP Server | Tool | Description |
|------------|------|-------------|
| `PowerBIQuery` | `ExecuteQuery` | HTTP endpoint for live DAX query execution against Semantic Models |

The consumer bundle includes the `PowerBIQuery` MCP server because interactive DAX execution is a primary consumer workflow — an analyst asking "what were our top 10 products by revenue last quarter?" benefits from a live DAX query rather than generated code. The MCP server bridges the gap between natural language and executable DAX.

### Target Persona Detail

The consumer persona covers users who:
- Run SQL queries against Fabric Warehouses and Lakehouse SQL Endpoints
- Analyze Delta tables via Livy/PySpark interactive sessions
- Execute KQL queries against Eventhouse databases for time-series analysis
- Query Power BI Semantic Models with DAX
- Inspect Eventstream topology configuration without modifying it
- Audit Activator alert rules and action targets
- Monitor Dataflow Gen2 refresh status and history
- Discover Fabric items across workspaces using catalog search

### Why `search-consumption-cli` Is in the Consumer Bundle (Not Authoring)

`search-consumption-cli` is a read-only, cross-workspace discovery skill — it never creates or modifies items. It belongs naturally in the consumption bundle as a precursor to other consumption workflows: "find which workspace contains the Warehouse named 'SalesGold', then query it." Developers who need it for pre-flight item discovery before authoring operations should install `fabric-skills`.

---

## 5. Bundle: fabric-operations (Diagnostics)

**Manifest:** `plugins/fabric-operations/.github/plugin/plugin.json`  
**Persona:** Operations engineers, SRE teams, data platform on-call engineers who investigate performance and health issues  
**Use case:** Slow query investigation, Spark job failure triage, Livy session health checks, performance diagnostics

### Install Command

```bash
/plugin install fabric-operations@fabric-collection
```

### Skill List (3 skills)

| Skill | Category | Fabric Workload |
|-------|----------|-----------------|
| `check-updates` | Meta | — |
| `sqldw-operations-cli` | Operations | Fabric Warehouse (Query Insights DMVs) |
| `spark-operations-cli` | Operations | Spark Jobs, Livy Sessions, Notebooks (execution health) |

### Agent List (3 agents)

Same as `fabric-skills`: `FabricAdmin`, `FabricDataEngineer`, `FabricAppDev`.

### MCP Servers

**None.** Operations workflows are read-only investigations using CLI tools (`az rest`, `sqlcmd`, REST API polling). No live query MCP server is needed.

### Target Persona Detail

The operations persona covers users who:
- Investigate why a Fabric Warehouse query is running slowly (Query Insights DMVs, active request monitoring)
- Triage failed Spark Job Definition runs (log retrieval, error analysis)
- Diagnose unhealthy Livy sessions (stuck sessions, OOM errors)
- Identify data skew and shuffle-spill bottlenecks in Spark jobs
- Surface Spark Advisor performance recommendations
- Monitor active queries for blocking chains or resource contention

### Why Only 2 Functional Skills?

The small size of `fabric-operations` reflects the current coverage gap (see `05-gaps-and-overlaps.md`): there are no operations skills yet for Eventhouse, Eventstream, Dataflows, Power BI, or platform-level components (Monitoring Hub, Capacities). The two existing operations skills cover the two highest-impact performance investigation scenarios. As new operations skills are added, they will be bundled here.

---

## 6. Why Skills Appear in Multiple Bundles

The complete `fabric-skills` bundle contains all 23 skills; the three persona bundles each contain a subset. Skills appear in both `fabric-skills` and a persona bundle because the persona bundles are subsets, not alternatives — they exist to reduce context noise.

### The Persona-Split Rationale (from Source Material)

The authoring/consumption/operations split originated from a recognition that the three access patterns are used by different people with different mental models:

| Pattern | Mental Model | Primary Action Verbs | Risk Profile |
|---------|-------------|---------------------|--------------|
| Authoring | "I need to build or change something" | create, deploy, alter, configure | Higher — can modify production data |
| Consumption | "I need to find, explore, or query something" | query, list, discover, monitor | Lower — read-only |
| Operations | "Something is broken; I need to diagnose it" | investigate, triage, diagnose, audit | Low — read-only |

Mixing authoring and consumption skills in the same context creates ambiguity for the AI assistant when the user's intent is exploratory: the assistant may incorrectly suggest an authoring operation when the user only wanted to query data. Separating by persona eliminates this ambiguity.

### Overlap Map (Skills in Multiple Bundles)

| Skill | fabric-skills | fabric-authoring | fabric-consumption | fabric-operations |
|-------|:---:|:---:|:---:|:---:|
| `check-updates` | ✓ | ✓ | ✓ | ✓ |
| `spark-authoring-cli` | ✓ | ✓ | — | — |
| `sqldw-authoring-cli` | ✓ | ✓ | — | — |
| `dataflows-authoring-cli` | ✓ | ✓ | — | — |
| `dataflows-save-as-authoring-cli` | ✓ | ✓ | — | — |
| `eventhouse-authoring-cli` | ✓ | ✓ | — | — |
| `eventstream-authoring-cli` | ✓ | ✓ | — | — |
| `activator-authoring-cli` | ✓ | ✓ | — | — |
| `powerbi-authoring-cli` | ✓ | ✓ | — | — |
| `spark-consumption-cli` | ✓ | — | ✓ | — |
| `sqldw-consumption-cli` | ✓ | — | ✓ | — |
| `dataflows-consumption-cli` | ✓ | — | ✓ | — |
| `eventhouse-consumption-cli` | ✓ | — | ✓ | — |
| `eventstream-consumption-cli` | ✓ | — | ✓ | — |
| `activator-consumption-cli` | ✓ | — | ✓ | — |
| `powerbi-consumption-cli` | ✓ | — | ✓ | — |
| `search-consumption-cli` | ✓ | — | ✓ | — |
| `spark-operations-cli` | ✓ | — | — | ✓ |
| `sqldw-operations-cli` | ✓ | — | — | ✓ |
| `e2e-medallion-architecture` | ✓ | ✓ | — | — |
| `synapse-migration` | ✓ | — | — | — |
| `hdinsight-migration` | ✓ | — | — | — |
| `databricks-migration` | ✓ | — | — | — |

---

## 7. Compatibility Files

For AI tools that do not support the GitHub Copilot CLI plugin marketplace, the repository provides root-level compatibility files that are auto-detected by each tool when the repository is opened as a workspace. These files contain equivalent skill knowledge in each tool's expected format.

| File | Tool | Size (approx.) | Format | Detection Mechanism |
|------|------|---------------|--------|---------------------|
| `CLAUDE.md` | Claude Code | ~1,500 lines | Markdown | Auto-loaded from repo root |
| `AGENTS.md` | Codex / Jules / OpenCode | ~80 lines | Markdown | Auto-loaded by OpenAI agents |
| `.cursorrules` | Cursor IDE | ~140 lines | Markdown | Auto-detected from repo root |
| `.windsurfrules` | Windsurf IDE | ~110 lines | Markdown | Auto-detected from repo root |
| `.github/copilot-instructions.md` | GitHub Copilot (contributors) | Varies | Markdown | Loaded by Copilot in-repo context |

### CLAUDE.md

The most comprehensive compatibility file. At ~1,500 lines, it contains the full skill catalog formatted for Claude Code's context-loading mechanism. Claude Code automatically reads `CLAUDE.md` from the repository root when invoked in that directory, giving all skills immediate visibility without any marketplace installation. Contents include: all 23 skill descriptions, authentication patterns, API audiences, tool stack guidance, LRO polling patterns, workspace/item ID discovery conventions, and cross-workload best practices.

### AGENTS.md

A condensed compatibility file (~80 lines) for Codex and Jules (OpenAI's coding agents) and OpenCode. It provides the essential agent/skill catalog in a compact format that fits within these tools' context constraints. Covers the key API patterns and pointers to deeper skill documentation.

### .cursorrules

A Cursor-specific instruction file (~140 lines). Cursor reads `.cursorrules` automatically from the repository root when a user opens the project in Cursor IDE. Contains Fabric-aware coding rules (must/prefer/avoid patterns), key API conventions, and authentication guidance that Cursor incorporates into its code generation context.

### .windsurfrules

A Windsurf-specific instruction file (~110 lines). Windsurf reads `.windsurfrules` from the repository root. Provides the same Fabric context as `.cursorrules` in Windsurf's format.

### .github/copilot-instructions.md

This file is specifically for developers contributing to the `skills-for-fabric` repository itself — not for end users. It contains the structural and naming requirements every new skill must follow, ensuring consistency across the catalog. Contents:
- SKILL.md frontmatter requirements (YAML `name` and `description`)
- Check-updates notice block (mandatory at top of every non-meta skill)
- Critical notes block (workspace/item ID discovery pattern)
- Must/Prefer/Avoid section structure
- Examples section requirements
- Naming convention rules
- Two/three-persona model documentation
- Cross-tool compatibility maintenance reminder

---

## 8. MCP Setup

### What mcp-setup/ Provides

The `mcp-setup/` directory contains tools for registering **external** Fabric MCP servers. It does not contain MCP server implementations. The three files are:

| File | Purpose |
|------|---------|
| `mcp-setup/README.md` | Installation and registration instructions |
| `mcp-setup/mcp-config-template.json` | Sample server configurations for three Fabric MCP endpoints |
| `mcp-setup/register-fabric-mcp.ps1` | PowerShell registration script |
| `mcp-setup/register-fabric-mcp.sh` | Bash registration script |

### mcp-config-template.json

Defines three sample MCP server configurations:

| Server Name | Description | Auth Type |
|-------------|-------------|-----------|
| `fabric` | General-purpose Fabric MCP server | Bearer token |
| `fabric-warehouse` | Warehouse-specific MCP endpoint | Bearer token |
| `fabric-lakehouse` | Lakehouse-specific MCP endpoint | Bearer token |

All use bearer token authentication (`Authorization: Bearer <token>`), acquired via `az account get-access-token`.

### Registration Scripts

Both `register-fabric-mcp.ps1` (PowerShell) and `register-fabric-mcp.sh` (Bash) accept the same parameters:

| Parameter | Description |
|-----------|-------------|
| `ServerUrl` | The URL of the MCP server to register |
| `ServerName` | Display name for the server |
| `AuthType` | Authentication type (currently: `bearer`) |
| `Token` | Bearer token (or token acquisition command) |
| `Tool` | Target AI tool: `copilot`, `claude`, `vscode`, or `all` |

### Why MCP Is Optional

Skills themselves are **self-contained markdown knowledge files** — an AI assistant can follow a skill's guidance to generate and execute CLI commands without any MCP server. MCP servers provide an **execution layer** on top of skills: instead of generating `az rest` commands for the user to copy and run, an MCP-enabled AI assistant can execute queries live during the conversation.

The key distinction:
- **Without MCP:** The AI assistant generates `az rest` or `sqlcmd` commands → user executes them in their terminal → user pastes results back to the AI
- **With MCP:** The AI assistant calls the MCP server's tool directly → results appear inline in the conversation → no copy-paste required

MCP is most valuable for consumption workflows (live queries) and least valuable for authoring workflows (which inherently require the user to review and approve changes before execution).

### Which Bundles Include MCP Servers

| Bundle | MCP Servers |
|--------|-------------|
| `fabric-skills` | `PowerBIQuery` (via root `.mcp.json`) |
| `fabric-authoring` | None |
| `fabric-consumption` | `PowerBIQuery` (via bundle config) |
| `fabric-operations` | None |

The `PowerBIQuery` MCP server is included in the consumption-oriented bundles because interactive DAX execution is a primary consumer workflow. The authoring and operations bundles do not include MCP servers because their workflows are command-generation-oriented (write DDL, run diagnostics), not live-query-oriented.

---

## 9. Marketplace Files

The repository uses two marketplace configuration files — one per AI tool ecosystem that supports marketplace-based plugin installation.

### .github/plugin/marketplace.json (GitHub Copilot CLI)

Used by the GitHub Copilot CLI marketplace (`/plugin marketplace add`, `/plugin install`).

**Contents:**
- Collection name: `fabric-collection`
- Version: `0.3.1`
- Four bundle entries: `fabric-skills`, `fabric-authoring`, `fabric-consumption`, `fabric-operations`
- One legacy alias: `skills-for-fabric` → `fabric-skills` (backward compatibility for users who installed before the bundle split in v0.3.0)

### .claude-plugin/marketplace.json (Claude Code)

Used by the Claude Code marketplace.

**Contents:**
- Same collection name, version, bundle entries, and legacy alias as the Copilot CLI marketplace file
- Format differences to match Claude Code's plugin discovery schema

### Why Both Files Contain the Same Bundle Definitions

The two AI tool ecosystems (GitHub Copilot CLI and Claude Code) use different plugin manifest formats but share the same logical bundle structure. Maintaining both files ensures that users of either tool can install the same persona-scoped bundles with equivalent commands. Updates to the bundle composition (adding a new skill, changing a skill name) must be reflected in both marketplace files to keep the two ecosystems in sync.
