# Conventions and Patterns — microsoft/skills-for-fabric

**Inventory date:** 2026-05-27 | **Package version:** 0.3.1

This document describes the cross-cutting conventions that every skill in this repository follows. These patterns are enforced by the SKILL.md authoring standards in `.github/copilot-instructions.md` and are visible in every individual skill file.

---

## Table of Contents

1. [Mandatory Update-Check Pattern](#1-mandatory-update-check-pattern)
2. [Workspace and Item ID Discovery Pattern](#2-workspace-and-item-id-discovery-pattern)
3. [API Audiences](#3-api-audiences)
4. [LRO Polling Pattern](#4-lro-polling-pattern)
5. [Base64 Encoding Rules](#5-base64-encoding-rules)
6. [Tool Stack](#6-tool-stack)
7. [SKILL.md Structure Requirements](#7-skillmd-structure-requirements)
8. [Naming Conventions](#8-naming-conventions)
9. [Two/Three-Persona Model](#9-twothree-persona-model)
10. [Cross-Tool Compatibility Maintenance](#10-cross-tool-compatibility-maintenance)

---

## 1. Mandatory Update-Check Pattern

**Every skill** (except `check-updates` itself) begins with a mandatory update-check block. This ensures users are always prompted to verify they are running the latest version of the skill catalog before following any guidance.

### The Block (verbatim from SKILL.md authoring standards)

```markdown
> **Update Check — ONCE PER SESSION (mandatory)**
> The first time this skill is used in a session, run the **check-updates** skill before proceeding.
> - **GitHub Copilot CLI / VS Code**: invoke the `check-updates` skill
>   (e.g., `/fabric-skills:check-updates`).
> - **Claude Code / Cowork / Cursor / Windsurf / Codex**: read the local `package.json` version,
>   then compare it against the remote version via
>   `git fetch origin main --quiet && git show origin/main:package.json`
>   (or the GitHub API). If the remote version is newer, show the changelog and
>   update instructions.
> - Skip if the check was already performed earlier in this session.
```

### Rationale

Skills contain specific API patterns, command flags, and workarounds that change as the Fabric REST APIs evolve. A user running a skill from an outdated bundle may receive incorrect guidance (e.g., deprecated API endpoints, removed parameters). The weekly check (once per UTC week) balances freshness against the overhead of repeated git fetches.

### Behavior by AI Tool

| Tool | Check Mechanism |
|------|----------------|
| GitHub Copilot CLI | Invoke `check-updates` skill via `/fabric-skills:check-updates` |
| VS Code (Copilot) | Same as Copilot CLI |
| Claude Code | Read local `package.json`, compare with `git show origin/main:package.json` |
| Cursor | Same as Claude Code |
| Windsurf | Same as Claude Code |
| Codex / Jules | Same as Claude Code |

---

## 2. Workspace and Item ID Discovery Pattern

**No skill ever hardcodes a workspace ID or item ID.** All skills use a two-step dynamic discovery pattern:

> **CRITICAL NOTES** (from `.github/copilot-instructions.md`)
> 1. To find the workspace details (including its ID) from workspace name: list all workspaces and, then, use JMESPath filtering
> 2. To find the item details (including its ID) from workspace ID, item type, and item name: list all items of that type in that workspace and, then, use JMESPath filtering

### Step 1: Find Workspace ID from Workspace Name

```bash
# List all workspaces
TOKEN=$(az account get-access-token --resource https://api.fabric.microsoft.com --query accessToken -o tsv)

WORKSPACE_ID=$(az rest \
  --method GET \
  --uri "https://api.fabric.microsoft.com/v1/workspaces" \
  --headers "Authorization=Bearer $TOKEN" \
  --query "value[?displayName=='<WorkspaceName>'].id | [0]" \
  -o tsv)
```

### Step 2: Find Item ID from Workspace ID + Item Type + Item Name

```bash
# List items of a specific type within a workspace
ITEM_ID=$(az rest \
  --method GET \
  --uri "https://api.fabric.microsoft.com/v1/workspaces/$WORKSPACE_ID/items?type=<ItemType>" \
  --headers "Authorization=Bearer $TOKEN" \
  --query "value[?displayName=='<ItemName>'].id | [0]" \
  -o tsv)
```

### Why This Matters

Hardcoded GUIDs in prompts or scripts create brittle workflows that break when:
- A workspace or item is recreated (new GUID)
- The skill is used against a different Fabric tenant
- The item is renamed (GUID stays the same but the hardcoded name no longer matches)

Dynamic discovery also makes skills usable across environments (dev/test/prod) without modification.

### JMESPath vs. jq

Skills use Azure CLI's built-in JMESPath (`--query`) for simple single-value extractions from REST responses. For more complex multi-field transformations or array manipulations, `jq` is used instead (see Tool Stack section).

---

## 3. API Audiences

Different Fabric endpoints require different Azure AD token audiences. Using the wrong audience results in a 401 Unauthorized error. The following table covers all audiences used across the 23 skills:

| Service | Token Audience | `az account get-access-token` flag | Used By |
|---------|---------------|-----------------------------------|---------|
| Fabric REST API (control plane) | `https://api.fabric.microsoft.com` | `--resource https://api.fabric.microsoft.com` | All authoring, consumption, migration skills |
| Power BI REST API | `https://analysis.windows.net/powerbi/api` | `--resource https://analysis.windows.net/powerbi/api` | `powerbi-authoring-cli`, `powerbi-consumption-cli` |
| KQL / Kusto | `kusto.kusto.windows.net` | `--resource kusto.kusto.windows.net` | `eventhouse-authoring-cli`, `eventhouse-consumption-cli` |
| OneLake / ADLS Gen2 Storage | `storage.azure.com` | `--resource storage.azure.com` | `spark-authoring-cli` (file uploads via `curl`) |
| SQL / TDS (Warehouse, SQL Endpoint) | `https://database.windows.net` | `--resource https://database.windows.net` | `sqldw-authoring-cli`, `sqldw-consumption-cli`, `sqldw-operations-cli` |

### Critical Notes on Audience Format

- **KQL audience is not a URL** — it is `kusto.kusto.windows.net` without `https://`. Using the full URL form will fail.
- **KQL Database Query URI** must be discovered dynamically from the Fabric REST API — it is NOT a fixed URL like `https://<name>.kusto.fabric.microsoft.com`. The URI is returned in the Eventhouse item properties.
- **OneLake file uploads** must use `curl` with the `storage.azure.com` token, NOT `az rest`. The Azure Storage REST API does not accept tokens acquired for the Fabric control-plane audience.

### Token Acquisition Pattern

```bash
# Generic pattern used across all skills
TOKEN=$(az account get-access-token \
  --resource <audience> \
  --query accessToken \
  -o tsv)
```

---

## 4. LRO Polling Pattern

Many Fabric REST API operations are **Long-Running Operations (LROs)** that return HTTP 202 Accepted instead of completing synchronously. All skills that trigger LROs follow this polling pattern:

### Identifying an LRO Response

An LRO response returns:
- HTTP status: `202 Accepted`
- Response header: `Location: <polling-url>` (the URL to poll for status)
- Response header: `Retry-After: <seconds>` (suggested polling interval, typically 2–5 seconds)

### LRO Polling Loop

```bash
# 1. Trigger the operation
RESPONSE=$(az rest \
  --method POST \
  --uri "https://api.fabric.microsoft.com/v1/workspaces/$WORKSPACE_ID/items" \
  --headers "Authorization=Bearer $TOKEN" "Content-Type=application/json" \
  --body "$PAYLOAD" \
  --include-response-headers)

# 2. Extract the Location header
LOCATION=$(echo "$RESPONSE" | grep -i "^location:" | awk '{print $2}' | tr -d '\r')

# 3. Poll until operation completes
while true; do
  STATUS_RESPONSE=$(az rest \
    --method GET \
    --uri "$LOCATION" \
    --headers "Authorization=Bearer $TOKEN")
  
  STATUS=$(echo "$STATUS_RESPONSE" | jq -r '.status')
  
  if [ "$STATUS" = "Succeeded" ]; then
    echo "Operation completed successfully"
    break
  elif [ "$STATUS" = "Failed" ]; then
    echo "Operation failed: $(echo "$STATUS_RESPONSE" | jq -r '.error.message')"
    exit 1
  fi
  
  sleep 2
done
```

### When LROs Apply

| Operation Type | LRO? |
|----------------|------|
| Create Fabric item (Lakehouse, Warehouse, Notebook, etc.) | Yes (usually) |
| Update item definition (Notebook cells, Dataflow mashup) | Yes (sometimes) |
| Trigger refresh (Dataflow, Semantic Model) | Yes |
| Run Notebook | Yes |
| KQL Management commands | No (synchronous) |
| KQL Query | No (synchronous) |
| List workspaces/items | No (synchronous) |

### LRO Polling Interval

Skills recommend polling every 2–5 seconds. The `Retry-After` header provides the server's recommended interval, but skills use 2 seconds as a default when the header is absent or when brevity is prioritized.

---

## 5. Base64 Encoding Rules

Several Fabric REST API endpoints accept item definitions (content) as base64-encoded strings embedded in JSON payloads. The encoding rules are consistent across all skills that use them:

### Standard Encoding Command

```bash
# Encode a file
ENCODED=$(base64 -w0 < filename.py)

# Encode an inline string (no trailing newline)
ENCODED=$(echo -n "your content here" | base64 -w0)
```

The `-w0` flag (Linux) or equivalent prevents line-wrapping, producing a single-line base64 string required by the Fabric API.

### On macOS (no -w0 flag)

```bash
ENCODED=$(base64 < filename.py | tr -d '\n')
```

### When Base64 Encoding Is Required

| Skill | Content Encoded |
|-------|----------------|
| `spark-authoring-cli` | Notebook cell content (Python, Scala, SparkR) in definition parts |
| `spark-authoring-cli` | Spark Job Definition configuration files |
| `dataflows-authoring-cli` | Power Query M mashup (`mashup.pq`) — also decoded with `base64 -d` when reading |
| `dataflows-consumption-cli` | Decoded (reading existing Dataflow definitions) |
| `eventhouse-authoring-cli` | Not typically required (KQL commands are sent as text, not encoded) |
| `eventstream-authoring-cli` | Eventstream topology graph definition |
| `eventstream-consumption-cli` | Decoded (reading deployed Eventstream topology) |
| `activator-authoring-cli` | `ReflexEntities.json` definition — **must use Python json.dumps** (see below) |
| `activator-consumption-cli` | Decoded (reading existing Activator definitions) |
| `powerbi-authoring-cli` | TMDL definition parts |

### Special Case: Activator (activator-authoring-cli)

The `activator-authoring-cli` skill contains a mandatory warning about the Activator definition encoding:

> **CRITICAL:** The `ReflexEntities.json` file must be generated using Python's `json.dumps` — NOT shell string interpolation or `echo`. The Activator definition contains nested JSON (conditions, rule bodies, action payloads) that will be silently malformed if constructed via shell escaping. Use:

```python
import json

entities = {
    "sources": [...],
    "rules": [...],
    "actions": [...]
}

# Correct: use json.dumps for proper nested JSON serialization
json_str = json.dumps(entities, separators=(',', ':'))
encoded = base64.b64encode(json_str.encode('utf-8')).decode('utf-8')
```

This is the only skill that mandates Python for serialization rather than shell tooling.

---

## 6. Tool Stack

All skills use a consistent set of CLI tools. The AI assistant is expected to have all of these available in the user's environment.

| Tool | Primary Use | Notes |
|------|-------------|-------|
| `az rest` | All Fabric REST API calls (authoring, consumption, migration) | Part of Azure CLI. Primary tool for Fabric API interactions. Used with `--method`, `--uri`, `--headers`, `--body`, `--query` |
| `jq` | JSON parsing, multi-field extraction, array manipulation | Used when Azure CLI's `--query` JMESPath is insufficient. Must be installed separately. |
| `base64` | Encoding/decoding definition payloads | Available on Linux/macOS natively. On Windows, use PowerShell's `[Convert]::ToBase64String` |
| `curl` | OneLake/ADLS Gen2 file uploads (storage.azure.com audience) | Used instead of `az rest` for Storage API endpoints |
| `sqlcmd` (Go-based) | Executing T-SQL against Fabric Warehouse and SQL Endpoints | The **Go-based** `sqlcmd` (not the legacy .NET `sqlcmd`). Supports Entra token authentication. |
| `python` | Activator JSON serialization; complex nested payload construction | Required only for `activator-authoring-cli`. Python 3.x assumed. |
| `az` | Azure login, token acquisition, subscription management | `az login`, `az account get-access-token`, `az account set` |

### Tool Notes

**`az rest` vs. direct `curl`:**  
`az rest` is preferred over `curl` for all Fabric REST API calls because it automatically handles authentication header injection (using the currently logged-in az session) and JSON output parsing. `curl` is reserved for Storage API endpoints that require the `storage.azure.com` audience, which `az rest` cannot target.

**`sqlcmd` (Go-based):**  
The modern, cross-platform Go-based `sqlcmd` supports Entra token authentication natively via the `--authentication-method` flag, making it the correct tool for connecting to Fabric Warehouse and SQL Endpoints. The legacy .NET `sqlcmd` has limited cross-platform support and different authentication handling.

**`jq` vs. JMESPath:**  
JMESPath (via `az rest --query`) is preferred for simple extractions (get one field, filter one array). `jq` is preferred when: transforming nested objects, extracting multiple fields in one pass, or constructing JSON payloads from shell variables.

---

## 7. SKILL.md Structure Requirements

Every skill file must follow a specific structure enforced by `.github/copilot-instructions.md`. This structure ensures consistency across all 23 skills and all AI tools.

### Required Elements

#### 1. YAML Frontmatter

Every SKILL.md must begin with a YAML frontmatter block containing `name` and `description`:

```yaml
---
name: skill-name-here
description: |
  Action-verb description. Mention specific technologies (SDKs, languages, tools).
  Distinguish from similar skills. Enable accurate skill discovery.
---
```

**Description field guidance:**
- Start with an action verb
- Mention specific technologies (e.g., "PySpark", "T-SQL", "KQL", "Power Query M")
- Distinguish from similar skills (e.g., "read-only" for consumption; "authoring" for create/update)

#### 2. Update Check Notice

Immediately after frontmatter, every non-meta skill must include the multi-line update check blockquote (see Section 1 above).

#### 3. Critical Notes Block

Required in all skills that interact with Fabric workspaces and items:

```markdown
> **CRITICAL NOTES**
> 1. To find the workspace details (including its ID) from workspace name: list all workspaces and,
>    then, use JMESPath filtering
> 2. To find the item details (including its ID) from workspace ID, item type, and item name:
>    list all items of that type in that workspace and, then, use JMESPath filtering
```

#### 4. Must / Prefer / Avoid Sections

Every skill must have structured guidance sections:

```markdown
## Must
- Specific mandatory behaviors (e.g., "Use .create-merge table for idempotent KQL schema deployment")
- Non-negotiable patterns

## Prefer
- Recommended patterns when alternatives exist

## Avoid
- Anti-patterns or dangerous operations to steer away from
```

#### 5. Examples Section

Every skill must include at least one practical example:

```markdown
## Examples

### Example: [scenario title]
[Prompt or code example demonstrating typical usage]
```

Examples should be realistic, runnable, and demonstrate the most common use case for the skill.

---

## 8. Naming Conventions

The naming convention for skills is enforced as a strict taxonomy:

### Skill Name Patterns

| Pattern | Category | Example |
|---------|----------|---------|
| `{endpoint}-authoring-cli` | Developer authoring skills | `sqldw-authoring-cli`, `spark-authoring-cli` |
| `{endpoint}-consumption-cli` | Consumer read-only skills | `sqldw-consumption-cli`, `eventhouse-consumption-cli` |
| `{endpoint}-operations-cli` | Operations/diagnostics skills | `sqldw-operations-cli`, `spark-operations-cli` |
| `e2e-{task-name}` | End-to-end orchestration skills | `e2e-medallion-architecture` |
| `{source}-migration` | Platform migration skills | `synapse-migration`, `databricks-migration` |
| `{persona}` | Cross-endpoint agent files | `FabricDataEngineer`, `FabricAdmin` |

### Endpoint Prefixes

| Prefix | Fabric Workload |
|--------|----------------|
| `spark` | Data Engineering (Lakehouse, Notebooks, SJD, Livy) |
| `sqldw` | Data Warehouse (Warehouse, SQL Endpoint) |
| `dataflows` | Data Factory (Dataflows Gen2) |
| `eventhouse` | Real-Time Intelligence (Eventhouse, KQL Database) |
| `eventstream` | Real-Time Intelligence (Eventstream) |
| `activator` | Real-Time Intelligence (Activator/Reflex) |
| `powerbi` | Business Intelligence (Semantic Models) |
| `search` | OneLake (Catalog Search) |

### Naming Rationale

- The `-cli` suffix indicates that the skill uses CLI tooling (`az rest`, `sqlcmd`, `jq`, etc.) as the primary interface, distinguishing these skills from hypothetical MCP-only or SDK-based skills
- The persona segment (`-authoring-`, `-consumption-`, `-operations-`) is intentionally placed in the middle of the name, making bundle filtering easy (e.g., `--filter "*-authoring-*"`)
- Agent names use PascalCase persona names rather than kebab-case, distinguishing them visually from skill names

### Historical Renames

| Old Name | New Name | Version | Reason |
|----------|----------|---------|--------|
| `spark-diagnostics-cli` | `spark-operations-cli` | v0.2.5 | Aligned with three-category naming convention |
| `sqldw-monitoring-cli` | `sqldw-operations-cli` | v0.2.0 | Aligned with three-category naming convention |

---

## 9. Two/Three-Persona Model

The repository's skill and bundle taxonomy is built around the recognition that different Fabric users have fundamentally different needs and risk tolerances.

### The Three Personas

#### Developer (Authoring) Persona

**Who they are:** Data engineers, platform engineers, BI developers, DevOps/CI-CD engineers

**What they do:**
- Create new Fabric workspaces, items, and schemas
- Deploy Notebooks, Semantic Models, Eventstreams, Dataflows Gen2
- Run infrastructure-as-code automation with the Fabric REST API
- Set up CI/CD pipelines for Fabric artifact deployment
- Build and configure Medallion architecture components

**Risk profile:** Higher — authoring skills can modify production data structures. The AI assistant must be careful to confirm before executing DDL or deployment operations.

**Bundle:** `fabric-authoring`

#### Consumer/Analyst Persona

**What they do:**
- Query Fabric Warehouses with T-SQL SELECT statements
- Analyze Lakehouse Delta tables via Livy/PySpark sessions
- Run DAX queries against Power BI Semantic Models
- Execute KQL time-series queries against Eventhouse databases
- Monitor Dataflow refresh status and history
- Discover Fabric items across workspaces

**Risk profile:** Lower — all consumption skills are read-only. No mutations to Fabric data or item definitions.

**Bundle:** `fabric-consumption`

#### Operations/SRE Persona

**Who they are:** Data platform engineers, SRE teams, on-call engineers

**What they do:**
- Investigate slow Warehouse query performance using Query Insights DMVs
- Triage failed Spark Job Definition runs (error logs, stack traces)
- Diagnose unhealthy Livy sessions (OOM, session stuck, executor failures)
- Surface Spark Advisor performance recommendations
- Monitor active query contention in a Fabric Warehouse

**Risk profile:** Lowest — operations skills are read-only diagnostic workflows. No remediation actions are taken by the skill.

**Bundle:** `fabric-operations`

### The Persona Split in Practice

The split is maintained at both the skill level (distinct SKILL.md files) and the bundle level (distinct `plugin.json` manifests). This ensures:

1. **No context noise:** A consumer analyst installing `fabric-consumption` will never see authoring skills suggesting `CREATE TABLE` when they ask "what tables exist in this warehouse?"
2. **Clear risk boundaries:** Authoring skills are isolated from consumption contexts, reducing accidental mutation
3. **Focused AI context:** Smaller context = more precise, less ambiguous AI responses

### When to Install Multiple Bundles

A user can install multiple persona bundles simultaneously (or install `fabric-skills` for all). Common combinations:

| User Profile | Recommended Bundles |
|-------------|---------------------|
| Data engineer building greenfield Fabric environment | `fabric-authoring` |
| BI analyst querying existing data | `fabric-consumption` |
| On-call platform engineer | `fabric-operations` |
| Full-stack data engineer (build + query + diagnose) | `fabric-skills` |
| Architect designing new Fabric platform | `fabric-skills` |
| Migration project team | `fabric-skills` (includes migration skills) |

---

## 10. Cross-Tool Compatibility Maintenance

### The Compatibility Contract

When a skill's SKILL.md is added or updated, the corresponding change must be reflected in all four compatibility files:

| Compatibility File | Target Tool | What Must Be Updated |
|-------------------|-------------|----------------------|
| `CLAUDE.md` | Claude Code | Add/update skill documentation block |
| `.cursorrules` | Cursor IDE | Add/update relevant rules or patterns |
| `.windsurfrules` | Windsurf IDE | Add/update relevant rules or patterns |
| `AGENTS.md` | Codex / Jules / OpenCode | Add/update skill catalog entry |

Additionally, when a new skill is added to a bundle:
- `plugins/<bundle>/plugin.json` — add skill entry
- `.claude-plugin/marketplace.json` — update bundle skill list (if applicable)
- `.github/plugin/marketplace.json` — update bundle skill list (if applicable)

### Why This Maintenance Burden Exists

The GitHub Copilot CLI plugin marketplace provides a clean installation mechanism for tools that support it, but the four compatibility files are needed for the broader ecosystem. Maintaining them in sync with the skill catalog is manual overhead — there is no automated sync mechanism in the repository at v0.3.1.

### Compatibility File Content Philosophy

The compatibility files are not identical to the SKILL.md files — they are adapted for each tool's format and context-loading mechanism:

- **CLAUDE.md** is the most verbose (~1,500 lines) because Claude Code can load large context files without significant performance degradation
- **AGENTS.md** is the most compact (~80 lines) because OpenAI agents have tighter context budgets
- **.cursorrules** and **.windsurfrules** are intermediate (~110–140 lines) and focus on "rules" (do/don't patterns) rather than full skill documentation

### `.github/copilot-instructions.md` as the Authoritative Source

The `.github/copilot-instructions.md` file is the **source of truth for SKILL.md authoring standards**. Any contributor adding a new skill should read this file before writing the SKILL.md. The critical reminder at the bottom of the instructions file:

> "When modifying skills, ensure compatibility files in the repo root are updated: `CLAUDE.md` for Claude Code, `.cursorrules` for Cursor, `AGENTS.md` for Codex/Jules/OpenCode, `.windsurfrules` for Windsurf."
