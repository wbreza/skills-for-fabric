# COMMON-CLI.md — CLI Implementation Patterns for Microsoft Fabric

> **Purpose**: This document translates every REST specification in
> [COMMON-CORE.md](./COMMON-CORE.md) into concrete, copy-pasteable CLI
> invocations using **the lowest-footprint tooling available** in the target
> agent environments (GitHub Copilot CLI, Claude Code / Cowork).
>
> **Assumed tools**: `az` (Azure CLI ≥ 2.55), `curl`, standard POSIX shell
> (`bash`), and `jq`.  These are pre-installed or trivially available in most
> development environments. No Python, no Node, no PowerShell modules, no SDKs.
>
> **Cross-reference**: This document assumes full knowledge of
> [COMMON-CORE.md](./COMMON-CORE.md).  Section numbers below match.

---

## 0. Tool Selection Rationale

| Tool | Role | Why |
|---|---|---|
| `az login` | Authenticate to Entra ID | Pre-installed on most dev machines; handles MFA, device-code, and SPN flows transparently. |
| `az account get-access-token` | Obtain bearer tokens for specific audiences | Supports `--resource` for arbitrary audiences (Fabric API, Storage, Database). |
| `az rest` | Invoke Fabric REST API calls | Auto-attaches bearer tokens, supports `--resource` for non-ARM endpoints. **This is the primary tool.** |
| `curl` | Invoke OneLake DFS / Blob APIs, TDS-adjacent calls, or any endpoint `az rest` doesn't cover | Universal, zero-dependency. |
| `jq` | Parse JSON responses | Standard in all modern shells. |

> **Key insight — `az rest` for Fabric**: Because `api.fabric.microsoft.com`
> is **not** a built-in Azure cloud endpoint, you must always pass
> `--resource https://api.fabric.microsoft.com` so that `az rest` acquires
> a token with the correct audience.  Without `--resource`, `az rest` will
> try to derive the audience from the URL and fail.

---

## 1. Authentication Recipes

All recipes below correspond to COMMON-CORE.md §3 (Authentication & Token
Acquisition).

### 1.1 Interactive Login (User Principal)

The standard flow for a developer working at a terminal.

```bash
# Basic interactive login (opens browser)
az login

# If Fabric tenant has no Azure subscription:
az login --allow-no-subscriptions --tenant <tenantId>

# Headless / SSH / no-browser (device code):
az login --use-device-code --tenant <tenantId>
```

> **When to use `--allow-no-subscriptions`**: Many Fabric users do not have
> an Azure subscription.  Without this flag, `az login` will report
> "No subscriptions found" and subsequent `az rest` / `az account get-access-token`
> calls may fail.

### 1.2 Service Principal Login (Client Secret)

For CI/CD pipelines, automated agents, and headless automation.

```bash
az login --service-principal \
  --username <appId> \
  --password <clientSecret> \
  --tenant <tenantId>
```

> **Prerequisites** (see COMMON-CORE.md §3.6):
> - Entra app registration with Redirect URI (if needed)
> - Application permissions granted with admin consent
> - Fabric admin portal: "Service principals can use Fabric APIs" → Enabled

### 1.3 Service Principal Login (Certificate)

Preferred over client secrets — no secret to rotate, more secure.

```bash
az login --service-principal \
  --username <appId> \
  --certificate /path/to/cert.pem \
  --tenant <tenantId>
```

### 1.4 Managed Identity Login

For code running on Azure VMs, App Service, Container Apps, etc.

```bash
# System-assigned managed identity
az login --identity

# User-assigned managed identity (by client ID)
az login --identity --username <clientId>
```

### 1.5 Environment Detection and API Configuration

**All Fabric skills use environment-aware API configuration** (see COMMON-CORE.md §2.4 for centralized pattern):

```bash
# Standard API Configuration - implemented per COMMON-CORE.md §2.4
FABRIC_API_BASE="https://api.fabric.microsoft.com"
FABRIC_RESOURCE_SCOPE="https://api.fabric.microsoft.com"

# API Versions (centrally managed)
FABRIC_API_VERSION="v1"
LIVY_API_VERSION="2023-12-01"

# Derived URLs
FABRIC_API_URL="$FABRIC_API_BASE/$FABRIC_API_VERSION"
LIVY_API_PATH="livyapi/versions/$LIVY_API_VERSION"
```

```powershell
# PowerShell version - implemented per COMMON-CORE.md §2.4
$FabricApiBase = "https://api.fabric.microsoft.com"
$FabricResourceScope = "https://api.fabric.microsoft.com"

$FabricApiVersion = "v1"
$LivyApiVersion = "2023-12-01"
$FabricApiUrl = "$FabricApiBase/$FabricApiVersion"
$LivyApiPath = "livyapi/versions/$LivyApiVersion"
```

### 1.6 Token Acquisition for Specific Audiences

After login, acquire tokens targeting the correct audience (COMMON-CORE.md §3.2):

```bash
# ── Fabric REST API ──
az account get-access-token \
  --resource https://api.fabric.microsoft.com \
  --query accessToken --output tsv

# ── OneLake (Storage audience ONLY) ──
az account get-access-token \
  --resource https://storage.azure.com \
  --query accessToken --output tsv

# ── SQL / TDS (Warehouse, SQL Endpoint, SQL Database) ──
az account get-access-token \
  --resource https://database.windows.net \
  --query accessToken --output tsv

# ── Power BI / XMLA ──
az account get-access-token \
  --resource https://analysis.windows.net/powerbi/api \
  --query accessToken --output tsv

# ── OneLake Table APIs (Schema-enabled Lakehouses) ──
az account get-access-token \
  --resource https://storage.azure.com \
  --query accessToken --output tsv
```

> **Note**: OneLake Table APIs require **storage token** authentication (`--resource https://storage.azure.com`), NOT Fabric API tokens.
> **Note**: `az account get-access-token --resource` uses the v1.0 token
> endpoint internally.  The double-slash gotcha for `database.windows.net`
> (COMMON-CORE.md §3.2) does **not** apply here — `az` handles it correctly.

### 1.6 Token-in-Variable Pattern

For all `curl` calls, capture the token once and reuse:

```bash
FABRIC_TOKEN=$(az account get-access-token \
  --resource https://api.fabric.microsoft.com \
  --query accessToken --output tsv)

STORAGE_TOKEN=$(az account get-access-token \
  --resource https://storage.azure.com \
  --query accessToken --output tsv)

SQL_TOKEN=$(az account get-access-token \
  --resource https://database.windows.net \
  --query accessToken --output tsv)
```

> **Token lifetime**: Entra tokens typically expire after **60–90 minutes**.
> For long-running scripts, re-acquire before expiry:
> ```bash
> EXPIRES_ON=$(az account get-access-token \
>   --resource https://api.fabric.microsoft.com \
>   --query expiresOn --output tsv)
> ```

### 1.7 Validate a Token (Debugging)

Decode a token to inspect its claims (audience, expiry, identity):

```bash
# Decode JWT payload (no external tools)
TOKEN=$(az account get-access-token \
  --resource https://api.fabric.microsoft.com \
  --query accessToken --output tsv)

echo "$TOKEN" | cut -d'.' -f2 | base64 -d 2>/dev/null | jq .
```

Check key claims: `aud` (must match target resource), `exp` (Unix timestamp),
`oid` (principal object ID), `tid` (tenant ID).

---

## 2. Fabric Control-Plane API via `az rest`

All calls in this section correspond to COMMON-CORE.md §4.
The `--resource` parameter ensures `az rest` acquires the correct Fabric token.

### 2.1 List Workspaces

```bash
az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces"
```

Filter by role:

```bash
az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces?roles=Admin"
```

Extract specific fields with `--query` (JMESPath):

```bash
# List workspace names and IDs
az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces" \
  --query "value[].{name:displayName, id:id}" \
  --output table
```

### 2.2 Get Workspace by ID

```bash
WS_ID="<workspaceId>"
az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID"
```

### 2.3 Resolve Workspace by Name

No direct lookup API exists (COMMON-CORE.md §4.7). Use JMESPath filtering:

```bash
WS_NAME="Marketing"
az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces" \
  --query "value[?displayName=='$WS_NAME'] | [0].id" \
  --output tsv
```

> **Caution**: This only searches the first page.  For tenants with many
> workspaces, pagination may be needed (see §5 below).

### 2.4 List Items in a Workspace

```bash
WS_ID="<workspaceId>"
az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/items"
```

Filter by type:

```bash
az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/items?type=Lakehouse"
```

### 2.5 List Items by Specific Type (with Properties)

Type-specific endpoints return additional `properties` (connection strings, etc.):

```bash
# Lakehouses — returns sqlEndpointProperties, oneLakeTablesPath, etc.
az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/lakehouses"

# Warehouses — returns connectionString, etc.
az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/warehouses"

# SQL Databases
az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/sqlDatabases"

# Notebooks
az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/notebooks"
```

### 2.6 Get Item by ID

```bash
ITEM_ID="<itemId>"
az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/items/$ITEM_ID"
```

Type-specific variant (returns richer `properties`):

```bash
# Get specific lakehouse with connection info
az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/lakehouses/$ITEM_ID"
```

### 2.7 Resolve Item by Name

```bash
ITEM_NAME="SalesLakehouse"
ITEM_TYPE="Lakehouse"
az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/items?type=$ITEM_TYPE" \
  --query "value[?displayName=='$ITEM_NAME'] | [0].id" \
  --output tsv
```

### 2.8 Catalog Search (Cross-Workspace Item Discovery)

**Prefer this over §2.7** when searching by name across all workspaces, or when the workspace is unknown.
See COMMON-CORE.md §4.8 for full request/response schema.

> **Temporary endpoint** — Uses the pre-release URL. Will change to
> `https://api.fabric.microsoft.com/v1/catalog/search` at GA.

```bash
# Search for items by name across all accessible workspaces
az rest --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://df-msit-scus-redirect.analysis.windows.net/v1/__private/internalCatalog/search" \
  --body '{"search": "SalesLakehouse"}'\
  --query "value[].{name:displayName, type:type, workspace:workspaceName, id:id}" \
  --output table

# Search filtered by item type (OData filter syntax)
az rest --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://df-msit-scus-redirect.analysis.windows.net/v1/__private/internalCatalog/search" \
  --body '{"search": "Sales", "filter":"Type eq '\''Lakehouse'\'' or Type eq '\''Warehouse'\''"}' \
  --query "value[].{name:displayName, type:type, workspace:workspaceName, id:id}" \
  --output table

# Paginated search (pageSize 1-1000)
az rest --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://df-msit-scus-redirect.analysis.windows.net/v1/__private/internalCatalog/search" \
  --body '{"search": "Revenue","filter": "Type eq '\''Report'\''", "pageSize": 5}' \
  --query "value[].{name:displayName, workspace:workspaceName}" \
  --output table

# Find item ID by name (cross-workspace — no need to know workspace ID)
ITEM_ID=$(az rest --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://df-msit-scus-redirect.analysis.windows.net/v1/__private/internalCatalog/search" \
  --body "{\"search\": \"$ITEM_NAME\", \"filter\": \"Type eq '$ITEM_TYPE'\"}" \
  --query "value[?displayName=='$ITEM_NAME'] | [0].id" \
  --output tsv)
```

> **Note**: Catalog Search returns catalog metadata only. After finding an item, use the type-specific
> GET endpoint (§2.5, §2.6) with the `workspaceId` and `id` from the search result to get
> full properties like `connectionString` or `sqlEndpointProperties`.
>
> **Unsupported types**: Dashboard, Dataflow (Gen1), Dataflow (Gen2) are not returned.

### 2.9 Create Workspace

```bash
az rest --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces" \
  --body '{"displayName": "NewWorkspace", "description": "Created via CLI", "capacityId": "<capacityId>"}'
```

### 2.10 Workspace Role Assignment

```bash
az rest --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/roleAssignments" \
  --body '{
    "principal": {"id": "<principalId>", "type": "User"},
    "role": "Contributor"
  }'
```

### 2.11 Provision Workspace Identity

```bash
az rest --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/provisionIdentity"
```

### 2.12 List Capacities

```bash
az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/capacities"
```

### 2.13 Admin APIs

```bash
# List all workspaces (tenant-wide, requires Fabric admin)
az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/admin/workspaces"

# Filter by name
az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/admin/workspaces?name=Marketing"
```

> **Rate limit**: Admin APIs are capped at **200 requests/hour** per principal.

### 2.14 Item Creation

**Generic Item Creation**:
```bash
WS_ID="<workspaceId>"
az rest --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/items" \
  --body '{"displayName": "MyItem", "type": "Lakehouse", "description": "Optional description"}'
```

**Lakehouse Creation Example**:
```bash
az rest --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/items" \
  --body '{"displayName": "DataLakehouse", "type": "Lakehouse", "description": "Lakehouse for analytics workloads"}'
```

**Common Item Types**:
- `Lakehouse` — Creates lakehouse with auto-generated SQL analytics endpoint
- `Warehouse` — Creates full transactional data warehouse  
- `Notebook` — Creates empty notebook (content deployed separately)
- `DataPipeline` — Creates empty data pipeline
- `SemanticModel` — Creates semantic model

**Get Item with Properties** (includes connection strings):
```bash
# Get lakehouse with connection info
az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/lakehouses/$LAKEHOUSE_ID" \
  --query "properties"
```

**Update Item Metadata**:
```bash
ITEM_ID="<itemId>"
az rest --method patch \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/items/$ITEM_ID" \
  --body '{"displayName": "Updated Name", "description": "Updated description"}'
```

**Delete Item**:
```bash
az rest --method delete \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/items/$ITEM_ID"
```

**Extract Created Item ID**:
```bash
LAKEHOUSE_ID=$(az rest --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/items" \
  --body '{"displayName": "DataLakehouse", "type": "Lakehouse"}' \
  --query "id" --output tsv)
echo "Created lakehouse: $LAKEHOUSE_ID"
```

### 2.15 Notebook CRUD Operations

**Create Empty Notebook**:
```bash
WS_ID="<workspaceId>"
NOTEBOOK_ID=$(az rest --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/items" \
  --body '{"displayName": "DataProcessingNotebook", "type": "Notebook", "description": "PySpark notebook"}' \
  --query "id" --output tsv)
```

**Create Notebook with Content** (single operation):
```bash
# First, create the notebook JSON and encode it
NOTEBOOK_CONTENT='{
  "nbformat": 4,
  "nbformat_minor": 5,
  "cells": [
    {
      "cell_type": "markdown",
      "source": ["# Data Processing Notebook"],
      "metadata": {}
    },
    {
      "cell_type": "code",
      "source": ["from pyspark.sql import SparkSession", "spark = SparkSession.builder.appName(\"DataProcessing\").getOrCreate()"],
      "execution_count": null,
      "outputs": [],
      "metadata": {}
    }
  ],
  "metadata": {"language_info": {"name": "python"}}
}'

# Base64 encode the content
ENCODED_CONTENT=$(echo "$NOTEBOOK_CONTENT" | base64 -w 0)

# Create notebook with content
az rest --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/items" \
  --body "{
    \"displayName\": \"DataProcessingNotebook\",
    \"type\": \"Notebook\",
    \"description\": \"PySpark notebook with initial content\",
    \"definition\": {
      \"format\": \"ipynb\",
      \"parts\": [{
        \"path\": \"notebook-content.ipynb\",
        \"payload\": \"$ENCODED_CONTENT\",
        \"payloadType\": \"InlineBase64\"
      }]
    }
  }"
```

**Deploy Content to Existing Notebook**:
```bash
NOTEBOOK_ID="<notebookId>"
ENCODED_CONTENT="<base64-encoded-notebook-json>"

az rest --method patch \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/items/$NOTEBOOK_ID/definition" \
  --body "{
    \"definition\": {
      \"format\": \"ipynb\",
      \"parts\": [{
        \"path\": \"notebook-content.ipynb\",
        \"payload\": \"$ENCODED_CONTENT\",
        \"payloadType\": \"InlineBase64\"
      }]
    }
  }"
```

**Update Notebook Metadata**:
```bash
az rest --method patch \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/items/$NOTEBOOK_ID" \
  --body '{"displayName": "Updated Notebook Name", "description": "Updated description"}'
```

**Delete Notebook**:
```bash
az rest --method delete \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/items/$NOTEBOOK_ID"
```

**Helper: Create Notebook from Local File**:
```bash
# Helper function to deploy local .ipynb file
deploy_notebook_file() {
  local ws_id=$1
  local notebook_path=$2
  local display_name=$3
  
  # Read and encode the notebook file
  local encoded_content=$(base64 -w 0 < "$notebook_path")
  
  # Create notebook with content
  az rest --method post \
    --resource "https://api.fabric.microsoft.com" \
    --url "https://api.fabric.microsoft.com/v1/workspaces/$ws_id/items" \
    --body "{
      \"displayName\": \"$display_name\",
      \"type\": \"Notebook\",
      \"definition\": {
        \"format\": \"ipynb\",
        \"parts\": [{
          \"path\": \"notebook-content.ipynb\",
          \"payload\": \"$encoded_content\",
          \"payloadType\": \"InlineBase64\"
        }]
      }
    }" \
    --query "id" --output tsv
}

# Usage
NOTEBOOK_ID=$(deploy_notebook_file "$WS_ID" "./notebooks/data_processing.ipynb" "DataProcessingNotebook")
echo "Deployed notebook: $NOTEBOOK_ID"
```

---

## 3. Pagination Pattern

Corresponds to COMMON-CORE.md §5.

The Fabric API uses continuation tokens for paged results. `az rest` combined
with a simple bash loop handles this:

```bash
# Generic paginated fetcher
fetch_all_pages() {
  local URL="$1"
  local RESOURCE="https://api.fabric.microsoft.com"
  local ALL_ITEMS="[]"
  local NEXT_URL="$URL"

  while [ -n "$NEXT_URL" ]; do
    RESPONSE=$(az rest --method get \
      --resource "$RESOURCE" \
      --url "$NEXT_URL" \
      --output json 2>/dev/null)

    PAGE_ITEMS=$(echo "$RESPONSE" | jq -c '.value // []')
    ALL_ITEMS=$(echo "$ALL_ITEMS $PAGE_ITEMS" | jq -sc 'add')

    NEXT_URL=$(echo "$RESPONSE" | jq -r '.continuationUri // empty')
  done

  echo "$ALL_ITEMS"
}

# Usage:
ALL_WORKSPACES=$(fetch_all_pages "https://api.fabric.microsoft.com/v1/workspaces")
echo "$ALL_WORKSPACES" | jq '.[].displayName'
```

---

## 4. Long-Running Operations (LRO) Pattern

Corresponds to COMMON-CORE.md §6.

When an API returns `202 Accepted`, poll the operation status:

```bash
# Step 1: Initiate a long-running operation (example: provision workspace identity)
RESPONSE_HEADERS=$(az rest --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/provisionIdentity" \
  --output none --include-response-headers 2>&1)

# Unfortunately, az rest doesn't natively expose response headers well.
# For LRO, the curl approach is more reliable:

FABRIC_TOKEN=$(az account get-access-token \
  --resource https://api.fabric.microsoft.com \
  --query accessToken --output tsv)

# Initiate LRO
RESPONSE=$(curl -si -X POST \
  "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/provisionIdentity" \
  -H "Authorization: Bearer $FABRIC_TOKEN" \
  -H "Content-Type: application/json")

# Extract operation URL and retry interval from headers
OPERATION_URL=$(echo "$RESPONSE" | grep -i '^location:' | tr -d '\r' | awk '{print $2}')
RETRY_AFTER=$(echo "$RESPONSE" | grep -i '^retry-after:' | tr -d '\r' | awk '{print $2}')
RETRY_AFTER=${RETRY_AFTER:-5}

# Step 2: Poll until terminal state
while true; do
  sleep "$RETRY_AFTER"

  STATUS_RESPONSE=$(curl -s \
    "$OPERATION_URL" \
    -H "Authorization: Bearer $FABRIC_TOKEN")

  STATUS=$(echo "$STATUS_RESPONSE" | jq -r '.status')
  echo "Operation status: $STATUS"

  case "$STATUS" in
    Succeeded) echo "Done!"; echo "$STATUS_RESPONSE" | jq '.'; break ;;
    Failed)    echo "FAILED:"; echo "$STATUS_RESPONSE" | jq '.error'; exit 1 ;;
    *)         continue ;;  # Running, NotStarted, etc.
  esac
done
```

### 4.1 LRO Helper Function

Reusable helper for any LRO:

```bash
# Usage: fabric_lro POST "https://api.fabric.microsoft.com/v1/..." '{"body":"..."}'
fabric_lro() {
  local METHOD="$1" URL="$2" BODY="$3"
  local TOKEN=$(az account get-access-token \
    --resource https://api.fabric.microsoft.com \
    --query accessToken --output tsv)

  local CURL_ARGS=(-si -X "$METHOD" "$URL" \
    -H "Authorization: Bearer $TOKEN" \
    -H "Content-Type: application/json")
  [ -n "$BODY" ] && CURL_ARGS+=(-d "$BODY")

  local RESPONSE=$(curl "${CURL_ARGS[@]}")
  local HTTP_STATUS=$(echo "$RESPONSE" | head -1 | awk '{print $2}')

  # If not 202, return the body directly (synchronous response)
  if [ "$HTTP_STATUS" != "202" ]; then
    echo "$RESPONSE" | sed '1,/^\r$/d'
    return 0
  fi

  local OP_URL=$(echo "$RESPONSE" | grep -i '^location:' | tr -d '\r' | awk '{print $2}')
  local RETRY=$(echo "$RESPONSE" | grep -i '^retry-after:' | tr -d '\r' | awk '{print $2}')
  RETRY=${RETRY:-5}

  echo "LRO started, polling $OP_URL every ${RETRY}s..." >&2
  while true; do
    sleep "$RETRY"
    local STATUS_JSON=$(curl -s "$OP_URL" -H "Authorization: Bearer $TOKEN")
    local STATUS=$(echo "$STATUS_JSON" | jq -r '.status')
    echo "  status: $STATUS" >&2
    case "$STATUS" in
      Succeeded) echo "$STATUS_JSON"; return 0 ;;
      Failed)    echo "$STATUS_JSON"; return 1 ;;
    esac
  done
}
```

---

## 5. OneLake Data Access via `curl`

Corresponds to COMMON-CORE.md §8.

OneLake uses ADLS Gen2-compatible REST APIs. `az rest` is **not suitable**
here because the audience is `https://storage.azure.com`, not the Fabric API.
Use `curl` with a Storage-audience token.

### 5.1 Token Acquisition

```bash
STORAGE_TOKEN=$(az account get-access-token \
  --resource https://storage.azure.com \
  --query accessToken --output tsv)
```

### 5.2 List Files in a Lakehouse

```bash
WS_NAME="<workspaceGuid>"        # or display name
LH_NAME="SalesLakehouse.Lakehouse"

# List filesystem contents (recursive=false for top level)
curl -s -X GET \
  "https://onelake.dfs.fabric.microsoft.com/$WS_NAME/$LH_NAME?resource=filesystem&recursive=false" \
  -H "Authorization: Bearer $STORAGE_TOKEN" \
  -H "x-ms-version: 2021-06-08" | jq .
```

### 5.3 List Files in a Subdirectory

```bash
# List files under Tables/
curl -s -X GET \
  "https://onelake.dfs.fabric.microsoft.com/$WS_NAME/$LH_NAME?resource=filesystem&recursive=true&directory=Tables" \
  -H "Authorization: Bearer $STORAGE_TOKEN" \
  -H "x-ms-version: 2021-06-08" | jq .
```

### 5.4 Read a File

```bash
FILE_PATH="Files/raw/data.csv"
curl -s -X GET \
  "https://onelake.dfs.fabric.microsoft.com/$WS_NAME/$LH_NAME/$FILE_PATH" \
  -H "Authorization: Bearer $STORAGE_TOKEN" \
  -H "x-ms-version: 2021-06-08"
```

### 5.5 Upload a File

OneLake upload requires a two-step process: create the file, then append + flush.

```bash
FILE_PATH="Files/uploads/data.csv"
LOCAL_FILE="./data.csv"
FILE_SIZE=$(wc -c < "$LOCAL_FILE" | tr -d ' ')

# Step 1: Create (empty file resource)
curl -s -X PUT \
  "https://onelake.dfs.fabric.microsoft.com/$WS_NAME/$LH_NAME/$FILE_PATH?resource=file" \
  -H "Authorization: Bearer $STORAGE_TOKEN" \
  -H "x-ms-version: 2021-06-08" \
  -H "Content-Length: 0"

# Step 2: Append data
curl -s -X PATCH \
  "https://onelake.dfs.fabric.microsoft.com/$WS_NAME/$LH_NAME/$FILE_PATH?action=append&position=0" \
  -H "Authorization: Bearer $STORAGE_TOKEN" \
  -H "x-ms-version: 2021-06-08" \
  -H "Content-Length: $FILE_SIZE" \
  --data-binary @"$LOCAL_FILE"

# Step 3: Flush (finalize)
curl -s -X PATCH \
  "https://onelake.dfs.fabric.microsoft.com/$WS_NAME/$LH_NAME/$FILE_PATH?action=flush&position=$FILE_SIZE" \
  -H "Authorization: Bearer $STORAGE_TOKEN" \
  -H "x-ms-version: 2021-06-08" \
  -H "Content-Length: 0"
```

### 5.6 Delete a File

```bash
curl -s -X DELETE \
  "https://onelake.dfs.fabric.microsoft.com/$WS_NAME/$LH_NAME/$FILE_PATH" \
  -H "Authorization: Bearer $STORAGE_TOKEN" \
  -H "x-ms-version: 2021-06-08"
```

### 5.7 Create a Directory

```bash
DIR_PATH="Files/new_folder"
curl -s -X PUT \
  "https://onelake.dfs.fabric.microsoft.com/$WS_NAME/$LH_NAME/$DIR_PATH?resource=directory" \
  -H "Authorization: Bearer $STORAGE_TOKEN" \
  -H "x-ms-version: 2021-06-08" \
  -H "Content-Length: 0"
```

---

## 6. SQL / TDS Data-Plane Access

Corresponds to COMMON-CORE.md §9.

TDS is a binary protocol — it cannot be invoked via `curl`. The
lowest-footprint CLI tool is **`sqlcmd`** (Go version), which is a standalone
binary with built-in Entra ID authentication.

### 6.1 Tool: sqlcmd (Go)

- **Install**: `winget install sqlcmd` (Windows), `brew install sqlcmd` (macOS),
  or download from https://aka.ms/go-sqlcmd
- **Zero-config auth**: Uses `az login` context automatically via `-G` flag
- **Standalone**: Single binary, no ODBC driver required

### 6.2 Connect with Interactive Entra Auth

```bash
# Uses the az login identity automatically
sqlcmd -S <server>.datawarehouse.fabric.microsoft.com -d "<DatabaseName>" -G

# Example: connect to a Warehouse
sqlcmd -S abc123.datawarehouse.fabric.microsoft.com -d "SalesWarehouse" -G
```

### 6.3 Run a Query Non-Interactively

```bash
sqlcmd -S <server>.datawarehouse.fabric.microsoft.com \
  -d "<DatabaseName>" -G \
  -Q "SELECT TOP 10 * FROM dbo.SalesFactTable"
```

### 6.4 Run a SQL Script File

```bash
sqlcmd -S <server>.datawarehouse.fabric.microsoft.com \
  -d "<DatabaseName>" -G \
  -i ./my_query.sql
```

### 6.5 Output to CSV

```bash
sqlcmd -S <server>.datawarehouse.fabric.microsoft.com \
  -d "<DatabaseName>" -G \
  -Q "SELECT * FROM dbo.SalesFactTable" \
  -s "," -W -h -1 > output.csv
```

### 6.6 Service Principal Authentication

```bash
# First, login as SPN
az login --service-principal -u <appId> -p <secret> --tenant <tenantId>

# Then sqlcmd picks up the SPN context via -G
sqlcmd -S <server>.datawarehouse.fabric.microsoft.com \
  -d "<DatabaseName>" -G \
  -Q "SELECT @@VERSION"
```

### 6.7 Discovering Connection Parameters via REST

Before connecting via `sqlcmd`, discover the server FQDN and database name
from the Fabric REST API:

```bash
# For a Warehouse:
az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/warehouses/$ITEM_ID" \
  --query "properties.{server:connectionString, database:displayName}" \
  --output table

# For a Lakehouse SQL Endpoint:
az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/lakehouses/$ITEM_ID" \
  --query "properties.sqlEndpointProperties.{server:connectionString, status:provisioningStatus}"

# For a SQL Database:
az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/sqlDatabases/$ITEM_ID" \
  --query "properties.{server:serverFqdn, database:databaseName}"
```

---

## 7. Job Execution

Corresponds to COMMON-CORE.md §10.

### 7.1 Run a Notebook

```bash
NOTEBOOK_ID="<notebookId>"
az rest --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/items/$NOTEBOOK_ID/jobs/instances?jobType=RunNotebook"
```

> **Critical**: Use `jobType=RunNotebook`, NOT `DefaultJob`.
> `DefaultJob` silently fails for most item types.

### 7.2 Run a Pipeline

```bash
PIPELINE_ID="<pipelineId>"
az rest --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/items/$PIPELINE_ID/jobs/instances?jobType=Pipeline"
```

### 7.3 Refresh a Semantic Model

```bash
MODEL_ID="<semanticModelId>"
az rest --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/items/$MODEL_ID/jobs/instances?jobType=Refresh"
```

### 7.4 Check Job Status

The POST above returns `202 Accepted` with a `Location` header. Use the LRO
pattern from §4, or:

```bash
JOB_INSTANCE_ID="<jobInstanceId>"
az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/items/$NOTEBOOK_ID/jobs/instances/$JOB_INSTANCE_ID"
```

### 7.5 Cancel a Running Job

```bash
az rest --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/items/$NOTEBOOK_ID/jobs/instances/$JOB_INSTANCE_ID/cancel"
```

---

## 8. OneLake Shortcuts

Corresponds to COMMON-CORE.md §8.4.

### 8.1 Create a Shortcut

```bash
az rest --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/items/$LH_ID/shortcuts" \
  --body '{
    "path": "Tables/external_data",
    "name": "my_shortcut",
    "target": {
      "oneLake": {
        "workspaceId": "<sourceWorkspaceId>",
        "itemId": "<sourceItemId>",
        "path": "Tables/source_table"
      }
    }
  }'
```

### 8.2 List Shortcuts

```bash
az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/items/$LH_ID/shortcuts"
```

### 8.3 Delete a Shortcut

```bash
SHORTCUT_NAME="my_shortcut"
SHORTCUT_PATH="Tables/external_data"
az rest --method delete \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/items/$LH_ID/shortcuts/$SHORTCUT_NAME?path=$SHORTCUT_PATH"
```

---

## 9. Capacity Management

Corresponds to COMMON-CORE.md §11.

### 9.1 List Capacities

```bash
az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/capacities" \
  --query "value[].{name:displayName, id:id, sku:sku, region:region}" \
  --output table
```

### 9.2 Assign Workspace to Capacity

```bash
az rest --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/assignToCapacity" \
  --body '{"capacityId": "<capacityId>"}'
```

---

## 10. Composite Recipes

These recipes combine multiple calls into common real-world workflows.

### 10.1 End-to-End: Find Workspace → List Lakehouses → Read OneLake File

```bash
#!/usr/bin/env bash
set -euo pipefail

WS_NAME="Marketing"
LH_NAME="SalesLakehouse"
FILE_PATH="Files/raw/latest_export.csv"

# Step 1: Resolve workspace ID
WS_ID=$(az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces" \
  --query "value[?displayName=='$WS_NAME'] | [0].id" \
  --output tsv)
echo "Workspace: $WS_ID"

# Step 2: Resolve lakehouse ID
LH_ID=$(az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/lakehouses" \
  --query "value[?displayName=='$LH_NAME'] | [0].id" \
  --output tsv)
echo "Lakehouse: $LH_ID"

# Step 3: Read file from OneLake
STORAGE_TOKEN=$(az account get-access-token \
  --resource https://storage.azure.com \
  --query accessToken --output tsv)

curl -s \
  "https://onelake.dfs.fabric.microsoft.com/$WS_ID/$LH_NAME.Lakehouse/$FILE_PATH" \
  -H "Authorization: Bearer $STORAGE_TOKEN" \
  -H "x-ms-version: 2021-06-08"
```

### 10.2 End-to-End: Discover SQL Endpoint → Query via sqlcmd

```bash
#!/usr/bin/env bash
set -euo pipefail

WS_ID="<workspaceId>"
LH_NAME="SalesLakehouse"

# Step 1: Get lakehouse ID
LH_ID=$(az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/lakehouses" \
  --query "value[?displayName=='$LH_NAME'] | [0].id" \
  --output tsv)

# Step 2: Get SQL endpoint connection string
SQL_INFO=$(az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/lakehouses/$LH_ID" \
  --query "properties.sqlEndpointProperties" \
  --output json)

SERVER=$(echo "$SQL_INFO" | jq -r '.connectionString')
STATUS=$(echo "$SQL_INFO" | jq -r '.provisioningStatus')

echo "SQL Endpoint: $SERVER (status: $STATUS)"

# Step 3: Query (wait for provisioning if needed)
if [ "$STATUS" = "Success" ]; then
  sqlcmd -S "$SERVER" -d "$LH_NAME" -G \
    -Q "SELECT TABLE_SCHEMA, TABLE_NAME FROM INFORMATION_SCHEMA.TABLES"
else
  echo "SQL endpoint not ready yet: $STATUS"
fi
```

### 10.3 Run Notebook and Wait for Completion

```bash
#!/usr/bin/env bash
set -euo pipefail

WS_ID="<workspaceId>"
NOTEBOOK_ID="<notebookId>"
TIMEOUT=600  # 10 minutes max

TOKEN=$(az account get-access-token \
  --resource https://api.fabric.microsoft.com \
  --query accessToken --output tsv)

# Start the notebook
RESPONSE=$(curl -si -X POST \
  "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/items/$NOTEBOOK_ID/jobs/instances?jobType=RunNotebook" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json")

LOCATION=$(echo "$RESPONSE" | grep -i '^location:' | tr -d '\r' | awk '{print $2}')
RETRY=$(echo "$RESPONSE" | grep -i '^retry-after:' | tr -d '\r' | awk '{print $2}')
RETRY=${RETRY:-10}

echo "Notebook started.  Polling every ${RETRY}s (timeout: ${TIMEOUT}s)..."
ELAPSED=0

while [ "$ELAPSED" -lt "$TIMEOUT" ]; do
  sleep "$RETRY"
  ELAPSED=$((ELAPSED + RETRY))

  STATUS_JSON=$(curl -s "$LOCATION" -H "Authorization: Bearer $TOKEN")
  STATUS=$(echo "$STATUS_JSON" | jq -r '.status')
  echo "  [$ELAPSED/${TIMEOUT}s] status: $STATUS"

  case "$STATUS" in
    Succeeded) echo "Notebook completed successfully."; exit 0 ;;
    Failed)    echo "Notebook FAILED:"; echo "$STATUS_JSON" | jq '.error'; exit 1 ;;
    Cancelled) echo "Notebook was cancelled."; exit 1 ;;
  esac
done

echo "TIMEOUT reached after ${TIMEOUT}s."
exit 1
```

---

## 11. Gotchas & Troubleshooting (CLI-Specific)

Extends COMMON-CORE.md §13 with CLI-specific issues.

| Symptom | Cause | Fix |
|---|---|---|
| `az rest` returns `"Can't derive appropriate Azure AD resource from --url"` | Fabric URL is not a built-in Azure endpoint | Always add `--resource "https://api.fabric.microsoft.com"` |
| `az account get-access-token` returns `"AADSTS500011: resource not found"` | Wrong resource URI string | Verify exact string from §1.5 — no trailing slash variations |
| `401 Unauthorized` on OneLake `curl` call | Using Fabric API token instead of Storage token | Use `--resource https://storage.azure.com` for OneLake |
| `401` with message "Audience validation failed" | Token audience mismatch | Decode the JWT (§1.7), compare `aud` with COMMON-CORE.md §3.2 |
| `az login` says "No subscriptions found" | Fabric-only tenant without Azure subscription | Use `az login --allow-no-subscriptions --tenant <tenantId>` |
| `sqlcmd` connection timeout | Port 1433 blocked outbound, or wrong server FQDN | Verify FQDN from REST API (§6.7); check firewall rules |
| `sqlcmd` auth error with `-G` | `az login` session expired or wrong tenant | Re-run `az login`; verify `az account show` shows correct tenant |
| `az rest` truncates large JSON bodies | Shell escaping issue with `--body` | Write body to a file and use `--body @body.json` |
| Pagination returns incomplete results | Only first page fetched | Implement the pagination loop from §3 |
| LRO poll returns stale token | Token expired during long operation | Re-acquire token in the poll loop |
| `jq` "Cannot iterate over null" | API returned error instead of expected shape | Check `az rest` stderr; add `--output json` and inspect raw response |

### 11.1 Shell Escaping Tips

```bash
# For complex JSON bodies, always use a file:
cat > /tmp/body.json << 'EOF'
{
  "displayName": "My Workspace",
  "description": "Contains \"special\" characters"
}
EOF
az rest --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces" \
  --body @/tmp/body.json

# For JMESPath queries with single quotes in names:
az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces" \
  --query "value[?displayName==\`Alice's Workspace\`]"
```

### 11.2 Verifying az CLI is Correctly Configured

```bash
# Check current identity
az account show --output table

# Check which tenant you're in
az account show --query tenantId --output tsv

# List all accessible tenants
az account tenant list --output table

# Verify a Fabric token can be acquired
az account get-access-token --resource https://api.fabric.microsoft.com \
  --query "{audience:resourceType, expires:expiresOn}" --output table
```

---

## 12. Quick Reference: `az rest` Template

Every Fabric REST API call follows this pattern:

```bash
az rest \
  --method {get|post|put|patch|delete} \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/{path}" \
  [--body '{"key": "value"}'] \
  [--query "jmesPathExpression"] \
  [--output {json|table|tsv}]
```

**Never omit `--resource`** for Fabric API calls. This is the single most
common mistake and produces a cryptic "Can't derive appropriate Azure AD
resource" error.

---

## 13. Quick Reference: Token Audience ↔ CLI Tool Matrix

| Access Target | Audience for `--resource` | Primary CLI Tool |
|---|---|---|
| Fabric REST API | `https://api.fabric.microsoft.com` | `az rest` |
| OneLake (DFS/Blob) | `https://storage.azure.com` | `curl` |
| SQL / TDS | `https://database.windows.net` | `sqlcmd -G` |
| Power BI / XMLA | `https://analysis.windows.net/powerbi/api` | `curl` or dedicated tools |
| KQL / Kusto | `https://kusto.kusto.windows.net` (or per-cluster URI) | `curl` |
| Azure Resource Manager | `https://management.azure.com` | `az rest` (native) |

---

*Last updated: 2025-06 · This document is maintained as part of the Fabric data-plane skill ecosystem.*
