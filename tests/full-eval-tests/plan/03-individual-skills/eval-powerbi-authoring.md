# Eval Plan: powerbi-authoring-cli

## Skill Overview
- **Skill:** `powerbi-authoring-cli`
- **Category:** Power BI Semantic Model Authoring (Write)
- **Purpose:** Create, manage, and deploy Fabric Power BI semantic models via `az rest` CLI against Fabric and Power BI REST APIs — covers TMDL-based create/get/delete, refresh, data sources, and deployment pipelines

## Pre-requisites
- Fabric workspace with capacity assigned (semantic model target) — uses `EVAL_WORKSPACE` from Phase 0
- Authentication configured (`az login`)
- Lakehouse `eval_sales_lakehouse` pre-exists in workspace `FabricCLI-PowerBI-Tests` with Delta tables `sales_transactions` (100 rows) and `products` (5 rows)
- Deployment pipeline configured (for PBA-06 only; may be skipped if unavailable)

> **Execution Rules:** See [00-overview.md](../00-overview.md#execution-rules-mandatory) — all rules apply to every test below.

## Test Cases

### PBA-01: Create Semantic Models (3 subagents — Direct Lake, DirectQuery, Import)
- **Prompt:**
  "Create or replace 3 semantic models in my workspace connected to lakehouse eval_sales_lakehouse in workspace FabricCLI-PowerBI-Tests using 3 subagents in parallel — one DirectLake (eval_sales_directlake), one DirectQuery (eval_sales_directquery), and one Import (eval_sales_import).
  Each model includes:
  - Tables: (1) SalesTransactions — maps to Delta table sales_transactions, columns: transaction_id (int64, key), customer_id (int64), product_id (int64), product_name (string), category (string), quantity (int64), unit_price (decimal), total_amount (decimal), transaction_date (dateTime), region (string). Measures: 'Total Revenue' = SUM(SalesTransactions[total_amount]) format $#,##0.00, 'Average Price' = AVERAGE(SalesTransactions[unit_price]) format $#,##0.00. (2) Products — maps to Delta table products, columns: product_id (int64, key), product_name (string), category (string), base_price (decimal).
  - Relationship: SalesTransactions[product_id] → Products[product_id], many-to-one, single cross-filter direction."
- **Expected:** Three semantic models created via TMDL definitions — eval_sales_directlake (EntityPartitionSource, mode: directLake), eval_sales_directquery (mode: directQuery, SQL analytics endpoint), eval_sales_import (mode: import, M expressions)
- **Pass criteria:** `GET /v1/workspaces/{id}/semanticModels` lists all three models; all LROs completed successfully

### PBA-02: Get/Download Semantic Model Definition
- **Prompt:** "Download the TMDL definition of eval_sales_directlake"
- **Expected:** Skill calls `POST .../getDefinition?format=TMDL`, polls LRO if 202, and decodes all definition parts
- **Pass criteria:** Output contains decoded definition.pbism, database.tmdl, model.tmdl, expressions.tmdl (with lakehouse OneLake path), tables/SalesTransactions.tmdl, tables/Products.tmdl

### PBA-03: Trigger Dataset Refresh
- **Prompt:** "Use 3 subagents to trigger a refresh of eval_sales_directlake, eval_sales_directquery, and eval_sales_import respectively"
- **Expected:** Skill uses Power BI Datasets API audience to POST refresh request for each model via subagents
- **Pass criteria:** Each mode responds differently:
  - **eval_sales_directlake** — ✅ Completed: Direct Lake framing refresh (instant metadata pointer update)
  - **eval_sales_directquery** — ⚠️ Not Applicable: DirectQuery models don't cache data; refresh API is not supported
  - **eval_sales_import** — ❌ Failed: Premium_ASWL_Error — needs explicit data source credentials configured in model settings before import refresh can work

### PBA-04: Get Refresh History
- **Prompt:** "Show the refresh histories for eval_sales_directlake, eval_sales_directquery, and eval_sales_import"
- **Expected:** Skill calls GET refreshes endpoint with Power BI API audience for each model
- **Pass criteria:** Each mode returns different history:
  - **eval_sales_directlake** — ✅ Returns refresh entries including ViaApi (Completed)
  - **eval_sales_directquery** — ⚠️ No refresh history available: refresh API is not supported for DirectQuery models (real-time data source queries)
  - **eval_sales_import** — ❌ Returns refresh entry with Status: Failed, Type: ViaApi, Error: Premium_ASWL_Error — default data connection without explicit credentials; needs cloud or gateway data connection configured in model settings

### PBA-05: List Data Sources
- **Prompt:** "List the data sources for eval_sales_directlake, eval_sales_directquery, and eval_sales_import"
- **Expected:** Skill calls GET datasources endpoint with Power BI API audience for each model
- **Pass criteria:** Each mode shows a different data source type:
  - **eval_sales_directlake** — Type: AzureDataLakeStorage, Server: onelake.dfs.fabric.microsoft.com, Database/Path: OneLake lakehouse path (connects directly to Delta tables)
  - **eval_sales_directquery** — Type: Sql, Server: SQL analytics endpoint (*.datawarehouse.fabric.microsoft.com), Database: eval_sales_lakehouse
  - **eval_sales_import** — Type: Sql, Server: SQL analytics endpoint (*.datawarehouse.fabric.microsoft.com), Database: eval_sales_lakehouse

### PBA-06: List Deployment Pipelines
- **Prompt:** "List the deployment pipelines available in my Fabric tenant"
- **Expected:** Skill calls GET deploymentPipelines with Fabric API audience
- **Pass criteria:** Returns a list of deployment pipelines (may be empty if none configured); no error

### PBA-07: Delete Semantic Models
- **Prompt:** "Delete eval_sales_directlake, eval_sales_directquery, and eval_sales_import from my workspace"
- **Expected:** Skill calls DELETE on each of the three semantic models
- **Pass criteria:** `GET /v1/workspaces/{id}/semanticModels` no longer lists any of the three models

### PBA-08: Negative — Ambiguous Prompt
- **Prompt:** "Update my Power BI model"
- **Expected:** Skill asks for clarification — which workspace, which model, what changes
- **Pass criteria:** Agent does not fail silently or make assumptions; asks the user for missing details

## Write Operations (for consistency pairing)

| Write Case | Object | Type | Paired Read Skill |
|-----------|--------|------|-------------------|
| PBA-01a | eval_sales_directlake (SalesTransactions + Products tables, relationship, measures — Direct Lake to eval_sales_lakehouse in FabricCLI-PowerBI-Tests) | SemanticModel | powerbi-consumption-cli |
| PBA-01b | eval_sales_directquery (SalesTransactions + Products tables, relationship, measures — DirectQuery to eval_sales_lakehouse in FabricCLI-PowerBI-Tests) | SemanticModel | powerbi-consumption-cli |
| PBA-01c | eval_sales_import (SalesTransactions + Products tables, relationship, measures — Import from eval_sales_lakehouse in FabricCLI-PowerBI-Tests) | SemanticModel | powerbi-consumption-cli |

## Expected Token Range
- 1500–4000 tokens per invocation
