param(
    [Parameter(Mandatory = $false)]
    [string]$TestFolder,
    [Parameter(Mandatory = $false)]
    [switch]$SkipCleanup,
    [Parameter(Mandatory = $false)]
    [string]$tenant = "E2EAPIMSIT2.onmicrosoft.com",
    [Parameter(Mandatory = $false)]
    [switch]$skipLogin,
    [Parameter(Mandatory = $false)]
    [switch]$SkipWarehouse,
    [Parameter(Mandatory = $false)]
    [switch]$SkipLakehouse,
    [Parameter(Mandatory = $false)]
    [string]$spLogin,
    [Parameter(Mandatory = $false)]
    [string]$spCertPath,
    [Parameter(Mandatory = $false)]
    [string]$spObjectId,
    [Parameter(Mandatory = $false)]
    [string]$capacityId
)

$ErrorActionPreference = "Stop"

# Validate SP login parameters: both must be set, or neither.
if (($spLogin -and -not $spCertPath) -or (-not $spLogin -and $spCertPath)) {
    Write-Error "-spLogin and -spCertPath must be provided together (got spLogin='$spLogin', spCertPath='$spCertPath'). Pass both to use a service principal, or neither to use the current az identity."
    return
}

# Validate -capacityId. The workflow guardrail trims + rejects whitespace-only
# before invoking this script, but when called locally we must apply the same
# validation so a typo or stray-space flag produces an actionable error early
# rather than a confusing REST failure on workspace create.
if ($PSBoundParameters.ContainsKey('capacityId') -and $null -ne $capacityId) {
    $capacityId = $capacityId.Trim().TrimStart('{').TrimEnd('}')
    if ([string]::IsNullOrWhiteSpace($capacityId)) {
        Write-Error "-capacityId must not be empty or whitespace-only. Omit the flag entirely to use discovery."
        return
    }
    $parsedGuid = [Guid]::Empty
    if (-not [Guid]::TryParse($capacityId, [ref]$parsedGuid)) {
        Write-Error "-capacityId must be a valid GUID (got '$capacityId'). Use the bare GUID form without braces."
        return
    }
    $capacityId = $parsedGuid.ToString()
}


# Resolve paths
$evalSource = Join-Path $PSScriptRoot "full-eval-tests"
$repoRoot   = Split-Path -Parent $PSScriptRoot

. (Join-Path $PSScriptRoot "copilot-session-telemetry.ps1")

function Get-RunStatus {
    param(
        [Parameter(Mandatory = $false)]
        [psobject]$Run,
        [Parameter(Mandatory = $false)]
        [string]$ErrorMessage
    )

    if ($Run -and $Run.BailedOut) {
        return "bailed_out"
    }

    if ($ErrorMessage) {
        return "error"
    }

    if ($Run -and $Run.ExitCode -ne 0) {
        return "error"
    }

    return "completed"
}

function Invoke-CopilotMonitored {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Prompt,
        [Parameter(Mandatory = $true)]
        [string]$WorkingDirectory,
        [Parameter(Mandatory = $true)]
        [string]$LogPath,
        [Parameter(Mandatory = $true)]
        [string]$BailOutCode,
        [Parameter(Mandatory = $true)]
        [string]$Context,
        [int]$UnknownOptionThreshold = 3
    )

    # Placeholder used only for failure-path identifiers. The actual session-state
    # directory is discovered via cwd matching after the run -- see comment below.
    $sessionId = [System.Guid]::NewGuid().ToString()
    $invocationStartUtc = [DateTime]::UtcNow

    if (Test-Path $LogPath) {
        Remove-Item -Path $LogPath -Force
    }

    $job = Start-Job -ScriptBlock {
        param($PromptArg, $WorkingDirectoryArg, $LogPathArg)

        Set-Location $WorkingDirectoryArg
        # Copilot CLI assigns its own session ID. Previously this harness
        # pinned the ID via `--resume=<new-uuid>` so the log directory name
        # was deterministic, but `--resume` was redefined in CLI 1.0.46+ to
        # only resume EXISTING sessions and errors out for fresh UUIDs.
        # The session is discovered after the run by matching the
        # session.start record's cwd against $WorkingDirectoryArg.
        & copilot --yolo -p $PromptArg 2>&1 | Tee-Object -FilePath $LogPathArg -Append

        [PSCustomObject]@{
            __copilot_exit_code = if ($LASTEXITCODE -ne $null) { [int]$LASTEXITCODE } else { 0 }
        }
    } -ArgumentList $Prompt, $WorkingDirectory, $LogPath

    $unsupportedCount = 0
    while ((Get-Job -Id $job.Id).State -eq 'Running') {
        Start-Sleep -Milliseconds 1000

        if (Test-Path $LogPath) {

            # Detect agent-emitted bail-out codes (EVAL-BAIL-001, EVAL-BAIL-003).
            # The agent writes these when it cannot proceed on a test case. Kill the
            # job immediately so the runner can move to the next plan instead of
            # waiting for the full timeout.
            $agentBail = Select-String -Path $LogPath -Pattern "EVAL-BAIL-00[13]" 2>$null | Select-Object -First 1
            if ($agentBail) {
                $detectedCode = if ($agentBail.Line -match "(EVAL-BAIL-00[13])") { $matches[1] } else { "EVAL-BAIL-00x" }
                Stop-Job -Id $job.Id -ErrorAction SilentlyContinue
                Remove-Job -Id $job.Id -Force -ErrorAction SilentlyContinue
                $discoveredId = Find-CopilotSessionByCwd -Cwd $WorkingDirectory -MaxWaitSeconds 5 -MinTimestampUtc $invocationStartUtc
                $effectiveId = if ($discoveredId) { $discoveredId } else { $sessionId }
                $sessionTelemetry = Get-CopilotSessionTelemetry -SessionId $effectiveId -MaxWaitSeconds 5
                return [PSCustomObject]@{
                    ExitCode              = 998
                    UnsupportedOptionHits = $unsupportedCount
                    BailedOut             = $true
                    BailOutCode           = $detectedCode
                    Context               = $Context
                    SessionId             = $effectiveId
                    SessionPath           = (Join-Path (Get-CopilotSessionStateRoot) $effectiveId)
                    SessionTelemetry      = $sessionTelemetry
                }
            }
        }
    }

    $jobOutput = Receive-Job -Id $job.Id -Keep 2>$null
    $jobExitCode = 0
    if ($jobOutput) {
        $exitRecord = $jobOutput | Where-Object { $_ -is [PSCustomObject] -and $_.PSObject.Properties.Name -contains '__copilot_exit_code' } | Select-Object -Last 1
        if ($exitRecord) {
            $jobExitCode = [int]$exitRecord.__copilot_exit_code
        }
    }
    Remove-Job -Id $job.Id -Force -ErrorAction SilentlyContinue

    if (Test-Path $LogPath) {
        Get-Content -Path $LogPath
    }

    if (Test-Path $LogPath) {
        $unsupportedCount = (Select-String -Path $LogPath -SimpleMatch "unknown option '--no-warnings'" 2>$null).Count
    }

    # Discover the session by cwd (works on any CLI version). All full-eval
    # plans share $TestFolder as their working directory, so multiple sequential
    # Invoke-CopilotMonitored calls in the same run produce sessions with
    # identical session.start.data.context.cwd. The disambiguation relies on
    # TWO mechanisms in Find-CopilotSessionByCwd:
    #   1. -MinTimestampUtc rejects candidates whose session-state directory
    #      LastWriteTimeUtc is earlier than this invocation's start. This
    #      excludes sessions written by prior Invoke-CopilotMonitored calls.
    #   2. Candidates are scanned in descending LastWriteTimeUtc order, so the
    #      most-recently-active session wins on ties (defense-in-depth).
    # If a different harness ever runs Copilot concurrently with this one,
    # full-eval call sites should be migrated to per-plan working directories
    # (matching the smoke harness's $perTestCwd pattern).
    $discoveredId = Find-CopilotSessionByCwd -Cwd $WorkingDirectory -MaxWaitSeconds 10 -MinTimestampUtc $invocationStartUtc
    $effectiveId = if ($discoveredId) { $discoveredId } else { $sessionId }
    $sessionTelemetry = Get-CopilotSessionTelemetry -SessionId $effectiveId -MaxWaitSeconds 5

    return [PSCustomObject]@{
        ExitCode              = $jobExitCode
        UnsupportedOptionHits = $unsupportedCount
        BailedOut             = $false
        BailOutCode           = $null
        Context               = $Context
        SessionId             = $effectiveId
        SessionPath           = (Join-Path (Get-CopilotSessionStateRoot) $effectiveId)
        SessionTelemetry      = $sessionTelemetry
    }
}

# Create or resolve TestFolder
if (-not $TestFolder) {
    $guid = [System.Guid]::NewGuid().ToString()
    $TestFolder = Join-Path ([System.IO.Path]::GetTempPath()) $guid
}
if (-not (Test-Path $TestFolder)) {
    New-Item -ItemType Directory -Path $TestFolder -Force | Out-Null
}

# -------------------------------------------------------------------
# Provision workspace (dynamic, like smoke tests)
# -------------------------------------------------------------------
$timestamp = (Get-Date).ToString("yyyyMMddHHmmss")
$workspaceName = "FullEval-$timestamp"
$fabricApi = "https://api.fabric.microsoft.com/v1"

# Shared infrastructure item names — timestamped to avoid cross-run collisions
$warehouseName   = "EvalWarehouse$timestamp"
$lakehouseName   = "eval_sales_lh_$timestamp"
$eventhouseName  = "EvalEventhouse$timestamp"
$kqlDbName       = "EvalKQLDB$timestamp"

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
Write-Host "  Full Eval Prerequisites" -ForegroundColor Cyan
Write-Host "==============================" -ForegroundColor Cyan
Write-Host "  Test user:    apitestadmin@E2EAPIMSIT2.onmicrosoft.com"
Write-Host "  Certificate:  Download from Azure Key Vault:"
Write-Host "    https://ms.portal.azure.com/#view/Microsoft_Azure_KeyVault/ListObjectVersionsRBACBlade/~/overview/objectType/certificates/objectId/https%3A%2F%2Fe2eapimsit2-ga.vault.azure.net%2Fcertificates%2FE2EAPIMSIT2-apitestadmin/vaultResourceUri/%2Fsubscriptions%2F70a05e70-7ce4-45b3-9503-0bbf83c2a864%2FresourceGroups%2FProdTestTenants%2Fproviders%2FMicrosoft.KeyVault%2Fvaults%2FE2EAPIMSIT2-GA/vaultId/%2Fsubscriptions%2F70a05e70-7ce4-45b3-9503-0bbf83c2a864%2FresourceGroups%2FProdTestTenants%2Fproviders%2FMicrosoft.KeyVault%2Fvaults%2FE2EAPIMSIT2-GA"
Write-Host "  Entitlement:  https://coreidentity.microsoft.com/manage/Entitlement/entitlement/pbitestusera-3iqq"
Write-Host ""

Write-Host "========================================="
Write-Host "  Full Eval Runner"
Write-Host "========================================="
Write-Host "  Test folder: $TestFolder"
Write-Host "  Workspace:   $workspaceName"
Write-Host "========================================="

if (-not $skipLogin) {
    if ($spLogin -and $spCertPath) {
        # Service principal login (CI path).
        Write-Host "`n--- Logging in as service principal: $spLogin (tenant $tenant) ---" -ForegroundColor Yellow
        if (-not (Test-Path $spCertPath)) {
            Write-Error "spCertPath '$spCertPath' does not exist"
            return
        }
        az login --service-principal --tenant $tenant --username $spLogin --certificate $spCertPath --allow-no-subscriptions | Out-Null
        if ($LASTEXITCODE -ne 0) {
            Write-Error "Service principal login failed (LASTEXITCODE=$LASTEXITCODE)"
            return
        }
        Write-Host "  Logged in as SP."
    } else {
        # Interactive login (local dev path).
        Write-Host "`n--- Logging in to $tenant ---"
        az login --tenant $tenant
        if ($LASTEXITCODE -ne 0) {
            Write-Error "az login failed with exit code $LASTEXITCODE"
            return
        }
        Write-Host "  Logged in."
    }
}

$token = (az account get-access-token --resource https://api.fabric.microsoft.com --query accessToken -o tsv)
if (-not $token) {
    Write-Error "Failed to get Fabric access token"
    return
}
$headers = @{ "Authorization" = "Bearer $token"; "Content-Type" = "application/json" }

# Discover capacity (or use pinned capacity when caller supplied -capacityId)
Write-Host "`n--- Discovering Fabric capacity ---"
if ($capacityId) {
    Write-Host "  Using pinned Fabric capacity: $capacityId" -ForegroundColor Cyan
} else {
    $capsResp = Invoke-RestMethod -Uri "$fabricApi/capacities" -Headers $headers -Method Get
    foreach ($cap in $capsResp.value) {
        if ($cap.state -eq "Active" -and -not $capacityId) {
            $capacityId = $cap.id
            Write-Host "  Using capacity: $($cap.displayName) ($capacityId)"
        }
    }
    if (-not $capacityId) {
        Write-Error "No active Fabric capacity found."
        return
    }
}

# Create workspace
Write-Host "`n--- Creating workspace: $workspaceName ---"
$wsBody = @{ displayName = $workspaceName; capacityId = $capacityId } | ConvertTo-Json
$ws = Invoke-RestMethod -Uri "$fabricApi/workspaces" -Headers $headers -Method Post -Body $wsBody
if (-not $ws.id) {
    Write-Error "Failed to create workspace: $($ws | ConvertTo-Json -Depth 5)"
    return
}
$workspaceId = $ws.id
Write-Host "  Created: $workspaceName ($workspaceId)"

# Wait for capacity assignment
for ($i = 0; $i -lt 24; $i++) {
    $wsCheck = Invoke-RestMethod -Uri "$fabricApi/workspaces/$workspaceId" -Headers $headers -Method Get
    if ($wsCheck.capacityAssignmentProgress -eq "Completed") { break }
    Write-Host "  Waiting for capacity assignment..."
    Start-Sleep -Seconds 5
}
Write-Host "  Capacity assigned.`n"

# Clean and copy eval framework
Get-ChildItem -Path $TestFolder -Recurse -Force | Remove-Item -Recurse -Force
Copy-Item -Path (Join-Path $evalSource "*") -Destination $TestFolder -Recurse -Force
Write-Host "Copied eval framework to: $TestFolder"

# Replace placeholders in copied eval plans
Get-ChildItem -Path $TestFolder -Filter "*.md" -Recurse | ForEach-Object {
    $content = Get-Content -Path $_.FullName -Raw
    if ($content -match '\{\{(WORKSPACE|WAREHOUSE|LAKEHOUSE|EVENTHOUSE|KQLDB)') {
        $content = $content -replace '\{\{WORKSPACE_ID\}\}', $workspaceId
        $content = $content -replace '\{\{WORKSPACE\}\}', $workspaceName
        $content = $content -replace '\{\{WAREHOUSE\}\}', $warehouseName
        $content = $content -replace '\{\{LAKEHOUSE\}\}', $lakehouseName
        $content = $content -replace '\{\{EVENTHOUSE\}\}', $eventhouseName
        $content = $content -replace '\{\{KQLDB\}\}', $kqlDbName
        Set-Content -Path $_.FullName -Value $content -NoNewline
        Write-Host "  Substituted placeholders in: $($_.Name)"
    }
}

# Reinstall the local plugin (remove only if already registered)
$marketplaceList = copilot plugin marketplace list 2>&1 | Out-String
if ($marketplaceList -match 'fabric-collection') {
    copilot plugin marketplace remove fabric-collection --force
}
copilot plugin marketplace add $repoRoot
copilot plugin install fabric-skills@fabric-collection

# ---------------------------------------------------------------------------
# Discover eval plan files
# ---------------------------------------------------------------------------
$plansDir = Join-Path $TestFolder "plan"
$evalPlans = @()
if (Test-Path $plansDir) {
    $evalPlans += Get-ChildItem -Path $plansDir -Filter "eval-*.md" -File -Recurse
}

if ($evalPlans.Count -eq 0) {
    Write-Error "No eval plan files found."
    return
}

Write-Host "`nFound $($evalPlans.Count) eval plan(s) to execute:`n"
$evalPlans | ForEach-Object { Write-Host "  - $($_.Name)" }

# ---------------------------------------------------------------------------
# Run workspace cleanup (Phase 0)
# ---------------------------------------------------------------------------
$cleanupTelemetry = $null
if ($SkipCleanup) {
    Write-Host "`n--- Phase 0: Workspace Cleanup (SKIPPED via -SkipCleanup) ---"
    $cleanupTelemetry = [PSCustomObject]@{
        phase                = "cleanup"
        status               = "skipped"
        durationSeconds      = 0
        error                = $null
        exitCode             = $null
        bailOutCode          = $null
        unsupportedOptionHits = 0
        logPath              = $null
        session              = $null
    }
}
else {
    Write-Host "`n--- Phase 0: Workspace Cleanup ---"
    $cleanupPrompt = @"
The eval workspace is '$workspaceName' (ID: $workspaceId). It was just created and is empty.
Follow plan/00-overview.md — Phase 0 workspace provisioning is already done. Confirm the workspace is ready.
"@
    $cleanupLog = Join-Path $TestFolder "phase0-cleanup.log"
    $cleanupRun = $null
    $cleanupError = $null
    $cleanupStart = Get-Date
    try {

        Write-Host "========================================="
        Write-Host "  INVOCATION:"
        Write-Host $cleanupPrompt
        Write-Host "========================================="

        $cleanupRun = Invoke-CopilotMonitored `
            -Prompt $cleanupPrompt `
            -WorkingDirectory $TestFolder `
            -LogPath $cleanupLog `
            -BailOutCode "EVAL-SUITE-021" `
            -Context "Phase 0 cleanup"


        if ($cleanupRun.ExitCode -ne 0) {
            Write-Warning "Cleanup exited with code $($cleanupRun.ExitCode)."
        }
    }
    catch {
        $cleanupError = $_.ToString()
        Write-Warning "Cleanup error: $cleanupError"
    }

    $cleanupDuration = [math]::Round(((Get-Date) - $cleanupStart).TotalSeconds, 1)
    $cleanupTelemetry = [PSCustomObject]@{
        phase                = "cleanup"
        status               = (Get-RunStatus -Run $cleanupRun -ErrorMessage $cleanupError)
        durationSeconds      = $cleanupDuration
        error                = $cleanupError
        exitCode             = if ($cleanupRun) { $cleanupRun.ExitCode } else { $null }
        bailOutCode          = if ($cleanupRun) { $cleanupRun.BailOutCode } else { $null }
        unsupportedOptionHits = if ($cleanupRun) { $cleanupRun.UnsupportedOptionHits } else { 0 }
        logPath              = $cleanupLog
        session              = if ($cleanupRun) { $cleanupRun.SessionTelemetry } else { $null }
    }

} # end -not SkipCleanup

# ---------------------------------------------------------------------------
# Phase 0b: Shared Infrastructure Provisioning
# ---------------------------------------------------------------------------
$infraTelemetry = $null
if ($SkipCleanup) {
    Write-Host "`n--- Phase 0b: Shared Infrastructure (SKIPPED via -SkipCleanup) ---"
    $infraTelemetry = [PSCustomObject]@{
        phase           = "infra-provisioning"
        status          = "skipped"
        durationSeconds = 0
        error           = $null
        exitCode        = $null
        bailOutCode     = $null
        unsupportedOptionHits = 0
        logPath         = $null
        session         = $null
    }
}
else {
    Write-Host "`n--- Phase 0b: Shared Infrastructure Provisioning ---"

    # Build optional steps depending on skip flags
    $warehouseStep = ""
    $lakehouseStep = ""
    $verifyItems = @()
    if (-not $SkipWarehouse) {
        $warehouseStep = @"

## Create Warehouse
``````powershell
`$body = @{ displayName = "$warehouseName"; type = "Warehouse" } | ConvertTo-Json
Invoke-RestMethod -Uri `$baseUrl -Method Post -Headers `$headers -Body `$body -ContentType "application/json"
``````
"@
        $verifyItems += $warehouseName
    }
    else {
        Write-Host "  (Warehouse creation skipped via -SkipWarehouse)"
    }
    if (-not $SkipLakehouse) {
        $lakehouseStep = @"

## Create Lakehouse
``````powershell
`$body = @{ displayName = "$lakehouseName"; type = "Lakehouse" } | ConvertTo-Json
Invoke-RestMethod -Uri `$baseUrl -Method Post -Headers `$headers -Body `$body -ContentType "application/json"
``````
"@
        $verifyItems += $lakehouseName
    }
    else {
        Write-Host "  (Lakehouse creation skipped via -SkipLakehouse)"
    }
    $verifyItems += @($eventhouseName, $kqlDbName)
    $verifyList = ($verifyItems -join ', ')

    $infraPrompt = @"
The eval workspace is '$workspaceName' (ID: $workspaceId).
Provision the shared infrastructure items using the EXACT PowerShell code below.
IMPORTANT: Use Invoke-RestMethod (NOT az rest) to avoid PowerShell JSON escaping issues.
Use -ContentType "application/json" as a parameter (NOT inside `$headers).
If a create call returns 409, the item already exists — skip it and continue.

## Setup — Get bearer token
``````powershell
`$token = (az account get-access-token --resource https://api.fabric.microsoft.com | ConvertFrom-Json).accessToken
`$headers = @{ Authorization = "Bearer `$token" }
`$baseUrl = "https://api.fabric.microsoft.com/v1/workspaces/$workspaceId/items"
``````
$warehouseStep
$lakehouseStep
## Create Eventhouse
``````powershell
`$body = @{ displayName = "$eventhouseName"; type = "Eventhouse" } | ConvertTo-Json
`$resp = Invoke-RestMethod -Uri `$baseUrl -Method Post -Headers `$headers -Body `$body -ContentType "application/json"
`$eventhouseId = `$resp.id
Write-Host "Eventhouse ID: `$eventhouseId"
``````

## Create KQL Database inside the Eventhouse
``````powershell
`$body = @{ displayName = "$kqlDbName"; type = "KQLDatabase"; creationPayload = @{ databaseType = "ReadWrite"; parentEventhouseItemId = `$eventhouseId } } | ConvertTo-Json -Depth 3
Invoke-RestMethod -Uri `$baseUrl -Method Post -Headers `$headers -Body `$body -ContentType "application/json"
``````

## Verify items exist
``````powershell
(Invoke-RestMethod -Uri `$baseUrl -Method Get -Headers `$headers).value | Select-Object displayName, type, id | Format-Table
``````
Confirm $verifyList all appear. Report the IDs.
"@
    $infraLog = Join-Path $TestFolder "phase0b-infra.log"
    $infraRun = $null
    $infraError = $null
    $infraStart = Get-Date
    try {
        Write-Host "========================================="
        Write-Host "  INVOCATION:"
        Write-Host $infraPrompt
        Write-Host "========================================="

        $infraRun = Invoke-CopilotMonitored `
            -Prompt $infraPrompt `
            -WorkingDirectory $TestFolder `
            -LogPath $infraLog `
            -BailOutCode "EVAL-SUITE-022" `
            -Context "Phase 0b infra provisioning"

        if ($infraRun.ExitCode -ne 0) {
            Write-Warning "Infra provisioning exited with code $($infraRun.ExitCode)."
        }
    }
    catch {
        $infraError = $_.ToString()
        Write-Warning "Infra provisioning error: $infraError"
    }

    $infraDuration = [math]::Round(((Get-Date) - $infraStart).TotalSeconds, 1)
    $infraTelemetry = [PSCustomObject]@{
        phase           = "infra-provisioning"
        status          = (Get-RunStatus -Run $infraRun -ErrorMessage $infraError)
        durationSeconds = $infraDuration
        error           = $infraError
        exitCode        = if ($infraRun) { $infraRun.ExitCode } else { $null }
        bailOutCode     = if ($infraRun) { $infraRun.BailOutCode } else { $null }
        unsupportedOptionHits = if ($infraRun) { $infraRun.UnsupportedOptionHits } else { 0 }
        logPath         = $infraLog
        session         = if ($infraRun) { $infraRun.SessionTelemetry } else { $null }
    }
} # end Phase 0b

# ---------------------------------------------------------------------------
# Result folder
# ---------------------------------------------------------------------------
$resultDest = Join-Path $evalSource "result"
if (-not (Test-Path $resultDest)) {
    New-Item -ItemType Directory -Path $resultDest -Force | Out-Null
}

$telemetryPath = Join-Path $resultDest "eval-run-telemetry.json"
$runnerTelemetry = [ordered]@{
    schemaVersion = 1
    generatedAt   = (Get-Date).ToString("o")
    runner        = [ordered]@{
        script            = "tests/run-full-tests.ps1"
        repoRoot          = $repoRoot
        evalSource        = $evalSource
        testFolder        = $TestFolder
        resultDestination = $resultDest
        skipCleanup       = [bool]$SkipCleanup
        skipWarehouse     = [bool]$SkipWarehouse
        skipLakehouse     = [bool]$SkipLakehouse
    }
    cleanup       = $cleanupTelemetry
    infraProvisioning = $infraTelemetry
    plans         = @()
    postProcessing = @()
    suite         = $null
}

# ---------------------------------------------------------------------------
# Run each eval plan as a SEPARATE copilot session
# ---------------------------------------------------------------------------
$summary = @()
$suiteBailOut = $false
$suiteBailOutCode = $null
$suiteBailOutReason = $null

# Plans that require a Warehouse item (uses {{WAREHOUSE}} placeholder)
$warehousePlans = @(
    'eval-sqldw-authoring',
    'eval-sqldw-consumption',
    'eval-sqldw-authoring-plus-consumption',
    'eval-powerbi-authoring-plus-consumption'
)

# Plans that require a Lakehouse item (uses {{LAKEHOUSE}} placeholder)
$lakehousePlans = @(
    'eval-powerbi-authoring',
    'eval-powerbi-consumption',
    'eval-spark-authoring',
    'eval-spark-consumption',
    'eval-spark-authoring-plus-consumption',
    'eval-sqldw-consumption'
)

foreach ($plan in $evalPlans) {
    $planName = $plan.BaseName            # e.g. "eval-medallion"
    $planRelPath = $plan.FullName.Replace($TestFolder, "").TrimStart("\", "/")

    # Skip warehouse-dependent plans when -SkipWarehouse is set
    if ($SkipWarehouse -and $planName -in $warehousePlans) {
        Write-Host "`n=========================================`n"
        Write-Host "  SKIPPING: $planName (warehouse unavailable)"
        Write-Host "`n=========================================`n"
        $summary += [PSCustomObject]@{
            Plan     = $planName
            Duration = 0
            Error    = 'skipped: warehouse unavailable'
        }
        $runnerTelemetry.plans += [PSCustomObject]@{
            plan            = $planName
            planPath        = $planRelPath
            status          = 'skipped_warehouse'
            durationSeconds = 0
            error           = 'Warehouse creation unavailable in this environment'
            exitCode        = $null
            bailOutCode     = $null
            unsupportedOptionHits = 0
            logPath         = $null
            session         = $null
            result          = $null
        }
        continue
    }

    # Skip lakehouse-dependent plans when -SkipLakehouse is set
    if ($SkipLakehouse -and $planName -in $lakehousePlans) {
        Write-Host "`n=========================================`n"
        Write-Host "  SKIPPING: $planName (lakehouse unavailable)"
        Write-Host "`n=========================================`n"
        $summary += [PSCustomObject]@{
            Plan     = $planName
            Duration = 0
            Error    = 'skipped: lakehouse unavailable'
        }
        $runnerTelemetry.plans += [PSCustomObject]@{
            plan            = $planName
            planPath        = $planRelPath
            status          = 'skipped_lakehouse'
            durationSeconds = 0
            error           = 'Lakehouse creation unavailable in this environment'
            exitCode        = $null
            bailOutCode     = $null
            unsupportedOptionHits = 0
            logPath         = $null
            session         = $null
            result          = $null
        }
        continue
    }

    Write-Host "`n=========================================`n"
    Write-Host "  Running: $planName"
    Write-Host "  Plan:    $planRelPath"
    Write-Host "`n=========================================`n"

    # Execute plan according to canonical rules in 00-overview.md
    $skillPrompt = @"
The eval workspace is '$workspaceName' (ID: $workspaceId). Use this workspace for all operations.
Follow plan/00-overview.md and execute eval plan '$planRelPath'.
Enforce Bailout Conditions exactly as defined in plan/00-overview.md.
"@

    $testStart = Get-Date
    $errorMsg  = $null
    $planRunLog = Join-Path $TestFolder "$planName-run.log"
    $cliUnsupportedOptionCount = 0
    $planRun = $null

    try {

        Write-Host "========================================="
        Write-Host "  INVOCATION:"
        Write-Host $skillPrompt
        Write-Host "========================================="        

        # Note: --no-warnings noise from the CLI fires once per internal tool call during plan
        # execution and is not a meaningful failure signal. Bail-out monitoring is intentionally
        # disabled for plan runs (threshold = MaxValue). EVAL-SUITE-021 still protects Phase 0.
        $planRun = Invoke-CopilotMonitored `
            -Prompt $skillPrompt `
            -WorkingDirectory $TestFolder `
            -LogPath $planRunLog `
            -BailOutCode "EVAL-SUITE-020" `
            -Context $planName `
            -UnknownOptionThreshold ([int]::MaxValue)

        if ($planRun.ExitCode -ne 0) {
            if ($planRun.BailedOut) {
                Write-Warning "  $planName bailed out ($($planRun.BailOutCode)) — agent could not proceed. Continuing to next plan."
            } else {
                $errorMsg = "copilot exited with code $($planRun.ExitCode)"
            }
        }
    }
    catch {
        $errorMsg = $_.ToString()
    }

    $testDuration = ((Get-Date) - $testStart).TotalSeconds
    Write-Host "  Finished: $planName — Duration: $([math]::Round($testDuration, 1)) s"
    if ($errorMsg) {
        Write-Warning "  $planName error: $errorMsg"
    }

    if (Test-Path $planRunLog) {
        $cliUnsupportedOptionCount = (Select-String -Path $planRunLog -SimpleMatch "unknown option '--no-warnings'" 2>$null).Count
    }

    $summary += [PSCustomObject]@{
        Plan     = $planName
        Duration = [math]::Round($testDuration, 1)
        Error    = $errorMsg
    }

    # Copy any result .md files produced (agents write into $TestFolder\result\)
    $resultSubDir = Join-Path $TestFolder "result"
    $mdFiles = @()
    if (Test-Path $resultSubDir) {
        $mdFiles += Get-ChildItem -Path $resultSubDir -Filter "*-results.md" -File 2>$null
    }
    $mdFiles += Get-ChildItem -Path $TestFolder -Filter "*-results.md" -File 2>$null
    if ($mdFiles) {
        foreach ($f in $mdFiles) {
            Copy-Item -Path $f.FullName -Destination $resultDest -Force
        }
    }

    # Suite-level bailout: stop entire run if this plan contains SKIP/SKIPPED
    $planResult = Get-ChildItem -Path $TestFolder -Filter "$planName-results.md" -File -Recurse 2>$null |
        Sort-Object LastWriteTime -Descending |
        Select-Object -First 1
    $planResultTelemetry = $null

    if ($planResult) {
        $copiedPlanResultPath = Join-Path $resultDest $planResult.Name
        if (Test-Path $copiedPlanResultPath) {
            $planResultTelemetry = Get-EvalResultTelemetry -ResultPath $copiedPlanResultPath
        }

        $planText = Get-Content -Path $planResult.FullName -Raw
        if ($planText -match '(?im)^\|[^\r\n]*\|\s*SKIP(?:PED)?\s*\|') {
            $suiteBailOut = $true
            $suiteBailOutCode = "EVAL-SUITE-010"
            $suiteBailOutReason = "Detected SKIP/SKIPPED in $($planResult.Name)."

            Write-Error "${suiteBailOutCode}: $suiteBailOutReason Suite aborted to avoid invalid downstream dependency assumptions."
            break
        }
    }

    $runnerTelemetry.plans += [PSCustomObject]@{
        plan                = $planName
        planPath            = $planRelPath
        status              = (Get-RunStatus -Run $planRun -ErrorMessage $errorMsg)
        durationSeconds     = [math]::Round($testDuration, 1)
        error               = $errorMsg
        exitCode            = if ($planRun) { $planRun.ExitCode } else { $null }
        bailOutCode         = if ($planRun) { $planRun.BailOutCode } else { $null }
        unsupportedOptionHits = if ($planRun) { $planRun.UnsupportedOptionHits } else { $cliUnsupportedOptionCount }
        logPath             = $planRunLog
        session             = if ($planRun) { $planRun.SessionTelemetry } else { $null }
        result              = $planResultTelemetry
    }

    if ($suiteBailOut) {
        break
    }
}

# ---------------------------------------------------------------------------
# Print execution summary
# ---------------------------------------------------------------------------
Write-Host "`n========================================="
Write-Host "  Eval Execution Summary"
Write-Host "========================================="
$summary | Format-Table -AutoSize
Write-Host "Total plans executed: $($summary.Count)"
Write-Host "Results copied to: $resultDest"

# ---------------------------------------------------------------------------
# Generate merged eval-results.md summary
# ---------------------------------------------------------------------------
if (-not $suiteBailOut) {
    Write-Host "`n--- Generating merged summary ---"

    # Build the list of individual result files that were produced
    $resultFiles = Get-ChildItem -Path $resultDest -Filter "eval-*-results.md" -File `
        | Where-Object { $_.Name -ne "eval-results.md" }

    if ($resultFiles.Count -gt 0) {
        $summaryPrompt = @"
The eval workspace is '$workspaceName' (ID: $workspaceId).
Follow plan/00-overview.md and generate the merged summary in full-eval-tests/result/eval-results.md.
"@
        $summaryLog = Join-Path $TestFolder "merged-summary.log"
        $summaryRun = $null
        $summaryError = $null
        $summaryStart = Get-Date

        try {
            $summaryRun = Invoke-CopilotMonitored `
                -Prompt $summaryPrompt `
                -WorkingDirectory $TestFolder `
                -LogPath $summaryLog `
                -BailOutCode "EVAL-SUITE-030" `
                -Context "Merged summary generation" `
                -UnknownOptionThreshold ([int]::MaxValue)

            if ($summaryRun.ExitCode -ne 0 -and -not $summaryRun.BailedOut) {
                $summaryError = "copilot exited with code $($summaryRun.ExitCode)"
            }
        }
        catch {
            $summaryError = $_.ToString()
            Write-Warning "Summary generation error: $summaryError"
        }

        $summaryDuration = [math]::Round(((Get-Date) - $summaryStart).TotalSeconds, 1)
        $summaryResultPath = $null

        # Copy the generated summary back (copilot writes into $TestFolder's copy)
        $summaryFile = Join-Path $TestFolder "full-eval-tests" "result" "eval-results.md"
        if (Test-Path $summaryFile) {
            Copy-Item -Path $summaryFile -Destination $resultDest -Force
            $summaryResultPath = Join-Path $resultDest "eval-results.md"
            Write-Host "Merged summary: $summaryResultPath"
        }
        # Also check if copilot wrote it directly in the TestFolder root
        $summaryFileAlt = Get-ChildItem -Path $TestFolder -Filter "eval-results.md" -File 2>$null | Select-Object -First 1
        if ($summaryFileAlt -and $summaryFileAlt.FullName -ne $summaryFile) {
            Copy-Item -Path $summaryFileAlt.FullName -Destination $resultDest -Force
            $summaryResultPath = Join-Path $resultDest "eval-results.md"
            Write-Host "Merged summary (alt): $summaryResultPath"
        }

        $runnerTelemetry.postProcessing += [PSCustomObject]@{
            phase                = "merged-summary"
            status               = (Get-RunStatus -Run $summaryRun -ErrorMessage $summaryError)
            durationSeconds      = $summaryDuration
            error                = $summaryError
            exitCode             = if ($summaryRun) { $summaryRun.ExitCode } else { $null }
            bailOutCode          = if ($summaryRun) { $summaryRun.BailOutCode } else { $null }
            unsupportedOptionHits = if ($summaryRun) { $summaryRun.UnsupportedOptionHits } else { 0 }
            logPath              = $summaryLog
            session              = if ($summaryRun) { $summaryRun.SessionTelemetry } else { $null }
            resultPath           = $summaryResultPath
        }
    }
    else {
        Write-Warning "No individual result files found to summarize."
        $runnerTelemetry.postProcessing += [PSCustomObject]@{
            phase                = "merged-summary"
            status               = "skipped"
            durationSeconds      = 0
            error                = "No individual result files found to summarize."
            exitCode             = $null
            bailOutCode          = $null
            unsupportedOptionHits = 0
            logPath              = $null
            session              = $null
            resultPath           = $null
        }
    }

    # ---------------------------------------------------------------------------
    # Regression analysis
    # ---------------------------------------------------------------------------
    Write-Host "`n--- Regression Analysis ---"
    $regressionsPrompt = @"
The eval workspace is '$workspaceName' (ID: $workspaceId).
Follow plan/00-overview.md and generate full-eval-tests/result/regression_analysis.md.
"@
    $regressionLog = Join-Path $TestFolder "regression-analysis.log"
    $regressionRun = $null
    $regressionError = $null
    $regressionStart = Get-Date

    try {
        $regressionRun = Invoke-CopilotMonitored `
            -Prompt $regressionsPrompt `
            -WorkingDirectory $TestFolder `
            -LogPath $regressionLog `
            -BailOutCode "EVAL-SUITE-031" `
            -Context "Regression analysis generation" `
            -UnknownOptionThreshold ([int]::MaxValue)

        if ($regressionRun.ExitCode -ne 0 -and -not $regressionRun.BailedOut) {
            $regressionError = "copilot exited with code $($regressionRun.ExitCode)"
        }
    }
    catch {
        $regressionError = $_.ToString()
        Write-Warning "Regression analysis error: $regressionError"
    }

    $regressionDuration = [math]::Round(((Get-Date) - $regressionStart).TotalSeconds, 1)
    $regressionResultPath = $null

    # Copy regression analysis back
    $regressionFile = Get-ChildItem -Path $TestFolder -Filter "regression_analysis.md" -Recurse -File 2>$null |
        Sort-Object LastWriteTime -Descending |
        Select-Object -First 1
    if ($regressionFile) {
        Copy-Item -Path $regressionFile.FullName -Destination $resultDest -Force
        $regressionResultPath = Join-Path $resultDest "regression_analysis.md"
        Write-Host "Regression analysis: $regressionResultPath"
    }

    $runnerTelemetry.postProcessing += [PSCustomObject]@{
        phase                = "regression-analysis"
        status               = (Get-RunStatus -Run $regressionRun -ErrorMessage $regressionError)
        durationSeconds      = $regressionDuration
        error                = $regressionError
        exitCode             = if ($regressionRun) { $regressionRun.ExitCode } else { $null }
        bailOutCode          = if ($regressionRun) { $regressionRun.BailOutCode } else { $null }
        unsupportedOptionHits = if ($regressionRun) { $regressionRun.UnsupportedOptionHits } else { 0 }
        logPath              = $regressionLog
        session              = if ($regressionRun) { $regressionRun.SessionTelemetry } else { $null }
        resultPath           = $regressionResultPath
    }
}

$runnerTelemetry.suite = [ordered]@{
    totalPlansDiscovered = $evalPlans.Count
    executedPlans        = $summary.Count
    suiteBailOut         = $suiteBailOut
    suiteBailOutCode     = $suiteBailOutCode
    suiteBailOutReason   = $suiteBailOutReason
    resultDestination    = $resultDest
    workspaceName        = $workspaceName
    workspaceId          = $workspaceId
}
$runnerTelemetry.generatedAt = (Get-Date).ToString("o")
$runnerTelemetry | ConvertTo-Json -Depth 20 | Set-Content -Path $telemetryPath -Encoding UTF8
Write-Host "Telemetry written to: $telemetryPath"

# ---------------------------------------------------------------------------
# Workspace cleanup — delete if no suite bail-out
# ---------------------------------------------------------------------------
if (-not $suiteBailOut) {
    Write-Host "`n--- Deleting eval workspace: $workspaceName ($workspaceId) ---"
    try {
        # Refresh token in case the run was long
        $token = (az account get-access-token --resource https://api.fabric.microsoft.com --query accessToken -o tsv)
        $headers = @{ "Authorization" = "Bearer $token"; "Content-Type" = "application/json" }
        Invoke-RestMethod -Uri "$fabricApi/workspaces/$workspaceId" -Headers $headers -Method Delete
        Write-Host "  Workspace deleted."
    }
    catch {
        Write-Warning "  Failed to delete workspace: $_"
        Write-Warning "  Clean up manually: $workspaceName ($workspaceId)"
    }
}
else {
    Write-Warning "Suite bailed out — workspace preserved for investigation: $workspaceName ($workspaceId)"
}

if ($suiteBailOut) {
    Write-Error "${suiteBailOutCode}: $suiteBailOutReason"
    exit 10
}
