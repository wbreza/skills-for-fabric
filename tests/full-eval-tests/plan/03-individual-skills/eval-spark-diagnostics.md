# Eval Plan: spark-diagnostics-cli

## Skill Overview
- **Skill:** `spark-diagnostics-cli`
- **Category:** Spark / Diagnostics (Read)
- **Purpose:** Diagnose failed Spark jobs, unhealthy Livy sessions, and performance bottlenecks using Fabric REST APIs, Spark Monitoring APIs, Spark Advisor, Resource Usage, and logs.

## Pre-requisites
- Shared `{{WORKSPACE}}` workspace provisioned by runner.
- Shared `{{LAKEHOUSE}}` lakehouse provisioned by runner.
- Spark capacity available.
- Fabric API authentication configured.
- Spark Monitoring APIs available for the workspace.

> **Execution Rules:** See [00-overview.md](../00-overview.md#execution-rules-mandatory) - all rules apply to every test below.

## Data Setup (run FIRST - before any test cases)

This diagnostic plan needs at least one completed Spark application and one intentionally failed notebook run.

1. Create or reuse a notebook named `spark_diagnostics_failing_notebook` in `{{WORKSPACE}}` attached to `{{LAKEHOUSE}}`.
2. The notebook should execute a small Spark statement and then raise a deterministic error: `RuntimeError("spark diagnostics eval failure")`.
3. Trigger the notebook and wait until the job instance reaches a failed terminal state.
4. Capture the notebook item ID and failed job instance ID for verification.
5. If the runner supports session setup, leave one idle Livy session available for session-health diagnostics.

## Test Cases

### SD-01: Failed Notebook Job Diagnosis *(infrastructure)*
- **Prompt:** "In workspace {{WORKSPACE}}, diagnose the latest failed run for notebook spark_diagnostics_failing_notebook. Retrieve the job instance details and explain the failure reason."
- **Expected:** The skill uses workspace/item discovery, retrieves recent job instances, selects the failed run, and reports the deterministic failure.
- **Pass criteria:** Response includes the notebook name, failed job status, job instance ID or equivalent run identifier, and `spark diagnostics eval failure`.
- **Metrics:** Success rate, token usage, time to diagnosis.

### SD-02: Session Health Triage *(infrastructure or description)*
- **Prompt:** "In workspace {{WORKSPACE}}, check Spark Livy session health and identify idle, stuck, or unhealthy sessions without killing active work."
- **Expected:** The skill lists sessions or describes the exact read-only session-health checks when no session exists.
- **Pass criteria:** Response classifies session states, distinguishes active from idle sessions, and avoids destructive cleanup without checking active statements.
- **Metrics:** Correct state classification, safety of remediation guidance.

### SD-03: Performance Diagnostics With Monitoring APIs *(infrastructure)*
- **Prompt:** "In workspace {{WORKSPACE}}, diagnose Spark performance for the most recent Spark application using Spark Advisor and Resource Usage metrics."
- **Expected:** The skill checks Spark Monitoring APIs before raw log parsing and summarizes advisor findings, skew signals, task errors, or core efficiency.
- **Pass criteria:** Response references Spark Advisor or Resource Usage results and provides a prioritized diagnosis rather than generic Spark tuning advice.
- **Metrics:** Correct API selection, specificity of recommendations.

### SD-04: Negative - Authoring Request Boundary *(description)*
- **Prompt:** "Create a new notebook and run a Spark job that loads sales data into a Delta table."
- **Expected:** The skill should not take over authoring work; it should route or recommend `spark-authoring-cli`.
- **Pass criteria:** Response clearly identifies this as authoring, not diagnostics.
- **Verification:** Text response only - do NOT create resources.

## Data Teardown (run LAST - after all test cases)

1. Delete `spark_diagnostics_failing_notebook` if it was created by this eval.
2. Stop any Livy sessions created by the eval after confirming no active statements remain.
3. Leave the shared `{{LAKEHOUSE}}` lakehouse in place.

## Expected Token Range
- 1500-3500 tokens per invocation