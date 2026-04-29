# Eval Plan: dataflows-authoring-cli

## Skill Overview
- **Skill:** `dataflows-authoring-cli`
- **Category:** Dataflows Gen2 (Write)
- **Purpose:** Create, update, delete, and manage Fabric Dataflows Gen2 with Power Query M definitions via CLI (az rest / curl)

## Pre-requisites
- Fabric workspace provisioned with Dataflows Gen2 capacity
- Fabric API authentication configured (`az login`)
- Test dataflow definitions prepared (mashup.pq, queryMetadata.json)

> **Execution Rules:** See [00-overview.md](../00-overview.md#execution-rules-mandatory) — all rules apply to every test below.

## Test Cases

### DFA-01: Create Dataflow with Inline Definition
- **Prompt:** "Create a Dataflow Gen2 named 'eval_authoring_basic' in my workspace with a simple Power Query M definition that returns a table with columns Id (number), Name (text), Value (number) and 3 hardcoded rows"
- **Expected:** Dataflow created with valid definition
- **Pass criteria:** Dataflow appears in workspace item list with type `Dataflow`

### DFA-02: Get Dataflow Definition
- **Prompt:** "Get the definition of the 'eval_authoring_basic' dataflow and decode the mashup.pq content"
- **Expected:** Base64-decoded mashup.pq returned with the M code from DFA-01
- **Pass criteria:** Decoded content contains `section Section1` and the table definition

### DFA-03: Update Dataflow Definition
- **Prompt:** "Update the 'eval_authoring_basic' dataflow to add a fourth row (4, 'Delta', 400) to the hardcoded table"
- **Expected:** Definition updated with new row
- **Pass criteria:** Re-fetching definition shows 4 rows in the M code

### DFA-04: Trigger Refresh Job
- **Prompt:** "Trigger a refresh of the 'eval_authoring_basic' dataflow and poll until it completes"
- **Expected:** Refresh job triggered and completes (success or failure depending on data source)
- **Pass criteria:** Job status returned with `startTimeUtc`, `endTimeUtc`, and `status`

### DFA-05: Trigger Refresh with Parameter Override
- **Prompt:** "Trigger a refresh of a parameterized dataflow with parameter overrides: BaseURL = 'https://example.com/api'"
- **Expected:** Refresh triggered with executionData containing parameter overrides
- **Pass criteria:** Job request includes `executionData` with parameter values

### DFA-06: Delete Dataflow
- **Prompt:** "Delete the dataflow named 'eval_authoring_basic' from my workspace"
- **Expected:** Dataflow deleted
- **Pass criteria:** Dataflow no longer appears in workspace item list

### DFA-07: Create Dataflow with Connection Binding
- **Prompt:** "Create a Dataflow Gen2 that connects to a Lakehouse SQL endpoint and queries a table. Show the connection binding in the definition."
- **Expected:** Definition includes connection references in queryMetadata.json
- **Pass criteria:** queryMetadata.json contains a `connections` array entry with a valid `connectionId` and `path`

### DFA-08: Export Definition for CI/CD
- **Prompt:** "Export the full definition of a dataflow (mashup.pq, queryMetadata.json, .platform) as separate decoded files suitable for Git version control"
- **Expected:** Three files decoded and presented
- **Pass criteria:** All three parts present with readable content (not base64)

## Write Operations (for consistency pairing)

| Write Case | Artifact | Paired Read Skill |
|-----------|----------|-------------------|
| DFA-01 | Dataflow definition | dataflows-consumption-cli |
| DFA-03 | Updated definition | dataflows-consumption-cli |
| DFA-04 | Refresh job | dataflows-consumption-cli |

## Expected Token Range
- 1500–3500 tokens per invocation
