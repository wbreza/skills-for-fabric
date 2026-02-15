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
> - **GitHub Copilot CLI / VS Code**: invoke the `check-updates` skill (e.g., `/fabric-skills:check-updates`).
> - **Claude Code / Cowork / Cursor / Windsurf / Codex**: read the local `package.json` version, then compare it against the remote version via `git fetch origin master --quiet && git show origin/master:package.json` (or the GitHub API). If the remote version is newer, show the changelog and update instructions.
> - Skip if the check was already performed earlier in this session.


# SQL Endpoint Authoring — CLI Skill

## Prerequisite Knowledge

Read these companion documents — they contain the foundational context this skill depends on:

- [COMMON-CORE.md](../../common/COMMON-CORE.md) — Fabric REST API patterns, authentication, token audiences, item discovery. Use §4.8 (Catalog Search API) to find artifacts by name across workspaces.
- [COMMON-CLI.md](../../common/COMMON-CLI.md) — `az rest`, `az login`, token acquisition, Fabric REST via CLI. See §2.8 for Catalog Search CLI recipes.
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

Identical to [sqldw-consumption-cli](../sqldw-consumption-cli/SKILL.md) §1. Use the same connection patterns:

```bash
# Reusable connection variables (set once)
FABRIC_SERVER="<endpoint>.datawarehouse.fabric.microsoft.com"
FABRIC_DB="<WarehouseName>"
SQLCMD="sqlcmd -S $FABRIC_SERVER -d $FABRIC_DB -G"

# Verify connectivity
$SQLCMD -Q "SELECT DB_NAME() AS [database], USER_NAME() AS [user]" -W
```

Discover the FQDN via REST API — see [COMMON-CLI.md](../../common/COMMON-CLI.md) §6.7 or [sqldw-consumption-cli](../sqldw-consumption-cli/SKILL.md) §1.1.

---

## 2. Table DDL via CLI (DW Only)

```bash
# CREATE TABLE
$SQLCMD -Q "
CREATE TABLE dbo.FactSales (
    SaleID bigint NOT NULL,
    ProductID int NOT NULL,
    SaleDate date NOT NULL,
    Amount decimal(19,4) NOT NULL,
    Notes varchar(500) NULL
)"

# CTAS (primary pattern for creating populated tables)
$SQLCMD -Q "
CREATE TABLE dbo.FactSales_2024
AS
SELECT * FROM dbo.FactSales WHERE SaleDate >= '2024-01-01'"

# CTAS with explicit types (avoid type inference surprises)
$SQLCMD -Q "
CREATE TABLE dbo.Summary
AS
SELECT
    CAST(YEAR(SaleDate) AS int) AS SaleYear,
    CAST(SUM(Amount) AS decimal(19,2)) AS Total
FROM dbo.FactSales
GROUP BY YEAR(SaleDate)"

# ALTER TABLE — add nullable column
$SQLCMD -Q "ALTER TABLE dbo.FactSales ADD DiscountPct decimal(5,2) NULL"

# ALTER TABLE — drop column (April 2025+)
$SQLCMD -Q "ALTER TABLE dbo.FactSales DROP COLUMN DiscountPct"

# sp_rename table
$SQLCMD -Q "EXEC sp_rename 'dbo.FactSales_Old', 'FactSales_Archive'"

# sp_rename column (April 2025+)
$SQLCMD -Q "EXEC sp_rename 'dbo.FactSales.OldCol', 'NewCol', 'COLUMN'"

# DROP TABLE (WARNING: destroys time-travel history)
$SQLCMD -Q "DROP TABLE IF EXISTS dbo.StagingTable"

# Add NOT ENFORCED constraint
$SQLCMD -Q "
ALTER TABLE dbo.FactSales
ADD CONSTRAINT PK_FactSales PRIMARY KEY NONCLUSTERED (SaleID) NOT ENFORCED"
```

---

## 3. DML via CLI (DW Only)

### 3.1 INSERT Patterns

```bash
# INSERT ... SELECT (preferred for bulk)
$SQLCMD -Q "
INSERT INTO dbo.FactSales (SaleID, ProductID, SaleDate, Amount)
SELECT SaleID, ProductID, SaleDate, Amount
FROM dbo.StagingTable WHERE IsValid = 1"

# Cross-database INSERT
$SQLCMD -Q "
INSERT INTO dbo.DimCustomer (CustomerID, CustomerName)
SELECT CustomerID, CustomerName FROM CRMLakehouse.dbo.Customers"

# TRUNCATE (fast, preserves history — use instead of DELETE FROM)
$SQLCMD -Q "TRUNCATE TABLE dbo.StagingTable"
```

### 3.2 UPDATE and DELETE

```bash
# UPDATE with JOIN
$SQLCMD -Q "
UPDATE fs SET fs.Category = dp.Category
FROM dbo.FactSales AS fs
INNER JOIN dbo.DimProduct AS dp ON fs.ProductID = dp.ProductID
WHERE fs.Category IS NULL"

# DELETE with condition
$SQLCMD -Q "DELETE FROM dbo.FactSales WHERE SaleDate < '2020-01-01'"
```

### 3.3 Upsert (Production-Safe: DELETE + INSERT)

```bash
# Prefer over MERGE for production — avoids concurrency issues
$SQLCMD -i upsert.sql
```

Write `upsert.sql`:
```sql
BEGIN TRY
    BEGIN TRANSACTION;
    DELETE tgt FROM dbo.DimProduct AS tgt
    WHERE EXISTS (SELECT 1 FROM dbo.StagingProduct AS src WHERE src.ProductID = tgt.ProductID);
    INSERT INTO dbo.DimProduct SELECT * FROM dbo.StagingProduct;
    COMMIT TRANSACTION;
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
    THROW;
END CATCH;
```

---

## 4. Data Ingestion via CLI (DW Only)

### 4.1 COPY INTO

COPY INTO is the highest-throughput ingestion method. Run via sqlcmd input file for complex statements.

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

# Auto-create table from Parquet
$SQLCMD -Q "
COPY INTO dbo.NewTable
FROM 'https://storageacct.dfs.core.windows.net/container/data.parquet'
WITH (FILE_TYPE = 'PARQUET', AUTO_CREATE_TABLE = 'TRUE')"

# OneLake source (preview)
$SQLCMD -Q "
COPY INTO dbo.FactSales
FROM 'https://onelake.dfs.fabric.microsoft.com/<workspaceId>/<lakehouseId>/Files/sales/'
WITH (FILE_TYPE = 'PARQUET')"
```

### 4.2 OPENROWSET + CTAS (Transform-on-Ingest)

```bash
# Ingest with transformation
$SQLCMD -Q "
CREATE TABLE dbo.CleanData AS
SELECT id, UPPER(country) AS Country, CAST(amount AS decimal(19,4)) AS Amount
FROM OPENROWSET(BULK 'https://storageacct.dfs.core.windows.net/container/raw/*.parquet') AS raw
WHERE amount > 0"
```

### 4.3 Ingestion Script Template

See [references/authoring-script-templates.md](references/authoring-script-templates.md) for full templates. Key pattern:

```bash
#!/usr/bin/env bash
set -euo pipefail
FABRIC_SERVER="${FABRIC_SERVER:?Set FABRIC_SERVER}" ; FABRIC_DB="${FABRIC_DB:?Set FABRIC_DB}"
command -v sqlcmd >/dev/null 2>&1 || { echo "ERROR: sqlcmd not found."; exit 1; }
az account show >/dev/null 2>&1 || { echo "Run 'az login' first."; exit 1; }

STORAGE_PATH="https://storageacct.dfs.core.windows.net/container/sales"
sqlcmd -S "$FABRIC_SERVER" -d "$FABRIC_DB" -G -Q "
COPY INTO dbo.FactSales
FROM '${STORAGE_PATH}/*.parquet'
WITH (FILE_TYPE = 'PARQUET')"
echo "✓ Ingestion complete"
```

---

## 5. Transactions via CLI (DW Only)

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

Write `etl_load.sql` (see [references/authoring-script-templates.md](references/authoring-script-templates.md) for full examples):
```sql
SET NOCOUNT ON;
BEGIN TRY
    BEGIN TRANSACTION;
    -- your DDL/DML here
    COMMIT TRANSACTION;
    PRINT 'SUCCESS';
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
    PRINT 'ERROR: ' + ERROR_MESSAGE();
    THROW;
END CATCH;
```

### Retry Logic for Write-Write Conflicts

When error 24556/24706 occurs, retry with backoff. See [references/authoring-script-templates.md](references/authoring-script-templates.md) for the retry script template and the T-SQL retry procedure pattern from [SQLEP-AUTHORING-CORE.md](../../common/SQLEP-AUTHORING-CORE.md) §4.4.

---

## 6. Schema Evolution via CLI (DW Only)

```bash
# Add nullable column (fast metadata op)
$SQLCMD -Q "ALTER TABLE dbo.FactSales ADD Region varchar(50) NULL"

# Drop column (April 2025+)
$SQLCMD -Q "ALTER TABLE dbo.FactSales DROP COLUMN Region"

# Rename column (April 2025+)
$SQLCMD -Q "EXEC sp_rename 'dbo.FactSales.OldCol', 'NewCol', 'COLUMN'"

# Change column type (CTAS workaround — unsupported natively)
$SQLCMD -i schema_migrate.sql
```

Write `schema_migrate.sql`:
```sql
CREATE TABLE dbo.FactSales_V2 AS
SELECT SaleID, ProductID, CAST(Amount AS decimal(19,2)) AS Amount, SaleDate
FROM dbo.FactSales;
GO
DROP TABLE dbo.FactSales;
GO
EXEC sp_rename 'dbo.FactSales_V2', 'FactSales';
GO
-- Re-apply constraints and security (GRANT/DENY)
ALTER TABLE dbo.FactSales
ADD CONSTRAINT PK_FactSales PRIMARY KEY NONCLUSTERED (SaleID) NOT ENFORCED;
```

> **Warning**: CTAS + rename loses time-travel history and security. Re-apply GRANT/DENY after swap.

---

## 7. Stored Procedures and Programmability via CLI

```bash
# Create ETL procedure (use -i for multi-statement with GO)
sqlcmd -S "$FABRIC_SERVER" -d "$FABRIC_DB" -G -i create_sp.sql

# Execute procedure
$SQLCMD -Q "EXEC dbo.sp_LoadFactSales @BatchDate = '2025-06-15'"

# Execute procedure and capture output
$SQLCMD -Q "EXEC dbo.sp_LoadFactSales @BatchDate = '2025-06-15'" -o etl_output.txt -W

# Create view on Lakehouse SQLEP (read-only endpoint — views/funcs/procs allowed)
sqlcmd -S "$LAKEHOUSE_SERVER" -d "$LAKEHOUSE_DB" -G -i create_views.sql
```

For procedure creation templates, see [references/authoring-script-templates.md](references/authoring-script-templates.md).

---

## 8. Time Travel and Recovery via CLI (DW Only)

```bash
# Query data as it existed at a specific time (UTC)
$SQLCMD -Q "
SELECT * FROM dbo.FactSales
OPTION (FOR TIMESTAMP AS OF '2025-06-14T23:59:59.999')" -W

# Recover deleted data into a new table
$SQLCMD -Q "
CREATE TABLE dbo.FactSales_Recovered AS
SELECT * FROM dbo.FactSales
OPTION (FOR TIMESTAMP AS OF '2025-06-14T23:59:59.999')"

# Merge recovered rows back
$SQLCMD -Q "
INSERT INTO dbo.FactSales
SELECT r.* FROM dbo.FactSales_Recovered r
WHERE NOT EXISTS (SELECT 1 FROM dbo.FactSales f WHERE f.SaleID = r.SaleID)"

$SQLCMD -Q "DROP TABLE dbo.FactSales_Recovered"
```

---

## 9. Monitoring Authoring Operations

Same tools as consumption monitoring ([SQLEP-CONSUMPTION-CORE.md](../../common/SQLEP-CONSUMPTION-CORE.md) §9). Key authoring-specific queries:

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

For full authoring gotchas: [SQLEP-AUTHORING-CORE.md](../../common/SQLEP-AUTHORING-CORE.md) §11 (20-row table).
For CLI-specific issues: [COMMON-CLI.md](../../common/COMMON-CLI.md) §11.

### MUST DO

- **Verify workspace has capacity before creating warehouse** — call `GET /v1/workspaces/{id}` and check `capacityId` field (see COMMON-CORE.md §4.10 and §11).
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
- **ALTER COLUMN** — not supported. Use CTAS workaround (§6).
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
3. Agent selects appropriate pattern from [SQLEP-AUTHORING-CORE.md](../../common/SQLEP-AUTHORING-CORE.md) (§1–§9).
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
