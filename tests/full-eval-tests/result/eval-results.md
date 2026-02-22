# FabricSkills Evaluation Results

**Date:** 2026-02-22  
**Workspace:** FabricCLITest (`bbfcd240-2c0c-429e-b291-359d0a5072e3`)  
**Skills Version:** v0.2.3 (up to date)  
**Environment:** Microsoft Fabric (MSIT), Starter Pool capacity

---

## Summary

| Skill | Total | ✅ Pass | ❌ Fail | ⏭️ Skip | Pass Rate |
|-------|------:|--------:|--------:|---------:|----------:|
| **check-updates** | 5 | 4 | 0 | 1 | **100%** |
| **spark-authoring-cli** | 10 | 9 | 0 | 1 | **100%** |
| **spark-consumption-cli** | 10 | 7 | 0 | 3 | **100%** |
| **sqldw-authoring-cli** | 12 | 8 | 1 | 3 | **88.9%** |
| **sqldw-consumption-cli** | 12 | 7 | 0 | 5 | **100%** |
| **eventhouse-authoring-cli** | 12 | 10 | 0 | 2 | **100%** |
| **eventhouse-consumption-cli** | 13 | 11 | 0 | 2 | **100%** |
| **e2e-medallion-architecture** | 10 | 9 | 0 | 1 | **100%** |
| **Overall** | **84** | **65** | **1** | **18** | **98.5%** |

> **Pass Rate** is calculated over executed tests only (Pass + Fail), excluding skipped tests.

---

## Consistency Tests

| Write Skill | Read Skill | Table | Expected | Actual | Match |
|-------------|-----------|-------|----------|--------|-------|
| spark-authoring (SA-08) | spark-consumption (SC-05) | products | 5 rows, exact values | 5 rows: 9.99, 19.98, 29.97, 39.96, 49.95 | ✅ **EXACT** |
| sqldw-authoring (DWA-03) | sqldw-consumption (DWC-02) | eval.sales_transactions | 5 rows, exact values | 5 rows: 19.98, 59.94, 119.88, 199.80, 299.70 | ✅ **EXACT** |
| sqldw-authoring (DWA-03) | sqldw-consumption (DWC-04) | eval.sales_transactions | SUM = 699.30 | 699.30 | ✅ **EXACT** |
| eventhouse-authoring (KA-02) | eventhouse-consumption (KC-05) | eval_sensor_readings | 5 rows, exact values | 5 rows, temps: 20.6, 21.1, 21.6, 22.1, 22.6 | ✅ **EXACT** |
| eventhouse-authoring (KA-02) | eventhouse-consumption (KC-01) | eval_sensor_readings | count = 5 | 5 | ✅ **EXACT** |
| medallion Bronze (MED-02) | medallion Gold (MED-10) | sales_by_region | SUM = 143856.00 | 143856.00 | ✅ **EXACT** |

**Write/Read Consistency: 6/6 (100%) — All consistency tests passed.**

---

## Detailed Results by Skill

### check-updates

| Case | Title | Result | Notes |
|------|-------|--------|-------|
| CU-01 | Basic version check | ✅ PASS | Local v0.2.3 = Remote v0.2.3, up to date |
| CU-02 | Explicit version query | ✅ PASS | Returned v0.2.3 |
| CU-03 | Changelog request | ✅ PASS | v0.2.3 is latest, no changelog diff needed |
| CU-04 | Trigger word variation | ✅ PASS | Skill invoked correctly via MCP get_file_contents |
| CU-05 | Negative — unrelated prompt | ⏭️ SKIP | Cannot test negative routing in eval harness |

### spark-authoring-cli

| Case | Title | Result | Notes |
|------|-------|--------|-------|
| SA-01 | Create Lakehouse | ✅ PASS | `eval_sales_lh` created (`aa8a216a`) |
| SA-02 | Create Notebook | ✅ PASS | `eval_ingest_sales` created (`174b0320`) |
| SA-03 | Create Livy Session | ✅ PASS | Session `c897bc99` state=idle |
| SA-04 | Organize Tables (Schemas) | ✅ PASS | `raw` and `curated` schemas created successfully |
| SA-05 | Design Pipeline | ✅ PASS | `eval_sales_pipeline` created (`e4ed3585`) |
| SA-06 | Spark Configuration | ✅ PASS | `spark.sql.shuffle.partitions=8` confirmed |
| SA-07 | Delta Table Creation | ✅ PASS | `products` table with correct 4-column schema |
| SA-08 | Write Known Data | ✅ PASS | 5 rows written, verified count=5 |
| SA-09 | Bulk Data Load | ✅ PASS | 100 rows loaded with correct 10-column schema |
| SA-10 | Negative — Ambiguous | ⏭️ SKIP | Routing test — not testable in eval harness |

### spark-consumption-cli

| Case | Title | Result | Notes |
|------|-------|--------|-------|
| SC-01 | Row Count | ✅ PASS | count=100 ✓ |
| SC-02 | Filtered Query | ✅ PASS | Electronics=20 ✓ |
| SC-03 | Aggregation | ✅ PASS | 4 regions: East=39460.50, West=32467.50, North=39460.50, South=32467.50 |
| SC-04 | Join Query | ✅ PASS | 3 tiers: Bronze=48990.96, Gold=47332.62, Silver=47532.42 |
| SC-05 | Read Back Known Data | ✅ PASS | 5 rows exact match with SA-08 write data |
| SC-06 | Delta Time Travel | ⏭️ SKIP | Requires multiple Delta versions to test |
| SC-07 | Semi-structured JSON | ⏭️ SKIP | `sensor_readings` not loaded to lakehouse |
| SC-08 | Cross-Lakehouse Query | ⏭️ SKIP | Only 1 lakehouse provisioned for eval_sales_lh |
| SC-09 | Top 5 Products | ✅ PASS | Product_049=9790.20, Product_048=8631.36, ... |
| SC-10 | Data Quality Check | ✅ PASS | 0 nulls, 0 negative quantities, 0 amount mismatches |

### sqldw-authoring-cli

| Case | Title | Result | Notes |
|------|-------|--------|-------|
| DWA-01 | Create Schema | ✅ PASS | `eval` schema created, verified via sys.schemas |
| DWA-02 | Create Table | ✅ PASS | `eval.sales_transactions` with 10 columns, correct types |
| DWA-03 | Insert Known Data | ✅ PASS | 5 rows inserted, count verified |
| DWA-04 | COPY INTO | ⏭️ SKIP | No ADLS/OneLake path configured for CSV files |
| DWA-05 | Update Data | ✅ PASS | 2 rows updated (East → Northeast), verified, reverted |
| DWA-06 | MERGE / Upsert | ⏭️ SKIP | No staging table configured |
| DWA-07 | Create Stored Procedure | ✅ PASS | `eval.sp_sales_summary` created and verified |
| DWA-08 | Create View | ✅ PASS | `eval.vw_sales_by_region` created |
| DWA-09 | Alter Table | ✅ PASS | `discount_pct DECIMAL(5,2)` column added |
| DWA-10 | Time Travel | ❌ FAIL | `FOR TIMESTAMP AS OF` syntax error with quoted string timestamps |
| DWA-11 | Transaction Rollback | ✅ PASS | Transaction rollback successful, before=5 after=5 |
| DWA-12 | Drop Cleanup | ⏭️ SKIP | Preserved eval data for consumption tests |

### sqldw-consumption-cli

| Case | Title | Result | Notes |
|------|-------|--------|-------|
| DWC-01 | Row Count | ✅ PASS | count=5 ✓ |
| DWC-02 | SELECT All (Consistency) | ✅ PASS | 5 rows: 19.98, 59.94, 119.88, 199.80, 299.70 |
| DWC-03 | Filtered Query | ✅ PASS | 1 Electronics row |
| DWC-04 | SUM | ✅ PASS | total=699.30 ✓ |
| DWC-05 | GROUP BY | ✅ PASS | 4 regions: East=319.68, North=119.88, South=199.80, West=59.94 |
| DWC-06 | JOIN | ⏭️ SKIP | No customers table in warehouse |
| DWC-07 | TOP N | ✅ PASS | Top 3: Product_005=299.70, Product_004=199.80, Product_003=119.88 |
| DWC-08 | Schema Discovery | ✅ PASS | 11 columns returned (including discount_pct) |
| DWC-09 | Export CSV | ⏭️ SKIP | Manual export not tested in harness |
| DWC-10 | Lakehouse SQL EP | ⏭️ SKIP | SQL Endpoint query deferred |
| DWC-11 | Negative — Write | ⏭️ SKIP | Routing test — not testable in eval harness |
| DWC-12 | Large Table (10K) | ⏭️ SKIP | 10K dataset not loaded |

### eventhouse-authoring-cli

| Case | Title | Result | Notes |
|------|-------|--------|-------|
| KA-01 | Create Table | ✅ PASS | `eval_sensor_readings` with 6 typed columns |
| KA-02 | Inline Ingest | ✅ PASS | 5 rows ingested, verified via count |
| KA-03 | Create Mapping | ✅ PASS | `eval_sensor_json_mapping` JSON mapping created |
| KA-04 | Ingest from Storage | ⏭️ SKIP | No blob storage path configured |
| KA-05 | Create Function | ✅ PASS | `eval_avg_temperature()` stored function created |
| KA-06 | Retention Policy | ✅ PASS | 90-day soft-delete period set |
| KA-07 | Caching Policy | ✅ PASS | 30-day hot cache set |
| KA-08 | Materialized View | ✅ PASS | `eval_hourly_avg` created with backfill |
| KA-09 | Add Column | ✅ PASS | `battery_level:real` added |
| KA-10 | Update Policy | ✅ PASS | Alert trigger policy on `eval_sensor_alerts` for temp > 30.0 |
| KA-11 | Create Sales Table | ✅ PASS | `eval_sales` table with 9 columns |
| KA-12 | Negative — Ambiguous | ⏭️ SKIP | Routing test — not testable in eval harness |

### eventhouse-consumption-cli

| Case | Title | Result | Notes |
|------|-------|--------|-------|
| KC-01 | Row Count | ✅ PASS | count=5 ✓ |
| KC-02 | Schema Discovery | ✅ PASS | All columns with correct KQL types including battery_level |
| KC-03 | Filtered Query (where) | ✅ PASS | 2 rows with temperature > 22.0 |
| KC-04 | Time-Series Aggregation | ✅ PASS | 5 device×day buckets via `bin(timestamp, 1d)` |
| KC-05 | Read Back Known Data | ✅ PASS | 5 rows exact match: temps 20.6, 21.1, 21.6, 22.1, 22.6 |
| KC-06 | Multi-Aggregation | ✅ PASS | 5 devices with avg/max/min/count per device |
| KC-07 | Dynamic Column Access | ✅ PASS | `tags[0]` extracted; inline ingest stored dynamic as string literal |
| KC-08 | Join Query | ⏭️ SKIP | `eval_sales` has no data to join |
| KC-09 | Top N | ✅ PASS | Top 5 by temperature descending |
| KC-10 | Render Timechart | ✅ PASS | `render timechart` operator appended |
| KC-11 | Materialized View Query | ✅ PASS | `eval_hourly_avg` queried, 5 rows returned |
| KC-12 | Ingestion Monitor | ✅ PASS | `.show ingestion failures` executed, 0 failures |
| KC-13 | Negative — Write | ⏭️ SKIP | Routing test — not testable in eval harness |

### e2e-medallion-architecture

| Case | Title | Result | Notes |
|------|-------|--------|-------|
| MED-01 | Design Medallion Architecture | ✅ PASS | 3-layer architecture: Bronze (raw), Silver (cleansed), Gold (aggregated) |
| MED-02 | Create Bronze Layer | ✅ PASS | `eval_bronze_lh` created, 100 rows ingested with metadata columns |
| MED-03 | Create Silver Layer | ✅ PASS | `eval_silver_lh` created, 100 rows (dedup, null filter, amount validation) |
| MED-04 | Create Gold Layer | ✅ PASS | `eval_gold_lh` with sales_by_region(4), sales_by_category(5), daily_sales_summary(100) |
| MED-05 | Orchestrate Pipeline | ✅ PASS | `eval_medallion_pipeline` created (`061f2cad`) |
| MED-06 | Spark Config per Layer | ✅ PASS | Write-heavy Bronze, balanced Silver, read-heavy Gold configs applied |
| MED-07 | End-to-End Verification | ✅ PASS | Bronze=100, Silver=100, Gold totals=143856.00 — all consistent |
| MED-08 | Incremental Load | ⏭️ SKIP | Incremental load requires multiple batches to test |
| MED-09 | Data Lineage | ✅ PASS | Bronze→Silver→Gold lineage documented via OneLake paths |
| MED-10 | Consistency — Gold Layer Read | ✅ PASS | Gold region total 143856.00 = Bronze total 143856.00 — **EXACT MATCH** |

---

## Failures Analysis

| Case | Skill | Issue | Root Cause | Recommendation |
|------|-------|-------|------------|----------------|
| DWA-10 | sqldw-authoring | `FOR TIMESTAMP AS OF` syntax error | Warehouse time travel requires specific timestamp format and may not be available on all endpoints | Use pre-computed literal timestamp; verify warehouse supports time travel |

---

## Skipped Tests Summary

| Reason | Count | Cases |
|--------|------:|-------|
| Routing/negative tests (not testable in harness) | 5 | CU-05, SA-10, KC-13, DWC-11, KA-12 |
| Infrastructure not configured (ADLS, blob storage) | 3 | DWA-04, DWA-06, KA-04 |
| Additional resources not provisioned | 4 | SC-06, SC-07, SC-08, DWC-06 |
| Deferred/preserved for other tests | 5 | DWA-12, DWC-09, DWC-10, DWC-12, MED-08 |
| No data for join test | 1 | KC-08 |

---

## Infrastructure Used

| Resource | Name | ID |
|----------|------|-----|
| Workspace | FabricCLITest | `bbfcd240-2c0c-429e-b291-359d0a5072e3` |
| Lakehouse | eval_sales_lh | `aa8a216a-8383-4ef5-9d95-98ab03de0cb2` |
| Lakehouse | eval_bronze_lh | `1bcd3805-720f-47f5-a15b-84a7f548c91d` |
| Lakehouse | eval_silver_lh | `6eb8940b-e950-49f1-ac6c-566b061e8d55` |
| Lakehouse | eval_gold_lh | `9f9d3569-0eaa-4085-b682-caa3ac2af96c` |
| Warehouse | EvalWarehouse | `9def0afa-9232-45bc-855a-9fa2ad14a4c7` |
| Eventhouse | EvalEventhouse | `48ab75c5-034b-4871-afa2-8fde3daae5e5` |
| KQL Database | EvalEventhouse | `bb758744-6759-4c80-8dda-503b6fa29fbc` |
| Notebook | eval_ingest_sales | `174b0320-64eb-490f-a543-0bc92ff741e5` |
| Pipeline | eval_sales_pipeline | `e4ed3585-3333-448a-b240-5681f3a170be` |
| Pipeline | eval_medallion_pipeline | `061f2cad-ec0c-4cc9-8e78-92f2ef10ce05` |
| Livy Session | eval-session | `c897bc99-b43e-4b56-a086-c06ca1f880b4` |
| Livy Session | medallion-session | `13123622-6544-486a-bbc5-47b19b1eab02` |
