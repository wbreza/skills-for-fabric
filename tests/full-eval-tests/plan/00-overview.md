# Master Evaluation Plan

## Objective

Evaluate all 8 FabricSkills for correctness, efficiency, and data consistency. Each skill is tested individually, then in combination with other skills to verify end-to-end workflows.

## Skills Under Test

| ID | Skill | Category | R/W |
|----|-------|----------|-----|
| S1 | `check-updates` | Utility | Read-only |
| S2 | `spark-authoring-cli` | Spark Authoring | Write |
| S3 | `spark-consumption-cli` | Spark Consumption | Read |
| S4 | `sqldw-authoring-cli` | SQL DW Authoring | Write |
| S5 | `sqldw-consumption-cli` | SQL DW Consumption | Read |
| S6 | `e2e-medallion-architecture` | Pipeline | Write+Read |
| S7 | `eventhouse-authoring-cli` | KQL / Eventhouse Authoring | Write |
| S8 | `eventhouse-consumption-cli` | KQL / Eventhouse Consumption | Read |

## Evaluation Phases

### Phase 0: Workspace Selection & Cleanup

Before any tests run, the evaluating agent must:

#### Step 0a: Workspace Selection

If no workspace is specified, **ask the user** for the target Fabric workspace name.

- **Default value:** `FabricCLITest`
- The selected workspace name is stored as `EVAL_WORKSPACE` and used for all subsequent eval phases.
- All prompts that reference "my workspace" resolve to `EVAL_WORKSPACE`.

#### Step 0b: Workspace Cleanup — Delete ALL Items

Delete **every item** in the selected workspace to ensure a clean slate. The workspace itself is preserved but fully emptied.

**Cleanup procedure:**
```
1. Resolve EVAL_WORKSPACE to its workspace ID
   GET https://api.fabric.microsoft.com/v1/workspaces?$filter=displayName eq '{EVAL_WORKSPACE}'

2. List all items in the workspace
   GET https://api.fabric.microsoft.com/v1/workspaces/{workspaceId}/items

3. Delete each item (lakehouses, warehouses, eventhouses, notebooks, pipelines,
   Spark job definitions, KQL databases, semantic models, reports, and any other items)
   DELETE https://api.fabric.microsoft.com/v1/workspaces/{workspaceId}/items/{itemId}

4. Verify the workspace is empty
   GET https://api.fabric.microsoft.com/v1/workspaces/{workspaceId}/items
   → Expected: empty list
```

> **⚠️ WARNING:** This step permanently deletes all items in the workspace. Ensure the correct workspace is selected.

### Phase 1: Data Generation
- Generate synthetic datasets (CSV, JSON, Parquet specs)
- Define expected schemas, row counts, and golden results
- See `01-data-generation.md`

### Phase 2: Individual Skill Evaluation
- Run each skill through a set of test prompts
- Measure success rate and token usage per prompt
- See `03-individual-skills/eval-*.md`

### Phase 3: Combined Skill Evaluation
- Chain write skills → read skills and verify consistency
- Run multi-step pipeline scenarios
- See `04-combined-skills/eval-*.md`

### Phase 4: Metrics Collection & Reporting
- Aggregate success rates, token counts, consistency scores
- See `02-metrics.md`

## Eval Execution Model

Each eval is a **prompt → skill invocation → result verification** loop:

> **Note:** All prompts that reference "my workspace" refer to the `EVAL_WORKSPACE` selected in Phase 0 (default: `FabricCLITest`).

```
For each eval case:
  1. Record start state (token counter, workspace state)
  2. Send the eval prompt to the agent
  3. Agent invokes the skill
  4. Capture: success/failure, token usage, output
  5. For write+read pairs: verify read output == expected data
  6. Log results to eval tracker
```

## Pass/Fail Criteria

| Metric | Pass Threshold |
|--------|---------------|
| Success Rate | ≥ 90% per skill |
| Token Usage | Within 2x of baseline (established in first run) |
| Read/Write Consistency | 100% exact match for all write→read pairs |

## Dependencies

- Active Microsoft Fabric workspace with capacity
- At least one Lakehouse provisioned
- At least one Data Warehouse provisioned
- At least one Eventhouse with a KQL Database provisioned
- Fabric API authentication configured (Azure CLI or token)
