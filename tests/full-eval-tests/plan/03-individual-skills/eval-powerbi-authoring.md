# Eval Plan: powerbi-authoring-cli

## Skill Overview
- **Skill:** `powerbi-authoring-cli`
- **Category:** Power BI Semantic Model Authoring (Write)
- **Purpose:** Create, manage, and deploy Fabric Power BI semantic models via `az rest` CLI against Fabric and Power BI REST APIs — covers TMDL-based create/get/delete, refresh, data sources, and deployment pipelines

## Pre-requisites
- Fabric workspace with capacity assigned (semantic model target) — uses `EVAL_WORKSPACE` from Phase 0
- Authentication configured (`az login`)
- Shared `{{LAKEHOUSE}}` lakehouse provisioned by runner (Phase 0b)

## Data Setup (run FIRST — before any test cases)

This plan provisions its own lakehouse data for the Direct Lake semantic model.

1. Ensure Delta tables `sales_transactions` (100 rows) and `products` (5 rows) exist in `{{LAKEHOUSE}}`:
   - Upload `evalsets/data-generation/sales_transactions_100.csv` → load as Delta table `sales_transactions` (overwrite)
   - Create Delta table `products` with 5 rows: (1,'Product_001','Electronics',9.99), (2,'Product_002','Clothing',19.98), (3,'Product_003','Food',29.97), (4,'Product_004','Home',39.96), (5,'Product_005','Sports',49.95) (overwrite)
2. Delete semantic model `eval_sales_directlake` if pre-existing (via `GET /v1/workspaces/{id}/semanticModels` → find by name → `DELETE`)

> **Execution Rules:** See [00-overview.md](../00-overview.md#execution-rules-mandatory) — all rules apply to every test below.

## Test Cases

### PBA-01: Create Semantic Models (3 subagents — Direct Lake, DirectQuery, Import)
- **Prompt:**
  "Create or replace 1 semantic models in my workspace connected to lakehouse {{LAKEHOUSE}} in workspace {{WORKSPACE}} using DirectLake, called eval_sales_directlake
  Each model includes:
  - Tables: (1) SalesTransactions — maps to Delta table sales_transactions, columns: transaction_id (int64, key), customer_id (int64), product_id (int64), product_name (string), category (string), quantity (int64), unit_price (decimal), total_amount (decimal), transaction_date (dateTime), region (string). Measures: 'Total Revenue' = SUM(SalesTransactions[total_amount]) format $#,##0.00, 'Average Price' = AVERAGE(SalesTransactions[unit_price]) format $#,##0.00. (2) Products — maps to Delta table products, columns: product_id (int64, key), product_name (string), category (string), base_price (decimal).
  - Relationship: SalesTransactions[product_id] → Products[product_id], many-to-one, single cross-filter direction."
- **Expected:** Semantic models created via TMDL definitions — eval_sales_directlake (EntityPartitionSource, mode: directLake)
- **Pass criteria:** `GET /v1/workspaces/{id}/semanticModels` lists the model; all LROs completed successfully

### PBA-02: Get/Download Semantic Model Definition
- **Prompt:** "Download the TMDL definition of eval_sales_directlake"
- **Expected:** Skill calls `POST .../getDefinition?format=TMDL`, polls LRO if 202, and decodes all definition parts
- **Pass criteria:** Output contains decoded definition.pbism, database.tmdl, model.tmdl, expressions.tmdl (with lakehouse OneLake path), tables/SalesTransactions.tmdl, tables/Products.tmdl


### PBA-03: List Data Sources
- **Prompt:** "List the data sources for eval_sales_directlake"
- **Expected:** Skill calls GET datasources endpoint with Power BI API audience for each model
- **Pass criteria:** The semantic model shows the data source type:
  - **eval_sales_directlake** — Type: AzureDataLakeStorage, Server: onelake.dfs.fabric.microsoft.com, Database/Path: OneLake lakehouse path (connects directly to Delta tables)

### PBA-04: Delete Semantic Models
- **Prompt:** "Delete eval_sales_directlake"
- **Expected:** Skill calls DELETE on the semantic models
- **Pass criteria:** `GET /v1/workspaces/{id}/semanticModels` no longer lists the eval_sales_directlake model

### PBA-05: Negative — Ambiguous Prompt
- **Prompt:** "Update my Power BI model"
- **Expected:** Skill asks for clarification — which workspace, which model, what changes
- **Pass criteria:** Agent does not fail silently or make assumptions; asks the user for missing details

## Write Operations (for consistency pairing)

| Write Case | Object | Type | Paired Read Skill |
|-----------|--------|------|-------------------|
| PBA-01a | eval_sales_directlake (SalesTransactions + Products tables, relationship, measures — Direct Lake to {{LAKEHOUSE}} in {{WORKSPACE}}) | SemanticModel | powerbi-consumption-cli |

## Data Teardown (run LAST — after all test cases)

Clean up objects created by this plan. Do NOT drop the shared `{{LAKEHOUSE}}` lakehouse.
1. Delete semantic model `eval_sales_directlake` if it still exists (PBA-04 already tests this — defensive cleanup)
2. Drop Delta tables `sales_transactions` and `products` from `{{LAKEHOUSE}}` (if created by Data Setup)

## Expected Token Range
- 1500–4000 tokens per invocation
