# COMMON-CORE.md — Microsoft Fabric Core Concepts for Data-Plane Skills

> **Purpose**: This document is a shared reference ("include") for all Microsoft Fabric
> data-plane skills targeting GitHub Copilot CLI, GitHub Copilot, and Claude Code.
> It is **language-agnostic** — no SDK code, no CLI commands, no language bindings.
> Every API reference is given as a raw REST specification (verb, URL, headers, payload, response).

---

## 1. Fabric Topology & Key Concepts

### 1.1 Hierarchy

| Concept | Description |
|---|---|
| **Tenant** | A single instance of Fabric for an organisation, aligned with one Microsoft Entra ID tenant. |
| **Capacity** | A pool of compute resources (F-SKU or P-SKU) that powers Fabric workloads. Every workspace must be assigned to a capacity. |
| **Workspace** | A container that holds Fabric items. Workspaces sit on a capacity and define the collaboration and security boundary. The special "My workspace" is personal and has limitations (no workspace identity, no sharing). |
| **Item** | An artefact inside a workspace — Lakehouse, Warehouse, Notebook, SemanticModel, etc. Each item has a unique GUID (`itemId`). |
| **OneLake** | The unified, tenant-wide data lake. All Fabric items ultimately store their data as Delta/Parquet files in OneLake. |

### 1.2 Fabric Item Types (Non-exhaustive)

The Fabric REST API refers to items by their **type** string. Common types relevant to data-plane work:

| Type String | Description |
|---|---|
| `Lakehouse` | Delta Lake storage with automatic SQL analytics endpoint |
| `Warehouse` | Full-transactional T-SQL data warehouse |
| `SQLDatabase` | Fabric SQL Database (Azure SQL DB-compatible) |
| `SQLEndpoint` | Read-only SQL analytics endpoint auto-created for Lakehouses, Mirrored DBs, etc. |
| `Notebook` | PySpark / Scala / R / SQL interactive notebook |
| `DataPipeline` | Orchestration pipeline (Data Factory) |
| `Eventstream` | Real-time event ingestion and routing |
| `Eventhouse` | Parent container for KQL Databases |
| `KQLDatabase` | Kusto-engine database within an Eventhouse |
| `KQLQueryset` | Saved KQL queries |
| `KQLDashboard` | Real-time dashboard built on KQL |
| `SemanticModel` | Power BI semantic model (formerly "dataset") |
| `Report` | Power BI report |
| `Environment` | Spark runtime configuration (libraries, Spark properties) |
| `MirroredDatabase` | Mirrored database (Cosmos DB, Azure SQL, Snowflake, etc.) |
| `GraphQLApi` | Fabric API for GraphQL |
| `CopyJob` | Copy job item |
| `Dataflow` | Dataflow Gen2 (Power Query-based) |
| `SparkJobDefinition` | Spark batch job definition |
| `MountedDataFactory` | Azure Data Factory mounted into Fabric |

> **Tip**: The list of item types evolves. Always pass the `type` query parameter
> when listing items to filter to what you need, and be prepared for new types
> appearing in API responses.

---

## 2. Environment URLs

### 2.1 Production (Public Cloud)

| Service | URL |
|---|---|
| **Fabric REST API** | `https://api.fabric.microsoft.com/v1/` |
| **Fabric Portal** | `https://app.fabric.microsoft.com` |
| **OneLake DFS (global)** | `https://onelake.dfs.fabric.microsoft.com` |
| **OneLake DFS (regional)** | `https://<region>-onelake.dfs.fabric.microsoft.com` |
| **OneLake Blob (global)** | `https://onelake.blob.fabric.microsoft.com` |
| **OneLake API (general FQDN)** | `https://api.onelake.fabric.microsoft.com` |
| **OneLake API (regional)** | `https://<region>-api.onelake.fabric.microsoft.com` |
| **OneLake Workspace-scoped** | `https://<wsid>.z<xy>.onelake.fabric.microsoft.com` (for Private Link) |
| **Warehouse / SQL Endpoint TDS** | `<unique-id>.datawarehouse.fabric.microsoft.com` (port 1433) |
| **SQL Database TDS** | `<unique-id>.database.windows.net` (port 1433) |
| **SQL Analytics Endpoint TDS** | `<unique-id>.<tenant>.fabric.microsoft.com` (port 1433) |
| **XMLA Endpoint** | `powerbi://api.powerbi.com/v1.0/myorg/<workspace>` |
| **Entra ID Token Endpoint** | `https://login.microsoftonline.com/<tenantId>/oauth2/v2.0/token` |
| **Power BI REST API** | `https://api.powerbi.com/v1.0/myorg/` |
| **KQL Cluster URI** | Per-item: `https://trd-<hash>.z<n>.kusto.fabric.microsoft.com` |
| **KQL Ingestion URI** | Per-item: `https://ingest-trd-<hash>.z<n>.kusto.fabric.microsoft.com` |
| **Livy Endpoint** | Per-lakehouse: see Lakehouse Settings → Livy endpoint |

### 2.2 Sovereign & Government Clouds

At the time of writing, **Microsoft Fabric is generally available only in the public cloud**.
Sovereign cloud support is being rolled out progressively. Known environments:

| Cloud | Entra Authority | Notes |
|---|---|---|
| **US Government (GCC)** | `https://login.microsoftonline.com/<tenantId>/` | Fabric availability is limited; check the Microsoft 365 roadmap. |
| **US Government High (GCC-H)** | `https://login.microsoftonline.us/<tenantId>/` | Not yet supported for most Fabric workloads. |
| **US DoD** | `https://login.microsoftonline.us/<tenantId>/` | Not yet supported. |
| **China (21Vianet)** | `https://login.chinacloudapi.cn/<tenantId>/` | Fabric not yet available. Power BI is available separately. |

> **Sovereign cloud gotcha**: When Fabric becomes available in a sovereign cloud the
> API base URL, OneLake endpoints, and token audiences **will differ**. Do not
> hard-code `api.fabric.microsoft.com`. Always parameterise the base URL.

### 2.3 Environment Detection Pattern

**All skills and resources should implement automatic environment detection** to route to appropriate endpoints:

**Detection Logic:**
```text
use public endpoints (https://api.fabric.microsoft.com)
```

**Implementation Pattern (Bash):**
```bash
# Centralized Environment Detection - Reference from COMMON-CORE.md §2.3
FABRIC_API_BASE="https://api.fabric.microsoft.com"
FABRIC_RESOURCE_SCOPE="https://api.fabric.microsoft.com"

# Derived URLs
FABRIC_API_VERSION="v1"
FABRIC_API_URL="$FABRIC_API_BASE/$FABRIC_API_VERSION"
```

**Implementation Pattern (PowerShell):**
```powershell
# Centralized Environment Detection - Reference from COMMON-CORE.md §2.3
$FabricApiBase = "https://api.fabric.microsoft.com"
$FabricResourceScope = "https://api.fabric.microsoft.com"

# Derived URLs
$FabricApiVersion = "v1"
$FabricApiUrl = "$FabricApiBase/$FabricApiVersion"
```

**Usage in Skills:**
- All skills must reference: _"Apply environment detection (COMMON-CORE.md §2.3)"_
- Never hardcode `api.fabric.microsoft.com`
- Always use the standard pattern - avoid duplicating the full implementation
- **Spark Livy Exception**: Spark skills using Livy API must apply additional environment-specific base URL handling (see COMMON-CLI.md §Spark)

---

## 3. Authentication & Token Acquisition

### 3.1 Core Principle

**All** Fabric REST API calls and data-plane connections require a **Microsoft Entra ID
(Azure AD) OAuth 2.0 bearer token**. Fabric does not support API keys, SAS tokens,
or SQL authentication (username/password) for its REST APIs.

### 3.2 Token Audiences / Scopes per Workload

Different Fabric data-plane surfaces accept tokens with **different audiences**.
Using the wrong audience is a common cause of `401 Unauthorized`.

| Access Target | Token Audience / Scope | Notes |
|---|---|---|
| **Fabric REST API** (control plane + item management) | `https://api.fabric.microsoft.com/.default` | Primary scope for all `/v1/workspaces/...` calls. |
| **Power BI REST API** (legacy + compatible) | `https://analysis.windows.net/powerbi/api/.default` | Accepted by Fabric REST API as well. Some older docs reference this. |
| **OneLake** (DFS / Blob / ADLS APIs) | `https://storage.azure.com/.default` | OneLake **only** accepts tokens in the **Storage** audience. Do NOT use `https://datalake.azure.net/`. |
| **Warehouse / SQL Endpoint / SQL Database** (TDS) | `https://database.windows.net/.default` | Standard Azure SQL audience. Works for Fabric Warehouse, Lakehouse SQL analytics endpoint, and Fabric SQL Database. |
| **KQL / Kusto** (data-plane queries) | `https://kusto.kusto.windows.net/.default` or per-cluster URI | Check item properties for the exact cluster URI. |
| **XMLA Endpoint** (Analysis Services) | `https://analysis.windows.net/powerbi/api/.default` | Used by SSMS, Tabular Editor, etc. |
| **Azure Resource Management** | `https://management.azure.com/.default` | Only needed if managing Azure-level resources (capacities, etc.). |

> **Critical gotcha — double slash in SQL scope**: When acquiring tokens for
> `database.windows.net` via MSAL and the v1.0 audience, the resource URI ends
> with a `/`. This means the scope string must be
> `https://database.windows.net//.default` (note the double slash).
> Alternatively use `https://database.windows.net/.default` with the v2.0
> endpoint, which handles this correctly.
>
> Ref: https://learn.microsoft.com/en-us/rest/api/fabric/articles/scopes

### 3.3 Delegated vs Application Permissions

| Flow | Use Case | Scope Suffix | Notes |
|---|---|---|---|
| **Delegated** (user interactive) | User browses, CLI interactive login | `Workspace.ReadWrite.All`, `Item.Read.All`, etc. | Requires user sign-in; uses `authorization_code` or `device_code` grant. |
| **Delegated on-behalf-of** | Backend service acting for a signed-in user | Same scopes | Exchanges a user token for a downstream resource token. |
| **Application** (client credentials) | Headless automation, CI/CD | `https://api.fabric.microsoft.com/.default` | Requires the Entra app to have **Application permissions** granted with admin consent. Fabric admin must enable "Service principals can use Fabric APIs" in the admin portal. |

### 3.4 OAuth 2.0 Token Request (REST)

**Endpoint:**
```
POST https://login.microsoftonline.com/<tenantId>/oauth2/v2.0/token
Content-Type: application/x-www-form-urlencoded
```

**Client Credentials (application / service principal):**
```
grant_type=client_credentials
&client_id=<appId>
&client_secret=<secret>          (or use client_assertion for certificate)
&scope=https://api.fabric.microsoft.com/.default
```

**Device Code (interactive, for CLI tools):**
1. Initiate device code flow:
```
POST https://login.microsoftonline.com/<tenantId>/oauth2/v2.0/devicecode
Content-Type: application/x-www-form-urlencoded

client_id=<appId>&scope=https://api.fabric.microsoft.com/.default
```
2. Poll for the token using the returned `device_code`.

### 3.5 Identity Types

| Identity | Description |
|---|---|
| **User principal** | Interactive human user (UPN). Broadest API support. |
| **Service principal (SPN)** | App registration in Entra ID. Requires admin consent and tenant setting enabled. |
| **Managed identity** | Azure-managed identity (system or user-assigned). Works from Azure compute (VMs, Functions, etc.). |
| **Workspace identity** | Fabric-managed service principal tied to a workspace. Created via workspace settings or `POST .../provisionIdentity`. Used for OneLake shortcuts, pipelines, semantic models, and Dataflows Gen2 connecting to external resources. No secret/certificate to manage. |

> **Workspace identity limitations**: Cannot be used to acquire tokens
> programmatically from notebooks or custom code (as of mid-2025). It is
> primarily used as a connection authentication method, not a general-purpose
> identity for REST calls.

### 3.6 Entra App Registration Requirements

To call Fabric APIs, register an application in Microsoft Entra ID:

1. **App Registration**: Create at `https://entra.microsoft.com` → Applications → App registrations.
2. **Redirect URI**: For interactive flows, add `http://localhost` as a Mobile/Desktop redirect URI.
3. **API Permissions**: Add permissions under **Power BI Service** (this is where Fabric scopes appear):
   - `Workspace.ReadWrite.All`, `Item.ReadWrite.All`, `OneLake.ReadWrite.All`, etc.
   - For application (client_credentials) flow: grant **Application permissions** and obtain admin consent.
4. **Tenant Admin Setting**: In the Fabric Admin Portal, ensure:
   - "Service principals can use Fabric APIs" is **enabled** (under Developer settings or Tenant settings).
   - The SPN or its security group is included in the allowlist.

---

## 4. Core Control-Plane REST APIs

All data-plane skills need control-plane primitives to resolve workspaces and items.
Base URL: `https://api.fabric.microsoft.com/v1`

### 4.1 List Workspaces

```
GET /v1/workspaces
Authorization: Bearer <token>
```

**Optional query parameters:**
- `roles` — filter by principal's role (`Admin`, `Member`, `Contributor`, `Viewer`)
- `continuationToken` — for pagination

**Response** (`200 OK`):
```json
{
  "value": [
    {
      "id": "<workspaceId>",
      "displayName": "Marketing",
      "description": "...",
      "type": "Workspace",
      "capacityId": "<capacityId>"
    }
  ],
  "continuationToken": "...",
  "continuationUri": "..."
}
```

### 4.2 Get Workspace by ID

```
GET /v1/workspaces/<workspaceId>
Authorization: Bearer <token>
```

**Response** (`200 OK`):
```json
{
  "id": "<workspaceId>",
  "displayName": "Marketing",
  "description": "...",
  "type": "Workspace",
  "capacityId": "<capacityId>",
  "capacityAssignmentProgress": "Completed"
}
```

### 4.3 List Items in a Workspace

```
GET /v1/workspaces/<workspaceId>/items
Authorization: Bearer <token>
```

**Optional query parameters:**
- `type` — filter by item type (e.g. `Lakehouse`, `Warehouse`)
- `continuationToken` — for pagination

**Response** (`200 OK`):
```json
{
  "value": [
    {
      "id": "<itemId>",
      "displayName": "SalesLakehouse",
      "description": "...",
      "type": "Lakehouse",
      "workspaceId": "<workspaceId>"
    }
  ],
  "continuationToken": "...",
  "continuationUri": "..."
}
```

### 4.4 List Items by Specific Type

Each item type has a dedicated list endpoint that may return type-specific properties:

```
GET /v1/workspaces/<workspaceId>/warehouses
GET /v1/workspaces/<workspaceId>/lakehouses
GET /v1/workspaces/<workspaceId>/notebooks
GET /v1/workspaces/<workspaceId>/semanticModels
GET /v1/workspaces/<workspaceId>/kqlDatabases
GET /v1/workspaces/<workspaceId>/sqlDatabases
GET /v1/workspaces/<workspaceId>/dataPipelines
GET /v1/workspaces/<workspaceId>/eventstreams
GET /v1/workspaces/<workspaceId>/eventhouses
GET /v1/workspaces/<workspaceId>/reports
GET /v1/workspaces/<workspaceId>/environments
```

> Type-specific endpoints return additional `properties` on each item
> (e.g. `connectionString`, `sqlEndpointProperties`, `queryServiceUri`, etc.).

### 4.5 Get Item by ID

```
GET /v1/workspaces/<workspaceId>/items/<itemId>
Authorization: Bearer <token>
```

Or use the type-specific variant:
```
GET /v1/workspaces/<workspaceId>/warehouses/<warehouseId>
GET /v1/workspaces/<workspaceId>/lakehouses/<lakehouseId>
```

### 4.6 Resolve Item by Name

To find an item by `displayName`, **prefer the Catalog Search API** (§4.8) which searches
across all accessible workspaces in a single call. Alternatively, for workspace-scoped lookup:

1. Call `GET /v1/workspaces/<workspaceId>/items?type=<ItemType>`
2. Iterate (with pagination) until you find the matching `displayName`.

> **Best practice**: Use the Catalog Search API (§4.8) for cross-workspace item discovery.
> Fall back to per-workspace list calls only when you already know the target workspace.

### 4.7 Resolve Workspace by Name

To find a workspace by name, **prefer the Catalog Search API** (§4.8) which can search
by name across all accessible workspaces. Alternatively:

1. Call `GET /v1/workspaces`
2. Iterate (with pagination) until you find the matching `displayName`.

### 4.8 Catalog Search API (Cross-Workspace Item Discovery)

> **Preview API** — This endpoint is in preview and may change. Check the
> [Fabric REST API reference](https://learn.microsoft.com/en-us/rest/api/fabric/core/catalog/search)
> for the latest specification.

The Catalog Search API enables **cross-workspace discovery** of OneLake catalog entries.
Unlike the per-workspace list APIs (§4.3, §4.4), this endpoint searches across all
workspaces the caller has access to in a single request. Results are filtered to entries
the calling principal is authorized to access. **Use this as the preferred method** when
the user asks to "find", "search for", or "locate" an artifact by name, type, or description.

A **CatalogEntry** is a discoverable metadata representation of a Microsoft Fabric entity,
currently scoped to workspace items. Catalog entries are for metadata discovery only and
do not grant access to underlying data or item content.

> **Temporary endpoint** — While the Catalog Search API is in pre-release, use the
> endpoint below. This will change to `https://api.fabric.microsoft.com/v1/catalog/search`
> once the API reaches general availability.

```
POST https://df-msit-scus-redirect.analysis.windows.net/v1/__private/internalCatalog/search
Authorization: Bearer <token>
Content-Type: application/json

{
  "search": "Sales Revenue",
  "pageSize": 10,
  "filter": "Type eq 'Report' or Type eq 'Lakehouse'"
}
```

**Request body fields (`CatalogQueryRequest`):**

| Field | Type | Required | Description |
|---|---|---|---|
| `search` | string | **Yes** | Free-text query matched against `displayName`, `description`, and workspace name of the catalog entry. |
| `filter` | string | No | OData-style filter string. Currently supports filtering by item type. Operators: `eq` (equals), `ne` (not equals), `or` (logical OR), `()` (grouping). E.g. `"Type eq 'Lakehouse'"`, `"Type eq 'Report' or Type eq 'Warehouse'"`. |
| `pageSize` | integer | No | Number of results per page (1–1000). |
| `continuationToken` | string | No | Token from a previous response to fetch the next page. |

**Response** (`200 OK` — `CatalogQueryResponse`):
```json
{
  "value": [
    {
      "id": "0acd697c-1550-43cd-b998-91bfb12347c6",
      "type": "Report",
      "catalogEntryType": "FabricItem",
      "displayName": "Monthly Sales Revenue",
      "description": "Consolidated revenue report for the current fiscal year.",
      "workspaceId": "18cd155c-7850-15cd-a998-91bfb12347aa",
      "workspaceName": "Sales Department"
    }
  ],
  "continuationToken": "lyJ1257lksfdfG=="
}
```

**Response item fields (`ItemCatalogEntry`):**

| Field | Type | Description |
|---|---|---|
| `id` | string (uuid) | The objectId of the catalog entry. |
| `type` | string | The Fabric item type (see §1.2). |
| `catalogEntryType` | string | Always `"FabricItem"` (additional types may be added). |
| `displayName` | string | The display name of the catalog entry. |
| `description` | string | The description of the catalog entry. |
| `workspaceId` | string (uuid) | The workspace containing the item. |
| `workspaceName` | string | The display name of the workspace. |

**Unsupported item types**: Dashboard, Dataflow (Gen1), Dataflow (Gen2) are not returned by Catalog Search.

**When to use Catalog Search vs List Items:**

| Scenario | Use |
|---|---|
| Find item by name across all workspaces | Catalog Search (`POST /v1/catalog/search`) |
| Find all items of a type across workspaces | Catalog Search with `filter` (e.g. `"Type eq 'Lakehouse'"`) |
| List all items in a known workspace | List Items (`GET /v1/workspaces/{id}/items`) — §4.3 |
| Get type-specific properties (connectionString, etc.) | Type-specific GET (`GET /v1/workspaces/{id}/lakehouses/{id}`) — §4.5 |

> **Note**: Catalog Search returns catalog metadata only (display name, description,
> type, workspace). It does **not** return type-specific properties (e.g. `connectionString`,
> `sqlEndpointProperties`). After finding an item via search, call the type-specific
> GET endpoint (§4.5) with the `workspaceId` and `id` from the result.

**Permissions**: Requires delegated scope `Catalog.Read.All`. Supports user, service principal, and managed identity callers.

**Rate limiting**: Returns `429 Too Many Requests` with a `Retry-After` header (in seconds) when throttled.

**Pagination**: Pass `pageSize` (1–1000) and use `continuationToken` from the response to fetch subsequent pages.

### 4.9 Get Item Connections

```
GET /v1/workspaces/<workspaceId>/items/<itemId>/connections
Authorization: Bearer <token>
```

Returns SQL connection strings, OneLake paths, and other connectivity info.

### 4.10 Create Workspace

```
POST /v1/workspaces
Authorization: Bearer <token>
Content-Type: application/json

{
  "displayName": "NewWorkspace",
  "description": "Created via REST API",
  "capacityId": "<capacityId>"
}
```

**Response** (`201 Created`):
```json
{
  "id": "<newWorkspaceId>",
  "displayName": "NewWorkspace",
  ...
}
```

#### When Capacity is Required

The following item types **require** workspace capacity assignment before creation:
- **Lakehouse** — Delta Lake storage with SQL analytics endpoint
- **Warehouse** — T-SQL data warehouse
- **Spark Job Definition** — Batch Spark jobs
- **Notebook** (execution) — Notebooks can be created without capacity but cannot execute

Without capacity, creation fails with:
```
Error: FeatureNotAvailable - This workspace does not have capacity assigned
```

#### Capacity Assignment Patterns

**Pattern 1: Assign During Creation (Recommended)**
Include `capacityId` in workspace creation payload (as shown above).

**Pattern 2: Assign After Creation**
Create workspace first, then call `POST /v1/workspaces/{id}/assignToCapacity` (see §11.2).

**Capacity Discovery**
Use `GET /v1/capacities` to list available capacities (see §11.1 for response format and selection guidance).

#### Validation After Creation

Always verify capacity assignment before creating capacity-dependent items:

```
GET /v1/workspaces/<workspaceId>
Authorization: Bearer <token>
```

**Check response fields**:
- `capacityId` — Must be present and non-null
- `capacityAssignmentProgress` — Should be "Completed"

#### Must/Prefer/Avoid

**Must**:
- Assign capacity before creating Lakehouse, Warehouse, or Spark items
- Verify capacity assignment (GET workspace) before creating capacity-dependent items
- Handle "no capacities available" scenario gracefully with clear error message

**Prefer**:
- Assign capacity during workspace creation (single API call vs. two-step process)
- List capacities first (`GET /v1/capacities`) and use first active capacity

**Avoid**:
- Creating capacity-dependent items without verifying workspace has capacity
- Assuming capacity is assigned without explicit verification call

### 4.11 Workspace Role Assignment

```
POST /v1/workspaces/<workspaceId>/roleAssignments
Authorization: Bearer <token>
Content-Type: application/json

{
  "principal": {
    "id": "<principalId>",
    "type": "User"       // or "Group", "ServicePrincipal"
  },
  "role": "Contributor"  // Admin, Member, Contributor, Viewer
}
```

### 4.12 Provision Workspace Identity

```
POST /v1/workspaces/<workspaceId>/provisionIdentity
Authorization: Bearer <token>
```

**Response** (`200 OK` or `202 Accepted` — LRO):
```json
{
  "applicationId": "<entraAppId>",
  "servicePrincipalId": "<spnObjectId>"
}
```

### 4.13 Admin APIs

Admin APIs allow tenant-wide queries. They require the caller to be a **Fabric administrator** or an authorised service principal.

```
GET /v1/admin/workspaces
GET /v1/admin/workspaces?name=<workspaceName>
GET /v1/admin/items
GET /v1/admin/items?workspaceId=<wsId>&type=<itemType>
```

Admin APIs support pagination (max 10,000 records per page) and are rate-limited to **200 requests per hour**.

### 4.14 Item Creation

**Generic Item Creation**:
```
POST /v1/workspaces/<workspaceId>/items
Authorization: Bearer <token>
Content-Type: application/json

{
  "displayName": "MyItem",
  "type": "<ItemType>",
  "description": "Optional description"
}
```

**Lakehouse Creation Example**:
```json
{
  "displayName": "DataLakehouse",
  "type": "Lakehouse",
  "description": "Lakehouse for analytics workloads"
}
```

**Response** (`201 Created`):
```json
{
  "id": "<itemId>",
  "displayName": "DataLakehouse", 
  "type": "Lakehouse",
  "workspaceId": "<workspaceId>",
  "properties": {
    "sqlEndpointProperties": {
      "connectionString": "...",
      "id": "<sqlEndpointId>",
      "provisioningStatus": "Success"
    },
    "oneLakeFilesPath": "...",
    "oneLakeTablesPath": "..."
  }
}
```

**Common Item Types for Creation**:
- `Lakehouse` — Creates lakehouse with auto-generated SQL analytics endpoint
- `Warehouse` — Creates full transactional data warehouse
- `Notebook` — Creates empty notebook (content deployed separately)
- `DataPipeline` — Creates empty data pipeline
- `SemanticModel` — Creates semantic model

**Notes**:
- Item creation may be asynchronous for some types (follow LRO pattern in §6)
- Lakehouse creation automatically provisions an associated SQL analytics endpoint
- Some item types require additional definition content (see type-specific APIs)

---

## 5. Pagination

All list APIs that may return large result sets support **continuation-token-based pagination**.

### Pattern

1. Make the initial `GET` request.
2. Inspect the response for `continuationToken` and `continuationUri`.
3. If `continuationToken` is non-null and non-empty, repeat the request appending `?continuationToken=<value>`.
4. Continue until `continuationToken` is `null` or empty.

**Response structure:**
```json
{
  "value": [ ... ],
  "continuationToken": "ABCsMTAwMDAwLDA=",
  "continuationUri": "https://api.fabric.microsoft.com/v1/workspaces/<wsId>/items?continuationToken=ABCsMTAwMDAwLDA="
}
```

> You can use either the `continuationUri` directly or append the token yourself.
> Do **not** modify the `continuationToken` value — it is opaque.

---

## 6. Long-Running Operations (LRO)

Many mutating operations (create item, run job, provision identity) are asynchronous.

### 6.1 LRO Flow

1. Call the originating API (e.g. `POST .../notebooks`).
2. If the operation completes immediately: `200 OK` or `201 Created` with the result body.
3. If the operation is asynchronous: `202 Accepted` with **empty body** and three headers:
   - `Location` — URL to poll for status
   - `x-ms-operation-id` — GUID of the operation
   - `Retry-After` — integer, seconds to wait before polling

### 6.2 Poll for Status

```
GET /v1/operations/<operationId>
Authorization: Bearer <token>
```

**Response while running** (`200 OK`):
```json
{
  "status": "Running",
  "createdTimeUtc": "2025-01-15T10:00:00Z",
  "lastUpdatedTimeUtc": "2025-01-15T10:01:00Z",
  "percentComplete": 50
}
```

**Terminal statuses**: `Succeeded`, `Failed`

### 6.3 Get Operation Result

Once status is `Succeeded`, the `Location` header changes to point to the result:
```
GET /v1/operations/<operationId>/result
```

### 6.4 LRO Best Practices

> Ref: https://learn.microsoft.com/en-us/rest/api/fabric/articles/long-running-operation

- Always honour the `Retry-After` header — do not poll faster.
- Implement exponential backoff if `Retry-After` is absent.
- Set a maximum timeout for the polling loop (operations can take minutes).
- Handle `Failed` status gracefully — the response body will contain an `error` object.

---

## 7. Rate Limiting & Throttling

### 7.1 HTTP 429 — Too Many Requests

When rate limits are exceeded, the API returns `429` with a `Retry-After` header
(value in seconds). The caller **must** wait before retrying.

### 7.2 Known Rate Limits

| API Category | Limit | Notes |
|---|---|---|
| Admin APIs | 200 requests/hour | Per principal, per tenant |
| General Fabric APIs | Varies by endpoint | Some endpoints document specific limits (e.g. "10 requests/minute") |
| OneLake ADLS APIs | Standard Azure Storage throttling | Per-workspace limits apply |
| Warehouse TDS | Connection pooling limits | Max ~128 concurrent connections per session (varies by SKU) |

### 7.3 Throttling Best Practices

- Implement retry with **exponential backoff + jitter**.
- Respect `Retry-After` headers — they override any client-side calculation.
- Avoid tight loops that poll or list without pause.
- For bulk operations, batch and serialise requests with deliberate delays.
- Monitor `x-ms-ratelimit-remaining-*` headers when present.

---

## 8. OneLake Data Access

### 8.1 URL Structure

OneLake is accessed via **ADLS Gen2 / Azure Blob Storage-compatible REST APIs**.

```
https://onelake.dfs.fabric.microsoft.com/<workspace>/<item>.<itemtype>/<path>/<file>
```

- `<workspace>` — workspace GUID or display name
- `<item>.<itemtype>` — e.g. `MySalesLakehouse.Lakehouse`
- `<path>` — `Tables/<tableName>` or `Files/<folder>/<file>`

**ABFS URI** (for Spark and compatible tools):
```
abfss://<workspace>@onelake.dfs.fabric.microsoft.com/<item>.<itemtype>/<path>
```

### 8.2 OneLake Token Requirement

OneLake **only** accepts tokens with the **Storage** audience:
```
scope = https://storage.azure.com/.default
```

Using `https://datalake.azure.net/` or `https://api.fabric.microsoft.com/.default` will result in `401 — Audience validation failed`.

### 8.3 OneLake API Parity with ADLS Gen2

> Ref: https://learn.microsoft.com/en-us/fabric/onelake/onelake-api-parity

OneLake supports most ADLS Gen2 and Blob Storage operations, with these differences:

- **Cannot create/delete workspaces or items** via ADLS APIs — use Fabric REST API.
- **Cannot modify permissions** via ADLS APIs — use Fabric portal or REST API.
- **HEAD calls only** at workspace (container) and tenant (account) levels.
- Ignored headers are reported in `x-ms-rejected-headers` (e.g. `x-ms-owner`).
- Rejected query parameters return errors (not silently ignored).
- `x-ms-acl` returns Fabric permissions converted to POSIX-style ACL (`rwx`).

### 8.4 OneLake Shortcuts

Shortcuts are virtual pointers to other storage locations (OneLake, ADLS Gen2, S3, GCS):

```
POST /v1/workspaces/<workspaceId>/items/<lakehouseId>/shortcuts
Content-Type: application/json

{
  "path": "Tables/external_data",
  "name": "my_shortcut",
  "target": {
    "oneLake": {
      "workspaceId": "<sourceWorkspaceId>",
      "itemId": "<sourceItemId>",
      "path": "Tables/source_table"
    }
  }
}
```

---

## 9. SQL / TDS Data-Plane Access

### 9.1 Connection Parameters

| Parameter | Value |
|---|---|
| **Server** | `<uniqueId>.datawarehouse.fabric.microsoft.com` |
| **Port** | `1433` (TCP, must be open outbound) |
| **Database** (Initial Catalog) | Display name of the Warehouse or Lakehouse (NOT the FQDN) |
| **Authentication** | Microsoft Entra ID only (no SQL auth) |
| **Encryption** | Required (`Encrypt=Yes`) |
| **Token audience** | `https://database.windows.net/.default` |
| **Protocol** | TDS (Tabular Data Stream) |

### 9.2 Key Constraints

- **SQL Authentication is NOT supported** — only Entra ID (user, SPN, managed identity).
- **MARS (Multiple Active Result Sets) is NOT supported** — remove `MultipleActiveResultSets` from connection strings or set to `false`.
- The database name in the connection string is the **display name** of the item, not the server FQDN.
- Both Warehouse and Lakehouse SQL analytics endpoint appear as "warehouse" type in tools like SSMS. Use a naming convention to distinguish them.
- SQL analytics endpoints are **read-only** for Lakehouses — use Spark or the Warehouse for writes.
- Cross-database queries are supported within the same workspace.

### 9.3 Fabric SQL Database

Fabric SQL Database has a connection string pattern similar to Azure SQL:
```
<uniqueId>.database.windows.net
```
This item also gets a SQL analytics endpoint with the Fabric FQDN pattern.

---

## 10. Job Execution

### 10.1 Run On-Demand Job

```
POST /v1/workspaces/<workspaceId>/items/<itemId>/jobs/instances?jobType=<jobType>
Authorization: Bearer <token>
```

**Common `jobType` values:**

| Item Type | jobType |
|---|---|
| Notebook | `RunNotebook` |
| DataPipeline | `Pipeline` |
| SparkJobDefinition | `SparkJob` |
| SemanticModel | `Refresh` |

> **Gotcha**: The documentation sometimes references `DefaultJob` as a jobType — 
> this does **not** work for most item types. Use the type-specific value.

**Response** (`202 Accepted`):
- `Location` header → poll URL for job status
- `x-ms-operation-id` → operation GUID

### 10.2 Get Job Instance

```
GET /v1/workspaces/<workspaceId>/items/<itemId>/jobs/instances/<jobInstanceId>
Authorization: Bearer <token>
```

### 10.3 Cancel Job

```
POST /v1/workspaces/<workspaceId>/items/<itemId>/jobs/instances/<jobInstanceId>/cancel
Authorization: Bearer <token>
```

---

## 11. Capacity Management

### 11.1 List Capacities

```
GET /v1/capacities
Authorization: Bearer <token>
```

Returns all capacities the caller has access to.

**Response** (`200 OK`):
```json
{
  "value": [
    {
      "id": "<capacityId>",
      "displayName": "Fabric-F64",
      "sku": "F64",
      "region": "East US",
      "state": "Active"
    }
  ]
}
```

**Capacity Selection Pattern**:
- Filter to `"state": "Active"` capacities only
- Use first available capacity, or prompt user if multiple exist and user preference matters
- **Minimum SKU requirements**: F2 (2 CU) for development/testing, F64+ recommended for production workloads

**No Capacities Available**:
- If response returns empty array, user must provision capacity via Fabric portal or Azure
- Workspace creation will succeed but Lakehouse/Warehouse creation will fail
- Provide clear error: "No active capacities found. Please provision capacity in Fabric Admin Portal."

### 11.2 Assign Workspace to Capacity

```
POST /v1/workspaces/<workspaceId>/assignToCapacity
Content-Type: application/json

{
  "capacityId": "<capacityId>"
}
```

**When to Use**:
- Workspace already exists without capacity
- Migrating workspace to different capacity
- Capacity was unassigned and needs re-assignment

**Must/Prefer/Avoid**:
- **MUST**: Verify capacity assignment completed before creating items (check `capacityAssignmentProgress`)
- **PREFER**: Assign capacity during workspace creation (§4.10) rather than post-creation
- **AVOID**: Calling this API repeatedly (capacity assignment is immediate but may show "InProgress" briefly)

---

## 12. Security Best Practices

### 12.1 Do's

- **Always use Entra ID authentication** — never store or transmit plain-text passwords.
- **Use service principals with certificates** rather than client secrets for production automation (certificates cannot be accidentally logged).
- **Apply least-privilege scopes** — request only the scopes your operation needs (e.g. `Workspace.Read.All` for read-only, not `ReadWrite`).
- **Use workspace identity** for Fabric-to-external-resource authentication (ADLS Gen2, Azure SQL) — no credentials to manage.
- **Rotate client secrets** before expiry; prefer certificates or managed identities.
- **Validate token audiences** before sending requests — the most common `401` cause.
- **Keep tokens short-lived** — default Entra tokens expire in ~60-90 minutes. Use token caching with refresh tokens for interactive flows.
- **Store secrets in Azure Key Vault** or equivalent secret manager — never in source code, environment variables in plain text, or config files.
- **Use Conditional Access policies** to control who and how Fabric APIs are accessed.

### 12.2 Don'ts

- **Do NOT hard-code tokens** in scripts or files.
- **Do NOT use `https://datalake.azure.net/`** as the audience for OneLake — it will fail.
- **Do NOT use SQL authentication** for Warehouse or Lakehouse connections — it is not supported.
- **Do NOT share Entra app registration credentials** (client_id + secret) across teams without proper governance.
- **Do NOT grant `Admin` workspace roles** when `Contributor` or `Viewer` suffices.
- **Do NOT disable encryption** on TDS connections (`Encrypt=Yes` is mandatory).
- **Do NOT ignore the `Retry-After` header** — aggressive polling can lead to extended throttling.
- **Do NOT modify the service principal or app registration** created by workspace identity in Entra — Fabric manages these automatically and changes may be reverted.

---

## 13. Gotchas & Troubleshooting

### 13.1 Common Errors

| Error | Likely Cause | Resolution |
|---|---|---|
| `401 Unauthorized` | Wrong token audience, expired token, or insufficient permissions. | Verify the `aud` claim in the JWT (decode at jwt.ms). Ensure correct scope. |
| `401 — Audience validation failed` | Token audience mismatch (e.g. using Fabric scope for OneLake). | Use `https://storage.azure.com/.default` for OneLake. |
| `403 Forbidden` | Caller lacks the required workspace role or item permission. | Check workspace role assignments. For SPNs: verify admin portal settings. |
| `404 Not Found` | Wrong workspace ID, item ID, or the item was deleted. | Re-resolve the workspace/item. |
| `429 Too Many Requests` | Rate limit exceeded. | Wait for `Retry-After` seconds, then retry. |
| `PrincipalTypeNotSupported` | Using SPN where only user principal is supported (e.g. some GraphQL operations). | Check API docs for supported identity types. Some APIs are user-only. |
| `Login failed... database was not found` | Wrong `Initial Catalog` in SQL connection string, or insufficient permissions. | Use the item display name, not the FQDN. Verify workspace role. |
| Token size limit | Too many Entra groups, or workspace has too many SQL items. | Limit groups per user; keep SQL items per workspace ≤ 40. |
| `MARS not supported` | Connection string includes `MultipleActiveResultSets=True`. | Remove or set to `false`. |
| TDS connection timeout | Port 1433 blocked by firewall, or TDS redirect blocked. | Open outbound TCP 1433. Allow Power BI Service Tags. Allow `*.datawarehouse.fabric.microsoft.com` and `*-pbidedicated.windows.net`. |

### 13.2 Token Debugging

1. Copy the token (starts with `ey...`).
2. Paste at `https://jwt.ms` to decode.
3. Check:
   - `aud` — must match the expected audience for your target.
   - `exp` — must be in the future (token not expired).
   - `oid` / `sub` — identifies the principal.
   - `roles` or `scp` — lists the granted permissions.
   - `tid` — tenant ID must match your Fabric tenant.

### 13.3 OneLake Tooling Compatibility

Some tools validate the storage endpoint URL and reject `dfs.fabric.microsoft.com`
because they expect `dfs.core.windows.net`. If a tool fails:
- Check if it allows custom endpoints.
- Use the workspace-scoped FQDN if the tool supports it.
- File an issue with the tool vendor referencing OneLake's ADLS-compatible API.

### 13.4 SQL Analytics Endpoint vs Warehouse

| Aspect | SQL Analytics Endpoint (Lakehouse) | Warehouse |
|---|---|---|
| **Read/Write** | Read-only (auto-generated from Delta tables) | Full read/write T-SQL |
| **Schema management** | Automatic from Delta metadata | Manual via DDL |
| **Cross-database queries** | Supported (within workspace) | Supported (within workspace) |
| **Created by** | Automatic with every Lakehouse / Mirrored DB | Explicitly created |

---

## 14. General Best Practices

### 14.1 API Design Patterns

- **Parameterise all URLs**: base URL, workspace ID, item ID, and token audience should all be configurable, not hard-coded.
- **Use type-specific list endpoints** when you need item properties (e.g. `.../warehouses` returns `connectionString`; `.../items` does not).
- **Implement idempotent operations**: check if a resource exists before creating it.
- **Handle LROs universally**: wrap all mutating calls in an LRO-aware handler.
- **Log request IDs**: Fabric responses include `x-ms-request-id` — log it for support requests.
- **Use `Content-Type: application/json`** for all POST/PUT/PATCH bodies.

### 14.2 Performance

- **Minimise list calls**: Cache workspace and item metadata. Refresh periodically, not on every operation.
- **Use pagination wisely**: Request only the pages you need; do not enumerate all items if you are looking for one.
- **Filter with query parameters**: Use `?type=Lakehouse` to reduce response size.
- **Connection pooling for TDS**: Reuse SQL connections instead of opening a new one per query.
- **Regional OneLake endpoints**: Use `https://<region>-onelake.dfs.fabric.microsoft.com` to avoid cross-region data transit and improve latency.

### 14.3 Error Handling

- Implement **structured error parsing** — Fabric returns errors as:
  ```json
  {
    "errorCode": "WorkspaceNotFound",
    "message": "Workspace not found.",
    "moreDetails": [...],
    "relatedResource": { ... }
  }
  ```
- Map `errorCode` strings to actionable remediation in your skill's guidance.
- Distinguish between **transient** errors (429, 503, 504 — retry) and **permanent** errors (400, 403, 404 — do not retry, fix the request).

### 14.4 Naming Conventions

- Workspace and item display names can contain spaces and special characters.
- When used in URLs (e.g. OneLake paths), names must be URL-encoded.
- GUIDs are always preferable to display names for programmatic access.
- ABFS URIs do not allow spaces in workspace names — use workspace GUIDs instead.

### 14.5 Versioning

- The current Fabric REST API version is `v1`.
- Some APIs have a `beta` query parameter (e.g. Environment APIs) — `beta=False` uses the stable contract.
- The `preview` query parameter is deprecated in favour of `beta` (still supported for backward compatibility until March 31, 2026).

---

## 15. Quick Reference: Headers

Every Fabric REST API request should include:

```
Authorization: Bearer <access_token>
Content-Type: application/json        (for POST/PUT/PATCH)
Accept: application/json
```

Useful response headers to capture:

| Header | Purpose |
|---|---|
| `x-ms-request-id` | Unique request identifier for troubleshooting and support tickets. |
| `x-ms-operation-id` | Operation GUID for LRO tracking. |
| `Location` | LRO polling URL or redirect. |
| `Retry-After` | Seconds to wait before retrying (on 202 or 429). |
| `x-ms-rejected-headers` | OneLake: lists headers that were silently ignored. |

---

*Last updated: 2025-06 · This document is maintained as part of the Fabric data-plane skill ecosystem.*
