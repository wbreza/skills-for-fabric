---
name: dataflows-authoring-cli
description: >
  Author and maintain Fabric Dataflows Gen2 via write-side CLI (az rest / curl) against Fabric
  Items and Connections APIs. Builds base64 mashup.pq + queryMetadata, creates and binds data
  source connections, previews Power Query M via `executeQuery` before persisting, triggers
  parameterized refreshes, and emits Git-checkable definitions. Use when the user wants to:
  (1) create or modify a Dataflow Gen2, (2) preview M before `updateDefinition`, (3) launch or
  trigger a refresh, (4) create or bind a connection, (5) discover supportedConnectionTypes,
  (6) round-trip a definition for CI/CD, (7) delete a dataflow. Triggers: "create dataflow",
  "author dataflow", "Power Query M", "preview mashup before save",
  "preview customMashupDocument", "Power Query M before updateDefinition",
  "executeQuery before updateDefinition", "author-preview-save loop",
  "trigger dataflow refresh", "bind connection", "create connection",
  "supportedConnectionTypes", "list supported connection types", "dataflow CI/CD".
---

> **Update Check — ONCE PER SESSION (mandatory)**
> The first time this skill is used in a session, run the **check-updates** skill before proceeding.
> - **GitHub Copilot CLI / VS Code**: invoke the `check-updates` skill.
> - **Claude Code / Cowork / Cursor / Windsurf / Codex**: compare local vs remote package.json version.
> - Skip if the check was already performed earlier in this session.

> **CRITICAL NOTES**
> 1. To find the workspace details (including its ID) from workspace name: list all workspaces and, then, use JMESPath filtering
> 2. To find the item details (including its ID) from workspace ID, item type, and item name: list all items of that type in that workspace and, then, use JMESPath filtering

# Dataflows Gen2 — Authoring via CLI

## Table of Contents

| Task | Reference | Notes |
|---|---|---|
| Finding Workspaces and Items in Fabric | [COMMON-CLI.md § Finding Workspaces and Items in Fabric](../../common/COMMON-CLI.md#finding-workspaces-and-items-in-fabric) | **Mandatory** — *READ link first* [needed for finding workspace id by its name or item id by its name, item type, and workspace id] |
| Fabric Topology & Key Concepts | [COMMON-CORE.md § Fabric Topology & Key Concepts](../../common/COMMON-CORE.md#fabric-topology--key-concepts) ||
| Environment URLs | [COMMON-CORE.md § Environment URLs](../../common/COMMON-CORE.md#environment-urls) ||
| Authentication & Token Acquisition | [COMMON-CORE.md § Authentication & Token Acquisition](../../common/COMMON-CORE.md#authentication--token-acquisition) | Wrong audience = 401; read before any auth issue |
| Core Control-Plane REST APIs | [COMMON-CORE.md § Core Control-Plane REST APIs](../../common/COMMON-CORE.md#core-control-plane-rest-apis) | Includes pagination, LRO polling, and rate-limiting patterns |
| Definition Envelope | [ITEM-DEFINITIONS-CORE.md § Definition Envelope](../../common/ITEM-DEFINITIONS-CORE.md#definition-envelope) | Definition payload structure |
| Per-Item-Type Definitions | [ITEM-DEFINITIONS-CORE.md § Per-Item-Type Definitions](../../common/ITEM-DEFINITIONS-CORE.md#per-item-type-definitions) | Support matrix, decoded content, part paths — [REST specs](../../common/COMMON-CORE.md#item-creation), [CLI recipes](../../common/COMMON-CLI.md#item-crud-operations) |
| Job Execution | [COMMON-CORE.md § Job Execution](../../common/COMMON-CORE.md#job-execution) ||
| Tool Selection Rationale | [COMMON-CLI.md § Tool Selection Rationale](../../common/COMMON-CLI.md#tool-selection-rationale) ||
| Authentication Recipes | [COMMON-CLI.md § Authentication Recipes](../../common/COMMON-CLI.md#authentication-recipes) | `az login` flows and token acquisition |
| Fabric Control-Plane API via `az rest` | [COMMON-CLI.md § Fabric Control-Plane API via az rest](../../common/COMMON-CLI.md#fabric-control-plane-api-via-az-rest) | **Always pass `--resource`**; includes pagination and LRO helpers |
| Item CRUD Operations | [COMMON-CLI.md § Item CRUD Operations](../../common/COMMON-CLI.md#item-crud-operations) | Create, get/update definition, delete patterns |
| Job Execution (CLI) | [COMMON-CLI.md § Job Execution](../../common/COMMON-CLI.md#job-execution) ||
| Gotchas & Troubleshooting (CLI-Specific) | [COMMON-CLI.md § Gotchas & Troubleshooting (CLI-Specific)](../../common/COMMON-CLI.md#gotchas--troubleshooting-cli-specific) | `az rest` audience, shell escaping, token expiry |
| Quick Reference | [COMMON-CLI.md § Quick Reference](../../common/COMMON-CLI.md#quick-reference) | `az rest` template + token audience/tool matrix |
| Authoring Capability Matrix | [DATAFLOWS-AUTHORING-CORE.md § Authoring Capability Matrix](../../common/DATAFLOWS-AUTHORING-CORE.md#authoring-capability-matrix) | Full CRUD lifecycle, parameterized refresh, Git CI/CD |
| Dataflow Definition Structure | [DATAFLOWS-AUTHORING-CORE.md § Dataflow Definition Structure](../../common/DATAFLOWS-AUTHORING-CORE.md#dataflow-definition-structure) | **Read first** — 3-part definition: queryMetadata.json, mashup.pq, .platform |
| REST API Surface (Authoring) | [DATAFLOWS-AUTHORING-CORE.md § REST API Surface](../../common/DATAFLOWS-AUTHORING-CORE.md#rest-api-surface-authoring) | Create, getDefinition, updateDefinition, delete, run job |
| Power Query M Code Structure | [DATAFLOWS-AUTHORING-CORE.md § Power Query M Code Structure](../../common/DATAFLOWS-AUTHORING-CORE.md#power-query-m-code-structure) | Section documents, multiple queries, parameters, fast copy |
| Connection Model | [DATAFLOWS-AUTHORING-CORE.md § Connection Model](../../common/DATAFLOWS-AUTHORING-CORE.md#connection-model) | Connection kinds, path patterns, connectionId requirements |
| Connection Binding Quick Patterns | [authoring-cli-quickref.md § Connection Binding Quick Patterns](references/authoring-cli-quickref.md#connection-binding-quick-patterns) | Bind connections to dataflows; get ClusterId; update queryMetadata |
| Connection Binding Templates | [authoring-script-templates.md § Connection Binding Templates](references/authoring-script-templates.md#connection-binding-templates) | End-to-end Bash/PowerShell bind scripts |
| Connection Creation Decision Tree | [connection-creation-cli.md § Decision Tree](references/connection-creation-cli.md#decision-tree) | When to call `supportedConnectionTypes`, `POST /v1/connections`, then bind |
| Supported Connection Types & Credentials | [connection-creation-cli.md § Step 1 — List Supported Connection Types](references/connection-creation-cli.md#step-1--list-supported-connection-types) | **Always call before create** — discover required parameters and credential types |
| Create Connection Bodies & Credential Schemas | [connection-creation-cli.md § Step 2 — Create Connection (Cloud)](references/connection-creation-cli.md#step-2--create-connection-cloud) | Schema-accurate `POST /v1/connections` bodies for Cloud and VNet; `passwordReference` Key Vault pattern |
| Mashup Preview / Author-Time Query Evaluation | [mashup-preview-cli.md](references/mashup-preview-cli.md) | **Preview candidate M via `executeQuery` before `updateDefinition`** — bootstrap branch, auto-wrap rule, hard avoid for unbounded preview |
| Query Evaluation Recipe | [dataflows-consumption-cli § Query Evaluation](../dataflows-consumption-cli/SKILL.md#query-evaluation) | Full `az rest` recipe + Apache Arrow → CSV/pandas; called from the authoring preview loop |
| Job Execution Patterns | [DATAFLOWS-AUTHORING-CORE.md § Job Execution Patterns](../../common/DATAFLOWS-AUTHORING-CORE.md#job-execution-patterns) | Trigger refresh, LRO polling, parameterized refresh |
| ALM / Git Integration | [DATAFLOWS-AUTHORING-CORE.md § ALM / Git Integration](../../common/DATAFLOWS-AUTHORING-CORE.md#alm--git-integration) | Export/import, CI/CD pipeline, cross-environment overrides |
| Gotchas and Troubleshooting | [DATAFLOWS-AUTHORING-CORE.md § Gotchas and Troubleshooting](../../common/DATAFLOWS-AUTHORING-CORE.md#gotchas-and-troubleshooting) | 15-row issue/cause/resolution table |
| Quick Reference: Authoring Decision Guide | [DATAFLOWS-AUTHORING-CORE.md § Quick Reference](../../common/DATAFLOWS-AUTHORING-CORE.md#quick-reference-authoring-decision-guide) | Scenario → recommended approach lookup |
| Core Authoring via CLI | [authoring-cli-quickref.md § Core Authoring via CLI](references/authoring-cli-quickref.md#core-authoring-via-cli) | Create, get/update definition, delete, refresh `az rest` one-liners |
| Base64 Encoding Helpers | [authoring-cli-quickref.md § Base64 Encoding Helpers](references/authoring-cli-quickref.md#base64-encoding-helpers) | Encode/decode definition parts in bash and PowerShell |
| Definition Manipulation | [authoring-cli-quickref.md § Definition Manipulation Patterns](references/authoring-cli-quickref.md#definition-manipulation-patterns) | Read-modify-write workflow for definitions |
| Bash Templates | [authoring-script-templates.md § Bash Templates](references/authoring-script-templates.md#bash-templates) | Create dataflow, read-modify-write, refresh with LRO, CI/CD export/import |
| PowerShell Templates | [authoring-script-templates.md § PowerShell Templates](references/authoring-script-templates.md#powershell-templates) | Create dataflow, trigger refresh with polling |
| **End-to-End Smoke Test** | [authoring-script-templates.md § End-to-End Smoke Test](references/authoring-script-templates.md#end-to-end-smoke-test--create--bootstrap--preview--update--refresh) | **Canonical happy-path** for new dataflow with credentialed source: create → bootstrap save → preview → update → refresh. Live-validated. |
| Status Enum Reference | [authoring-cli-quickref.md § Status Enum Reference](references/authoring-cli-quickref.md#status-enum-reference--lro-operation-vs-job-instance) | Which terminal value (`Succeeded` vs `Completed`) to expect when polling — varies by endpoint |
| PersonalCloud vs OnPremisesGateway | [connection-creation-cli.md § Picking between PersonalCloud and OnPremisesGateway](references/connection-creation-cli.md#picking-between-personalcloud-and-onpremisesgateway-when-both-exist) | Which `connectivityType` to bind when both exist for the same source |
| Tool Stack | [SKILL.md § Tool Stack](#tool-stack) | `az` CLI + `jq` + `base64`; verify before first op |
| Connection | [SKILL.md § Connection](#connection) | Workspace/dataflow ID discovery via REST |
| Agentic Workflows | [SKILL.md § Agentic Workflows](#agentic-workflows) | **Start here** — discover→formulate→execute→verify |
| Gotchas, Rules, Troubleshooting | [SKILL.md § Gotchas, Rules, Troubleshooting](#gotchas-rules-troubleshooting) | **MUST DO / AVOID / PREFER** checklists |
| Agent Integration Notes | [authoring-cli-quickref.md § Agent Integration Notes](references/authoring-cli-quickref.md#agent-integration-notes) | Platform-specific tips (Copilot CLI, Claude Code) |

---

## Tool Stack

| Tool | Role | Install |
|---|---|---|
| `az` CLI | **Primary**: Auth (`az login`), REST API calls (`az rest`), token acquisition. | Pre-installed in most dev environments |
| `jq` | Parse and manipulate JSON responses and definition payloads. | Pre-installed or trivial |
| `base64` | Encode/decode definition parts for the REST API. | Built into bash / `[Convert]::ToBase64String()` in PowerShell |
| `curl` | Alternative to `az rest` when raw HTTP control is needed. | Pre-installed |

> **Agent check** — verify `az`, `jq`, and `curl` are available before first operation.
> For installation and auth setup see [COMMON-CLI.md](../../common/COMMON-CLI.md).

---

## Connection

### Discover Workspace and Dataflow IDs

Per [COMMON-CLI.md](../../common/COMMON-CLI.md) Finding Workspaces and Items in Fabric:

```bash
# List workspaces — find workspace ID by name
az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces" \
  --query "value[?displayName=='MyWorkspace'].id" --output tsv

# List dataflows in workspace — find dataflow ID by name
WS_ID="<workspaceId>"
az rest --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/dataflows" \
  --query "value[?displayName=='MyDataflow'].id" --output tsv
```

### Reusable Connection Variables

```bash
WS_ID="<workspaceId>"
DF_ID="<dataflowId>"
API="https://api.fabric.microsoft.com/v1"
RESOURCE="https://api.fabric.microsoft.com"
```

---

## Agentic Workflows

### Discover → Formulate → Execute → Verify (with Connection Validation)

1. **Discover** 
   - List workspaces, list dataflows, get definition (decode to inspect M code and metadata)
   - **NEW**: List and validate all connections referenced in the dataflow
   
2. **Formulate** 
   - Create or modify M code (`mashup.pq`), update `queriesMetadata`, prepare all 3 definition parts
   - **NEW**: Ensure all referenced `connectionId` values exist in your Fabric connection store

3. **Execute** 
   - Create or update dataflow via REST API
   - **NEW**: Pre-refresh validation: check all connectionIds exist before triggering refresh
   - Optionally trigger refresh

4. **Verify** 
   - Poll LRO for completion, get definition again to confirm changes, check refresh status

```bash
# Concise skeleton — full templates in references/authoring-script-templates.md

# 1. Discover — getDefinition (handles 200 or 202/LRO via curl).
#    Acquire $TOKEN per common/COMMON-CLI.md § Token-in-Variable Pattern (resource = $RESOURCE).
HDR=$(mktemp); BODY=$(mktemp)
CODE=$(curl -sS -X POST -H "Authorization: Bearer $TOKEN" -H "Content-Length: 0" \
  "$API/workspaces/$WS_ID/dataflows/$DF_ID/getDefinition" \
  -D "$HDR" -o "$BODY" -w "%{http_code}")
if [ "$CODE" = "202" ]; then
  # Fabric LRO — poll the operation, then GET /result.
  # See references/authoring-script-templates.md § Fabric LRO Polling Pattern.
  LOC=$(tr -d '\r' < "$HDR" | grep -i "^location:" | awk '{print $2}')
  RETRY=$(tr -d '\r' < "$HDR" | grep -i "^retry-after:" | awk '{print $2}'); RETRY=${RETRY:-5}
  while :; do
    sleep "$RETRY"
    OP=$(az rest --method get --resource "$RESOURCE" --url "$LOC")
    case "$(echo "$OP" | jq -r '.status // empty')" in
      Succeeded) RESULT=$(az rest --method get --resource "$RESOURCE" --url "${LOC%/}/result"); break ;;
      Failed|Cancelled) echo "ERROR: getDefinition $(echo "$OP" | jq -r '.status')" >&2; exit 1 ;;
    esac
  done
else
  RESULT=$(cat "$BODY")
fi
rm -f "$HDR" "$BODY"

# Decode and validate connections
QUERY_META=$(echo "$RESULT" | jq -r '.definition.parts[] | select(.path=="queryMetadata.json") | .payload' | base64 -d)
ALL_CONNECTIONS=$(az rest --method get --resource "$RESOURCE" \
  --url "https://api.fabric.microsoft.com/v1/connections" --query "value" -o json)

# Safe iteration — connectionId is a composite JSON string containing spaces.
echo "$QUERY_META" | jq -c '.connections[]' | while IFS= read -r conn; do
  RAW_CONN_ID=$(echo "$conn" | jq -r '.connectionId')
  DATASOURCE_ID=$(echo "$RAW_CONN_ID" | jq -r '.DatasourceId? // empty' 2>/dev/null)
  [ -z "$DATASOURCE_ID" ] && DATASOURCE_ID="$RAW_CONN_ID"
  # ... validate against ALL_CONNECTIONS ...
done

# 2. Formulate — edit M, re-encode, build JSON payload

# 3. Execute — updateDefinition (always use --body "@<file>", never inline)
az rest --method post --resource "$RESOURCE" \
  --url "$API/workspaces/$WS_ID/dataflows/$DF_ID/updateDefinition?updateMetadata=true" \
  --body "@definition.json"

# 4. Verify — trigger refresh via curl (az rest cannot capture Location header).
#    See references/authoring-script-templates.md for full LRO polling.
```

> Full end-to-end templates (with getDefinition LRO handling, connection validation, and refresh polling): [authoring-script-templates.md](references/authoring-script-templates.md).

### Preview-Driven Authoring Loop (executeQuery → updateDefinition)

When the change touches Power Query M (new query, edited mashup, new source, changed parameters), preview the candidate `customMashupDocument` against the dataflow's bound connections **before** persisting. Catches syntax, schema, and credential errors at authoring time instead of at refresh time. Full prerequisites, bootstrap branch (for new credentialed dataflows), auto-wrap rule, hard-avoid for unbounded preview, and Apache Arrow handling: [mashup-preview-cli.md](references/mashup-preview-cli.md).

Minimal ordered skeleton:

1. **Locate or create dataflow shell** (`POST /v1/workspaces/{ws}/dataflows` with `{"displayName":"…"}` — `definition` optional on the workload-specific create path).
2. **Ensure connections are created and bound** — for new credentialed sources, do a minimal `updateDefinition` with `queryMetadata.json connections[]` first (bootstrap save).
3. **Compose the candidate `customMashupDocument`** as a complete `section Section1; ...` document. `QueryName` must match a `shared` member in the document.
4. **Preview**: `POST /v1/workspaces/{ws}/dataflows/{df}/executeQuery` with `{"QueryName": "<name>", "customMashupDocument": "<section>"}`. **Pass `--output-file results.arrow`** — `az rest` writes the raw Arrow IPC stream to disk. Recipe + Arrow parsing: [dataflows-consumption-cli § Query Evaluation](../dataflows-consumption-cli/SKILL.md#query-evaluation).
5. **Detect failures** — `executeQuery` returns raw Apache Arrow IPC bytes via `az rest` (use `--output-file`). Failures are embedded inside the stream as `{"Error":"..."}`; HTTP 200 alone does **not** mean success. Detector pattern (full Python decoder in [dataflows-consumption-cli § Query Evaluation](../dataflows-consumption-cli/SKILL.md#query-evaluation)):
   - `if grep -q '"Error":"' results.arrow; then ...inspect, adjust M, return to step 4...; fi`
   - On clean output → proceed.
6. **Persist** via `updateDefinition` — strip any preview-only `Table.FirstN` / `TOP N` / test-mode parameters from the saved mashup. Verify `queryMetadata.json connections[]` survived the full-replacement write before triggering refresh.

Skip the preview only for metadata-only edits (display name, schedule, `loadEnabled` toggle) or when the agent records an explicit skip reason (bootstrap, prohibitive cost, side-effecting source).

---

## Gotchas, Rules, Troubleshooting

For full authoring gotchas: [DATAFLOWS-AUTHORING-CORE.md](../../common/DATAFLOWS-AUTHORING-CORE.md) Gotchas and Troubleshooting.
For CLI-specific issues: [COMMON-CLI.md](../../common/COMMON-CLI.md) Gotchas & Troubleshooting (CLI-Specific).
For connection discovery: [authoring-cli-quickref.md § Connection Discovery and Validation](references/authoring-cli-quickref.md#connection-discovery-and-validation).

### MUST DO

- **`az login` first** — all `az rest` calls use the active session. No session → 401.
- **Always `--resource "https://api.fabric.microsoft.com"`** — wrong audience = 401.
- **Base64-encode all definition parts** — REST API expects `payloadType: "InlineBase64"`.
- **Send all 3 parts in updateDefinition** — it's a full replacement, not incremental.
- **Handle LRO polling** — `getDefinition`, `updateDefinition` (with def), and job execution return 202; poll via `Location` header.
- **Verify workspace has capacity** — `GET /v1/workspaces/{id}` and check `capacityId`.
- **Set `formatVersion` to `"202502"`** in `queryMetadata.json`.
- **Include a top-level `name` matching `displayName`** in `queryMetadata.json` — required by the Items API; omitting it has been observed to cause save-time failures and stale display-name state.
- **`loadEnabled` is an opt-out flag, not an opt-in** — Fabric auto-attaches a staging Lakehouse to every new dataflow and **every query loads to it by default**. Omitting `loadEnabled` in `queriesMetadata.<Query>` is the normal case (load enabled). Set `loadEnabled: false` only on helper / staging queries you do **not** want written to the destination. Note: Fabric's create / updateDefinition endpoints **strip `loadEnabled: true` on persist** (verified via `getDefinition`) — it's redundant with the default. To redirect output to a custom destination, add a `DataDestinations` annotation in M (Lakehouse table, Warehouse, SQL DB).
- **Re-push the full definition via `updateDefinition` immediately after `POST /v1/workspaces/{ws}/dataflows`** — Fabric's create endpoint silently drops parts of `queryMetadata.json` and may not fully wire connection bindings (verified: `loadEnabled` stripped; the `executeQuery` preview engine cannot resolve credentialed sources until a `updateDefinition` "bootstrap save" persists `connections[]`). Canonical flow: `POST /dataflows` → `POST /dataflows/{dfId}/updateDefinition` with the same definition parts → only then `executeQuery` / refresh. Skipping the post-create save is a common cause of `EntityUserFailure` on first refresh.
- **Prefer `WorkspaceIdentity` or `ServicePrincipal` credentials for connections used in scheduled / unattended refresh** — `OAuth2` with `singleSignOnType: None` works for interactive `executeQuery` (resolves at query time against the caller's identity) but is fragile for refresh: tenant Conditional Access policies routinely block service-context use of saved refresh tokens, surfacing as a generic `EntityUserFailure` with no actionable detail. `GET /v1/connections/supportedConnectionTypes` exposes which credential types each connector supports.
- **Validate all referenced connections before refresh** — Fabric will not resolve nonexistent `connectionId` values; refresh will fail with cryptic error.
- **Verify connection is accessible** — for a known ID, `GET /v1/connections/{id}` returns `connectivityType`, `connectionDetails.type`, and `credentialDetails`; for discovery by name, `GET /v1/connections` and filter on `value[?displayName=='…']`. Match the M `kind` in `queryMetadata.json` against `connectionDetails.type` (casing may differ — see [connection-creation-cli.md § Connection Type Examples](references/connection-creation-cli.md#connection-type-examples)). Optionally `POST /v1/connections/{id}/testConnection` (LRO) as a pre-refresh sanity check.
- **Call `GET /v1/connections/supportedConnectionTypes` before `POST /v1/connections`** — never guess parameter names or credential types. Connector parameters and supported credentials vary by tenant, gateway, and over time.
- **Verify `queryMetadata.json connections[]` survived `updateDefinition`** — it is a full replacement and a stale read-modify-write can silently drop bindings; re-fetch the definition and re-bind before triggering refresh.
- **Use the right ID format per context** — REST `/v1/connections` operations want the **plain GUID** from `connection.id`; the **`queryMetadata.json connections[].connectionId`** field wants the **stringified composite** `{"ClusterId":"…","DatasourceId":"…"}`. See `connection-creation-cli.md` § Connection ID Format Cheat Sheet.
- **Preview candidate M via `executeQuery` before `updateDefinition`** — unless the change is metadata-only (display name, schedule, `loadEnabled` toggle) or the agent records an explicit skip reason (bootstrap, unsafe to evaluate, prohibitive cost). See [mashup-preview-cli.md](references/mashup-preview-cli.md). Treat preview success as "M evaluates"; treat the next refresh as the real go/no-go.
- **Bootstrap-bind connections before previewing credentialed M** — for a brand-new dataflow whose M touches credentialed sources, save a minimal `queryMetadata.json connections[]` binding via `updateDefinition` first, then preview the real M. **A `connections[]` array declared only in the initial `POST /dataflows` create payload is NOT yet visible to the `executeQuery` preview engine** — the binding must be persisted through at least one `updateDefinition` (the "bootstrap save") before the first preview will resolve credentialed sources. Symptom of skipping this: `executeQuery` returns `{"Error":"Credentials are required to connect to the <source> source"}` even though the connection is correctly declared in the create payload. See [mashup-preview-cli.md § Bootstrap branch](references/mashup-preview-cli.md#bootstrap-branch--new-dataflow--new-credentialed-source).
- **Send a full `section Section1; ...` document in `customMashupDocument`** — `executeQuery` does not auto-wrap raw expressions. The `QueryName` request field must match a `shared` member declared in the document. See [mashup-preview-cli.md § customMashupDocument format](references/mashup-preview-cli.md#custommashupdocument-format).
- **Pass JSON bodies via `--body "@<file>"`, not inline** — write the JSON to a temp file (`$env:TEMP\<name>.json` on PowerShell, `/tmp/<name>.json` on bash) and pass it as `--body "@<path>"`. Inline `--body "<json>"` / `--body $body` is fragile in bash and **broken on Windows/PowerShell** because `az.exe` is invoked through `cmd.exe`'s argument parser, which mangles embedded quotes and corrupts base64 payloads. PowerShell-safe write: `[System.IO.File]::WriteAllText($f, $json, [System.Text.UTF8Encoding]::new($false))` (UTF-8, no BOM). See [authoring-script-templates.md § PowerShell — Create Dataflow with Definition](references/authoring-script-templates.md#powershell--create-dataflow-with-definition) and [COMMON-CLI.md § Gotchas — Complex JSON with special characters](../../common/COMMON-CLI.md#gotchas--troubleshooting-cli-specific).

### AVOID

- **Adding a `format` property to `definition`** — Items API uses `parts[]` only (3 entries: `mashup.pq`, `queryMetadata.json`, `.platform`); sending `"format": "json"` returns `400 InvalidDefinitionFormat`.
- **Hardcoded GUIDs** — discover workspace/dataflow IDs via REST API (Connection section).
- **Skipping base64 encoding** — payloads will be rejected or corrupted.
- **Partial definition updates** — sending 1 or 2 parts silently drops queries.
- **Creating dataflows with unbound connections** — queries referencing nonexistent `connectionId` will fail at refresh.
- **Using GET for `getDefinition`** — it's a POST endpoint; GET returns 405.
- **Constructing operation URLs manually** — always use the `Location` header from 202 responses.
- **Duplicate `displayName`** values — not enforced but causes confusion.
- **Assuming all connections are accessible to all users** — connection visibility is **per-caller**, not workspace-wide. `GET /v1/connections/{id}` returns `403` (insufficient permission) or `404 EntityNotFound` for callers without access, even when the connection exists in the tenant. For discovery, `GET /v1/connections` only lists connections the caller can see; an empty result is **not** proof the connection is absent — request access from the owner.
- **Binding connections by display name** — connection IDs, not names, are the source of truth. Names can change; IDs are immutable.
- **Reusing connection IDs across workspaces** — connections are tenant-wide but may not be visible in all workspace contexts; validate per workspace.
- **Hand-crafting connection request bodies without `supportedConnectionTypes`** — guessing parameter names produces `400 InvalidConnectionDetails`; guessing credential types produces `400 InvalidCredentialDetails`.
- **Plaintext credentials in committed scripts** — prefer `passwordReference` / `keyReference` / `tokenReference` / `servicePrincipalSecretReference` (Key Vault-backed via a Fabric Key Vault connection). Plaintext is local-testing-only.
- **Templating on-prem gateway connection bodies as plaintext** — `OnPremisesGateway` requires RSA-encrypted credentials per gateway member; the cloud `CreateCredentialDetails` shape will not work.
- **Converting a published single-source dataflow to multi-source in place** — bindings frequently get into an inconsistent state. Create a fresh multi-source dataflow and retire the old one.
- **Persisting un-previewed candidate M via `updateDefinition`** — M syntax errors, schema mismatches, and credential failures only surface at the next `Execute` refresh and present as generic refresh-failure errors. Preview first via `executeQuery`. The blanket `updateDefinition`-then-debug-refresh loop is significantly slower than `executeQuery`-then-`updateDefinition`.
- **Unbounded preview against production-volume sources** — `executeQuery` returns the **full** evaluated dataset, not a sample. Inject `Table.FirstN`, `Value.NativeQuery` with `TOP N`, a date predicate, or a test-mode parameter into the preview-only `customMashupDocument`. Strip the temporary bound before saving the production mashup. See [mashup-preview-cli.md § Hard avoid: unbounded production-volume preview](references/mashup-preview-cli.md#hard-avoid-unbounded-production-volume-preview).
- **Confusing `executeQuery` with `EvaluateQuery`** — `EvaluateQuery` requires a prior successful refresh (see [DATAFLOWS-AUTHORING-CORE.md § Gotchas](../../common/DATAFLOWS-AUTHORING-CORE.md#gotchas-and-troubleshooting) row 15). `executeQuery` with `customMashupDocument` evaluates a self-contained section document on demand and does **not** need a prior refresh — use it for the authoring preview loop.
- **Passing JSON inline via `--body "<json>"` or `--body $body` on Windows/PowerShell** — `az.exe` runs through `cmd.exe`'s argument parser, which strips/mangles embedded quotes and corrupts base64 payloads, producing cryptic 400s or empty-payload errors. Symptom looks like an escaping problem in the agent's shell quoting; the real fix is to stop using inline `--body` entirely. Always write to a temp file with UTF-8 no-BOM and pass `--body "@$env:TEMP\<name>.json"`.

### PREFER

- **`az rest` over raw `curl`** — handles token acquisition and refresh automatically.
- **`getDefinition` before `updateDefinition`** — read-modify-write prevents accidental data loss.
- **Validate M code before creating dataflow** — syntax errors won't surface until refresh. **Use `executeQuery` with `customMashupDocument`** as the validation mechanism: see [mashup-preview-cli.md](references/mashup-preview-cli.md) and [dataflows-consumption-cli § Query Evaluation](../dataflows-consumption-cli/SKILL.md#query-evaluation).
- **Preview with a bound `Table.FirstN` (or source-side `TOP N`)** — `executeQuery` returns the full evaluated dataset; cap preview cost explicitly. Strip the cap before saving the production mashup.
- **Validate all connections before refresh** — extract each `connectionId` (`DatasourceId`) from `queryMetadata.json`, then `GET /v1/connections/{id}` per binding to confirm existence and inspect `connectivityType`; for unknown IDs (e.g., dataflows authored by other users), fall back to `GET /v1/connections` + filter. Optionally `POST /v1/connections/{id}/testConnection` to catch rotated/expired credentials before the refresh job surfaces them as a generic `EntityUserFailure`.
- **`jq` for JSON manipulation** — build definition payloads programmatically.
- **`"Automatic"` for parameter type in job execution** — lets engine infer from definition.
- **`?updateMetadata=true`** on `updateDefinition` — ensures `.platform` changes (display name) are applied.
- **Env vars** (`WS_ID`, `DF_ID`, `API`, `RESOURCE`) for script reuse.
- **Batch connection validation** — write a loop to validate all referenced connections in one pass before refresh.

### TROUBLESHOOTING

| Symptom | Fix |
|---|---|
| 401 Unauthorized | Verify `az login` is active; check `--resource "https://api.fabric.microsoft.com"` |
| 405 Method Not Allowed on getDefinition | Use POST, not GET — `getDefinition` follows LRO pattern |
| updateDefinition silently drops queries | Send all 3 parts (queryMetadata.json, mashup.pq, .platform) |
| Refresh fails with "Connection not found" | Extract `connectionId` from `queryMetadata.json`; list all connections with `GET /v1/connections`; filter to confirm the ID exists |
| Connection ID not found | Connection does not exist or is inaccessible in this tenant; list all connections with `GET /v1/connections` and verify the ID exists |
| formatVersion mismatch error | Set `formatVersion` to `"202502"` in queryMetadata.json |
| Fast copy not engaged | Add `[StagingDefinition = [Kind = "FastCopy"]]` before `section` in mashup.pq |
| LRO polling returns 404 | Use `Location` header URL — don't construct operation URLs manually |
| Multiple connections with same display name | Use `GET /v1/connections | jq '.value[] | select(.displayName=="X")'` to list all; manually select the correct one by ID |
| 429 Too Many Requests | Respect `Retry-After` header; implement exponential backoff |
| base64 decode produces garbage | Ensure no trailing newlines; use `base64 -w0` (Linux) for encoding |
| 400 InvalidConnectionDetails on POST /v1/connections | Wrong `type`, `creationMethod`, or parameter names — re-run `GET /v1/connections/supportedConnectionTypes` and copy parameter names exactly |
| Inline `--body "<json>"` returns 400 / empty body / JSON escape errors on Windows | `cmd.exe` arg parser mangles quotes when launching `az.exe`. Write the body to `$env:TEMP\body.json` (UTF-8, no BOM) and pass `--body "@$env:TEMP\body.json"`. See [authoring-script-templates.md § PowerShell — Create Dataflow with Definition](references/authoring-script-templates.md#powershell--create-dataflow-with-definition). |
| 400 InvalidCredentialDetails on POST /v1/connections | `credentialType` not in that connection type's `supportedCredentialTypes`, or required fields missing (e.g. ServicePrincipal without `tenantId`) |
| 400 IncorrectCredentials at create time | Test connection failed — verify credentials by hand against the source, or set `skipTestConnection: true` if supported |
| 409 DuplicateConnectionName | A connection with that `displayName` already exists — list-and-reuse, or rename with an environment suffix |
| Refresh fails with `EntityUserFailure` / "Something went wrong" and no detail | (1) Confirm `updateDefinition` was called after create (Fabric's create endpoint drops parts of the definition); (2) check the connection's credential type — `OAuth2` + `singleSignOnType: None` often fails under tenant Conditional Access for unattended refresh; prefer `WorkspaceIdentity` / `ServicePrincipal`; (3) `executeQuery` against the dataflow to isolate M+source from the load pipeline; (4) `GET https://api.powerbi.com/v1.0/myorg/groups/{ws}/dataflows/{df}/transactions` (PBI v1.0, resource `https://analysis.windows.net/powerbi/api`) sometimes returns richer per-entity errors than the Fabric jobs endpoint. |
| connections[] missing after updateDefinition | Read-modify-write rebuilt `queryMetadata.json` from a snapshot without bindings — re-bind and updateDefinition again before refresh |
| Refresh reports "connection not found" after create+bind | Wrong ID format embedded in `queryMetadata.json` — REST `id` is plain GUID; `queryMetadata` `connectionId` is the stringified composite `{"ClusterId":"…","DatasourceId":"…"}` |
| 404 fetching `ClusterId` from `api.fabric.microsoft.com/v2/power-gateway/datasources/{id}` | That endpoint is Fabric-audience-incompatible for ShareableCloud connections. Use the Power BI control-plane endpoint `GET https://api.powerbi.com/v2.0/myorg/me/gatewayClusterDatasources/{connId}` with `--resource "https://analysis.windows.net/powerbi/api"`; the field is `clusterId` (camelCase). |

---

## Examples

> **Platform note** — examples below are bash. On Windows / PowerShell the bash patterns (`MASHUP='...'` heredoc, `echo -n | base64 -w0`, `tr -d '\r' | grep -i location | awk`) cause real escaping pain and refresh-pattern flakes. **PowerShell variants** are linked from the two highest-friction examples (Create and Refresh) below. For full PowerShell templates (Create, Refresh, Validate Connections, Bind Connection, Create Cloud Connection): [authoring-script-templates.md § PowerShell](references/authoring-script-templates.md). On PowerShell, prefer `--body "@$env:TEMP\body.json"` and write the body via `[IO.File]::WriteAllText($path, $body, [System.Text.UTF8Encoding]::new($false))` over `Out-File` (which writes a UTF-8 BOM on Windows PowerShell 5.1 and breaks `az.exe` body parsing) and over inline `--body "{...}"` (which `cmd.exe` mangles).

### Example 1: Create a Dataflow Gen2 with Inline Definition

```bash
# 1. Prepare mashup.pq
MASHUP='section Section1;
shared Output = let
    Source = #table(type table [Name = text, Value = number],
        {{"Alpha", 100}, {"Beta", 200}, {"Gamma", 300}})
in Source;'

# 2. Prepare queryMetadata.json (top-level `name` must match displayName)
QUERY_META='{
  "formatVersion": "202502",
  "name": "MyDataflow",
  "queriesMetadata": {
    "Output": { "queryId": "00000000-0000-0000-0000-000000000001",
                "queryName": "Output" }
  }
}'

# 3. Prepare .platform
PLATFORM='{"$schema":"https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json","metadata":{"type":"Dataflow","displayName":"MyDataflow"},"config":{"version":"2.0","logicalId":"00000000-0000-0000-0000-000000000001"}}'

# 4. Base64-encode all parts
MASHUP_B64=$(echo -n "$MASHUP" | base64 -w0)
META_B64=$(echo -n "$QUERY_META" | base64 -w0)
PLAT_B64=$(echo -n "$PLATFORM" | base64 -w0)

# 5. Create the dataflow — write the JSON body to a temp file and use --body "@file"
# (inline --body "{...}" with embedded base64 payloads is brittle on Windows and
#  large bodies overflow some shells' argv limits; the @file pattern is portable.)
BODY_FILE=$(mktemp --suffix=.json 2>/dev/null || mktemp)
cat > "$BODY_FILE" <<EOF
{
  "displayName": "MyDataflow",
  "definition": {
    "parts": [
      {"path": "mashup.pq",          "payload": "${MASHUP_B64}", "payloadType": "InlineBase64"},
      {"path": "queryMetadata.json", "payload": "${META_B64}",   "payloadType": "InlineBase64"},
      {"path": ".platform",          "payload": "${PLAT_B64}",   "payloadType": "InlineBase64"}
    ]
  }
}
EOF
trap 'rm -f "$BODY_FILE"' EXIT

az rest --method post \
  --url "https://api.fabric.microsoft.com/v1/workspaces/${WS_ID}/dataflows" \
  --resource "https://api.fabric.microsoft.com" \
  --headers "Content-Type=application/json" \
  --body "@${BODY_FILE}"
```

**PowerShell variant**: see [references/authoring-script-templates.md § PowerShell — Create Dataflow with Definition](references/authoring-script-templates.md#powershell--create-dataflow-with-definition) for the canonical template (Windows-friendly: `[IO.File]::WriteAllText` no-BOM body file, GUID-suffixed temp path, `try/finally` cleanup, LRO branch for the 202 async case).

### Example 2: Trigger a Refresh Job

```bash
# Trigger refresh (returns 202 + Location header for polling)
# jobType MUST be "Refresh" for dataflows — "Pipeline" returns 400 InvalidJobType.
# Acquire $TOKEN per common/COMMON-CLI.md § Token-in-Variable Pattern (resource = https://api.fabric.microsoft.com).
LOCATION=$(curl -sS -X POST \
  -H "Authorization: Bearer $TOKEN" -H "Content-Length: 0" \
  "https://api.fabric.microsoft.com/v1/workspaces/${WS_ID}/dataflows/${DF_ID}/jobs/instances?jobType=Refresh" \
  -o /dev/null -D - | tr -d '\r' | grep -i "^location:" | awk '{print $2}')

# Poll until terminal (Fabric refresh job status enum: NotStarted / InProgress / Completed / Failed / Cancelled).
while true; do
  STATUS=$(az rest --method get --url "$LOCATION" \
    --resource "https://api.fabric.microsoft.com" --query "status" -o tsv)
  echo "Status: $STATUS"
  [[ "$STATUS" == "Completed" || "$STATUS" == "Failed" || "$STATUS" == "Cancelled" ]] && break
  sleep 10
done
```

**PowerShell variant** (`Invoke-WebRequest` exposes response headers natively; avoids the `tr | grep | awk` pipe):

```powershell
# Notes:
# - $resp.Headers["Location"] returns the header value as string (or string[] on some PS
#   versions) — never use $Resp.Headers.Location[0], which returns the first character
#   when Location is a plain string on Windows PS 5.1.
# - Don't use -SkipHttpErrorCheck (PS 7+ only). Wrap Invoke-WebRequest in try/catch on 5.1.
# - Fabric refresh job status enum (verified live 2026-05-13): NotStarted / InProgress /
#   Completed / Failed / Cancelled. Note: this is the JOB enum and is distinct from the
#   LRO operation enum (Running / Succeeded / Failed / Cancelled) returned by long-running
#   endpoints like getDefinition / updateDefinition. Refresh "success" = "Completed", not
#   "Succeeded".
# Acquire $Token per common/COMMON-CLI.md § Token-in-Variable Pattern (resource = https://api.fabric.microsoft.com).
try {
  $Resp = Invoke-WebRequest -Method POST -UseBasicParsing `
    -Uri "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/dataflows/$DF_ID/jobs/instances?jobType=Refresh" `
    -Headers @{ Authorization = "Bearer $Token"; "Content-Length" = "0" }
} catch {
  Write-Error "Refresh trigger failed: $($_.Exception.Message)"; exit 1
}
$Location = $Resp.Headers["Location"]
if ($Location -is [array]) { $Location = $Location[0] }   # 202 Accepted -> Location for polling

while ($true) {
  $Status = az rest --method get --url $Location `
    --resource "https://api.fabric.microsoft.com" --query "status" -o tsv
  Write-Host "Status: $Status"
  if ($Status -in 'Completed','Failed','Cancelled') { break }
  Start-Sleep -Seconds 10
}
```

### Example 3: Update a Dataflow Definition

```bash
# Get current definition. getDefinition is an LRO — handle 200 sync and 202 + Location.
# See references/authoring-script-templates.md § Fabric LRO Polling Pattern for the contract.
RESOURCE="https://api.fabric.microsoft.com"
# Acquire $TOKEN per common/COMMON-CLI.md § Token-in-Variable Pattern (resource = $RESOURCE).
HDR=$(mktemp); BODY=$(mktemp)
CODE=$(curl -sS -X POST -H "Authorization: Bearer $TOKEN" -H "Content-Length: 0" \
  "https://api.fabric.microsoft.com/v1/workspaces/${WS_ID}/dataflows/${DF_ID}/getDefinition" \
  -D "$HDR" -o "$BODY" -w "%{http_code}")
if [ "$CODE" = "202" ]; then
  LOC=$(tr -d '\r' < "$HDR" | grep -i "^location:" | awk '{print $2}')
  RETRY=$(tr -d '\r' < "$HDR" | grep -i "^retry-after:" | awk '{print $2}'); RETRY=${RETRY:-5}
  while :; do
    sleep "$RETRY"
    OP=$(az rest --method get --resource "$RESOURCE" --url "$LOC")
    case "$(echo "$OP" | jq -r '.status // empty')" in
      Succeeded) DEF=$(az rest --method get --resource "$RESOURCE" --url "${LOC%/}/result"); break ;;
      Failed|Cancelled) echo "ERROR: getDefinition $(echo "$OP" | jq -r '.status')" >&2; exit 1 ;;
    esac
  done
else
  DEF=$(cat "$BODY")
fi
rm -f "$HDR" "$BODY"

# Decode, modify, re-encode, then updateDefinition with all 3 parts
az rest --method post \
  --url "https://api.fabric.microsoft.com/v1/workspaces/${WS_ID}/dataflows/${DF_ID}/updateDefinition" \
  --resource "https://api.fabric.microsoft.com" \
  --headers "Content-Type=application/json" \
  --body "{\"definition\": {\"parts\": [ ... ]}}"
```

### Example 4: Bind Connections to a Dataflow

See [authoring-cli-quickref.md § Connection Binding Quick Patterns](references/authoring-cli-quickref.md#connection-binding-quick-patterns) and [authoring-script-templates.md § Connection Binding Templates](references/authoring-script-templates.md#connection-binding-templates) for the full end-to-end workflow.

Quick steps:

```bash
# Step 1: Get current definition (LRO-aware — handle 200 sync and 202 + Location).
# See references/authoring-script-templates.md § Fabric LRO Polling Pattern for the contract.
RESOURCE="https://api.fabric.microsoft.com"
# Acquire $TOKEN per common/COMMON-CLI.md § Token-in-Variable Pattern (resource = $RESOURCE).
HDR=$(mktemp); BODY=$(mktemp)
CODE=$(curl -sS -X POST -H "Authorization: Bearer $TOKEN" -H "Content-Length: 0" \
  "$RESOURCE/v1/workspaces/$WS_ID/dataflows/$DF_ID/getDefinition" \
  -D "$HDR" -o "$BODY" -w "%{http_code}")
if [ "$CODE" = "202" ]; then
  LOCATION=$(tr -d '\r' < "$HDR" | grep -i "^location:" | awk '{print $2}')
  RETRY=$(tr -d '\r' < "$HDR" | grep -i "^retry-after:" | awk '{print $2}'); RETRY=${RETRY:-5}
  while :; do
    sleep "$RETRY"
    OP=$(az rest --method get --resource "$RESOURCE" --url "$LOCATION")
    case "$(echo "$OP" | jq -r '.status // empty')" in
      Succeeded) DEF=$(az rest --method get --resource "$RESOURCE" --url "${LOCATION%/}/result"); break ;;
      Failed|Cancelled) echo "ERROR: getDefinition $(echo "$OP" | jq -r '.status')" >&2; exit 1 ;;
    esac
  done
else
  DEF=$(cat "$BODY")
fi
rm -f "$HDR" "$BODY"

# Step 2: Extract queryMetadata.json
QUERY_META=$(echo "$DEF" | jq -r '.definition.parts[] | select(.path=="queryMetadata.json") | .payload' | base64 --decode)

# Step 3: Get ClusterId for connection (Power BI audience; field is `clusterId`)
CONN_ID="<connectionId>"
CLUSTER_ID=$(az rest --method get \
  --resource "https://analysis.windows.net/powerbi/api" \
  --url "https://api.powerbi.com/v2.0/myorg/me/gatewayClusterDatasources/$CONN_ID" \
  --query "clusterId" --output tsv)

# Step 4: Add connection to queryMetadata.json
UPDATED_META=$(echo "$QUERY_META" | jq \
  --arg cid "$CONN_ID" \
  --arg clid "$CLUSTER_ID" \
  '.connections += [{
    "connectionId": "{\"ClusterId\": \"" + $clid + "\", \"DatasourceId\": \"" + $cid + "\"}",
    "kind": "Sql",
    "path": "[dbo]"
  }]')

# Step 5: Update definition with all 3 parts (complete workflow in COMMON-CLI.md)
```

