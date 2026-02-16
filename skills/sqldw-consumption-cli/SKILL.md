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

> **Finding workspaces or items in Fabric (mandatory)**
> Whenever trying to find an item or workspace in Fabric,  **Read prereq knowledge (mandatory) -- do not assume you know the APIs before reading**
> Read these companion documents — they contain the foundational context this skill depends on:
> - [COMMON-CORE.md](../../common/COMMON-CORE.md) — Fabric REST API patterns, authentication, token audiences, item discovery.
> - [COMMON-CLI.md](../../common/COMMON-CLI.md) — `az rest`, `az login`, token acquisition, Fabric REST via CLI.


## Prerequisite Knowledge
> **Read prereq knowledge (mandatory) -- do not assume you know the APIs before reading**
Read these companion documents — they contain the foundational context this skill depends on:

- [COMMON-CORE.md](../../common/COMMON-CORE.md) — Fabric REST API patterns, authentication, token audiences, item discovery.
- [COMMON-CLI.md](../../common/COMMON-CLI.md) — `az rest`, `az login`, token acquisition, Fabric REST via CLI.
- [SQLEP-CONSUMPTION-CORE.md](../../common/SQLEP-CONSUMPTION-CORE.md) — Full T-SQL surface area: SELECT, views, functions, procedures, temp tables, security, DMVs, Query Insights, performance, troubleshooting.

This skill adds: **how to invoke** all consumption scenarios from an agentic terminal using the lowest-footprint tools.

# SQL Endpoint Consumption — CLI Skill

---

## 0. Tool Stack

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


## 1. Connection

### 1.1 Discover the SQL Endpoint FQDN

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

### 1.2 Connect with sqlcmd (Go)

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

### 1.3 Reusable Connection Variables

```bash
# Set once at script top
FABRIC_SERVER="<endpoint>.datawarehouse.fabric.microsoft.com"
FABRIC_DB="<DatabaseName>"
SQLCMD="sqlcmd -S $FABRIC_SERVER -d $FABRIC_DB -G"

# Use throughout
$SQLCMD -Q "SELECT TOP 5 * FROM dbo.DimProduct"
$SQLCMD -i myscript.sql
```

### 1.4 PowerShell / Windows CMD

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

## 2. Agentic Exploration ("Chat With My Data")

### 2.1 Schema Discovery Sequence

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

### 2.2 Agentic Workflow

1. **Discover** → Run Steps 1–3 to understand available tables/columns.
2. **Sample** → `SELECT TOP 5` on relevant tables.
3. **Formulate** → Write T-SQL using [SQLEP-CONSUMPTION-CORE.md](../../common/SQLEP-CONSUMPTION-CORE.md) Supported T-SQL Surface Area.
4. **Execute** → `$SQLCMD -Q "..."`.
5. **Iterate** → Refine based on results.
6. **Present** → Show results or generate a reusable script (Script Generation section).

---

## 3. Script Generation

### 3.1 Bash Template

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

### 3.2 sqlcmd Output Formatting Flags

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

### 3.3 Piped Input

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

### 3.4 Parameterized Queries (sqlcmd Variables)

```bash
sqlcmd -S "$FABRIC_SERVER" -d "$FABRIC_DB" -G \
  -v StartDate="2025-01-01" EndDate="2025-06-30" \
  -Q "SET NOCOUNT ON; SELECT * FROM dbo.FactSales WHERE SaleDate BETWEEN '$(StartDate)' AND '$(EndDate)'" -W
```

---

## 4. Monitoring and Performance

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

## 5. Gotchas, Rules, Troubleshooting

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

## 6. Agent Integration Notes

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
