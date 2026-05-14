# Mashup Preview & Author-Time Query Evaluation (CLI)

> **Scope.** This reference covers the **preview-driven authoring loop** for Dataflows Gen2: how to evaluate a candidate Power Query M document against the dataflow's bound connections via `POST /v1/workspaces/{ws}/dataflows/{df}/executeQuery` **before** persisting via `updateDefinition`. The actual `az rest` recipe and Apache Arrow parsing live in [dataflows-consumption-cli § Query Evaluation](../../dataflows-consumption-cli/SKILL.md#query-evaluation) — **this file does not duplicate them**. It supplies the authoring framing, prerequisites, iteration pattern, and gotchas that doc does not.

---

## Why preview before save

`updateDefinition` is a full-replacement write. M syntax errors, type mismatches, missing source columns, and connection-credential failures **do not surface at save time** — they only surface at the next `Execute` refresh job, often hours later, in a generic refresh-failure error. Previewing the candidate `customMashupDocument` against the dataflow's connection context before `updateDefinition` shifts those failures left to the authoring step, where the agent can read the error and adjust the M.

---

## Preview-driven authoring loop

```
┌──────────────────────────────────────────────────────────────────────────┐
│ 1. Locate or create dataflow shell                                       │
│    POST /v1/workspaces/{ws}/dataflows                                    │
│    body: {"displayName":"…", "definition":{"parts":[…]}}                 │
│    (or reuse existing dataflow)                                          │
│                                                                          │
│ 2. Ensure required connections exist + are bound                         │
│    See connection-creation-cli.md (create) and the SKILL.md              │
│    Connection Binding Workflows (bind via queryMetadata.json connections)│
│                                                                          │
│ 3. Author candidate M as a full section document                         │
│                                                                          │
│ 4. Preview: POST /workspaces/{ws}/dataflows/{df}/executeQuery            │
│    Body: { "QueryName": "<name>", "customMashupDocument": "<section>" }  │
│    Recipe + Arrow parsing → consumption-cli + COMMON-CLI                 │
│                                                                          │
│ 5. Read preview result                                                   │
│    No embedded {"Error":"…"} in Arrow stream → proceed to step 6         │
│    Embedded error found → inspect, adjust M, return to step 4            │
│                                                                          │
│ 6. Persist via updateDefinition                                          │
│    POST /workspaces/{ws}/dataflows/{df}/updateDefinition?updateMetadata=true │
│                                                                          │
│ 7. Verify queryMetadata.json connections[] survived (full-replacement    │
│    semantics — re-bind if dropped). Then trigger refresh.                │
└──────────────────────────────────────────────────────────────────────────┘
```

The preview step is a **read-side evaluation**, not a save. It does not mutate `mashup.pq` or `queryMetadata.json`. You can call it as many times as needed.

---

## Bootstrap branch — new dataflow / new credentialed source

Connections are bound via `queryMetadata.json connections[]`, which is persisted through `updateDefinition`. That creates a chicken-and-egg for first-time credentialed authoring:

> Preview needs connections bound, but binding requires an `updateDefinition` save.

Resolve by saving a **minimal binding placeholder** before previewing the real M:

1. Create the empty dataflow shell (`POST /v1/workspaces/{ws}/dataflows` with body `{"displayName":"…"}` — the `definition` is optional on the workload-specific create path).
2. Create or reuse the Fabric connection (see `connection-creation-cli.md`).
3. Build a minimal `mashup.pq` + `queryMetadata.json` whose only purpose is to declare the connection binding. The `mashup.pq` can hold a trivial placeholder query (e.g. `shared Placeholder = 1;`); the binding lives in `queryMetadata.json connections[]`.
4. `updateDefinition` with the minimal payload — this is a **bootstrap save**, not a final save.
5. Re-fetch the definition. Confirm `queryMetadata.json connections[]` survived.
6. Now run `executeQuery` with the **real** candidate `customMashupDocument`. The dataflow's bound connection context is in place; credentialed sources resolve.
7. Iterate the preview until correct, then `updateDefinition` again with the final mashup.

For **anonymous / public sources** (e.g. `Web.Contents("https://example.com/data.csv")`), step 3 is unnecessary — preview an empty dataflow directly.

---

## customMashupDocument format

The Fabric REST `executeQuery` endpoint expects `customMashupDocument` to be a **complete section document** — raw M expressions are not auto-wrapped server-side. When calling the API directly via `az rest` / `curl`:

- **Send a full `section Section1;` document.** Do not send a bare expression like `Sql.Database("srv", "db")`.
- The document must be syntactically complete: `section` declaration first, every `shared` member terminated with `;`.
- The `QueryName` field in the request body must name a `shared` member that exists in the document. Mismatch → `Query not found`.
- For non-identifier names (spaces, dashes, leading digits): use quoted identifiers — `shared #"Sales Query" = ...;` and `"QueryName": "Sales Query"`.
- If the candidate query references parameters, helper functions, or other queries, **include all dependencies in the same `customMashupDocument`** — the document is evaluated standalone; the dataflow's existing `mashup.pq` is not merged in.

**Example — minimal valid `customMashupDocument`**:

```m
section Section1;

shared MyQuery = let
    Source = Sql.Database("server.database.windows.net", "mydb"),
    Customers = Source{[Schema="dbo", Item="Customers"]}[Data]
in
    Customers;
```

**Example — with dependencies**:

```m
section Section1;

shared ServerName = "server.database.windows.net" meta [IsParameterQuery = true, ...];
shared GetTable = (schema as text, table as text) =>
    Sql.Database(ServerName, "mydb"){[Schema=schema, Item=table]}[Data];
shared Customers = GetTable("dbo", "Customers");
```

`QueryName` would be `"Customers"`. Without `ServerName` and `GetTable` in the same document, the preview fails with `Query not found` for the dependencies.

---

## When to preview

| Category | Examples | Action |
|---|---|---|
| **Preview required** | Changed M logic, changed source path, new connector, new/renamed parameter, changed query dependencies, switching credential type | Always run `executeQuery` against candidate `customMashupDocument` before `updateDefinition`. |
| **Preview optional** | `displayName` change, schedule change, `loadEnabled` toggle, deterministic static M generated from a known-good template | Preview is cheap insurance; skip only when M itself is unchanged. Document the skip reason in the agent's output. |
| **Do not preview unmodified** | Credentialed M before required connections are bound; unbounded production-volume sources; side-effecting `Web.Contents` POSTs | Bootstrap connection binding first (see above), or inject a temporary filter, or preview a smaller surrogate M. |

### Hard avoid: unbounded production-volume preview

`executeQuery` returns the **full evaluated dataset**, not a sample. A preview of `Sql.Database(...)` against a billion-row fact table or `Lakehouse.Contents()` reading a multi-terabyte Delta table will:

- Consume Fabric capacity / source quotas
- Time out (surfaces as an embedded `{"Error":"Timeout..."}` marker inside the Arrow stream's `PQ Arrow Metadata` section — see § Detecting failures inside the Arrow body)
- Make the agent appear hung
- Potentially expose more data than intended in agent context

For preview, **inject a temporary bound** in `customMashupDocument`:

```m
section Section1;
shared CustomersPreview = let
    Source = Sql.Database("srv", "db"),
    Customers = Source{[Schema="dbo", Item="Customers"]}[Data],
    Limited = Table.FirstN(Customers, 100)   // ← preview only
in
    Limited;
```

Or push the predicate to the source:

```m
shared OrdersPreview = let
    Source = Sql.Database("srv", "db"),
    Orders = Value.NativeQuery(Source, "SELECT TOP 100 * FROM dbo.Orders WHERE OrderDate >= '2025-01-01'")
in
    Orders;
```

**Remove the `Table.FirstN` / `TOP N` / test-mode parameter before saving the production mashup via `updateDefinition`.** The preview-only filter must not bleed into the persisted definition.

---

## Response shape on the wire

`az rest` and direct `curl` callers receive a **raw Apache Arrow IPC stream** with `Content-Type: application/vnd.apache.arrow.stream` — **not** a JSON envelope. There is no top-level `success` / `data` / `error` field on the wire; the response body is the Arrow bytes themselves (the first four bytes of a valid stream are the IPC continuation marker `ff ff ff ff`).

Capture the binary cleanly with `--output-file`:

```bash
az rest --method post \
  --url "https://api.fabric.microsoft.com/v1/workspaces/${WS_ID}/dataflows/${DF_ID}/executeQuery" \
  --resource "https://api.fabric.microsoft.com" \
  --body "@request.json" \
  --output-file preview.arrow
```

```powershell
az rest --method post `
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/dataflows/$DF_ID/executeQuery" `
  --resource "https://api.fabric.microsoft.com" `
  --body "@request.json" `
  --output-file preview.arrow
```

Without `--output-file`, `az rest` dumps the raw bytes to stdout and prints the warning `Not a json response, outputting to stdout. For binary data suggest use "--output-file" to write to a file`. Always pass `--output-file` for `executeQuery`.

Parse the file with `pyarrow`:

```python
import pyarrow as pa

with open("preview.arrow", "rb") as f:
    table = pa.ipc.open_stream(f).read_all()
print(table.schema)
print(table.to_pandas().head())
```

> **Wire format**: `executeQuery` returns the raw Apache Arrow IPC byte stream (`Content-Type: application/vnd.apache.arrow.stream`) — **not JSON**. Don't try to parse it with `jq` — there is no JSON envelope to extract.

---

## Detecting failures inside the Arrow body

`executeQuery` returns **HTTP 200 with `Content-Type: application/vnd.apache.arrow.stream` even when the underlying source query fails** (Kusto SEM0100, T-SQL syntax error, schema-resolution error, missing column, etc.). The error is embedded as a JSON literal inside the stream's `PQ Arrow Metadata` section — naive callers checking only the HTTP status will silently treat failures as success and call `updateDefinition` against a broken M.

The error envelope shape inside the body is exactly:

```text
PQ Arrow Metadata...{"Error":"<engine-formatted message>"}...
```

Verified live: a typo'd Kusto column name (`TIMESTAMP_TYPO` instead of `TIMESTAMP`) returned `200 OK` with a 544-byte body containing
`{"Error":"Request is invalid and cannot be processed: Semantic error: SEM0100: 'where' operator: Failed to resolve column or scalar expression named 'TIMESTAMP_TYPO'"}`.

**Bash detector:**

```bash
if grep -q '"Error":"' preview.arrow; then
  python3 - <<'PY' preview.arrow
import re, sys
raw = open(sys.argv[1], "rb").read().decode("utf-8", errors="replace")
m = re.search(r'\{"Error":"[^"]+"\}', raw)
print("PREVIEW FAILED:", m.group(0) if m else "(error marker present, JSON not parsed)")
PY
  exit 1
fi
```

**PowerShell detector:**

```powershell
$raw = [Text.Encoding]::UTF8.GetString([IO.File]::ReadAllBytes("preview.arrow"))
$err = [Regex]::Match($raw, '\{"Error":"[^"]+"\}').Value
if ($err) {
    Write-Error "Preview failed: $err"
    exit 1
}
```

**Robust check via `pyarrow`** — inspect schema-level metadata rather than scanning bytes:

```python
import pyarrow as pa, json

with open("preview.arrow", "rb") as f:
    reader = pa.ipc.open_stream(f)
    md = reader.schema.metadata or {}

for k, v in md.items():
    s = v.decode("utf-8", errors="replace")
    if '"Error"' in s:
        raise SystemExit(f"Preview failed: {json.loads(s)['Error']}")
```

Treat any non-empty `"Error"` JSON as a hard preview failure: do **not** call `updateDefinition` until you re-author the M and the next preview returns no embedded error. The Arrow stream may still contain a degenerate schema with zero rows on failure — do not be fooled by the presence of column metadata alone.

Recipes for `pyarrow` + `pandas` parsing of successful previews live in [dataflows-consumption-cli § Query Evaluation](../../dataflows-consumption-cli/SKILL.md#query-evaluation) Examples 5–7.

---

## What `executeQuery` validates — and what it does NOT

`executeQuery` is a **pre-save M evaluation guardrail**, not a refresh equivalent:

| Validates | Does NOT validate |
|---|---|
| M syntax | Refresh/load to staging or destination |
| Source connectivity (with bound connection) | `loadEnabled`, schedule, Fast Copy path |
| Credential resolution | Full materialization at production volume |
| Schema/column references in the candidate M | Side-effecting refresh hooks |
| Type coercion at evaluation time | Cross-query orchestration on refresh |

A successful preview of `Table.FirstN(..., 100)` does **not** prove the unfiltered query will finish at refresh time. Treat preview success as "M evaluates"; treat the next refresh as the real go/no-go.

---

## `executeQuery` is not `EvaluateQuery`

[common/DATAFLOWS-AUTHORING-CORE.md § Gotchas and Troubleshooting](../../../common/DATAFLOWS-AUTHORING-CORE.md#gotchas-and-troubleshooting) row 15 notes that `EvaluateQuery` fails on a never-refreshed dataflow because it requires a prior successful refresh.

That constraint is **specific to `EvaluateQuery`**. It does **not** apply to `executeQuery` with `customMashupDocument`:

- `EvaluateQuery` runs an already-saved query against the last successful refresh state.
- `executeQuery` with `customMashupDocument` evaluates a self-contained M section on demand against the dataflow's connection context. It does not need a prior refresh.

Use `executeQuery` for the authoring preview loop. `EvaluateQuery` is a different surface.

---

## Quick recipe

The full bash recipe lives in the consumption skill. Inline minimal snippet for the authoring preview call:

```bash
# Pre-reqs: WS_ID, DF_ID set; az login active; connections bound.
QUERY_NAME="Customers"
M_DOC=$(cat <<'EOF'
section Section1;
shared Customers = let
    Source = Sql.Database("srv", "db"),
    T = Source{[Schema="dbo", Item="Customers"]}[Data],
    Limited = Table.FirstN(T, 100)
in
    Limited;
EOF
)

# executeQuery returns raw Apache Arrow IPC bytes (NOT a JSON envelope) via az rest.
# Pass --output-file so az captures the binary; failures are embedded as
# {"Error":"..."} inside the stream and HTTP 200 alone does NOT mean success.
jq -n --arg q "$QUERY_NAME" --arg m "$M_DOC" \
  '{QueryName: $q, customMashupDocument: $m}' > preview-req.json

az rest --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/dataflows/$DF_ID/executeQuery" \
  --body @preview-req.json \
  --output-file preview.arrow

if grep -q '"Error":"' preview.arrow; then
  echo "Preview failed (embedded source error):" >&2
  python3 -c "import re,sys; raw=open(sys.argv[1],'rb').read().decode('utf-8','replace'); m=re.search(r'\\{\"Error\":\"[^\"]+\"\\}', raw); print(m.group(0) if m else '(marker present, JSON not parsed)')" preview.arrow >&2
  exit 1
fi

echo "Preview OK. capturedBytes=$(wc -c < preview.arrow)"
# Decode Arrow to inspect rows/schema → see consumption-cli Examples 5–7
```

For Apache Arrow → CSV/pandas, save-to-file workflow, and the custom-M variant, follow [dataflows-consumption-cli § Query Evaluation](../../dataflows-consumption-cli/SKILL.md#query-evaluation).

---

## Common pitfalls

| Symptom | Likely cause | Fix |
|---|---|---|
| `Query not found` | `QueryName` does not match a `shared` member in `customMashupDocument`; quoted-identifier mismatch | Match exactly. For `shared #"Sales Query" = ...;`, send `"QueryName": "Sales Query"`. |
| `Invalid M code` | Section document missing `section Section1;`, missing `;` terminators, or referenced helper not included | Validate locally; ensure the document is self-contained — include parameters and helper functions. |
| `Access denied` | Caller lacks Contributor on the dataflow; or connection is not shared with caller | Confirm role; check connection sharing/role assignment. |
| `Source not found` / credential prompt | Connection not bound to dataflow at preview time, or bound `connectionId` invalid | Bootstrap-bind first. Verify `queryMetadata.json connections[]` includes the source. Verify `connection.id` resolves via `GET /v1/connections`. |
| `Timeout` | Unbounded preview against large source | Add `Table.FirstN`, `TOP N` via `Value.NativeQuery`, or a date predicate. Preview is full-dataset by default. |
| Preview succeeds but refresh fails later | Preview validated read; refresh validates write/staging too | Preview is not a refresh substitute. Use [common/DATAFLOWS-AUTHORING-CORE.md § Gotchas and Troubleshooting](../../../common/DATAFLOWS-AUTHORING-CORE.md#gotchas-and-troubleshooting) for refresh-time issues. |
| Preview of static/in-memory M succeeds against unbound dataflow | `Table.FromRecords(...)` and similar do not need a connection | Expected; useful for testing the loop itself before sources are wired. |

---

## Related references

- [dataflows-consumption-cli § Query Evaluation](../../dataflows-consumption-cli/SKILL.md#query-evaluation) — full `az rest` recipe, Arrow → pandas, custom-M variant, on-the-wire response shape
- [connection-creation-cli.md](connection-creation-cli.md) — create + bind connections (the bootstrap step prerequisite)
- [DATAFLOWS-AUTHORING-CORE.md § Power Query M Code Structure](../../../common/DATAFLOWS-AUTHORING-CORE.md#power-query-m-code-structure) — section documents, multiple queries, parameters
- [DATAFLOWS-AUTHORING-CORE.md § REST API Surface](../../../common/DATAFLOWS-AUTHORING-CORE.md#rest-api-surface-authoring) — `updateDefinition`, `getDefinition`, refresh
