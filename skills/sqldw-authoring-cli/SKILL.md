---
name: sqldw-authoring-cli
description: >
  Execute authoring T-SQL (DDL, DML, data ingestion, transactions, schema changes) against Microsoft Fabric
  Data Warehouse and SQL endpoints from agentic CLI environments. Use when the user wants to: (1) create/alter/drop
  tables from terminal, (2) insert/update/delete/merge data via CLI, (3) run COPY INTO or OPENROWSET ingestion,
  (4) manage transactions or stored procedures, (5) perform schema evolution, (6) use time travel or snapshots,
  (7) generate ETL/ELT shell scripts, (8) create views/functions/procedures on Lakehouse SQLEP. Triggers:
  "create table in warehouse", "insert data via T-SQL", "load from ADLS", "COPY INTO", "run ETL with T-SQL", "alter warehouse table", "upsert with T-SQL", "merge into warehouse",
  "create T-SQL procedure", "warehouse time travel", "recover deleted warehouse data", "create warehouse schema", "deploy warehouse", "transaction
  conflict", "snapshot isolation error".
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

# SQL Endpoint Authoring — CLI Skill

## Prerequisite Knowledge

Read these companion documents — they contain the foundational context this skill depends on:

- [COMMON-CORE.md](../../common/COMMON-CORE.md) — Fabric REST API patterns, authentication, token audiences, item discovery. Use Catalog Search API (Cross-Workspace Item Discovery) to find artifacts by name across workspaces.
- [COMMON-CLI.md](../../common/COMMON-CLI.md) — `az rest`, `az login`, token acquisition, Fabric REST via CLI. See Catalog Search (Cross-Workspace Item Discovery) for CLI recipes.
- [SQLEP-AUTHORING-CORE.md](../../common/SQLEP-AUTHORING-CORE.md) — Full authoring T-SQL surface: DDL, DML, COPY INTO, OPENROWSET, transactions, stored procedures, schema evolution, IDENTITY, time travel, snapshots, CI/CD, gotchas.

Also reference:
- [SQLEP-CONSUMPTION-CORE.md](../../common/SQLEP-CONSUMPTION-CORE.md) — Read-side patterns (SELECT, views, security, DMVs, monitoring, performance). All consumption material applies to authoring too.

This skill adds: **how to invoke** all authoring scenarios from an agentic terminal using the lowest-footprint tools.

---

## 0. Tool Stack and Authoring Scope

| Tool | Role | Install |
|---|---|---|
| `sqlcmd` (Go) | **Primary**: Execute DDL/DML T-SQL. Standalone binary, no ODBC, built-in Entra ID auth. | `winget install sqlcmd` / `brew install sqlcmd` / `apt-get install sqlcmd` |
| `az` CLI | Auth (`az login`), token acquisition, Fabric REST for endpoint discovery, snapshot management. | Pre-installed in most dev environments |
| `jq` | Parse JSON from `az rest` | Pre-installed or trivial |

> **Agent check** — verify before first operation:
> ```bash
> sqlcmd --version 2>/dev/null || echo "INSTALL: winget install sqlcmd OR brew install sqlcmd"
> ```

### Authoring Scope by Item Type

| Capability | Warehouse (DW) | Lakehouse/Mirrored DB SQLEP |
|---|---|---|
| Table DDL (CREATE/ALTER/DROP) | ✅ | ❌ |
| DML (INSERT/UPDATE/DELETE/MERGE) | ✅ | ❌ |
| COPY INTO, OPENROWSET (ingest) | ✅ | OPENROWSET read-only |
| Transactions | ✅ | ❌ |
| Time travel, snapshots | ✅ | ❌ |
| CREATE VIEW/FUNCTION/PROCEDURE | ✅ | ✅ |
| CREATE SCHEMA | ✅ | ✅ |

---

## 1. Connection

Identical to [sqldw-consumption-cli](../sqldw-consumption-cli/SKILL.md) Connection section. Use the same connection patterns:

```bash
# Reusable connection variables (set once)
FABRIC_SERVER="<endpoint>.datawarehouse.fabric.microsoft.com"
FABRIC_DB="<WarehouseName>"
SQLCMD="sqlcmd -S $FABRIC_SERVER -d $FABRIC_DB -G"

# Verify connectivity
$SQLCMD -Q "SELECT DB_NAME() AS [database], USER_NAME() AS [user]" -W
```

Discover the FQDN via REST API — see [COMMON-CLI.md](../../common/COMMON-CLI.md) Discovering Connection Parameters via REST or [sqldw-consumption-cli](../sqldw-consumption-cli/SKILL.md) Discover the SQL Endpoint FQDN.

---

## 2. Table DDL via CLI (DW Only)

For full DDL patterns (CREATE, CTAS, ALTER, sp_rename, constraints), see [SQLEP-AUTHORING-CORE.md](../../common/SQLEP-AUTHORING-CORE.md) Table DDL.

```bash
# CREATE TABLE
$SQLCMD -Q "
CREATE TABLE dbo.FactSales (
    SaleID bigint NOT NULL,
    ProductID int NOT NULL,
    SaleDate date NOT NULL,
    Amount decimal(19,4) NOT NULL
)"

# CTAS with explicit types (preferred for populated tables)
$SQLCMD -Q "
CREATE TABLE dbo.FactSales_2024 AS
SELECT SaleID, CAST(Amount AS decimal(19,2)) AS Amount
FROM dbo.FactSales WHERE SaleDate >= '2024-01-01'"

# ALTER TABLE — add column / DROP TABLE
$SQLCMD -Q "ALTER TABLE dbo.FactSales ADD Region varchar(50) NULL"
$SQLCMD -Q "DROP TABLE IF EXISTS dbo.StagingTable"
```

---

## 3. DML via CLI (DW Only)

For full DML patterns (INSERT...SELECT, UPDATE with JOIN, DELETE, upsert via DELETE+INSERT), see [SQLEP-AUTHORING-CORE.md](../../common/SQLEP-AUTHORING-CORE.md) DML Operations.

```bash
# INSERT...SELECT (preferred for bulk)
$SQLCMD -Q "
INSERT INTO dbo.FactSales (SaleID, ProductID, SaleDate, Amount)
SELECT SaleID, ProductID, SaleDate, Amount
FROM dbo.StagingTable WHERE IsValid = 1"

# Upsert (production-safe: DELETE + INSERT) — use -i for multi-statement
$SQLCMD -i upsert.sql

# TRUNCATE (fast, preserves history — use instead of DELETE FROM)
$SQLCMD -Q "TRUNCATE TABLE dbo.StagingTable"
```

See [references/authoring-script-templates.md](references/authoring-script-templates.md) for full upsert script with retry logic.

---

## 4. Data Ingestion via CLI (DW Only)

For full ingestion patterns (COPY INTO options, OPENROWSET + CTAS, OneLake sources), see [SQLEP-AUTHORING-CORE.md](../../common/SQLEP-AUTHORING-CORE.md) Data Ingestion.

```bash
# Parquet from ADLS Gen2 (uses caller's Entra ID credentials)
$SQLCMD -Q "
COPY INTO dbo.FactSales
FROM 'https://storageacct.dfs.core.windows.net/container/sales/*.parquet'
WITH (FILE_TYPE = 'PARQUET')"

# CSV with options
$SQLCMD -Q "
COPY INTO dbo.FactSales
FROM 'https://storageacct.dfs.core.windows.net/container/sales/*.csv'
WITH (FILE_TYPE = 'CSV', FIRSTROW = 2, FIELDTERMINATOR = ',', ROWTERMINATOR = '\n')"

# OPENROWSET + CTAS (transform-on-ingest)
$SQLCMD -Q "
CREATE TABLE dbo.CleanData AS
SELECT id, UPPER(country) AS Country, CAST(amount AS decimal(19,4)) AS Amount
FROM OPENROWSET(BULK 'https://storageacct.dfs.core.windows.net/container/raw/*.parquet') AS raw
WHERE amount > 0"
```

See [references/authoring-script-templates.md](references/authoring-script-templates.md) for full ingestion script templates.

---

## 5. Transactions via CLI (DW Only)

For full transaction patterns (TRY/CATCH, retry on snapshot conflicts), see [SQLEP-AUTHORING-CORE.md](../../common/SQLEP-AUTHORING-CORE.md) Transactions.

Multi-statement transactions require input files (GO separators needed between batch-scoped statements).

```bash
# Simple transaction via piped input
cat <<'SQL' | sqlcmd -S "$FABRIC_SERVER" -d "$FABRIC_DB" -G
BEGIN TRANSACTION;
INSERT INTO dbo.FactSales SELECT * FROM dbo.StagingTable WHERE IsValid = 1;
DELETE FROM dbo.StagingTable WHERE IsValid = 1;
COMMIT TRANSACTION;
SQL

# Transaction with TRY/CATCH via input file
sqlcmd -S "$FABRIC_SERVER" -d "$FABRIC_DB" -G -i etl_load.sql
```

For retry scripts handling error 24556/24706, see [references/authoring-script-templates.md](references/authoring-script-templates.md).

---

## 6. Schema Evolution via CLI (DW Only)

For full schema evolution patterns (add/drop/rename columns, CTAS type-change workaround), see [SQLEP-AUTHORING-CORE.md](../../common/SQLEP-AUTHORING-CORE.md) Schema Evolution.

```bash
# Add nullable column (fast metadata op)
$SQLCMD -Q "ALTER TABLE dbo.FactSales ADD Region varchar(50) NULL"

# Drop column (April 2025+)
$SQLCMD -Q "ALTER TABLE dbo.FactSales DROP COLUMN Region"

# Change column type (CTAS workaround — ALTER COLUMN not supported)
$SQLCMD -i schema_migrate.sql
```

See [references/authoring-script-templates.md](references/authoring-script-templates.md) for the full schema migration script template.

> **Warning**: CTAS + rename loses time-travel history and security. Re-apply GRANT/DENY after swap.

---

## 7. Stored Procedures and Programmability via CLI

For full procedure patterns, see [SQLEP-AUTHORING-CORE.md](../../common/SQLEP-AUTHORING-CORE.md) Stored Procedures (Authoring Patterns).

```bash
# Create procedure (use -i for multi-statement with GO)
sqlcmd -S "$FABRIC_SERVER" -d "$FABRIC_DB" -G -i create_sp.sql

# Execute procedure
$SQLCMD -Q "EXEC dbo.sp_LoadFactSales @BatchDate = '2025-06-15'"

# Create view on Lakehouse SQLEP (read-only endpoint — views/funcs/procs allowed)
sqlcmd -S "$LAKEHOUSE_SERVER" -d "$LAKEHOUSE_DB" -G -i create_views.sql
```

For procedure creation templates, see [references/authoring-script-templates.md](references/authoring-script-templates.md).

---

## 8. Time Travel and Recovery via CLI (DW Only)

For full time travel and snapshot patterns, see [SQLEP-AUTHORING-CORE.md](../../common/SQLEP-AUTHORING-CORE.md) Time Travel and Warehouse Snapshots.

```bash
# Query data as it existed at a specific time (UTC)
$SQLCMD -Q "
SELECT * FROM dbo.FactSales
OPTION (FOR TIMESTAMP AS OF '2025-06-14T23:59:59.999')" -W

# Recover deleted data via CTAS + merge back
$SQLCMD -Q "
CREATE TABLE dbo.FactSales_Recovered AS
SELECT * FROM dbo.FactSales
OPTION (FOR TIMESTAMP AS OF '2025-06-14T23:59:59.999')"
```

See [references/authoring-script-templates.md](references/authoring-script-templates.md) for the full recovery script template.

---

## 9. Monitoring Authoring Operations

Same tools as consumption monitoring ([SQLEP-CONSUMPTION-CORE.md](../../common/SQLEP-CONSUMPTION-CORE.md) Monitoring and Diagnostics). Key authoring-specific queries:

```bash
# Active DML/DDL operations
$SQLCMD -Q "SELECT request_id, session_id, command, status, total_elapsed_time/1000 AS sec FROM sys.dm_exec_requests WHERE command IN ('INSERT','UPDATE','DELETE','MERGE','CREATE TABLE','COPY') ORDER BY total_elapsed_time DESC" -W

# Recent ETL queries (last 24h)
$SQLCMD -Q "SELECT TOP 20 distributed_statement_id, login_name, label, total_elapsed_time_ms FROM queryinsights.exec_requests_history WHERE start_time >= DATEADD(HOUR,-24,GETUTCDATE()) AND label LIKE 'ETL_%' ORDER BY total_elapsed_time_ms DESC" -W

# Failed writes (last 7d) — detect snapshot conflicts
$SQLCMD -Q "SELECT TOP 10 distributed_statement_id, command, start_time, status FROM queryinsights.exec_requests_history WHERE status='Failed' AND start_time >= DATEADD(DAY,-7,GETUTCDATE()) ORDER BY start_time DESC" -W
```

---

## 10. Gotchas, Rules, Troubleshooting

For full authoring gotchas: [SQLEP-AUTHORING-CORE.md](../../common/SQLEP-AUTHORING-CORE.md) Authoring Gotchas and Troubleshooting (20-row table).
For CLI-specific issues: [COMMON-CLI.md](../../common/COMMON-CLI.md) Gotchas & Troubleshooting (CLI-Specific).

### MUST DO

- **Verify workspace has capacity before creating warehouse** — call `GET /v1/workspaces/{id}` and check `capacityId` field (see COMMON-CORE.md Create Workspace and Capacity Management).
- **Always `-d <WarehouseName>`** — FQDN alone is insufficient.
- **Always `-G` or `--authentication-method`** — SQL auth not supported.
- **`az login` first** — ActiveDirectoryDefault uses az session.
- **Use `-i file.sql`** for multi-statement batches (CREATE PROCEDURE, transactions with GO separators).
- **Label authoring queries** with `OPTION (LABEL = 'ETL_description')`.
- **Use `SET NOCOUNT ON;`** at top of all script files.
- **Use explicit `CAST()`** in CTAS to control output types.
- **Keep transactions short** — long transactions increase conflict window.

### AVOID

- **Singleton `INSERT ... VALUES`** at scale — creates tiny Parquet files, destroys performance. Use INSERT...SELECT, CTAS, or COPY INTO.
- **`DROP TABLE IF EXISTS` + `CREATE TABLE`** to refresh — loses time-travel history. Use `TRUNCATE TABLE` + `INSERT INTO` instead.
- **MERGE in production** — preview, table-level conflict detection. Use DELETE + INSERT.
- **ALTER COLUMN** — not supported. Use CTAS workaround (Schema Evolution section).
- **Variables in CTAS** — not allowed. Wrap in dynamic SQL: `EXEC sp_executesql N'CREATE TABLE ...'`.
- **DML on Lakehouse/Mirrored DB SQLEP** — read-only for table data. Only views/funcs/procs can be authored.
- **Concurrent UPDATE/DELETE on same table** — snapshot isolation conflicts at table level. Serialize writes.

### PREFER

- **CTAS** over `CREATE TABLE` + `INSERT` — parallel, single-operation.
- **`INSERT ... SELECT`** over singleton INSERTs.
- **`COPY INTO`** for external file ingestion — highest throughput.
- **DELETE + INSERT** over MERGE for upserts in production.
- **`TRUNCATE TABLE`** over `DELETE FROM` without WHERE — faster, preserves history.
- **`-i file.sql`** over `-Q "..."` for anything beyond simple one-liners.
- **Piped here-doc** for multi-statement batches without GO requirements.
- **CTAS + sp_rename** for large-scale transforms instead of UPDATE.

### TROUBLESHOOTING

| Symptom | Fix |
|---|---|
| Error 24556/24706 snapshot conflict | Serialize writes to same table; retry with backoff |
| COPY INTO auth error | Grant Storage Blob Data Reader on ADLS; or SAS in CREDENTIAL |
| COPY INTO from OneLake fails | Provision workspace identity; check firewall rules |
| CTAS unexpected types | Use explicit `CAST()` in SELECT |
| Variables in CTAS fail | Wrap in `sp_executesql` |
| `ALTER COLUMN` not supported | CTAS workaround: new table → drop old → rename |
| Singleton INSERT poor perf | Remediate: CTAS + drop + rename to consolidate Parquet |
| Proc CREATE fails with `-Q` | Use `-i file.sql` (GO separators needed) |
| MERGE fails intermittently | Use DELETE + INSERT pattern instead |
| DROP+CREATE loses time travel | Use TRUNCATE + INSERT to preserve history |
| sp_rename on SQLEP fails | Only available on Warehouse, not Lakehouse/Mirrored DB |
| Deploy drops/recreates table | Avoid ALTER TABLE in DB project; apply manually |
| Compaction conflicts | Keep transactions short; retry on conflict |

---

## 11. Agentic Workflows

### Agentic Exploration Before Authoring

Before any write operation, discover the target schema:

1. **List tables** → `$SQLCMD -Q "SELECT table_schema, table_name FROM information_schema.tables ORDER BY 1,2" -W`
2. **Check columns** → `$SQLCMD -Q "SELECT column_name, data_type, is_nullable FROM information_schema.columns WHERE table_name='FactSales' ORDER BY ordinal_position" -W`
3. **Sample data** → `$SQLCMD -Q "SELECT TOP 5 * FROM dbo.FactSales" -W`
4. **Check constraints** → `$SQLCMD -Q "SELECT constraint_name, constraint_type FROM information_schema.table_constraints WHERE table_name='FactSales'" -W`
5. **Proceed** with DDL/DML based on what was discovered.

### Agentic Script Generation Workflow

1. User describes intent ("load sales data from ADLS", "add a column", "create upsert procedure").
2. Agent discovers current schema (steps above).
3. Agent selects appropriate pattern from [SQLEP-AUTHORING-CORE.md](../../common/SQLEP-AUTHORING-CORE.md) (Table DDL through Source Control and CI/CD).
4. Agent generates a self-contained `.sh` or `.ps1` script using templates from [references/authoring-script-templates.md](references/authoring-script-templates.md).
5. Agent explains what the script does and any prerequisites (storage access, workspace role).

---

## 12. Agent Integration Notes

### GitHub Copilot CLI / GitHub Copilot

- Generate `sqlcmd` one-liners for DDL/DML or complete `.sql` + `.sh` file pairs.
- Ensure generated commands always include `-G` and `-d`.
- For COPY INTO, remind the user about Storage Blob Data Reader role requirement.

### Claude Code / Cowork

- Use `bash` tool to execute `sqlcmd -Q "..."` or `sqlcmd -i file.sql` directly.
- For multi-statement authoring (procedures, transactions): write a `.sql` file first, then execute with `-i`.
- Always verify `sqlcmd` availability and `az login` session before first use.
- After writes: verify success by querying affected table (`SELECT COUNT(*)`, `SELECT TOP 5`).

### Common Agent Pattern

```text
User: "Create a monthly sales summary table from FactSales"
Agent:
1. Discover FactSales schema (columns, types)
2. Formulate CTAS with GROUP BY YEAR/MONTH and explicit CASTs
3. Execute via sqlcmd
4. Verify result (row count, sample)
5. Optionally generate reusable script
```
