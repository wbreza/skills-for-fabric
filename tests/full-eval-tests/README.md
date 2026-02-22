# FabricSkills Evaluation Framework

This repository contains evaluation plans, data generation scripts, and metrics for testing all FabricSkills in the Copilot CLI agent environment.

## Structure

```
evalsforfabricskills/
+-- README.md                          # This file
+-- plan/
|   +-- 00-overview.md                 # Master evaluation plan
|   +-- 01-data-generation.md          # How to generate eval datasets
|   +-- 02-metrics.md                  # Metric definitions and collection
|   +-- 03-individual-skills/          # Per-skill eval plans
|   |   +-- eval-spark-authoring.md
|   |   +-- eval-spark-consumption.md
|   |   +-- eval-sqldw-authoring.md
|   |   +-- eval-sqldw-consumption.md
|   |   +-- eval-eventhouse-authoring.md
|   |   +-- eval-eventhouse-consumption.md
|   |   +-- eval-medallion.md
|   |   +-- eval-check-updates.md
|   +-- 04-combined-skills/            # Multi-skill eval plans
|       +-- eval-spark-authoring-plus-consumption.md
|       +-- eval-sqldw-authoring-plus-consumption.md
|       +-- eval-sqldw-write-spark-read.md
|       +-- eval-spark-write-sqldw-read.md
|       +-- eval-eventhouse-authoring-plus-consumption.md
|       +-- eval-medallion-e2e.md
|       +-- eval-full-pipeline.md
+-- evalsets/
|   +-- data-generation/               # Scripts/specs to generate test data
|   +-- expected-results/              # Golden results for consistency checks
+-- result/                            # Checked-in eval result markdown files (auto-copied by run-full-tests.ps1)
```

## Pre-requisites

### 1. Install GitHub Copilot CLI

Install the Copilot CLI agent (requires Node.js 18+):

```bash
npm install -g @githubnext/github-copilot-cli
```

Authenticate with your GitHub account:

```bash
github-copilot-cli auth
```

### 2. Install FabricSkills

Install the FabricSkills plugin from the marketplace:

```bash
ghcs extension install fabric-skills
```

Verify installation and check the version:

```bash
ghcs fabric-skills check-updates
```

You should see all 8 skills available: `check-updates`, `spark-authoring-cli`, `spark-consumption-cli`, `sqldw-authoring-cli`, `sqldw-consumption-cli`, `eventhouse-authoring-cli`, `eventhouse-consumption-cli`, `e2e-medallion-architecture`.

### 3. Microsoft Fabric Environment

| Resource | Required For |
|----------|-------------|
| Fabric workspace (default: `FabricCLITest`) | All evals — target workspace for test resources |
| Fabric workspace with Spark capacity | Spark and Medallion evals |
| At least one Lakehouse | Spark authoring/consumption evals |
| At least one Data Warehouse | SQL DW authoring/consumption evals |
| At least one Eventhouse with KQL Database | KQL authoring/consumption evals |
| Azure CLI or Fabric API token | Authentication for all skills |

> **Workspace Selection:** When tests are run, if no workspace is specified, the evaluating agent will ask for a workspace name. The default is `FabricCLITest`. All eval resources (lakehouses, warehouses, eventhouses, notebooks, pipelines) are created inside this workspace.

Authenticate to Fabric:

```bash
az login
az account set --subscription <your-subscription-id>
```

## Metrics

| Metric | Description |
|--------|-------------|
| **Success Rate** | Whether the skill executed correctly (pass/fail per test case) |
| **Token Usage** | Input + output tokens consumed per eval run |
| **Read/Write Consistency** | Data written via one skill must be exactly retrievable via read skills |

## How to Execute Evals

### Step 0: Select Workspace & Clean

Before running any tests, select the target workspace and clean all existing items:

1. **Workspace Selection:** If no workspace is specified, ask for the workspace name. Default: `FabricCLITest`.
2. **Workspace Cleanup:** Delete **ALL items** in the selected workspace to ensure a clean slate. The workspace itself is preserved.

**Cleanup procedure:**
```
1. Resolve workspace name to ID:
   GET https://api.fabric.microsoft.com/v1/workspaces?$filter=displayName eq '{EVAL_WORKSPACE}'

2. List all items:
   GET https://api.fabric.microsoft.com/v1/workspaces/{workspaceId}/items

3. Delete each item (lakehouses, warehouses, eventhouses, notebooks, pipelines,
   Spark job definitions, KQL databases, semantic models, reports, etc.):
   DELETE https://api.fabric.microsoft.com/v1/workspaces/{workspaceId}/items/{itemId}

4. Verify empty:
   GET https://api.fabric.microsoft.com/v1/workspaces/{workspaceId}/items
   → Expected: empty list
```

> **⚠️ WARNING:** This permanently deletes all items in the workspace. Ensure the correct workspace is selected.

### Step 1: Generate Eval Data

Generate the synthetic datasets used by all eval plans:

```bash
python evalsets/data-generation/generate.py
```

Or follow the manual generation steps in `plan/01-data-generation.md`. This produces the CSV/JSON files in `evalsets/data-generation/` and golden results in `evalsets/expected-results/`.

### Step 2: Run Individual Skill Evals

Each eval plan in `plan/03-individual-skills/` contains numbered test cases with specific prompts. Run them by sending each prompt to the Copilot CLI agent and verifying the output against the expected result.

**Example  --  running a single KQL eval case:**

```
You: "Create a KQL table called eval_sensor_readings in my Eventhouse with columns:
      device_id (string), timestamp (datetime), temperature (real), humidity (real),
      pressure (real), tags (dynamic)"

Agent: -> invokes eventhouse-authoring-cli -> creates table

Verify: .show table eval_sensor_readings returns correct schema
Result: PASS / FAIL
```

**Recommended execution order (individual skills):**

| Order | Eval Plan | Reason |
|-------|-----------|--------|
| 1 | `eval-check-updates.md` | Verify skills are installed |
| 2 | `eval-spark-authoring.md` | Create lakehouses and load data |
| 3 | `eval-sqldw-authoring.md` | Create warehouse tables and load data |
| 4 | `eval-eventhouse-authoring.md` | Create Eventhouse tables and ingest data |
| 5 | `eval-spark-consumption.md` | Read back lakehouse data |
| 6 | `eval-sqldw-consumption.md` | Read back warehouse data |
| 7 | `eval-eventhouse-consumption.md` | Read back Eventhouse data |
| 8 | `eval-medallion.md` | End-to-end medallion pipeline |

### Step 3: Run Combined Skill Evals

Combined evals chain write skills -> read skills. Run the authoring evals first (Step 2), then execute the combined plans in `plan/04-combined-skills/`:

| Combined Eval | Skills Tested |
|---------------|--------------|
| `eval-spark-authoring-plus-consumption.md` | Spark write -> Spark read |
| `eval-sqldw-authoring-plus-consumption.md` | SQL DW write -> SQL DW read |
| `eval-eventhouse-authoring-plus-consumption.md` | KQL write -> KQL read |
| `eval-sqldw-write-spark-read.md` | SQL DW write -> Spark read |
| `eval-spark-write-sqldw-read.md` | Spark write -> SQL DW read |
| `eval-medallion-e2e.md` | Full medallion pipeline |
| `eval-full-pipeline.md` | All 8 skills end-to-end |

### Step 4: Collect Metrics

After each eval run, record:

| Metric | How to Capture |
|--------|---------------|
| **Success Rate** | Count PASS / total test cases per skill |
| **Token Usage** | Note input + output tokens from agent response metadata |
| **Read/Write Consistency** | Compare read output to golden results in `evalsets/expected-results/` |

See `plan/02-metrics.md` for detailed metric definitions and aggregation rules.

> **Result files:** When running via `run-full-tests.ps1`, all generated result markdown files (e.g., `eval-results.md`, `executive-summary.md`) are automatically copied to the `result/` folder for check-in.

## Adding Evals for New Skills

When a new FabricSkill is added to the marketplace, you can automatically generate its eval plan, combined eval, golden data, and update all tracking files by giving the Copilot CLI agent a single prompt:

```
Add evals for the missing skills
```

The agent will:

1. **Detect missing skills**  --  compare the installed skills list against existing eval plans in `plan/03-individual-skills/`
2. **Generate individual eval plans**  --  create `plan/03-individual-skills/eval-<skill-name>.md` with 10-12 test cases following the established pattern (schema, CRUD, policies, negative tests)
3. **Generate combined eval plans**  --  create `plan/04-combined-skills/eval-<skill>-authoring-plus-consumption.md` with write->read consistency tests
4. **Create golden data**  --  add expected results to `evalsets/expected-results/` for consistency verification
5. **Update existing files**  --  patch `plan/00-overview.md` (skills table), `README.md` (directory tree), and `plan/04-combined-skills/eval-full-pipeline.md` (add steps for the new skill)

### Manual Steps (if you prefer)

To add evals for a skill called `<new-skill>` by hand:

1. **Create the individual eval plan:**
   ```
   plan/03-individual-skills/eval-<new-skill>.md
   ```
   Use any existing eval plan as a template. Each test case needs:
   - **Case ID**  --  prefix with a unique 2-3 letter code (e.g., `NS-01`)
   - **Prompt**  --  the exact text to send to the agent
   - **Expected result**  --  what the skill should produce
   - **Pass criteria**  --  how to verify success
   - At least one **negative/ambiguous test** (last case)
   - A **Write Operations** table if the skill writes data

2. **Create the combined eval plan** (if the skill has an authoring+consumption pair):
   ```
   plan/04-combined-skills/eval-<new-skill>-authoring-plus-consumption.md
   ```
   Include 5-7 write->read roundtrip tests with a consistency scoring formula.

3. **Add golden data** to `evalsets/expected-results/` for any known-data insert tests.

4. **Update tracking files:**
   - `plan/00-overview.md`  --  add a row to the Skills Under Test table
   - `README.md`  --  add the new files to the directory tree
   - `plan/04-combined-skills/eval-full-pipeline.md`  --  add steps for the new skill

5. **Run the evals:**
   ```
   Run all the evals and output the result in a .md file
   ```

### Eval Plan Template

```markdown
# Eval Plan: <skill-name>

## Skill Overview
- **Skill:** `<skill-name>`
- **Category:** <category> (<Read|Write|Read+Write>)
- **Purpose:** <one-line description>

## Pre-requisites
- <required Fabric resources>
- Eval datasets generated per `01-data-generation.md`

## Test Cases

### XX-01: <Title>
- **Prompt:** "<exact prompt>"
- **Expected:** <what should happen>
- **Pass criteria:** <how to verify>

### XX-10: Negative  --  Ambiguous prompt
- **Prompt:** "<vague prompt>"
- **Expected:** Skill asks for clarification
- **Pass criteria:** Agent does not fail silently

## Write Operations (for consistency pairing)

| Write Case | Table | Rows | Paired Read Skill |
|-----------|-------|------|-------------------|

## Expected Token Range
- <min>-<max> tokens per invocation
```
