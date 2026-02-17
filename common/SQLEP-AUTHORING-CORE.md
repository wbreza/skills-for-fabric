# SQLEP-AUTHORING-CORE.md

> **Scope**: Authoring-oriented T-SQL patterns — DDL, DML, data ingestion, schema management, transactions, stored procedures, time travel, and CI/CD — for **Fabric Data Warehouse (DW)** (primary), with coverage of the limited authoring capabilities available on **Lakehouse SQL analytics endpoints** and **Mirrored Database SQL analytics endpoints**.
> This document is *language-agnostic* — no C#, Python, CLI, or SDK references.
>
> **Companion files**:
> - `SQLEP-CONSUMPTION-CORE.md` — Read-side patterns: SELECT queries, views, functions, security (RLS/CLS/DDM), monitoring (DMVs, Query Insights), performance tuning, metadata sync, system catalog queries. **All consumption material applies to authoring scenarios too — do not duplicate; reference that document.**
> - `COMMON-CORE.md` — Fabric REST APIs.
> - `COMMON-CLI.md` — CLI invocation patterns.

---

## Relationship to SQLEP-CONSUMPTION-CORE.md

Authoring and consumption overlap significantly. This document covers what is **exclusive to authoring**:

| Topic | Where Documented |
|---|---|
| SELECT queries, CTEs, window functions, cross-database queries | `SQLEP-CONSUMPTION-CORE.md` Supported T-SQL Surface Area, Cross-Database Queries |
| Data types, type mappings, collation | `SQLEP-CONSUMPTION-CORE.md` Data Types |
| Views, inline TVFs, stored procedures (read-only logic) | `SQLEP-CONSUMPTION-CORE.md` Read-Side Objects You Can Create |
| Temp tables (distributed vs. non-distributed) | `SQLEP-CONSUMPTION-CORE.md` Temporary Tables |
| Security (GRANT/DENY, RLS, CLS, DDM) | `SQLEP-CONSUMPTION-CORE.md` Security for Consumption |
| Query labels | `SQLEP-CONSUMPTION-CORE.md` Query Labels |
| Monitoring (DMVs, Query Insights) | `SQLEP-CONSUMPTION-CORE.md` Monitoring and Diagnostics |
| Performance (statistics, caching, clustering, troubleshooting) | `SQLEP-CONSUMPTION-CORE.md` Performance: Best Practices and Troubleshooting |
| Metadata sync REST API | `SQLEP-CONSUMPTION-CORE.md` REST API: Refresh SQL Endpoint Metadata |
| **CREATE TABLE, ALTER TABLE, DROP TABLE** | **This document — Table DDL** |
| **DML: INSERT, UPDATE, DELETE, MERGE, TRUNCATE** | **This document — DML Operations** |
| **Data ingestion: COPY INTO, OPENROWSET, cross-DB ingestion** | **This document — Data Ingestion** |
| **Transactions (BEGIN/COMMIT/ROLLBACK, snapshot isolation)** | **This document — Transactions** |
| **Stored procedures with DML (authoring-specific patterns)** | **This document — Stored Procedures (Authoring Patterns)** |
| **Schema evolution (ALTER TABLE, sp_rename, CTAS workarounds)** | **This document — Schema Evolution** |
| **IDENTITY columns (surrogate keys)** | **This document — IDENTITY Columns** |
| **Time travel and warehouse snapshots** | **This document — Time Travel and Warehouse Snapshots** |
| **Source control, CI/CD, database projects** | **This document — Source Control and CI/CD** |
| **Authoring permission model** | **This document — Authoring Permission Model** |
| **Authoring gotchas and troubleshooting** | **This document — Authoring Gotchas and Troubleshooting** |

---

## Authoring Capability Matrix

| Capability | Lakehouse SQLEP | Mirrored DB SQLEP | Warehouse (DW) |
|---|---|---|---|
| CREATE TABLE | ❌ | ❌ | ✅ |
| CREATE TABLE AS SELECT (CTAS) | ❌ | ❌ | ✅ |
| SELECT INTO | ❌ | ❌ | ✅ |
| INSERT / UPDATE / DELETE | ❌ | ❌ | ✅ |
| MERGE (preview) | ❌ | ❌ | ✅ |
| TRUNCATE TABLE | ❌ | ❌ | ✅ |
| ALTER TABLE (limited) | ❌ | ❌ | ✅ |
| DROP TABLE | ❌ | ❌ | ✅ |
| sp_rename (tables, columns) | ❌ | ❌ | ✅ |
| COPY INTO | ❌ | ❌ | ✅ |
| OPENROWSET (read external files) | ✅ (read-only) | ✅ (read-only) | ✅ (read + ingest) |
| IDENTITY columns | ❌ | ❌ | ✅ (preview) |
| Constraints (PK, FK, UNIQUE) | ❌ | ❌ | ✅ (NOT ENFORCED only) |
| Transactions (BEGIN/COMMIT/ROLLBACK) | ❌ | ❌ | ✅ |
| Time travel (FOR TIMESTAMP AS OF) | ❌ | ❌ | ✅ |
| Warehouse snapshots | ❌ | ❌ | ✅ |
| CREATE VIEW | ✅ | ✅ | ✅ |
| CREATE FUNCTION | ✅ | ✅ | ✅ |
| CREATE PROCEDURE | ✅ | ✅ | ✅ |
| CREATE SCHEMA | ✅ | ✅ | ✅ |
| Git integration / source control | ❌ | ❌ | ✅ (preview) |

**Summary**: Lakehouse and Mirrored DB SQL endpoints support authoring only for **programmability objects** (views, functions, procedures, schemas). All table-level DDL/DML is exclusive to Warehouse.

---

## Table DDL (DW Only)

### CREATE TABLE

```sql
CREATE TABLE dbo.FactSales (
    SaleID        bigint NOT NULL,
    ProductID     int NOT NULL,
    CustomerID    int NOT NULL,
    SaleDate      date NOT NULL,
    Amount        decimal(19,4) NOT NULL,
    Quantity      int NULL,
    Notes         varchar(500) NULL
);
```

**Rules**:
- Max 1,024 columns per table.
- Table/column names max 128 characters. No `/` or `\` in schema/table names.
- 8,060 byte per row limit (error 511/611 on violation).
- Default collation: `Latin1_General_100_BIN2_UTF8` (case-sensitive). Case-insensitive collation (`Latin1_General_100_CI_AS_KS_WS_SC_UTF8`) is also available.
- No default value constraints on columns.
- No computed columns — use views to add computed expressions.
- Variables are not allowed in CTAS.

### CREATE TABLE AS SELECT (CTAS)

CTAS is the **primary pattern** for creating and populating tables simultaneously. It runs fully in parallel and is the most efficient way to create tables from query results.

```sql
-- Basic CTAS from an existing table
CREATE TABLE dbo.FactSales_2024
AS
SELECT * FROM dbo.FactSales WHERE SaleDate >= '2024-01-01';

-- CTAS from lakehouse (cross-database)
CREATE TABLE dbo.Sales_FromLakehouse
AS
SELECT * FROM SalesLakehouse.dbo.RawSales;

-- CTAS from external file via OPENROWSET
CREATE TABLE dbo.ExternalData
AS
SELECT *
FROM OPENROWSET(
    BULK 'https://storage.dfs.core.windows.net/container/data.parquet'
) AS data;

-- CTAS with data clustering
CREATE TABLE dbo.FactSales_Clustered
WITH (CLUSTER BY (SaleDate, ProductID))
AS
SELECT * FROM dbo.FactSales;

-- CTAS with transformation
CREATE TABLE dbo.MonthlySummary
AS
SELECT
    YEAR(SaleDate) AS SaleYear,
    MONTH(SaleDate) AS SaleMonth,
    ProductID,
    SUM(Amount) AS TotalAmount,
    COUNT(*) AS TransactionCount
FROM dbo.FactSales
GROUP BY YEAR(SaleDate), MONTH(SaleDate), ProductID;
```

**CTAS rules in Fabric (differs from Synapse)**:
- `WITH (DISTRIBUTION = ...)` is **not supported** in Fabric — distribution is engine-managed.
- `CLUSTERED COLUMNSTORE INDEX` hints are **not supported** — Fabric manages indexing automatically.
- `WITH (CLUSTER BY (...))` **is supported** (max 4 columns; preview).
- Explicit column definitions are **not allowed** — types and nullability are inferred from the SELECT.
- Variables in CTAS are **not allowed**.
- Implicit type inference can produce unexpected types — use explicit `CAST()` in the SELECT to control types.

### SELECT INTO

```sql
SELECT *
INTO dbo.FactSales_Backup
FROM dbo.FactSales
WHERE SaleDate < '2023-01-01';
```

Functionally similar to CTAS but without the `WITH` clause options (no CLUSTER BY).

### ALTER TABLE (Limited Subset)

Only the following ALTER TABLE operations are supported:

```sql
-- ADD nullable columns
ALTER TABLE dbo.FactSales ADD DiscountPct decimal(5,2) NULL;
ALTER TABLE dbo.FactSales ADD Comments varchar(200) NULL;

-- DROP COLUMN (added April 2025)
ALTER TABLE dbo.FactSales DROP COLUMN Comments;

-- ADD constraints (NOT ENFORCED only)
ALTER TABLE dbo.FactSales
ADD CONSTRAINT PK_FactSales PRIMARY KEY NONCLUSTERED (SaleID) NOT ENFORCED;

ALTER TABLE dbo.FactSales
ADD CONSTRAINT FK_FactSales_Product
FOREIGN KEY (ProductID) REFERENCES dbo.DimProduct (ProductID) NOT ENFORCED;

ALTER TABLE dbo.FactSales
ADD CONSTRAINT UK_FactSales_Unique
UNIQUE NONCLUSTERED (SaleID) NOT ENFORCED;

-- DROP constraints
ALTER TABLE dbo.FactSales DROP CONSTRAINT FK_FactSales_Product;
```

**NOT supported**:
- ALTER COLUMN (change data type, nullability)
- ADD NOT NULL columns
- ADD columns with default values
- Any constraint without NOT ENFORCED

### sp_rename

```sql
-- Rename a table
EXEC sp_rename 'dbo.FactSales_Old', 'FactSales_Archive';

-- Rename a column (added April 2025)
EXEC sp_rename 'dbo.FactSales.OldColumnName', 'NewColumnName', 'COLUMN';

-- Rename a stored procedure
EXEC sp_rename 'dbo.sp_OldName', 'sp_NewName';

-- Rename a view
EXEC sp_rename 'dbo.vw_OldName', 'vw_NewName';
```

**Scope**: sp_rename works for tables, columns, stored procedures, views, and functions in Warehouse. It is **not available** on Lakehouse/Mirrored DB SQL endpoints.

### DROP TABLE

```sql
DROP TABLE dbo.FactSales_Archive;

-- Conditional drop
DROP TABLE IF EXISTS dbo.StagingTable;
```

**Warning**: Dropping a table destroys its time-travel history. If the table is recreated with the same name, the history starts fresh. Use `TRUNCATE TABLE` instead of drop + recreate to preserve the table object and its history.

### Constraints Reference

| Constraint | Supported? | Requirement |
|---|---|---|
| PRIMARY KEY | ✅ | NONCLUSTERED + NOT ENFORCED |
| UNIQUE | ✅ | NONCLUSTERED + NOT ENFORCED |
| FOREIGN KEY | ✅ | NOT ENFORCED |
| DEFAULT | ❌ | Not supported |
| CHECK | ❌ | Not supported |
| NOT NULL | ✅ | On CREATE TABLE only (not via ALTER) |

Constraints are **metadata-only** (NOT ENFORCED) — the engine does not enforce them at DML time. They serve as hints for query optimizer and documentation for BI tools (Power BI uses FK relationships for automatic relationship detection).

---

## DML Operations (DW Only)

### INSERT

```sql
-- INSERT with VALUES (singleton — anti-pattern for bulk, acceptable for ≤ few rows)
INSERT INTO dbo.DimProduct (ProductID, ProductName, Category)
VALUES (1001, 'Widget Pro', 'Electronics');

-- INSERT ... SELECT (preferred for bulk operations)
INSERT INTO dbo.FactSales (SaleID, ProductID, CustomerID, SaleDate, Amount)
SELECT SaleID, ProductID, CustomerID, SaleDate, Amount
FROM dbo.StagingTable
WHERE IsValid = 1;

-- INSERT from cross-database source
INSERT INTO dbo.DimCustomer (CustomerID, CustomerName)
SELECT CustomerID, CustomerName
FROM CRMLakehouse.dbo.Customers;
```

**Critical**: Avoid singleton `INSERT ... VALUES` for bulk data loading. Each singleton INSERT creates a separate Parquet file, leading to file fragmentation, poor query performance, and increased compaction overhead. Use `INSERT ... SELECT`, CTAS, or `COPY INTO` instead.

**If singleton INSERTs have already been used**: Recreate the table using CTAS to consolidate Parquet files:
```sql
CREATE TABLE dbo.FactSales_Clean AS SELECT * FROM dbo.FactSales;
DROP TABLE dbo.FactSales;
EXEC sp_rename 'dbo.FactSales_Clean', 'FactSales';
```

### UPDATE

```sql
UPDATE dbo.FactSales
SET Amount = Amount * 1.10
WHERE SaleDate >= '2025-01-01' AND ProductID = 42;

-- UPDATE with JOIN
UPDATE fs
SET fs.Category = dp.Category
FROM dbo.FactSales AS fs
INNER JOIN dbo.DimProduct AS dp ON fs.ProductID = dp.ProductID
WHERE fs.Category IS NULL;
```

### DELETE

```sql
DELETE FROM dbo.FactSales
WHERE SaleDate < '2020-01-01';

-- DELETE with JOIN
DELETE fs
FROM dbo.FactSales AS fs
INNER JOIN dbo.DeletedOrders AS d ON fs.SaleID = d.SaleID;
```

### TRUNCATE TABLE

```sql
TRUNCATE TABLE dbo.StagingTable;
```

TRUNCATE removes all rows but preserves the table structure, constraints, and time-travel history. It is faster than `DELETE FROM table` (metadata operation vs. row-by-row).

### MERGE (Preview)

```sql
MERGE INTO dbo.DimProduct AS target
USING dbo.StagingProduct AS source
ON target.ProductID = source.ProductID
WHEN MATCHED THEN
    UPDATE SET
        target.ProductName = source.ProductName,
        target.Category = source.Category,
        target.Price = source.Price
WHEN NOT MATCHED THEN
    INSERT (ProductID, ProductName, Category, Price)
    VALUES (source.ProductID, source.ProductName, source.Category, source.Price);
```

**MERGE gotchas**:
- MERGE is in **preview** — test thoroughly before production use.
- Even append-only MERGE operations trigger write-write conflict detection at the **table level**.
- MERGE on the same table as other concurrent DML will conflict — first committer wins, others are rolled back.
- If MERGE is not available or problematic, use the classic DELETE + INSERT pattern (see Upsert Without MERGE).

### DML Best Practices Summary

| Pattern | Use When | Avoid |
|---|---|---|
| `INSERT ... SELECT` | Loading from staging/other tables | Singleton `INSERT ... VALUES` at scale |
| `COPY INTO` | Bulk loading from external storage | COPY for < 4 MB files |
| `CTAS` | Creating transformed or filtered copies | CTAS when you need to preserve existing table metadata/history |
| `UPDATE` with JOIN | Targeted column updates | Large-scale full-table UPDATE (use CTAS + swap instead) |
| `MERGE` (preview) | Upsert patterns | Concurrent MERGE on same table |
| `TRUNCATE TABLE` | Clearing all rows | `DELETE FROM` without WHERE for full-table clears |

---

## Data Ingestion (DW Only)

### COPY INTO (Recommended for External Files)

COPY INTO is the primary, highest-throughput method for loading data from external storage.

```sql
-- Parquet (simplest — auto-schema inference)
COPY INTO dbo.FactSales
FROM 'https://storageaccount.dfs.core.windows.net/container/sales/*.parquet'
WITH (
    FILE_TYPE = 'PARQUET'
);

-- CSV with options
COPY INTO dbo.FactSales
FROM 'https://storageaccount.dfs.core.windows.net/container/sales/*.csv'
WITH (
    FILE_TYPE = 'CSV',
    FIRSTROW = 2,
    FIELDTERMINATOR = ',',
    ROWTERMINATOR = '\n',
    FIELDQUOTE = '"'
);

-- Auto table creation (table need not exist)
COPY INTO dbo.NewTable
FROM 'https://storageaccount.dfs.core.windows.net/container/data.parquet'
WITH (
    FILE_TYPE = 'PARQUET',
    AUTO_CREATE_TABLE = 'TRUE'
);

-- With authentication (Service Principal)
COPY INTO dbo.FactSales
FROM 'https://storageaccount.dfs.core.windows.net/container/sales/'
WITH (
    FILE_TYPE = 'PARQUET',
    CREDENTIAL = (
        IDENTITY = 'ClientId@https://login.microsoftonline.com/tenantId/oauth2/v2.0/token',
        SECRET = '<client_secret>'
    )
);

-- OneLake source (preview)
COPY INTO dbo.FactSales
FROM 'abfss://<workspaceID>@onelake.dfs.fabric.microsoft.com/<lakehouseID>/Files/sales/'
WITH (
    FILE_TYPE = 'PARQUET'
);
```

**COPY INTO rules**:
- Supported file formats: **PARQUET**, **CSV**.
- Supported sources: **ADLS Gen2**, **Azure Blob Storage**, **OneLake** (preview).
- By default, authenticates as the executing Entra ID user.
- For firewall-protected storage: requires workspace identity + resource instance rule.
- Files should be ≥ 4 MB for optimal performance. Split large files into multiple chunks.
- ADLS Gen2 offers better performance than legacy Azure Blob Storage.

### OPENROWSET (Flexible — Read + Transform + Ingest)

OPENROWSET reads external files and returns rows, allowing transformation before ingestion.

```sql
-- Browse file content (exploration)
SELECT TOP 10 * FROM OPENROWSET(
    BULK 'https://storage.dfs.core.windows.net/container/data.parquet'
) AS data;

-- Ingest with transformation via CTAS
CREATE TABLE dbo.CleanData
AS
SELECT
    id,
    UPPER(country) AS Country,
    CAST(amount AS decimal(19,4)) AS Amount,
    CAST(sale_date AS date) AS SaleDate
FROM OPENROWSET(
    BULK 'https://storage.dfs.core.windows.net/container/raw/*.parquet'
) AS raw
WHERE amount > 0;

-- Ingest with INSERT ... SELECT
INSERT INTO dbo.FactSales (SaleID, Amount, SaleDate)
SELECT id, amount, updated
FROM OPENROWSET(
    BULK 'https://storage.dfs.core.windows.net/container/incremental/*.parquet'
) AS data;

-- Wildcards and recursive patterns
SELECT * FROM OPENROWSET(
    BULK 'https://storage.dfs.core.windows.net/container/year=*/month=*/*.parquet'
) AS partitioned_data;

-- WITH clause for explicit schema
SELECT * FROM OPENROWSET(
    BULK 'https://storage.dfs.core.windows.net/container/data.csv',
    FORMAT = 'CSV',
    HEADER_ROW = TRUE
) WITH (
    id int,
    name varchar(100),
    amount decimal(19,4),
    created date
) AS data;

-- JSONL support
SELECT * FROM OPENROWSET(
    BULK 'https://storage.dfs.core.windows.net/container/events.jsonl'
) AS events;

-- Schema discovery helper
EXEC sp_describe_first_result_set N'SELECT TOP 0 * FROM OPENROWSET(
    BULK ''https://storage.dfs.core.windows.net/container/data.parquet''
) AS data';
```

**OPENROWSET details**:
- Supported formats: Parquet, CSV, TSV, JSONL.
- Available on both DW and SQL analytics endpoints (read-only on SQLEP).
- Complex Parquet types (maps, lists) are returned as JSON text — use JSON_VALUE/OPENJSON to parse.
- Performance is slower than querying materialized tables. Ingest data into a table for repeated access.
- Hive-partitioned folder structures are supported — partition values can be extracted as columns.
- File metadata (file name, path) can be retrieved for auditing/lineage.

### COPY INTO vs. OPENROWSET vs. T-SQL Ingestion

| Method | Best For | Throughput | Transforms | Source |
|---|---|---|---|---|
| COPY INTO | Straightforward bulk loads | Highest | No (direct load) | ADLS Gen2, Blob, OneLake |
| OPENROWSET + INSERT/CTAS | Load with transformations | Medium | Yes (full T-SQL) | ADLS Gen2, Blob, OneLake |
| INSERT ... SELECT (cross-DB) | Ingesting from other Fabric items | Medium | Yes (full T-SQL) | Lakehouse, Warehouse, Mirrored DB |
| CTAS (cross-DB) | Create new table from other items | High (parallel) | Yes (full T-SQL) | Lakehouse, Warehouse, Mirrored DB |
| Pipelines / Dataflows | Scheduled, multi-source ETL | Varies | Yes (visual/code) | 100+ connectors |

### V-Order and Automatic Optimization

All data ingested into a Warehouse (via any method) is automatically optimized with **V-Order** — a write-time Parquet optimization that enables fast reads across Fabric engines. Do not disable V-Order.

Automatic **data compaction** merges small Parquet files into optimally-sized ones in the background. This happens asynchronously and cannot be manually triggered.

---

## Transactions (DW Only)

### Fundamentals

Fabric DW supports ACID-compliant transactions using **snapshot isolation exclusively**.

```sql
BEGIN TRANSACTION;

    INSERT INTO dbo.FactSales (SaleID, ProductID, Amount, SaleDate)
    SELECT SaleID, ProductID, Amount, SaleDate
    FROM dbo.StagingTable;

    DELETE FROM dbo.StagingTable;

COMMIT TRANSACTION;
```

**Key behaviors**:
- All operations within a transaction are atomic — all succeed or all fail.
- Reads within a transaction see a consistent snapshot from the transaction start.
- `SET TRANSACTION ISOLATION LEVEL` is **ignored** — snapshot isolation is always used.
- DDL (CREATE TABLE) is allowed inside transactions.
- Cross-database transactions are supported within the same workspace.
- Parquet-based rollback: Since data is stored in immutable Parquet files, rollbacks are fast — they simply revert to previous file versions (metadata operation).

### Error Handling

```sql
BEGIN TRY
    BEGIN TRANSACTION;

    -- Stage data
    CREATE TABLE dbo.StagingClean
    AS
    SELECT * FROM dbo.RawData WHERE IsValid = 1;

    -- Swap into target
    TRUNCATE TABLE dbo.TargetTable;
    INSERT INTO dbo.TargetTable
    SELECT * FROM dbo.StagingClean;

    DROP TABLE dbo.StagingClean;

    COMMIT TRANSACTION;
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0
        ROLLBACK TRANSACTION;

    -- Log or re-raise error
    DECLARE @ErrorMsg varchar(4000) = ERROR_MESSAGE();
    DECLARE @ErrorNum int = ERROR_NUMBER();
    RAISERROR(@ErrorMsg, 16, 1);
END CATCH;
```

### Write-Write Conflicts (Snapshot Isolation)

Fabric DW tracks conflicts at the **table level**, not the row level. Two concurrent transactions touching the **same table** will conflict — even if they modify different rows.

**Conflict rules**:
- INSERT vs. INSERT on the same table: **Usually safe** (new Parquet files are appended).
- UPDATE vs. UPDATE on the same table: **First committer wins**; others fail with error 24556 or 24706.
- DELETE vs. DELETE on the same table: Same as UPDATE conflicts.
- MERGE vs. any DML on the same table: Always conflicts (even if MERGE is append-only).
- UPDATE/DELETE vs. background data compaction: Compaction can trigger conflicts if it commits first.

**Error messages**:
```
Error 24556: Snapshot isolation transaction aborted due to update conflict.
Error 24706: Snapshot isolation transaction aborted due to update conflict.
  You cannot use snapshot isolation to access table '...' to update, delete,
  or insert the row that has been modified or deleted by another transaction.
```

### Conflict Mitigation Strategies

```sql
-- Strategy 1: Retry logic (recommended for single-statement DML)
DECLARE @retryCount int = 0;
DECLARE @maxRetries int = 3;

WHILE @retryCount < @maxRetries
BEGIN
    BEGIN TRY
        UPDATE dbo.FactSales
        SET Status = 'Processed'
        WHERE BatchID = @currentBatch;

        BREAK; -- Success, exit loop
    END TRY
    BEGIN CATCH
        SET @retryCount = @retryCount + 1;
        IF @retryCount >= @maxRetries
            THROW;
        WAITFOR DELAY '00:00:02'; -- Exponential backoff recommended
    END CATCH;
END;
```

**Additional strategies**:
- Avoid concurrent UPDATE/DELETE/MERGE on the same table.
- Serialize writes to the same table (queue through pipeline orchestration).
- Use INSERT-only patterns where possible (append, then reconcile).
- Keep transactions short-lived — long transactions increase conflict window.
- For large-scale updates, prefer CTAS + table swap over in-place UPDATE.
- Add retry logic with exponential backoff in pipelines and applications.

### Transaction Limitations

| Feature | Supported? |
|---|---|
| Explicit transactions (BEGIN/COMMIT/ROLLBACK) | ✅ |
| Auto-commit transactions | ✅ |
| Cross-database transactions (same workspace) | ✅ |
| DDL inside transactions | ✅ (CREATE TABLE, etc.) |
| Savepoints | ❌ |
| Named transactions (WITH MARK) | ❌ |
| Distributed transactions | ❌ |
| Nested transactions (inner BEGIN TRANSACTION) | ❌ (error raised) |
| SET AUTOCOMMIT | ❌ in Fabric DW |

---

## Stored Procedures (Authoring Patterns)

Stored procedures on DW can perform full DDL/DML operations. On Lakehouse/Mirrored DB SQLEPs, procedures are read-only.

### ETL Procedure Pattern (DW)

```sql
CREATE PROCEDURE dbo.sp_LoadFactSales
    @BatchDate date
AS
BEGIN
    BEGIN TRY
        BEGIN TRANSACTION;

        -- Stage incoming data
        CREATE TABLE #incoming
        WITH (DISTRIBUTION = ROUND_ROBIN)
        AS
        SELECT *
        FROM dbo.StagingFactSales
        WHERE LoadDate = @BatchDate;

        -- Delete existing records for the batch
        DELETE tgt
        FROM dbo.FactSales AS tgt
        INNER JOIN #incoming AS src ON tgt.SaleID = src.SaleID;

        -- Insert new/updated records
        INSERT INTO dbo.FactSales
        SELECT * FROM #incoming;

        -- Clean staging
        DELETE FROM dbo.StagingFactSales
        WHERE LoadDate = @BatchDate;

        DROP TABLE #incoming;

        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0
            ROLLBACK TRANSACTION;
        THROW;
    END CATCH;
END;
GO

-- Execute
EXEC dbo.sp_LoadFactSales @BatchDate = '2025-06-15';
```

### Upsert Without MERGE (DW — Production-Safe Pattern)

When MERGE is unavailable or risky due to concurrency, use the classic DELETE + INSERT:

```sql
CREATE PROCEDURE dbo.sp_UpsertDimProduct
AS
BEGIN
    BEGIN TRY
        BEGIN TRANSACTION;

        -- Delete existing records that will be replaced
        DELETE tgt
        FROM dbo.DimProduct AS tgt
        WHERE EXISTS (
            SELECT 1 FROM dbo.StagingProduct AS src
            WHERE src.ProductID = tgt.ProductID
        );

        -- Insert all records from staging (new + updated)
        INSERT INTO dbo.DimProduct
        SELECT * FROM dbo.StagingProduct;

        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0
            ROLLBACK TRANSACTION;
        THROW;
    END CATCH;
END;
GO
```

### CTAS-Based Table Swap Pattern

For large-scale transforms where UPDATE would be slow or conflict-prone:

```sql
CREATE PROCEDURE dbo.sp_RebuildFactSales
AS
BEGIN
    -- Create new version of the table
    CREATE TABLE dbo.FactSales_New
    AS
    SELECT
        SaleID,
        ProductID,
        CustomerID,
        SaleDate,
        Amount * 1.10 AS Amount,  -- Apply transformation
        Quantity
    FROM dbo.FactSales;

    -- Swap tables
    EXEC sp_rename 'dbo.FactSales', 'FactSales_Old';
    EXEC sp_rename 'dbo.FactSales_New', 'FactSales';

    -- Cleanup
    DROP TABLE IF EXISTS dbo.FactSales_Old;
END;
GO
```

**Warning**: This pattern destroys time-travel history for the table (drop + rename). If history must be preserved, use in-place UPDATE or TRUNCATE + INSERT instead.

### Cursor Replacement Pattern

Cursors are **not supported** in Fabric DW. Replace with WHILE loops using ROW_NUMBER():

```sql
CREATE PROCEDURE dbo.sp_ProcessRows
AS
BEGIN
    -- Materialize into temp table with row numbers
    CREATE TABLE #work
    WITH (DISTRIBUTION = ROUND_ROBIN)
    AS
    SELECT
        ROW_NUMBER() OVER (ORDER BY (SELECT NULL)) AS RowNum,
        SaleID,
        Amount
    FROM dbo.FactSales
    WHERE NeedsProcessing = 1;

    DECLARE @rowCount int = (SELECT COUNT(*) FROM #work);
    DECLARE @current int = 1;
    DECLARE @saleID bigint, @amount decimal(19,4);

    WHILE @current <= @rowCount
    BEGIN
        SELECT @saleID = SaleID, @amount = Amount
        FROM #work WHERE RowNum = @current;

        -- Row-level logic here
        -- (prefer set-based operations instead when possible)

        SET @current = @current + 1;
    END;

    DROP TABLE #work;
END;
GO
```

**Best practice**: Always prefer set-based operations over row-by-row processing. WHILE loops should be a last resort.

### Procedure Capabilities Reference

| Feature | DW | Lakehouse/Mirrored DB SQLEP |
|---|---|---|
| Parameters (input/output) | ✅ | ✅ |
| Variables (DECLARE, SET) | ✅ | ✅ |
| Control flow (IF/ELSE, WHILE) | ✅ | ✅ |
| TRY/CATCH error handling | ✅ | ✅ |
| Dynamic SQL (sp_executesql) | ✅ | ✅ |
| DDL inside procedures | ✅ | ❌ (no table DDL on auto-generated tables) |
| DML inside procedures | ✅ | ❌ (read-only) |
| Transactions inside procedures | ✅ | ❌ |
| Temp tables inside procedures | ✅ | ✅ |
| Cursors | ❌ | ❌ |
| RETURN (value) | ✅ | ✅ |
| Result sets | ✅ | ✅ |

### Running Procedures from Pipelines

- **DW stored procedures**: Can be invoked via the **Script activity** in Fabric Data Pipelines (select Warehouse connection). The Stored Procedure activity in Data Pipelines currently supports only Azure SQL and Azure SQL Managed Instance — **not** Fabric Warehouse directly.
- **Lakehouse SQLEP stored procedures**: Not directly callable from pipeline Stored Procedure activities. Workaround: use a Notebook activity with `pyodbc` to connect and call `EXEC`.

---

## Schema Evolution (DW Only)

### Supported Schema Changes

| Operation | Syntax | Notes |
|---|---|---|
| Add nullable column | `ALTER TABLE t ADD col type NULL` | Fast metadata operation |
| Drop column | `ALTER TABLE t DROP COLUMN col` | Available since April 2025; metadata-only (data not physically removed) |
| Rename column | `EXEC sp_rename 't.old', 'new', 'COLUMN'` | Available since April 2025 |
| Rename table | `EXEC sp_rename 'old', 'new'` | |
| Change column type | Not supported directly | Use CTAS workaround (CTAS Workaround for Unsupported Schema Changes) |
| Change nullability | Not supported directly | Use CTAS workaround (CTAS Workaround for Unsupported Schema Changes) |
| Add NOT NULL column | Not supported | Use CTAS workaround (CTAS Workaround for Unsupported Schema Changes) |

### CTAS Workaround for Unsupported Schema Changes

To change a column's data type, add a NOT NULL column, or perform other unsupported alterations:

```sql
-- Step 1: Create new table with desired schema
CREATE TABLE dbo.FactSales_V2
AS
SELECT
    SaleID,
    ProductID,
    CustomerID,
    SaleDate,
    CAST(Amount AS decimal(19,2)) AS Amount,  -- Change type
    ISNULL(Quantity, 0) AS Quantity            -- Make non-nullable
FROM dbo.FactSales;

-- Step 2: Drop original and rename
DROP TABLE dbo.FactSales;
EXEC sp_rename 'dbo.FactSales_V2', 'FactSales';

-- Step 3: Re-add constraints
ALTER TABLE dbo.FactSales
ADD CONSTRAINT PK_FactSales PRIMARY KEY NONCLUSTERED (SaleID) NOT ENFORCED;
```

**Warning**: This pattern loses time-travel history and any security (GRANT/DENY) on the original table. Re-apply security after the swap.

---

## IDENTITY Columns (Preview — DW Only)

IDENTITY columns generate automatic surrogate keys.

```sql
CREATE TABLE dbo.DimProduct (
    ProductKey bigint IDENTITY,
    ProductName varchar(100),
    Category varchar(50)
);

-- Insert without specifying IDENTITY column
INSERT INTO dbo.DimProduct (ProductName, Category)
VALUES ('Widget', 'Electronics');

-- Or omit column names entirely
INSERT INTO dbo.DimProduct
VALUES ('Gadget', 'Electronics');

-- CTAS preserves IDENTITY property
CREATE TABLE dbo.DimProduct_Archive
AS
SELECT * FROM dbo.DimProduct;

-- SELECT INTO also preserves IDENTITY
SELECT * INTO dbo.DimProduct_Backup FROM dbo.DimProduct;
```

**IDENTITY rules**:
- Data type must be `bigint`.
- Cannot be added to an existing table via ALTER TABLE — use CTAS.
- IDENTITY values are not guaranteed to be sequential (gaps can occur after failed transactions).
- `SET IDENTITY_INSERT` is supported for explicit value insertion.

---

## Time Travel and Warehouse Snapshots (DW Only)

### Time Travel (FOR TIMESTAMP AS OF)

Warehouse automatically retains historical versions for **30 calendar days**.

```sql
-- Query a table as it existed at a specific time
SELECT *
FROM dbo.FactSales
OPTION (FOR TIMESTAMP AS OF '2025-06-01T08:00:00.000');

-- Time travel in CTAS (recover deleted data)
CREATE TABLE dbo.RecoveredSales
AS
SELECT * FROM dbo.FactSales
OPTION (FOR TIMESTAMP AS OF '2025-06-15T10:30:00.000');

-- Time travel in INSERT ... SELECT
INSERT INTO dbo.FactSales_History
SELECT * FROM dbo.FactSales
OPTION (FOR TIMESTAMP AS OF '2025-06-15T10:30:00.000');

-- Time travel on a view
SELECT * FROM dbo.vw_TopCustomers
OPTION (FOR TIMESTAMP AS OF '2025-06-01T00:00:00.000');
```

**Time travel rules**:
- Timestamp must be in UTC.
- `FOR TIMESTAMP AS OF` can only appear **once** per SELECT statement — all tables in the query see the same point in time.
- Cannot be used in view definitions (CREATE VIEW). Can be used when querying views.
- Returns the **latest version of table schema** — if columns were added/dropped, the current schema applies.
- Dropping and recreating a table resets its history.
- Works inside stored procedures via dynamic SQL (sp_executesql).
- No cost for storing historical data — it leverages Delta Lake's versioning.

### Warehouse Snapshots (GA)

Snapshots provide named, read-only, point-in-time views of the entire warehouse.

```sql
-- Create a snapshot (via REST API or portal — not T-SQL)
-- Snapshots appear as read-only database references

-- Query a snapshot
SELECT * FROM MonthEnd_Sept2025.dbo.FactSales;
```

**Use cases**:
- Financial close: Lock KPIs for month/quarter-end while operations continue.
- Audit: Compare data at two points in time without blocking writes.
- Stable reporting: Point Power BI to a snapshot for consistent dashboards during ETL.
- Data recovery: Retrieve accidentally deleted data.

**Snapshot behaviors**:
- Snapshots are created by users (not automatic).
- Retained for up to 30 days (aligned with time-travel retention).
- Read-only — no writes to snapshot databases.
- Zero-copy — snapshots reference existing Parquet files without duplication.
- Can be refreshed (rolled forward) to a new point in time atomically.

---

## Source Control and CI/CD (DW Only — Preview)

### Git Integration

Fabric DW supports Git integration with Azure DevOps and GitHub. When connected, the warehouse schema is exported as a **SQL database project** — each object becomes a `.sql` file.

**Repository structure** (auto-generated):
```
WarehouseName/
├── .platform                   # Fabric item metadata
├── WarehouseName.SQLDatabase/
│   ├── dbo/
│   │   ├── Tables/
│   │   │   ├── FactSales.sql
│   │   │   └── DimProduct.sql
│   │   ├── Views/
│   │   │   └── vw_SalesReport.sql
│   │   ├── StoredProcedures/
│   │   │   └── sp_LoadFactSales.sql
│   │   └── Functions/
│   │       └── fn_SalesByRegion.sql
│   └── ...
└── ...
```

### SQL Database Projects (VS Code)

Develop warehouse schema locally using the SQL Database Projects extension for VS Code:
- Build and validate `.dacpac` files.
- Schema comparison between local project and live warehouse.
- Publish changes incrementally.
- Cross-warehouse references via database references and SQLCMD variables.

```xml
<!-- Cross-warehouse reference in project file -->
<ArtifactReference Include="..\OtherWarehouse\OtherWarehouse.dacpac">
    <DatabaseVariableLiteralValue>$(OtherWarehouseName)</DatabaseVariableLiteralValue>
</ArtifactReference>
```

### Deployment Pipelines

Fabric Deployment Pipelines promote warehouse code across environments (Dev → Test → Prod):
- Schema changes are applied via DacFx.
- Data is **not** deployed — only schema (tables, views, procedures, functions).
- Triggered manually or via Fabric REST APIs for automation.

### CI/CD Limitations

| Limitation | Impact | Workaround |
|---|---|---|
| ALTER TABLE (add column/constraint) via deploy causes table drop + recreate | Data loss | Avoid ALTER TABLE in database project; apply manually or via migration scripts |
| Lakehouse SQL endpoint not supported in Git integration | Can't version SQLEP views/procedures | Manage Lakehouse SQLEP objects via external scripts |
| DataflowsStagingWarehouse blocks Git sync | Commit/update blocked | Don't create Dataflow Gen2 with warehouse output destination while Git-connected |
| Cross-item dependencies not fully resolved | Branch switching/workspace creation may fail | Plan item sequencing carefully; use SQLCMD variables for cross-references |

---

## Authoring Permission Model

### Required Permissions for Authoring

| Operation | Minimum Workspace Role | Notes |
|---|---|---|
| CREATE TABLE, DROP TABLE | Contributor | |
| INSERT, UPDATE, DELETE | Contributor | Or Admin/Member |
| COPY INTO | Contributor | Also needs access to source storage |
| CREATE VIEW/PROCEDURE/FUNCTION | Contributor | Also available on Lakehouse/Mirrored DB SQLEP for read-only objects |
| ALTER TABLE | Contributor | |
| GRANT / DENY / REVOKE | Admin | |
| KILL sessions | Admin | |
| Git operations | Contributor | Must have Git repo access |

### COPY INTO Authentication

By default, COPY INTO uses the executing user's Entra ID credentials to access external storage. The user must have:
- **Storage Blob Data Reader** (or higher) role on the ADLS Gen2 account, OR
- A valid SAS token provided in the CREDENTIAL clause, OR
- Workspace identity configured for firewall-protected storage.

For OneLake sources (preview), the user needs appropriate Fabric permissions on the source item.

---

## Authoring Gotchas and Troubleshooting

| # | Issue | Cause | Resolution |
|---|---|---|---|
| 1 | Singleton INSERT causes poor query performance | Each INSERT creates a tiny Parquet file | Use INSERT...SELECT, CTAS, or COPY INTO. Remediate by CTAS + drop + rename. |
| 2 | ALTER COLUMN not supported | Fabric DW limited ALTER TABLE surface | Use CTAS workaround (CTAS Workaround for Unsupported Schema Changes) to recreate table with new schema |
| 3 | Snapshot isolation write conflict (error 24556/24706) | Concurrent UPDATE/DELETE/MERGE on same table | Avoid concurrent DML on same table; add retry logic with backoff |
| 4 | MERGE fails intermittently | Preview feature + table-level conflict detection | Use DELETE + INSERT pattern for production workloads |
| 5 | `DROP TABLE IF EXISTS` + `CREATE TABLE` loses time travel | Drop destroys history | Use `TRUNCATE TABLE` + `INSERT INTO` to preserve history |
| 6 | CTAS produces unexpected types | Type inference from SELECT expressions | Use explicit `CAST()` in the SELECT clause |
| 7 | Variables in CTAS fail | Not supported in Fabric | Use dynamic SQL with `sp_executesql` wrapping the CTAS |
| 8 | Constraints not enforced at DML time | All constraints require NOT ENFORCED | Constraints are metadata-only; validate data in ETL logic |
| 9 | IDENTITY gaps after rollback | By design — IDENTITY values consumed on attempt | Don't rely on IDENTITY being gapless; use for surrogate keys only |
| 10 | sp_rename on Lakehouse SQLEP fails | Not supported on SQL analytics endpoints | Only available on DW; manage lakehouse objects via Spark |
| 11 | Deployment pipeline drops and recreates table | ALTER TABLE in database project triggers full recreate | Apply schema changes manually; avoid ALTER TABLE in project |
| 12 | Stored procedure fails with snapshot conflict | DML inside long transaction + concurrent compaction | Keep transactions short; add retry logic; avoid unnecessary DDL in transactions |
| 13 | COPY INTO fails with auth error | User lacks Storage Blob Data Reader on ADLS Gen2 | Grant storage role; or use SAS token in CREDENTIAL clause |
| 14 | COPY INTO from OneLake fails | Preview feature; workspace identity not configured | Ensure workspace identity is provisioned; check firewall rules |
| 15 | WHILE loop in procedure is slow | Row-by-row processing is anti-pattern on distributed engine | Rewrite as set-based operations (INSERT...SELECT, UPDATE with JOIN) |
| 16 | Cursors not available | Not supported in Fabric DW | Replace with WHILE + ROW_NUMBER() pattern (Cursor Replacement Pattern); prefer set-based |
| 17 | Time travel returns current schema | FOR TIMESTAMP AS OF uses latest schema version | If columns were dropped, they won't appear in time-travel results |
| 18 | CTAS + rename loses GRANT/DENY | Security is on the original object which was dropped | Re-apply security (GRANT/DENY) after table swap |
| 19 | Background compaction conflicts with explicit transactions | Compaction commits between DML operations in long transaction | Keep transactions short; use retry logic |
| 20 | OPENROWSET slower than table queries | External file reads go through storage layer | Materialize frequently-accessed external data into warehouse tables |

---

## Common Authoring Patterns (End-to-End Examples)

### Full ELT Pipeline (COPY INTO → Stage → Transform → Load)

```sql
-- Step 1: Load raw data from external storage
COPY INTO dbo.Staging_RawSales
FROM 'https://storage.dfs.core.windows.net/landing/sales/2025-06/*.parquet'
WITH (FILE_TYPE = 'PARQUET');

-- Step 2: Transform and load into fact table
INSERT INTO dbo.FactSales (SaleID, ProductID, CustomerID, SaleDate, Amount)
SELECT
    SaleID,
    ProductID,
    CustomerID,
    CAST(SaleTimestamp AS date) AS SaleDate,
    CAST(RawAmount AS decimal(19,4)) AS Amount
FROM dbo.Staging_RawSales
WHERE RawAmount > 0 AND SaleID IS NOT NULL;

-- Step 3: Clean up staging
TRUNCATE TABLE dbo.Staging_RawSales;
```

### Incremental Load (Delete + Insert Pattern)

```sql
CREATE PROCEDURE dbo.sp_IncrementalLoad
    @CutoffDate date
AS
BEGIN
    BEGIN TRY
        BEGIN TRANSACTION;

        -- Remove records that will be refreshed
        DELETE FROM dbo.FactSales
        WHERE SaleDate >= @CutoffDate;

        -- Insert fresh data from lakehouse
        INSERT INTO dbo.FactSales
        SELECT *
        FROM SalesLakehouse.dbo.ProcessedSales
        WHERE SaleDate >= @CutoffDate;

        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0
            ROLLBACK TRANSACTION;
        THROW;
    END CATCH;
END;
GO
```

### Dimension SCD Type 1 (Overwrite)

```sql
CREATE PROCEDURE dbo.sp_UpdateDimCustomer
AS
BEGIN
    BEGIN TRY
        BEGIN TRANSACTION;

        -- Update changed attributes
        UPDATE tgt
        SET
            tgt.CustomerName = src.CustomerName,
            tgt.Email = src.Email,
            tgt.Region = src.Region
        FROM dbo.DimCustomer AS tgt
        INNER JOIN dbo.Staging_Customer AS src
            ON tgt.CustomerID = src.CustomerID
        WHERE tgt.CustomerName <> src.CustomerName
           OR tgt.Email <> src.Email
           OR tgt.Region <> src.Region;

        -- Insert new customers
        INSERT INTO dbo.DimCustomer (CustomerID, CustomerName, Email, Region)
        SELECT src.CustomerID, src.CustomerName, src.Email, src.Region
        FROM dbo.Staging_Customer AS src
        WHERE NOT EXISTS (
            SELECT 1 FROM dbo.DimCustomer AS tgt
            WHERE tgt.CustomerID = src.CustomerID
        );

        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0
            ROLLBACK TRANSACTION;
        THROW;
    END CATCH;
END;
GO
```

### Data Recovery via Time Travel

```sql
-- Discover when data was deleted
SELECT TOP 1 *
FROM dbo.FactSales
OPTION (FOR TIMESTAMP AS OF '2025-06-14T23:59:59.999');
-- If this returns rows that are missing from the current table, recovery is needed

-- Recover into a new table
CREATE TABLE dbo.FactSales_Recovered
AS
SELECT * FROM dbo.FactSales
OPTION (FOR TIMESTAMP AS OF '2025-06-14T23:59:59.999');

-- Merge recovered data back
INSERT INTO dbo.FactSales
SELECT r.*
FROM dbo.FactSales_Recovered AS r
WHERE NOT EXISTS (
    SELECT 1 FROM dbo.FactSales AS f
    WHERE f.SaleID = r.SaleID
);

DROP TABLE dbo.FactSales_Recovered;
```

### View Layer on Lakehouse SQLEP (Authoring on Read-Only Endpoint)

```sql
-- Connected to Lakehouse SQL analytics endpoint
-- (This is the only authoring available on SQLEP)

CREATE SCHEMA gold;
GO

CREATE VIEW gold.vw_DailySales
AS
SELECT
    CAST(SaleTimestamp AS date) AS SaleDate,
    ProductCategory,
    SUM(Amount) AS TotalSales,
    COUNT(*) AS TransactionCount
FROM dbo.RawSales
GROUP BY CAST(SaleTimestamp AS date), ProductCategory;
GO

CREATE FUNCTION gold.fn_SalesByCategory(@Category varchar(50))
RETURNS TABLE
AS
RETURN (
    SELECT SaleDate, TotalSales, TransactionCount
    FROM gold.vw_DailySales
    WHERE ProductCategory = @Category
);
GO

CREATE PROCEDURE gold.sp_SalesReport
    @StartDate date,
    @EndDate date
AS
BEGIN
    SELECT *
    FROM gold.vw_DailySales
    WHERE SaleDate BETWEEN @StartDate AND @EndDate
    ORDER BY SaleDate DESC;
END;
GO
```

---

## Quick Reference: Authoring Decision Guide

| Scenario | Recommended Approach |
|---|---|
| Initial bulk data load from ADLS Gen2 | `COPY INTO` (fastest throughput) |
| Load with transformations | OPENROWSET + CTAS or INSERT...SELECT |
| Ingest from another Fabric item | CTAS or INSERT...SELECT with 3-part naming |
| Upsert (production, concurrent) | DELETE + INSERT in transaction with retry logic |
| Upsert (low concurrency) | MERGE (preview) |
| Large-scale column transform | CTAS + sp_rename (table swap pattern) |
| Add a nullable column | ALTER TABLE ADD col type NULL |
| Change column data type | CTAS workaround (CTAS Workaround for Unsupported Schema Changes) |
| Rename table or column | sp_rename |
| Recover deleted data (< 30 days) | Time travel: FOR TIMESTAMP AS OF + CTAS |
| Stable reporting during ETL | Warehouse snapshots |
| Version control warehouse schema | Git integration + SQL database project |
| Build consumption layer on lakehouse | CREATE VIEW/FUNCTION/PROCEDURE on SQLEP |
| Automate ETL with T-SQL | Stored procedures + pipeline Script activity |
| Handle concurrent writes | Serialize by table; retry on conflict |
