---
name: sqldw-consumption-cli
description: >
  Execute read-only T-SQL queries against Fabric Data Warehouse, Lakehouse SQL Endpoints, and Mirrored Databases
  via CLI. Default skill for any lakehouse data query (row counts, SELECT, filtering, aggregation) unless the user
  explicitly requests PySpark or Spark DataFrames. Use when the user wants to: (1) query warehouse/lakehouse data,
  (2) count rows or explore lakehouse tables, (3) discover schemas/columns, (4) generate T-SQL scripts,
  (5) monitor SQL performance, (6) export results to CSV/JSON.
  Triggers: "warehouse", "SQL query", "T-SQL", "query warehouse", "show warehouse tables",
  "show lakehouse tables", "query lakehouse", "lakehouse table", "how many rows", "count rows",
  "SQL endpoint", "describe warehouse schema", "generate T-SQL script", "warehouse performance",
  "export SQL data", "connect to warehouse", "lakehouse data", "explore lakehouse".
---

> **Update Check — ONCE PER SESSION (mandatory)**
> The first time this skill is used in a session, run the **check-updates** skill before proceeding.
> - **GitHub Copilot CLI / VS Code**: invoke the `check-updates` skill.
> - **Claude Code / Cowork / Cursor / Windsurf / Codex**: compare local vs remote package.json version.
> - Skip if the check was already performed earlier in this session.

> **CRITICAL NOTES**
> 1. To find the workspace details (including its ID) from workspace name: list all workspaces and, then, use JMESPath filtering
> 2. To find the item details (including its ID) from workspace ID, item type, and item name: list all items of that type in that workspace and, then, use JMESPath filtering

# SQL Endpoint Consumption — CLI Skill

## Table of Contents

| Task | Reference | Notes |
|---|---|---|
| Finding Workspaces and Items in Fabric | [COMMON-CLI.md § Finding Workspaces and Items in Fabric](../../common/COMMON-CLI.md#finding-workspaces-and-items-in-fabric) | **Mandatory** to follow (*READ link first*) when you want to find a workspace id by its name or an item id by its name, item type, and workspace id |
| Fabric Topology & Key Concepts | [COMMON-CORE.md § Fabric Topology & Key Concepts](../../common/COMMON-CORE.md#fabric-topology--key-concepts) | Tenant → Capacity → Workspace → Item hierarchy; how to locate items |
| Environment URLs | [COMMON-CORE.md § Environment URLs](../../common/COMMON-CORE.md#environment-urls) | All Fabric service FQDNs (API, OneLake, TDS, XMLA, KQL, Entra) |
| Authentication & Token Acquisition | [COMMON-CORE.md § Authentication & Token Acquisition](../../common/COMMON-CORE.md#authentication--token-acquisition) | Token audiences per workload; wrong audience = 401. Read before any auth issue |
| Core Control-Plane REST APIs | [COMMON-CORE.md § Core Control-Plane REST APIs](../../common/COMMON-CORE.md#core-control-plane-rest-apis) | REST specs for workspace/item CRUD, role assignment, identity provisioning |
| Pagination | [COMMON-CORE.md § Pagination](../../common/COMMON-CORE.md#pagination) | Continuation-token pattern for all list APIs |
| Long-Running Operations (LRO) | [COMMON-CORE.md § Long-Running Operations (LRO)](../../common/COMMON-CORE.md#long-running-operations-lro) | Poll pattern for 202 Accepted responses |
| Rate Limiting & Throttling | [COMMON-CORE.md § Rate Limiting & Throttling](../../common/COMMON-CORE.md#rate-limiting--throttling) ||
| OneLake Data Access | [COMMON-CORE.md § OneLake Data Access](../../common/COMMON-CORE.md#onelake-data-access) | ADLS Gen2 REST API for file operations; requires `storage.azure.com` token, not Fabric token |
| Job Execution | [COMMON-CORE.md § Job Execution](../../common/COMMON-CORE.md#job-execution) | Run notebooks/pipelines/refreshes; use `RunNotebook` not `DefaultJob` |
| Capacity Management | [COMMON-CORE.md § Capacity Management](../../common/COMMON-CORE.md#capacity-management) ||
| Gotchas & Troubleshooting | [COMMON-CORE.md § Gotchas & Troubleshooting](../../common/COMMON-CORE.md#gotchas--troubleshooting) | Common 401/403/404 errors and resolutions |
| Best Practices | [COMMON-CORE.md § Best Practices](../../common/COMMON-CORE.md#best-practices) ||
| Tool Selection Rationale | [COMMON-CLI.md § Tool Selection Rationale](../../common/COMMON-CLI.md#tool-selection-rationale) | Why `az rest` + `curl` + `sqlcmd` — no SDKs needed |
| Authentication Recipes | [COMMON-CLI.md § Authentication Recipes](../../common/COMMON-CLI.md#authentication-recipes) | `az login` flows (interactive, SPN, managed identity, device code) and token acquisition |
| Fabric Control-Plane API via `az rest` | [COMMON-CLI.md § Fabric Control-Plane API via az rest](../../common/COMMON-CLI.md#fabric-control-plane-api-via-az-rest) | **Always pass `--resource https://api.fabric.microsoft.com`** or `az rest` fails |
| Pagination Pattern | [COMMON-CLI.md § Pagination Pattern](../../common/COMMON-CLI.md#pagination-pattern) | Bash loop for continuation-token pagination |
| Long-Running Operations (LRO) Pattern | [COMMON-CLI.md § Long-Running Operations (LRO) Pattern](../../common/COMMON-CLI.md#long-running-operations-lro-pattern) | Reusable `fabric_lro` bash helper for polling |
| OneLake Data Access via `curl` | [COMMON-CLI.md § OneLake Data Access via curl](../../common/COMMON-CLI.md#onelake-data-access-via-curl) | List/read/upload/delete files; use `curl` not `az rest` (different token audience) |
| SQL / TDS Data-Plane Access | [COMMON-CLI.md § SQL / TDS Data-Plane Access](../../common/COMMON-CLI.md#sql--tds-data-plane-access) | `sqlcmd` (Go) install, connect, query, output to CSV |
| Job Execution (CLI) | [COMMON-CLI.md § Job Execution](../../common/COMMON-CLI.md#job-execution) ||
| OneLake Shortcuts | [COMMON-CLI.md § OneLake Shortcuts](../../common/COMMON-CLI.md#onelake-shortcuts) ||
| Capacity Management (CLI) | [COMMON-CLI.md § Capacity Management](../../common/COMMON-CLI.md#capacity-management) ||
| Composite Recipes | [COMMON-CLI.md § Composite Recipes](../../common/COMMON-CLI.md#composite-recipes) | End-to-end bash scripts: find workspace → query data → export |
| Gotchas & Troubleshooting (CLI-Specific) | [COMMON-CLI.md § Gotchas & Troubleshooting (CLI-Specific)](../../common/COMMON-CLI.md#gotchas--troubleshooting-cli-specific) | `az rest` audience errors, shell escaping, token expiry during LRO |
| Quick Reference: `az rest` Template | [COMMON-CLI.md § Quick Reference: az rest Template](../../common/COMMON-CLI.md#quick-reference-az-rest-template) | Copy-paste template for every Fabric REST call |
| Quick Reference: Token Audience / CLI Tool Matrix | [COMMON-CLI.md § Quick Reference: Token Audience ↔ CLI Tool Matrix](../../common/COMMON-CLI.md#quick-reference-token-audience--cli-tool-matrix) | Which `--resource` value + which tool for each Fabric service |
| Item-Type Capability Matrix | [SQLEP-CONSUMPTION-CORE.md § Item-Type Capability Matrix](../../common/SQLEP-CONSUMPTION-CORE.md#item-type-capability-matrix) | **Read first** — shows what's read-only (SQLEP) vs read-write (DW) |
| Connection Fundamentals | [SQLEP-CONSUMPTION-CORE.md § Connection Fundamentals](../../common/SQLEP-CONSUMPTION-CORE.md#connection-fundamentals) | TDS endpoint, port 1433, Entra-only auth, MARS not supported |
| Supported T-SQL Surface Area (Consumption Focus) | [SQLEP-CONSUMPTION-CORE.md § Supported T-SQL Surface Area](../../common/SQLEP-CONSUMPTION-CORE.md#supported-t-sql-surface-area-consumption-focus) | **Read before writing T-SQL** — what's supported and what's not (no FOR XML, no recursive CTEs) |
| Data Types | [SQLEP-CONSUMPTION-CORE.md § Data Types](../../common/SQLEP-CONSUMPTION-CORE.md#data-types) | No `nvarchar`/`datetime`/`money`; use `varchar`/`datetime2`/`decimal` instead |
| Read-Side Objects You Can Create | [SQLEP-CONSUMPTION-CORE.md § Read-Side Objects You Can Create](../../common/SQLEP-CONSUMPTION-CORE.md#read-side-objects-you-can-create) | Views, inline TVFs, scalar UDFs, stored procedures — even on read-only SQLEP |
| Temporary Tables | [SQLEP-CONSUMPTION-CORE.md § Temporary Tables](../../common/SQLEP-CONSUMPTION-CORE.md#temporary-tables) | Use `DISTRIBUTION = ROUND_ROBIN` for INSERT INTO SELECT support |
| Cross-Database Queries | [SQLEP-CONSUMPTION-CORE.md § Cross-Database Queries](../../common/SQLEP-CONSUMPTION-CORE.md#cross-database-queries) | 3-part naming across items in same workspace |
| Security for Consumption | [SQLEP-CONSUMPTION-CORE.md § Security for Consumption](../../common/SQLEP-CONSUMPTION-CORE.md#security-for-consumption) | GRANT/DENY, RLS, CLS, DDM; Viewer role + SQL grants for least privilege |
| Query Labels | [SQLEP-CONSUMPTION-CORE.md § Query Labels](../../common/SQLEP-CONSUMPTION-CORE.md#query-labels) | `OPTION (LABEL = '...')` for tracing in Query Insights |
| Monitoring and Diagnostics | [SQLEP-CONSUMPTION-CORE.md § Monitoring and Diagnostics](../../common/SQLEP-CONSUMPTION-CORE.md#monitoring-and-diagnostics) | DMVs for live state; `queryinsights.*` views for 30-day history |
| Performance: Best Practices and Troubleshooting | [SQLEP-CONSUMPTION-CORE.md § Performance: Best Practices and Troubleshooting](../../common/SQLEP-CONSUMPTION-CORE.md#performance-best-practices-and-troubleshooting) | Statistics, result set caching, data clustering, query writing tips |
| REST API: Refresh SQL Endpoint Metadata | [SQLEP-CONSUMPTION-CORE.md § REST API: Refresh SQL Endpoint Metadata](../../common/SQLEP-CONSUMPTION-CORE.md#rest-api-refresh-sql-endpoint-metadata) | Force metadata sync when SQLEP data is stale after ETL |
| System Catalog Queries (Metadata Exploration) | [SQLEP-CONSUMPTION-CORE.md § System Catalog Queries](../../common/SQLEP-CONSUMPTION-CORE.md#system-catalog-queries-metadata-exploration) | `sys.tables`, `sys.columns`, `sys.views`, `sys.stats` queries |
| Common Consumption Patterns (End-to-End Examples) | [SQLEP-CONSUMPTION-CORE.md § Common Consumption Patterns](../../common/SQLEP-CONSUMPTION-CORE.md#common-consumption-patterns-end-to-end-examples) | Reporting views, cross-DB analytics, temp table staging, performance audit |
| Gotchas and Troubleshooting Reference | [SQLEP-CONSUMPTION-CORE.md § Gotchas and Troubleshooting Reference](../../common/SQLEP-CONSUMPTION-CORE.md#gotchas-and-troubleshooting-reference) | 18 numbered issues with cause and resolution |
| Quick Reference: Consumption Capabilities by Scenario | [SQLEP-CONSUMPTION-CORE.md § Quick Reference: Consumption Capabilities](../../common/SQLEP-CONSUMPTION-CORE.md#quick-reference-consumption-capabilities-by-scenario) | Scenario → recommended approach lookup table |
| Table and Column Metadata | [discovery-queries.md § Table and Column Metadata](references/discovery-queries.md#table-and-column-metadata) | Extended column types, row counts, constraints, FK relationships |
| View and Function Definitions | [discovery-queries.md § View and Function Definitions](references/discovery-queries.md#view-and-function-definitions) | Source SQL for views, functions, procedures + procedure parameters |
| Security Discovery | [discovery-queries.md § Security Discovery](references/discovery-queries.md#security-discovery) | Current user, principals, role memberships, object-level permissions |
| Statistics and Performance Metadata | [discovery-queries.md § Statistics and Performance Metadata](references/discovery-queries.md#statistics-and-performance-metadata) ||
| Cross-Database Discovery | [discovery-queries.md § Cross-Database Discovery](references/discovery-queries.md#cross-database-discovery) | List accessible databases and their tables |
| Bash — Query to CSV | [script-templates.md § Bash — Query to CSV](references/script-templates.md#bash--query-to-csv) ||
| Bash — Parameterized Date Range Export | [script-templates.md § Bash — Parameterized Date Range Export](references/script-templates.md#bash--parameterized-date-range-export) | Uses `sqlcmd -v` for parameterized date filtering |
| Bash — Schema Discovery Report | [script-templates.md § Bash — Schema Discovery Report](references/script-templates.md#bash--schema-discovery-report) | Full schema dump: tables, views, procedures, functions with row counts |
| Bash — Performance Investigation | [script-templates.md § Bash — Performance Investigation](references/script-templates.md#bash--performance-investigation) | Active queries + top 20 slowest + top 10 most frequent |
| PowerShell — Query to CSV | [script-templates.md § PowerShell — Query to CSV](references/script-templates.md#powershell--query-to-csv) ||
| PowerShell — Schema Discovery | [script-templates.md § PowerShell — Schema Discovery](references/script-templates.md#powershell--schema-discovery) ||
| Tool Stack | [SKILL.md § Tool Stack](#tool-stack) | `sqlcmd` (Go) + `az` + `jq`; verify `sqlcmd` before first query |
| Connection | [SKILL.md § Connection](#connection) | Discover FQDN via REST, connect with `sqlcmd -G`, reusable env vars |
| Agentic Exploration ("Chat With My Data") | [SKILL.md § Agentic Exploration](#agentic-exploration-chat-with-my-data) | **Start here** for data exploration: 6-step discover → sample → query workflow |
| Script Generation | [SKILL.md § Script Generation](#script-generation) | Output formatting flags (`-W`, `-s`, `-h`), piped input, parameterized queries |
| Monitoring and Performance | [SKILL.md § Monitoring and Performance](#monitoring-and-performance) | CLI-wrapped monitoring queries (active, slowest, frequent, long-running) |
| Gotchas, Rules, Troubleshooting | [SKILL.md § Gotchas, Rules, Troubleshooting](#gotchas-rules-troubleshooting) | **MUST DO / AVOID / PREFER** checklists + CLI-specific troubleshooting table |
| Agent Integration Notes | [SKILL.md § Agent Integration Notes](#agent-integration-notes) | Copilot CLI and Claude Code/Cowork integration patterns |

---

## Tool Stack

| Tool | Role | Install |
|---|---|---|
| `sqlcmd` (Go) | **Primary**: Execute T-SQL. Standalone binary, no ODBC driver, built-in Entra ID auth via `DefaultAzureCredential`. | `winget install sqlcmd` / `brew install sqlcmd` / `apt-get install sqlcmd` |
| `az` CLI | Auth (`az login`), token acquisition, Fabric REST for endpoint discovery. | Pre-installed in most dev environments |
| `jq` | Parse JSON from `az rest` | Pre-installed or trivial |

**Why sqlcmd (Go)?** Standalone Go binary — no ODBC driver dependency. Supports `ActiveDirectoryDefault` (uses `az login` session automatically). Cross-platform. Machine-parseable output.

> **Agent check** — verify before first SQL operation:
> ```bash
> sqlcmd --version 2>/dev/null || echo "INSTALL: winget install sqlcmd OR brew install sqlcmd"
> ```

---

## Connection

### Discover the SQL Endpoint FQDN

Per [COMMON-CLI.md](../../common/COMMON-CLI.md) Discovering Connection Parameters via REST:

```bash
WS_ID="<workspaceId>"
ITEM_ID="<warehouseOrLakehouseId>"

# Warehouse
az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/warehouses/$ITEM_ID" \
  --query "properties.connectionString" --output tsv

# Lakehouse SQL endpoint
az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/lakehouses/$ITEM_ID" \
  --query "properties.sqlEndpointProperties.connectionString" --output tsv
```

Result: `<uniqueId>.datawarehouse.fabric.microsoft.com`

### Connect with sqlcmd (Go)

```bash
# Interactive session (Entra login via browser if needed)
sqlcmd -S "<endpoint>.datawarehouse.fabric.microsoft.com" -d "<DatabaseName>" -G

# Non-interactive one-shot query
sqlcmd -S "<endpoint>.datawarehouse.fabric.microsoft.com" -d "<DatabaseName>" -G \
  -Q "SELECT TOP 10 * FROM dbo.FactSales"

# Explicit ActiveDirectoryDefault (uses az login session)
sqlcmd -S "<endpoint>.datawarehouse.fabric.microsoft.com" -d "<DatabaseName>" \
  --authentication-method ActiveDirectoryDefault \
  -Q "SELECT TOP 10 * FROM dbo.FactSales"

# Service principal (CI/CD)
SQLCMDPASSWORD="<clientSecret>" \
sqlcmd -S "<endpoint>.datawarehouse.fabric.microsoft.com" -d "<DatabaseName>" \
  --authentication-method ActiveDirectoryServicePrincipal \
  -U "<appId>" \
  -Q "SELECT COUNT(*) FROM dbo.FactSales"
```

### Reusable Connection Variables

```bash
# Set once at script top
FABRIC_SERVER="<endpoint>.datawarehouse.fabric.microsoft.com"
FABRIC_DB="<DatabaseName>"
SQLCMD="sqlcmd -S $FABRIC_SERVER -d $FABRIC_DB -G"

# Use throughout
$SQLCMD -Q "SELECT TOP 5 * FROM dbo.DimProduct"
$SQLCMD -i myscript.sql
```

### PowerShell / Windows CMD

```powershell
# PowerShell
$s = "<endpoint>.datawarehouse.fabric.microsoft.com"; $db = "<DatabaseName>"
sqlcmd -S $s -d $db -G -Q "SELECT TOP 10 * FROM dbo.FactSales"
```
```cmd
:: Windows CMD
set S=<endpoint>.datawarehouse.fabric.microsoft.com
set DB=<DatabaseName>
sqlcmd -S %S% -d %DB% -G -Q "SELECT TOP 10 * FROM dbo.FactSales"
```

---

## Agentic Exploration ("Chat With My Data")

### Schema Discovery Sequence

Run these in order to understand what's in the endpoint. See [references/discovery-queries.md](references/discovery-queries.md) for extended discovery queries.

```bash
# 1. List schemas
$SQLCMD -Q "SELECT schema_name FROM information_schema.schemata ORDER BY schema_name" -W

# 2. List tables and views
$SQLCMD -Q "SELECT table_schema, table_name, table_type FROM information_schema.tables ORDER BY table_schema, table_name" -W

# 3. Columns for a table
$SQLCMD -Q "SELECT column_name, data_type, character_maximum_length, is_nullable FROM information_schema.columns WHERE table_schema='dbo' AND table_name='FactSales' ORDER BY ordinal_position" -W

# 4. Preview rows
$SQLCMD -Q "SELECT TOP 5 * FROM dbo.FactSales" -W

# 5. Row counts
$SQLCMD -Q "SELECT s.name AS [schema], t.name AS [table], SUM(p.rows) AS row_count FROM sys.tables t JOIN sys.schemas s ON t.schema_id=s.schema_id JOIN sys.partitions p ON t.object_id=p.object_id AND p.index_id IN (0,1) GROUP BY s.name, t.name ORDER BY row_count DESC" -W

# 6. Programmability objects (views, functions, procedures)
$SQLCMD -Q "SELECT name, type_desc FROM sys.objects WHERE type IN ('V','FN','IF','P','TF') ORDER BY type_desc, name" -W
```

### Agentic Workflow

1. **Discover** → Run Steps 1–3 to understand available tables/columns.
2. **Sample** → `SELECT TOP 5` on relevant tables.
3. **Formulate** → Write T-SQL using [SQLEP-CONSUMPTION-CORE.md](../../common/SQLEP-CONSUMPTION-CORE.md) Supported T-SQL Surface Area.
4. **Execute** → `$SQLCMD -Q "..."`.
5. **Iterate** → Refine based on results.
6. **Present** → Show results or generate a reusable script (Script Generation section).

---

## Script Generation

### Bash Template

See [references/script-templates.md](references/script-templates.md) for full bash and PowerShell templates.

Key pattern for script generation:

```bash
#!/usr/bin/env bash
set -euo pipefail
FABRIC_SERVER="${FABRIC_SERVER:?Set FABRIC_SERVER env var}"
FABRIC_DB="${FABRIC_DB:?Set FABRIC_DB env var}"
command -v sqlcmd >/dev/null 2>&1 || { echo "ERROR: sqlcmd not found. Install: winget install sqlcmd"; exit 1; }
az account show >/dev/null 2>&1 || { echo "Run 'az login' first."; exit 1; }

sqlcmd -S "$FABRIC_SERVER" -d "$FABRIC_DB" -G \
  -Q "SET NOCOUNT ON; SELECT * FROM dbo.FactSales WHERE SaleDate >= '2025-01-01'" \
  -W -s"," -h-1 -o results.csv
echo "Results written to results.csv"
```

### sqlcmd Output Formatting Flags

| Flag | Purpose | When |
|---|---|---|
| `-W` | Trim trailing spaces | Always |
| `-s","` | Column separator | CSV export |
| `-s"\t"` | Tab separator | TSV export |
| `-h-1` | No headers/dashes | Clean CSV body |
| `-h 1` | Headers, no dashes | CSV with headers |
| `-w 4000` | Line width | Wide tables |
| `-o file` | Output to file | Export |
| `-i file.sql` | Input from file | Complex queries |
| `-F vertical` | One column per row | Exploration |
| `SET NOCOUNT ON;` | Suppress row-affected messages | Always in scripts |

### Piped Input

```bash
# Pipe SQL from stdin
echo "SELECT TOP 5 * FROM dbo.FactSales" | sqlcmd -S "$FABRIC_SERVER" -d "$FABRIC_DB" -G

# Here-doc for multi-statement
cat <<'SQL' | sqlcmd -S "$FABRIC_SERVER" -d "$FABRIC_DB" -G
SET NOCOUNT ON;
SELECT COUNT(*) AS TotalRows FROM dbo.FactSales;
SELECT TOP 3 ProductID, SUM(Amount) AS Total FROM dbo.FactSales GROUP BY ProductID ORDER BY Total DESC;
SQL
```

### Parameterized Queries (sqlcmd Variables)

```bash
sqlcmd -S "$FABRIC_SERVER" -d "$FABRIC_DB" -G \
  -v StartDate="2025-01-01" EndDate="2025-06-30" \
  -Q "SET NOCOUNT ON; SELECT * FROM dbo.FactSales WHERE SaleDate BETWEEN '$(StartDate)' AND '$(EndDate)'" -W
```

---

## Monitoring and Performance

All queries from [SQLEP-CONSUMPTION-CORE.md](../../common/SQLEP-CONSUMPTION-CORE.md) Monitoring and Diagnostics / Performance sections.

```bash
# Active queries
$SQLCMD -Q "SELECT request_id, session_id, command, status, total_elapsed_time/1000 AS elapsed_sec FROM sys.dm_exec_requests WHERE status='running' ORDER BY total_elapsed_time DESC" -W

# Top 20 slowest queries (last 24h)
$SQLCMD -Q "SELECT TOP 20 distributed_statement_id, login_name, label, total_elapsed_time_ms, data_scanned_remote_storage_mb FROM queryinsights.exec_requests_history WHERE start_time >= DATEADD(HOUR,-24,GETUTCDATE()) ORDER BY total_elapsed_time_ms DESC" -W

# Frequently run queries
$SQLCMD -Q "SELECT TOP 10 query_hash, last_query_text, execution_count, median_total_elapsed_time_ms FROM queryinsights.frequently_run_queries ORDER BY execution_count DESC" -W

# Long-running queries
$SQLCMD -Q "SELECT TOP 10 distributed_statement_id, command, total_elapsed_time_ms FROM queryinsights.long_running_queries ORDER BY median_total_elapsed_time_ms DESC" -W

# Kill a stuck session (Admin role)
$SQLCMD -Q "KILL '<distributed_statement_id>'"
```

---

## Gotchas, Rules, Troubleshooting

For full T-SQL/platform gotchas: [SQLEP-CONSUMPTION-CORE.md](../../common/SQLEP-CONSUMPTION-CORE.md) Gotchas and Troubleshooting Reference and [COMMON-CLI.md](../../common/COMMON-CLI.md) Gotchas & Troubleshooting (CLI-Specific).

### MUST DO

- **Always `-d <DatabaseName>`** — FQDN alone is insufficient.
- **Always `-G` or `--authentication-method`** — SQL auth not supported on Fabric.
- **`az login` first** — `ActiveDirectoryDefault` uses az session. No session → cryptic failure.
- **`SET NOCOUNT ON;`** in scripts — suppresses row-count messages that corrupt output.
- **Label queries** with `OPTION (LABEL = 'AGENTCLI_...')` for Query Insights tracing.

### AVOID

- **ODBC sqlcmd** (`/opt/mssql-tools/bin/sqlcmd`) — requires ODBC driver. Use Go version.
- **Omitting `-W`** in scripts — trailing spaces corrupt CSV.
- **DML on SQLEP** — Lakehouse/Mirrored DB endpoints are read-only. DML only on Warehouse.
- **MARS** — not supported. Remove `MultipleActiveResultSets` from connection strings.
- **Hardcoded FQDNs** — discover via REST API (Discover the SQL Endpoint FQDN).

### PREFER

- **`sqlcmd (Go) -G`** over curl+token for SQL queries.
- **`-Q`** (non-interactive exit) for agentic use.
- **Piped input** for multi-statement batches or queries with quotes.
- **`-i file.sql`** for complex queries — avoids shell escaping.
- **`-F vertical`** for exploration of wide tables.
- **Env vars** (`FABRIC_SERVER`, `FABRIC_DB`) for script reuse.
- **`az rest`** for Fabric REST API — use sqlcmd only for T-SQL.

### TROUBLESHOOTING

| Symptom | Cause | Fix |
|---|---|---|
| `Login failed for user '<token-identified principal>'` | Wrong DB name or no access | Verify `-d` matches item name exactly (case-sensitive) |
| `Cannot open server` | Wrong FQDN or network | Re-discover via REST API; check port 1433 |
| `Login timeout expired` | Port 1433 blocked | `nc -zv <endpoint> 1433`; check firewall/VPN |
| `ActiveDirectoryDefault` failure | `az login` expired or wrong tenant | `az login --tenant <tenantId>` |
| Garbled CSV output | Missing `-W` or wrong `-s` | Add `-W -s"," -w 4000` |
| `(N rows affected)` in file | No `SET NOCOUNT ON` | Prepend `SET NOCOUNT ON;` |
| `Invalid object name 'queryinsights...'` | New warehouse < 2 min old | Wait ~2 minutes |
| No rows but data exists | RLS filtering | Check `USER_NAME()`, verify RLS policies |
| `sqlcmd` not found | Go version not installed | `winget install sqlcmd` / `brew install sqlcmd` |

---

## Agent Integration Notes

### GitHub Copilot CLI / GitHub Copilot

- Generate `sqlcmd` one-liners or scripts via `gh copilot suggest -t shell`.
- Ensure generated commands include `-G` and `-d`.
- Use "explain" mode to interpret `sqlcmd` output or errors.

### Claude Code / Cowork

- Use `bash` tool to run `sqlcmd -Q "..."` directly.
- For exploration: run discovery (Schema Discovery Sequence), read results, formulate follow-ups.
- For scripts: produce self-contained `.sh`/`.ps1` using templates (Script Generation section, [references/script-templates.md](references/script-templates.md)).
- Always verify `sqlcmd` availability first.

### Common Agent Pattern

```text
User: "What are the top 10 products by revenue?"
Agent:
1. Discover schema → find relevant tables/columns
2. Sample → SELECT TOP 5
3. Formulate → SELECT TOP 10 ProductName, SUM(Amount) ... GROUP BY ... ORDER BY DESC
4. Execute via sqlcmd -Q
5. Present results
6. Optionally: generate reusable script
```
