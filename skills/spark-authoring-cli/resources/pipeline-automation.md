# Pipeline Automation — CLI Resource

Essential CLI patterns for data pipeline automation and orchestration in Microsoft Fabric.

## Prerequisite Knowledge

Read these companion documents — they contain the foundational context this resource depends on:

- [COMMON-CORE.md](../../../common/COMMON-CORE.md) — Fabric REST API patterns, authentication, token audiences, item discovery.
- [COMMON-CLI.md](../../../common/COMMON-CLI.md) — `az rest`, `az login`, token acquisition, Fabric REST via CLI.  
- [SPARK-AUTHORING-CORE.md](../../../common/SPARK-AUTHORING-CORE.md) — Pipeline orchestration patterns and workflow management.

This resource adds: **how to create, deploy, and manage** data pipeline automation workflows using CLI tools.

---

## 0. Prerequisites

**Environment Setup**: Apply environment detection pattern from COMMON-CORE.md §2.4 to set:
- `$FABRIC_API_BASE` and `$FABRIC_RESOURCE_SCOPE` (MSIT vs Public endpoints)  
- `$FABRIC_API_URL` for pipeline API calls

**Authentication**: Use patterns from COMMON-CLI.md §1.5 for token acquisition.

## 1. Tool Stack

| Tool | Role | Install |
|---|---|---|
| `az` CLI | **Primary**: Pipeline REST operations via `az rest` | Pre-installed in most dev environments |
| `jq` | JSON processing for pipeline definitions | Pre-installed or trivial |
| `git` | Version control for pipeline definitions | Pre-installed or trivial |

> **Agent check** — verify before first pipeline operation:
> ```bash
> az account show >/dev/null 2>&1 || echo "Run 'az login' first"
> ```

---

## 2. Pipeline Creation

```bash
# Create basic pipeline with Notebook activity
create_fabric_pipeline() {
    local workspace_id="$1"
    local pipeline_name="$2"
    local notebook_id="$3"
    
    # Pipeline definition with activities
    pipeline_json=$(cat << EOF
{
  "displayName": "$pipeline_name",
  "description": "Created via FabricSkills CLI",
  "properties": {
    "activities": [
      {
        "name": "ProcessData",
        "type": "SparkJob",
        "sparkJob": {
          "notebookId": "$notebook_id",
          "parameters": {
            "processing_date": {
              "type": "String", 
              "defaultValue": "@formatDateTime(utcnow(), 'yyyy-MM-dd')"
            }
          }
        }
      }
    ],
    "parameters": {
      "ProcessDate": {
        "type": "String",
        "defaultValue": "@formatDateTime(utcnow(), 'yyyy-MM-dd')"
      }
    }
  }
}
EOF
)

    # Create the pipeline artifact
    pipeline_id=$(az rest --method post --resource "$FABRIC_RESOURCE_SCOPE" --url "$FABRIC_API_URL/workspaces/$workspace_id/items" --body '{
        "displayName": "'$pipeline_name'",
        "type": "DataPipeline"
    }' --query "id" --output tsv)
    
    echo "✅ Pipeline created with ID: $pipeline_id"
    
    # Update pipeline definition
    az rest --method post --resource "$FABRIC_RESOURCE_SCOPE" --url "$FABRIC_API_URL/workspaces/$workspace_id/items/$pipeline_id/updateDefinition" --body "$pipeline_json"
    
    echo "✅ Pipeline definition updated with Notebook activity"
    return $pipeline_id
}

# Execute pipeline 
run_fabric_pipeline() {
    local workspace_id="$1"
    local pipeline_id="$2" 
    local parameters="$3"
    
    run_id=$(az rest --method post --resource "$FABRIC_RESOURCE_SCOPE" --url "$FABRIC_API_URL/workspaces/$workspace_id/items/$pipeline_id/jobs/instances?jobType=Pipeline" --body "{
        \"executionData\": {
            \"parameters\": $parameters
        }
    }" --query "id" --output tsv)
    
    echo "✅ Pipeline run started: $run_id"
    return $run_id
}

# Example usage
# workspace_id="your-workspace-id"
# notebook_id="your-notebook-id" 
# pipeline_id=$(create_fabric_pipeline "$workspace_id" "DataProcessingPipeline" "$notebook_id")
# run_id=$(run_fabric_pipeline "$workspace_id" "$pipeline_id" '{"ProcessDate":"2024-01-15"}')
```

---

## 2. Pipeline Scheduling

```bash
# Manual pipeline execution
az rest --method post --resource "$FABRIC_RESOURCE_SCOPE" --url "$FABRIC_API_URL/workspaces/{workspaceId}/items/{pipelineId}/jobs/instances?jobType=Pipeline" --body '{
  "executionData": {
    "parameters": {
      "ProcessDate": "2024-01-15",
      "InputPath": "/data/input/"
    }
  }
}' --query "id" --output tsv

# Note: Scheduled triggers typically managed via Fabric Portal
# Trigger types: Schedule, Blob Events, Manual
```

---

## 3. Pipeline Monitoring

```bash  
# List pipeline runs
az rest --resource "$FABRIC_RESOURCE_SCOPE" --url "$FABRIC_API_URL/workspaces/{workspaceId}/items/{pipelineId}/jobs/instances" --query "value[].{id:id,status:status,startTime:startTime}" --output table

# Get run details  
az rest --resource "$FABRIC_RESOURCE_SCOPE" --url "$FABRIC_API_URL/workspaces/{workspaceId}/items/{pipelineId}/jobs/instances/{runId}" --query "{status:status,startTime:startTime,endTime:endTime}" --output json

# Activity-level status
az rest --resource "$FABRIC_RESOURCE_SCOPE" --url "$FABRIC_API_URL/workspaces/{workspaceId}/items/{pipelineId}/jobs/instances/{runId}" --query "properties.activities[].{name:name,status:status}" --output table
```

---

## 4. Pipeline Templates

### Sequential Processing
```json
{
  "activities": [
    {"name": "Ingest", "type": "SparkJob"},
    {"name": "Transform", "type": "SparkJob", "dependsOn": [{"activity": "Ingest", "dependencyConditions": ["Succeeded"]}]},
    {"name": "Load", "type": "SparkJob", "dependsOn": [{"activity": "Transform", "dependencyConditions": ["Succeeded"]}]}
  ]
}
```

### Parallel Processing  
```json
{
  "activities": [
    {"name": "Validate", "type": "SparkJob"},
    {"name": "ProcessA", "type": "SparkJob", "dependsOn": [{"activity": "Validate", "dependencyConditions": ["Succeeded"]}]}, 
    {"name": "ProcessB", "type": "SparkJob", "dependsOn": [{"activity": "Validate", "dependencyConditions": ["Succeeded"]}]},
    {"name": "Aggregate", "type": "SparkJob", "dependsOn": [{"activity": "ProcessA", "dependencyConditions": ["Succeeded"]}, {"activity": "ProcessB", "dependencyConditions": ["Succeeded"]}]}
  ]
}
```

### Error Handling
```json
{
  "name": "ProcessWithRetry",
  "type": "SparkJob",
  "policy": {
    "timeout": "01:00:00",
    "retry": 3,
    "retryIntervalInSeconds": 300
  }
}
```

---

## 5. CI/CD Integration

```bash
# Validate pipeline JSON
jq empty pipeline.json || echo "Invalid JSON"

# Deploy pipeline using function from §2
workspace_id="$WORKSPACE_ID"
notebook_id="$NOTEBOOK_ID"
pipeline_id=$(create_fabric_pipeline "$workspace_id" "CI-Pipeline" "$notebook_id")

# Test deployment using function from §2  
run_id=$(run_fabric_pipeline "$workspace_id" "$pipeline_id" '{"ProcessDate":"2024-01-15"}')
echo "✅ CI/CD pipeline deployed and tested: $run_id"
```

---

## 6. Gotchas and Troubleshooting

### MUST DO  
- **Validate JSON structure** before deployment
- **Verify notebook dependencies** exist before creating pipeline references
- **Use parameterized workflows** for environment flexibility
- **Implement error handling** with appropriate retry policies

### AVOID
- **Overly complex single pipelines** - break into focused workflows  
- **Hardcoded values** - use parameters and expressions
- **Missing dependencies** - verify activity dependency chains
- **Insufficient monitoring** - ensure observability coverage

### TROUBLESHOOTING

| Symptom | Fix |
|---|---|
| Pipeline creation fails | Verify notebook IDs exist; check workspace permissions |
| Activity never starts | Check dependency conditions; verify upstream completion |
| Parameter errors | Validate parameter references in expressions |  
| Timeout errors | Increase timeout values; optimize notebook performance |
| Scheduling issues | Use Fabric Portal for trigger management |

---

Focus: **Essential CLI patterns for pipeline automation** with agent-generated detailed implementations on demand.