# Notebook API Operations — Skill Resource

Step-by-step CLI patterns for reading and updating Fabric notebook content via REST API.
Use this guide when the task requires modifying an **existing** notebook in a Fabric workspace
(e.g., adding new columns, updating SQL logic, changing cell code).

> **Local file authoring?** See [local-development.md](local-development.md) instead.
> This guide covers **service-mode** operations that require a workspace ID and a Fabric token.

---

## Quick Decision: Which Endpoint to Use?

| Goal | Endpoint | Notes |
|---|---|---|
| Read notebook content | `POST .../getDefinition` | Returns 202 LRO — must poll |
| Write/update notebook content | `POST .../updateDefinition` | Returns 202 LRO — must poll |
| Update display name / description only | `PATCH .../items/{id}` | Synchronous, no LRO |

---

## Step 1 — Retrieve Notebook Content (`getDefinition`)

### Endpoint

```
POST https://api.fabric.microsoft.com/v1/workspaces/{workspaceId}/notebooks/{notebookId}/getDefinition?format=ipynb
```

> **Always include `?format=ipynb`** to get the standard Jupyter notebook JSON format.
> Without the format parameter the response may be in the `.py` source format instead.

### CLI Command

```bash
# Step 1a — POST getDefinition (returns 202 with Location header)
RESPONSE=$(az rest \
  --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/${WORKSPACE_ID}/notebooks/${NOTEBOOK_ID}/getDefinition?format=ipynb" \
  --body '{}' \
  --headers "Content-Type=application/json" \
  --verbose 2>&1)

# Extract the Location header from verbose output
LOCATION=$(echo "$RESPONSE" | grep -i "^< location:" | awk '{print $3}' | tr -d '\r')
```

> **`--body '{}'` is required.** The Fabric API returns HTTP 411 (Length Required) if no request
> body is sent for POST endpoints. Pass an empty JSON object `{}` to satisfy the Content-Length header.

### Step 1b — Poll the LRO Until Complete

```bash
# Poll every 5 seconds until status is Succeeded or Failed
while true; do
  STATUS_RESPONSE=$(az rest \
    --method get \
    --resource "https://api.fabric.microsoft.com" \
    --url "${LOCATION}")

  STATUS=$(echo "$STATUS_RESPONSE" | python3 -c "import json,sys; d=json.load(sys.stdin); print(d.get('status',''))")

  if [ "$STATUS" = "Succeeded" ]; then
    break
  elif [ "$STATUS" = "Failed" ]; then
    echo "getDefinition failed"
    echo "$STATUS_RESPONSE"
    exit 1
  fi

  echo "Waiting... status=$STATUS"
  sleep 5
done
```

### Step 1c — Retrieve the Actual Content

```bash
# For getDefinition, append /result to the Location URL to get the notebook content
DEFINITION=$(az rest \
  --method get \
  --resource "https://api.fabric.microsoft.com" \
  --url "${LOCATION}/result")
```

> **The `/result` suffix is specific to `getDefinition`'s LRO pattern.**
> For other LRO operations (notebook creation, updateDefinition), polling the Location URL
> directly returns the final status without a separate `/result` call.

---

## Step 2 — Decode the Notebook Content

The `payload` field in the LRO result is Base64-encoded. Decode it to get the raw `.ipynb` JSON.

### Extract and Decode

```bash
# Extract base64 payload from the definition response
PAYLOAD_B64=$(echo "$DEFINITION" | python3 -c "
import json, sys
d = json.load(sys.stdin)
parts = d['definition']['parts']
nb_part = next(p for p in parts if p['path'].endswith('.ipynb'))
print(nb_part['payload'])
")

# Decode to a temp file
echo "$PAYLOAD_B64" | base64 --decode > /tmp/notebook.ipynb

# Or decode in Python
python3 -c "
import base64, json

payload_b64 = '''${PAYLOAD_B64}'''
notebook_json = base64.b64decode(payload_b64).decode('utf-8')
nb = json.loads(notebook_json)

# Pretty-print to inspect
print(json.dumps(nb, indent=2)[:2000])  # Preview first 2000 chars
"
```

### Understanding the `.ipynb` Structure

```json
{
  "nbformat": 4,
  "nbformat_minor": 5,
  "metadata": {
    "kernel_info": { "name": "synapse_pyspark" },
    "dependencies": {
      "lakehouse": {
        "default_lakehouse": "<lakehouse-id>",
        "default_lakehouse_workspace_id": "<workspace-id>",
        "default_lakehouse_name": "MyLakehouse"
      }
    }
  },
  "cells": [
    {
      "cell_type": "code",
      "id": "abc123",
      "metadata": { "jupyter": { "source_hidden": false } },
      "source": [
        "SELECT col1,\n",
        "       col2\n",
        "FROM my_table\n"
      ],
      "outputs": [],
      "execution_count": null
    }
  ]
}
```

**Key rule**: Each line in `source` must end with `\n` **except** the last line of a cell.
Omitting `\n` causes lines to merge when the notebook is rendered in Fabric.

---

## Step 3 — Modify the Notebook Content

### Find and Edit a Cell

```python
import json, base64

# Load decoded notebook
with open('/tmp/notebook.ipynb', 'r') as f:
    nb = json.load(f)

# Find the cell containing target text
for i, cell in enumerate(nb['cells']):
    source_text = ''.join(cell['source'])
    if 'Rolling24MonthFlag' in source_text:
        print(f"Found in cell {i}:")
        print(source_text[:500])
        break
```

### Insert a New Line After a Matching Line

```python
# Example: add Rolling48MonthFlag after Rolling24MonthFlag
new_line = "       CASE WHEN DCR.RelativeMonthNumber BETWEEN -48 AND 0 THEN 'True' ELSE 'False' END AS Rolling48MonthFlag,\n"

new_source = []
for line in cell['source']:
    new_source.append(line)
    if 'Rolling24MonthFlag' in line:
        new_source.append(new_line)

cell['source'] = new_source
```

### Replace a Specific Line

```python
# Replace a line containing a known pattern
cell['source'] = [
    new_line if 'OldPattern' in line else line
    for line in cell['source']
]
```

---

## Step 4 — Re-encode and Upload (`updateDefinition`)

### Encode the Modified Notebook

```python
import json, base64

# Serialize to JSON string — no trailing newline issues
notebook_str = json.dumps(nb, ensure_ascii=False)

# Base64 encode
payload_b64 = base64.b64encode(notebook_str.encode('utf-8')).decode('utf-8')

print(f"Encoded {len(notebook_str)} bytes → {len(payload_b64)} base64 chars")
```

### Build the Request Payload

```python
# Write the updateDefinition payload to a temp file
update_payload = {
    "definition": {
        "format": "ipynb",
        "parts": [
            {
                "path": "notebook-content.ipynb",
                "payload": payload_b64,
                "payloadType": "InlineBase64"
            }
        ]
    }
}

with open('/tmp/update_payload.json', 'w') as f:
    json.dump(update_payload, f)
```

### Call `updateDefinition`

```bash
# POST updateDefinition — returns 202 LRO
az rest \
  --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/${WORKSPACE_ID}/notebooks/${NOTEBOOK_ID}/updateDefinition" \
  --body @/tmp/update_payload.json \
  --headers "Content-Type=application/json"
```

> **Do NOT include `updateMetadata: true`** in the request unless you are also supplying a
> `.platform` file part. Sending `updateMetadata: true` without a `.platform` part causes
> HTTP 400. Omit the flag (or set it to `false`) for content-only updates.

### Poll the updateDefinition LRO

```bash
# Same polling loop as Step 1b — wait for Succeeded/Failed
# updateDefinition does NOT have a /result endpoint; the 200 poll response
# confirms success when status == "Succeeded"
while true; do
  STATUS=$(az rest \
    --method get \
    --resource "https://api.fabric.microsoft.com" \
    --url "${UPDATE_LOCATION}" \
    | python3 -c "import json,sys; print(json.load(sys.stdin).get('status',''))")

  [ "$STATUS" = "Succeeded" ] && break
  [ "$STATUS" = "Failed" ] && echo "Update failed" && exit 1
  sleep 5
done
```

---

## Step 5 — Verify the Update

Always call `getDefinition` again after updating to confirm the change was applied.

```bash
# Re-fetch and decode to verify
VERIFY=$(az rest \
  --method post \
  --resource "https://api.fabric.microsoft.com" \
  --url "https://api.fabric.microsoft.com/v1/workspaces/${WORKSPACE_ID}/notebooks/${NOTEBOOK_ID}/getDefinition?format=ipynb" \
  --body '{}' \
  --headers "Content-Type=application/json")

# Poll and retrieve content as in Step 1b/1c, then search for your change
echo "$VERIFIED_PAYLOAD_DECODED" | grep "Rolling48MonthFlag" && echo "✅ Verified" || echo "❌ Not found"
```

---

## Complete End-to-End Script

```bash
#!/bin/bash
# Full workflow: get → decode → modify → encode → update → verify

WORKSPACE_ID="<your-workspace-id>"
NOTEBOOK_ID="<your-notebook-id>"
FABRIC_BASE="https://api.fabric.microsoft.com"

# --- Step 1: getDefinition ---
echo "Fetching notebook definition..."
GET_RESP=$(az rest --method post \
  --resource "$FABRIC_BASE" \
  --url "$FABRIC_BASE/v1/workspaces/$WORKSPACE_ID/notebooks/$NOTEBOOK_ID/getDefinition?format=ipynb" \
  --body '{}' --headers "Content-Type=application/json" 2>&1)

LOCATION=$(echo "$GET_RESP" | grep -i "operation-location:" | awk '{print $2}' | tr -d '\r')

# Poll LRO
while true; do
  STATUS=$(az rest --method get --resource "$FABRIC_BASE" --url "$LOCATION" \
    | python3 -c "import json,sys; print(json.load(sys.stdin).get('status',''))")
  [ "$STATUS" = "Succeeded" ] && break
  sleep 5
done

# Get result
DEFINITION=$(az rest --method get --resource "$FABRIC_BASE" --url "$LOCATION/result")

# --- Step 2: Decode ---
python3 << 'EOF'
import json, base64, sys

definition = json.loads(sys.argv[1]) if len(sys.argv) > 1 else json.loads(input())
parts = definition['definition']['parts']
nb_part = next(p for p in parts if p['path'].endswith('.ipynb'))

nb = json.loads(base64.b64decode(nb_part['payload']))
with open('/tmp/notebook.ipynb', 'w') as f:
    json.dump(nb, f, indent=2)
print(f"Decoded {len(nb['cells'])} cells")
EOF

# --- Step 3: Modify & Step 4: Re-encode ---
python3 << 'PYEOF'
import json, base64

with open('/tmp/notebook.ipynb') as f:
    nb = json.load(f)

# Locate and modify the target cell
for cell in nb['cells']:
    src = ''.join(cell['source'])
    if 'Rolling24MonthFlag' in src:
        new_line = "       CASE WHEN DCR.RelativeMonthNumber BETWEEN -48 AND 0 THEN 'True' ELSE 'False' END AS Rolling48MonthFlag,\n"
        new_source = []
        for line in cell['source']:
            new_source.append(line)
            if 'Rolling24MonthFlag' in line:
                new_source.append(new_line)
        cell['source'] = new_source
        print("Modified cell")
        break

# Re-encode
payload_b64 = base64.b64encode(json.dumps(nb, ensure_ascii=False).encode()).decode()
update_payload = {
    "definition": {
        "format": "ipynb",
        "parts": [{"path": "notebook-content.ipynb", "payload": payload_b64, "payloadType": "InlineBase64"}]
    }
}
with open('/tmp/update_payload.json', 'w') as f:
    json.dump(update_payload, f)
print("Payload written to /tmp/update_payload.json")
PYEOF

# --- Upload ---
echo "Uploading modified notebook..."
UPD_RESP=$(az rest --method post \
  --resource "$FABRIC_BASE" \
  --url "$FABRIC_BASE/v1/workspaces/$WORKSPACE_ID/notebooks/$NOTEBOOK_ID/updateDefinition" \
  --body @/tmp/update_payload.json \
  --headers "Content-Type=application/json" 2>&1)

UPD_LOCATION=$(echo "$UPD_RESP" | grep -i "operation-location:" | awk '{print $2}' | tr -d '\r')

while true; do
  STATUS=$(az rest --method get --resource "$FABRIC_BASE" --url "$UPD_LOCATION" \
    | python3 -c "import json,sys; print(json.load(sys.stdin).get('status',''))")
  [ "$STATUS" = "Succeeded" ] && echo "✅ Update succeeded" && break
  [ "$STATUS" = "Failed" ]    && echo "❌ Update failed"    && exit 1
  sleep 5
done

# --- Step 5: Verify ---
echo "Verifying..."
# Re-run Steps 1-2 and grep for the new column name
```

---

## Error Reference

| HTTP | Error | Root Cause | Fix |
|---|---|---|---|
| 411 | Length Required | POST with no request body | Add `--body '{}'` to all `getDefinition` and `updateDefinition` calls |
| 400 | Bad Request: updateMetadata | `updateMetadata: true` sent without a `.platform` file part | Remove `updateMetadata` flag or set to `false` for content-only updates |
| 400 | Bad Request: invalid base64 | Malformed base64 or wrong encoding | Verify with `base64 --decode` before uploading; use standard Base64 (not URL-safe) |
| 400 | Invalid notebook format | `.ipynb` JSON is malformed | Validate JSON structure; ensure `nbformat`, `cells`, and `metadata` keys are present |
| 401 | Unauthorized | Expired or wrong token audience | Re-run `az login`; ensure `--resource https://api.fabric.microsoft.com` is set |
| 403 | Forbidden | Insufficient workspace permissions | Verify caller has Contributor or Admin role on the workspace |

---

## Gotchas

| # | Issue | Details |
|---|---|---|
| 1 | `getDefinition` LRO result needs `/result` suffix | Unlike most LROs (which return final data in the poll response), `getDefinition` requires an additional `GET {Location}/result` call after the poll shows `Succeeded` |
| 2 | `updateDefinition` LRO does NOT need `/result` | Polling `{Location}` is sufficient; no `/result` step |
| 3 | Empty body causes 411 | All `getDefinition` and `updateDefinition` POSTs require at minimum `--body '{}'` |
| 4 | `updateMetadata: true` requires `.platform` part | If you include this flag, you must also supply a `.platform` file in the `parts` array; for content-only updates, omit the flag entirely |
| 5 | Source lines must end with `\n` | Every line in `cell['source']` except the last must end with `\n`; missing newlines cause lines to visually merge in Fabric's notebook editor |
| 6 | `format=ipynb` query parameter matters | Without it, `getDefinition` may return `.py` source format; always append `?format=ipynb` |
| 7 | Operation-Location vs Location header | Fabric uses `Operation-Location` (not `Location`) for async responses; check both header names if polling fails |
