# Ephemeral Tenant Smoke (CI flow)

> **Status:** Experimental, parallel to the existing E2EAPIMSIT2 flow. Validated end-to-end on a laptop 2026-05-11. CI deployment (Bicep + KV + OIDC) is the next step once the production Key Vault location is decided.

## Why this exists

The current smoke flow in `run-smoke-tests.ps1` uses `apitestadmin@E2EAPIMSIT2.onmicrosoft.com` with a certificate downloaded from the `E2EAPIMSIT2-GA` Key Vault. Two problems:

1. **Access is gated** — every developer + CI principal needs the `pbitestusera-3iqq` entitlement to download the cert.
2. **Not shared with the rest of the Fabric platform** — other teams use the ephemeral Shared Test Tenant pattern at `aka.ms/fabrictenants`.

This document describes a parallel CI flow that uses the ephemeral pattern + a service principal we register ourselves, so the smoke can run unattended in GitHub Actions without per-developer entitlements.

## Architecture

```
GitHub Actions runner (or developer laptop)
        │
        │  1. az login --service-principal --tenant <ephemeral-tenant>
        │     --username <our-SP-appId> --certificate <PEM>
        ▼
ephemeral Shared Test Tenant (msitprimary03192026.onmicrosoft.com or current rotation)
        │
        │  2. Acquire Fabric token (aud: https://api.fabric.microsoft.com, idtyp: app)
        ▼
Fabric REST API
        │  3. setup_test_env.py creates a fresh workspace + lakehouse + eventhouse + dataflow
        │     and grants our SP Contributor on the workspace (via --sp-object-id)
        ▼
testFabricSkills.ps1
        │  4. Reinstalls the local fabric-skills plugin
        │  5. Runs each test in tests/tests.json against the workspace
        │  6. Grades pass/fail via substring match
        ▼
Results (testsResults.json + per-test *_output.txt)
```

## What this is NOT

- **Not a replacement for the existing E2EAPIMSIT2 flow.** Both flows continue to live side-by-side until the team decides to cut over.
- **Wired into GitHub Actions via `workflow_dispatch` only.** `.github/workflows/fabric-smoke-ephemeral.yml` lands in this PR; manual dispatch is the trigger today. Nightly cron + Phase B (KV + OIDC) are follow-up PRs (ADO 2088637).
- **Not a substitute for the manual `Validation Results` PR section.** The existing PR gate stays.

## What was validated (2026-05-11 PoC)

| Step | Result |
|---|---|
| Cert from `aka.ms/fabrictenants` (AdminUser01 PFX) | ✅ Valid for the current rotation (expiry varies per rotation cycle — see runbook for current date) |
| `az login --tenant msitprimary03192026.onmicrosoft.com` as AdminUser01 (browser CBA) | ✅ |
| `az ad app create` + `az ad sp create` for a new SP named `fabric-skills-smoke-test` | ✅ (AdminUser01 has Application Administrator role) |
| Self-signed cert uploaded to the new SP | ✅ |
| SP added as Contributor on the test workspace | ✅ |
| `az login --service-principal --certificate` as the new SP | ✅ |
| Fabric REST API as SP returns only workspaces SP has explicit access to | ✅ |
| `testFabricSkills.ps1 -testName dataflows-consumption-list-and-inspect` as SP | ✅ Y, 1/1, 280s |

The end-to-end flow works without any human in the loop after the SP cert is installed.

## How to run locally

### One-time setup (per developer)

1. Join `PBI-Test-UserAcc-Access` AAD security group (auto-approved for Azure Data Org).
2. Wait 24-48 hours for propagation.
3. Open `aka.ms/fabrictenants`, download `AdminCert01.pfx` for the current `MsitPrimary` tenant.
4. Install in `Cert:\CurrentUser\My` (`Import-PfxCertificate -FilePath <pfx> -CertStoreLocation Cert:\CurrentUser\My`).
5. `az login --tenant <current-tenant>.onmicrosoft.com` (browser will offer the installed cert).
6. *Optional, one-time*: provision your own SP in the test tenant by following Steps 3-4 of [the tenant rotation runbook](tenant-rotation-runbook.md). AdminUser01 has Application Administrator role, so you can do this yourself.

### Each test run

```powershell
# Option 1 — run as the user you logged in as (matches today's flow, but on the ephemeral tenant)
./tests/run-smoke-tests.ps1 -tenant "msitprimary03192026.onmicrosoft.com" -skipLogin -testName "dataflows-consumption-list-and-inspect"

# Option 2 — run as a service principal (matches CI flow exactly)
./tests/run-smoke-tests.ps1 `
    -tenant "msitprimary03192026.onmicrosoft.com" `
    -spLogin "<your-SP-app-id>" `
    -spCertPath "C:\path\to\sp-cert.pem" `
    -spObjectId "<your-SP-object-id>" `
    -testName "dataflows-consumption-list-and-inspect"
```

The runner will:
1. Log in as the SP (Option 2 only)
2. Run `setup_test_env.py` which provisions a fresh workspace and grants the SP Contributor on it (when `--sp-object-id` is set)
3. Invoke `testFabricSkills.ps1` against the provisioned workspace
4. Write results to a temp directory printed at the end

## How this maps to CI

The workflow `.github/workflows/fabric-smoke-ephemeral.yml` supports **two auth modes**, selected automatically by which secrets are configured:

### Phase A — Direct repo secrets (works today, no Azure infra)

Set the following GitHub Actions secrets on the repo (or environment `fabric-smoke-shared-tenant`):

| Secret | Source |
|---|---|
| `SP_APP_ID` | The SP's `appId` from step 4 of `tenant-rotation-runbook.md` |
| `SP_OBJECT_ID` | The SP's object id from the same step |
| `SP_CERT_BASE64` | The SP private cert PEM, base64-encoded (`base64 -w0 fabric-smoke-sp.pem`) |
| `TENANT_DOMAIN` | e.g., `msitprimary03192026.onmicrosoft.com` |
| `COPILOT_GITHUB_TOKEN` | Fine-grained PAT with Account-level **Copilot Requests** permission. Generate at <https://github.com/settings/personal-access-tokens/new>. Microsoft enterprise policy caps personal-account PATs at **7-day expiry** — rotate weekly (calendar a Monday-morning reminder) OR upgrade to a service account (long-term). |

Trade-off: the cert lives directly in GH Secrets. Rotation = update the secret value every ~90 days manually (or via `gh secret set`). No Azure infra needed.

### Phase B — OIDC + Key Vault (future, when central KV exists)

Set repo secrets `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, and repo variable `FABRIC_SMOKE_KV_NAME`. The workflow then federates GitHub's OIDC token to a User-Assigned Managed Identity that has `Secrets User` on a central KV holding the SP cert + tenant identifiers.

Trade-off: no long-lived secrets in GH; rotation in one place (KV) for many workflows. Requires Azure subscription + RG + KV + UAMI + federated credential to be provisioned first (tracked under ADO 2088637).

```text
GitHub Actions runner
  → (Phase A) decode SP_CERT_BASE64 → PEM
  → (Phase B) azure/login OIDC → UAMI → KV → PEM
  → run-smoke-tests.ps1 -tenant <current> -spLogin <appId> -spCertPath <pem> -spObjectId <oid>
```

The Bicep + composite action templates that deploy Phase B are **planned for a follow-up PR** (drafted but not in this PR). Planned filenames (subject to change):

- `tools/provision-fabric-smoke-kv.ps1` — wrapper for the Bicep deployment
- `infra/fabric-smoke-shared-tenant.bicep` — KV + UAMI + federated credential
- `.github/actions/fabric-smoke-auth/action.yml` — composite action that does OIDC → KV → SP cert login

## Known caveats

- **Tenant rotates every ~90 days.** See `tenant-rotation-runbook.md`.
- **Some smoke tests need lakehouse data** (`nyctlc` table). Setup loads it via Livy; if Livy is slow to start (intermittent on fresh tenants), tests that need it fail with timeouts. Not auth-related.
- **Spark/Livy `HTTP 430 TooManyRequestsForCapacity`**: Spark CU-smoothing throttle, distinct from the control-plane HTTP 429 throttle (often with `CapacityLimitExceeded` in the body, but body wording varies). `setup_test_env.py`'s `api()` helper retries on both status codes (429, 430) and on the body codes `CapacityLimitExceeded`, `TooManyRequestsForCapacity`, `RequestThrottled`, `BurstThrottle` (case-insensitive) -- honoring the server's `Retry-After` header when present (capped at 10 minutes), otherwise exponential backoff. The rotation loop only covers workspace + lakehouse creation; if a Spark throttle hits during `_load_lakehouse_data` (post-rotation), `api()`'s in-place retries are the only mitigation.
- **Eventhouse-consumption-analytical-query timed out** in a batch run; on retry it passed (agent memory learned the right query path). May need timeout tuning per test.
- **The cert in `aka.ms/fabrictenants` is for a USER**, not an SP. You must provision your own SP in the test tenant (one-time, requires Application Administrator role, which AdminUser01 has) — see `tenant-rotation-runbook.md`.

## Pinned capacity (optional)

By default the smoke workflow discovers capacities via `GET /v1/capacities` and rotates through them on `CapacityLimitExceeded`; full-eval also discovers via `GET /v1/capacities` but picks the first active capacity (no inline rotation). Both paths work, but on a shared trial tenant they pay a multi-minute throttle-retry cost when the discovered capacities are busy. To pin CI to a known-stable F-SKU capacity:

1. **Provision (one-time) Contributor permissions for the CI service principal** on the target Fabric capacity:
   - Open the capacity in `https://app.fabric.microsoft.com/admin-portal/capacities` (Fabric admin portal).
   - Under **Contributor permissions**, set "Apply to: Specific users or groups" and add the security group that contains the CI SP (e.g. `fabric-skills-ci-sps`).
   - Click **Apply**. Propagation typically takes 1-5 minutes.
   - Note: the Contributor permission grants workspace assignment but no settings/scale rights -- least-privilege for CI.

2. **Verify locally** (optional, recommended before flipping the variable):

   ```pwsh
   ./tests/verify-sp-capacity-access.ps1 `
     -tenant "<tenant-domain>" `
     -spLogin "<sp-app-id>" `
     -spCertPath "<path-to-pem>" `
     -capacityId "<capacity-guid>"
   ```

3. **Set the repo variable** `FABRIC_CAPACITY_ID` to the capacity GUID (NOT a secret -- visibility is fine):

   ```pwsh
   gh variable set FABRIC_CAPACITY_ID --body "<capacity-guid>"
   ```

4. **Roll back in 30 seconds** if anything misbehaves -- `gh variable delete FABRIC_CAPACITY_ID`. With the variable unset, both workflows fall back to their default capacity-selection behavior: smoke uses `setup_test_env.py`'s discovery + rotation; full-eval uses `run-full-tests.ps1`'s first-active-capacity discovery (no inline rotation).

Wiring details:

- Smoke: `FABRIC_CAPACITY_ID` (workflow env) -> `-capacityId` (`run-smoke-tests.ps1`) -> `--capacity-id` (`setup_test_env.py`). The Python override path disables rotation, so an unreachable pinned capacity fails loudly.
- Full-eval: `FABRIC_CAPACITY_ID` (workflow env) -> `-capacityId` (`run-full-tests.ps1`). The script consumes it directly when provisioning workspace + warehouse + lakehouse + eventhouse (it does not delegate to `setup_test_env.py`).

Both paths intentionally have **no silent fallback to discovery** when the variable is set. Silent fallback would mask the real problem (typically a permission propagation lag, wrong tenant, or paused capacity). To recover, unset the variable. The CI logs and the verifier script (`tests/verify-sp-capacity-access.ps1`) are the diagnostic surface.

## References

- `tenant-rotation-runbook.md` — manual rotation steps when wiki shows a new tenant
- `aka.ms/fabrictenants` — current rotation
- PBI repo `auth-flow.md` — Playwright + cert proxy pattern (alternative we chose NOT to use)
- ADO 2088637 — credentials decision (rescoped to this work)
