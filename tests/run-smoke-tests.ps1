param(
    [Parameter(Mandatory = $false)]
    [string]$tenant = "E2EAPIMSIT2.onmicrosoft.com",
    [Parameter(Mandatory = $false)]
    [string]$testName,
    [Parameter(Mandatory = $false)]
    [switch]$skipLogin,
    [Parameter(Mandatory = $false)]
    [switch]$skipSetup
)

$ErrorActionPreference = "Stop"
$testsRoot = $PSScriptRoot
$repoRoot = Split-Path -Parent $testsRoot
$testdataDir = Join-Path $testsRoot "testdata"
$setupScript = Join-Path $testdataDir "setup_test_env.py"
$lastSetupJson = Join-Path $testdataDir "last_setup.json"
$testRunner = Join-Path $testsRoot "testFabricSkills.ps1"

# -------------------------------------------------------------------
# Validate build_plugins.py has been run
# -------------------------------------------------------------------
$pluginSkillsDir = Join-Path $repoRoot "plugins" "fabric-skills" "skills"
if (-not (Test-Path $pluginSkillsDir)) {
    Write-Host "ERROR: Plugin skills not materialized. Run 'python build/build_plugins.py' first." -ForegroundColor Red
    Write-Error "build_plugins.py must be run before executing tests."
    return
}

# -------------------------------------------------------------------
# Prerequisites
# -------------------------------------------------------------------
# Test user:  apitestadmin@E2EAPIMSIT2.onmicrosoft.com
#
# Authentication uses a certificate downloaded from Azure Key Vault:
#   https://ms.portal.azure.com/#view/Microsoft_Azure_KeyVault/ListObjectVersionsRBACBlade/~/overview/objectType/certificates/objectId/https%3A%2F%2Fe2eapimsit2-ga.vault.azure.net%2Fcertificates%2FE2EAPIMSIT2-apitestadmin/vaultResourceUri/%2Fsubscriptions%2F70a05e70-7ce4-45b3-9503-0bbf83c2a864%2FresourceGroups%2FProdTestTenants%2Fproviders%2FMicrosoft.KeyVault%2Fvaults%2FE2EAPIMSIT2-GA/vaultId/%2Fsubscriptions%2F70a05e70-7ce4-45b3-9503-0bbf83c2a864%2FresourceGroups%2FProdTestTenants%2Fproviders%2FMicrosoft.KeyVault%2Fvaults%2FE2EAPIMSIT2-GA
#
# To get access to the Key Vault, request this entitlement:
#   https://coreidentity.microsoft.com/manage/Entitlement/entitlement/pbitestusera-3iqq
# -------------------------------------------------------------------

Write-Host ""
Write-Host "==============================" -ForegroundColor Cyan
Write-Host "  Smoke Test Prerequisites" -ForegroundColor Cyan
Write-Host "==============================" -ForegroundColor Cyan
Write-Host "  Test user:    apitestadmin@E2EAPIMSIT2.onmicrosoft.com"
Write-Host "  Certificate:  Download from Azure Key Vault:"
Write-Host "    https://ms.portal.azure.com/#view/Microsoft_Azure_KeyVault/ListObjectVersionsRBACBlade/~/overview/objectType/certificates/objectId/https%3A%2F%2Fe2eapimsit2-ga.vault.azure.net%2Fcertificates%2FE2EAPIMSIT2-apitestadmin/vaultResourceUri/%2Fsubscriptions%2F70a05e70-7ce4-45b3-9503-0bbf83c2a864%2FresourceGroups%2FProdTestTenants%2Fproviders%2FMicrosoft.KeyVault%2Fvaults%2FE2EAPIMSIT2-GA/vaultId/%2Fsubscriptions%2F70a05e70-7ce4-45b3-9503-0bbf83c2a864%2FresourceGroups%2FProdTestTenants%2Fproviders%2FMicrosoft.KeyVault%2Fvaults%2FE2EAPIMSIT2-GA"
Write-Host "  Entitlement:  https://coreidentity.microsoft.com/manage/Entitlement/entitlement/pbitestusera-3iqq"
Write-Host ""

# -------------------------------------------------------------------
# Step 1: Run setup_test_env.py to provision workspace + lakehouse
# -------------------------------------------------------------------
if (-not $skipSetup) {
    Write-Host "`n=== Provisioning test environment ===" -ForegroundColor Cyan

    $setupArgs = @()
    if ($tenant) { $setupArgs += "--tenant", $tenant }
    if ($skipLogin) { $setupArgs += "--skip-login" }

    & python $setupScript @setupArgs
    if ($LASTEXITCODE -ne 0) {
        Write-Error "setup_test_env.py failed with exit code $LASTEXITCODE"
        return
    }
}

# -------------------------------------------------------------------
# Step 2: Read workspace name from last_setup.json
# -------------------------------------------------------------------
if (-not (Test-Path $lastSetupJson)) {
    Write-Error "last_setup.json not found at $lastSetupJson. Run setup first."
    return
}

$setupInfo = Get-Content $lastSetupJson -Raw | ConvertFrom-Json
$workspaceName = $setupInfo.workspace_name

if (-not $workspaceName) {
    Write-Error "workspace_name not found in last_setup.json"
    return
}

if (-not $setupInfo.data_loaded) {
    Write-Warning "Data was not loaded into the lakehouse. Some tests may fail."
}

Write-Host "`nWorkspace: $workspaceName" -ForegroundColor Green
Write-Host "Lakehouse: $($setupInfo.lakehouse_name) ($($setupInfo.lakehouse_id))" -ForegroundColor Green
if ($setupInfo.eventhouse_name) {
    Write-Host "Eventhouse: $($setupInfo.eventhouse_name) ($($setupInfo.eventhouse_id))" -ForegroundColor Green
    Write-Host "KQL Database: $($setupInfo.kql_database_name)" -ForegroundColor Green
    if (-not $setupInfo.weather_loaded) {
        Write-Warning "Weather data was not loaded into the Eventhouse. Eventhouse tests may fail."
    }
}

# -------------------------------------------------------------------
# Step 3: Run testFabricSkills.ps1 with the provisioned workspace
# -------------------------------------------------------------------
Write-Host "`n=== Running smoke tests ===" -ForegroundColor Cyan

$runnerArgs = @{ workspace = $workspaceName }
if ($testName) { $runnerArgs["testName"] = $testName }

& $testRunner @runnerArgs

# -------------------------------------------------------------------
# Step 4: If ALL tests passed, delete the workspace (cleanup)
# -------------------------------------------------------------------
$latestResultsDir = Get-ChildItem "$env:TEMP" -Directory |
    Where-Object { Test-Path (Join-Path $_.FullName "testsResults.json") } |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 1

if ($latestResultsDir) {
    $resultsFile = Join-Path $latestResultsDir.FullName "testsResults.json"
    $results = Get-Content $resultsFile -Raw | ConvertFrom-Json
    $failedCount = @($results | Where-Object { $_.passed -ne "Y" }).Count

    if ($failedCount -eq 0 -and $results.Count -gt 0) {
        $wsId = $setupInfo.workspace_id
        Write-Host "`n=== All $($results.Count) tests passed — deleting workspace ===" -ForegroundColor Green
        try {
            az rest --method DELETE --url "https://api.fabric.microsoft.com/v1/workspaces/$wsId" --resource "https://api.fabric.microsoft.com" 2>&1 | Out-Null
            Write-Host "  Deleted workspace: $workspaceName ($wsId)" -ForegroundColor Green
        }
        catch {
            Write-Warning "  Failed to delete workspace: $_"
        }
    }
    else {
        Write-Host "`n=== $failedCount test(s) failed — keeping workspace for investigation ===" -ForegroundColor Yellow
        Write-Host "  Workspace: $workspaceName" -ForegroundColor Yellow
        Write-Host "  ID: $($setupInfo.workspace_id)" -ForegroundColor Yellow
    }
}
