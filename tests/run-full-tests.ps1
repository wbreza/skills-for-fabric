param(
    [Parameter(Mandatory = $false)]
    [string]$TestFolder,
    [Parameter(Mandatory = $false)]
    [switch]$SkipCleanup
)

$ErrorActionPreference = "Stop"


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

    $sessionId = [System.Guid]::NewGuid().ToString()
    $sessionPath = Join-Path (Get-CopilotSessionStateRoot) $sessionId

    if (Test-Path $LogPath) {
        Remove-Item -Path $LogPath -Force
    }

    $job = Start-Job -ScriptBlock {
        param($PromptArg, $WorkingDirectoryArg, $LogPathArg, $SessionIdArg)

        Set-Location $WorkingDirectoryArg
        # Use an explicit session ID so the runner can read the exact Copilot
        # session log afterward. The CLI creates or resumes the session with
        # this ID, which makes telemetry lookup deterministic.
        & copilot --yolo --resume=$SessionIdArg -p $PromptArg 2>&1 | Tee-Object -FilePath $LogPathArg -Append

        [PSCustomObject]@{
            __copilot_exit_code = if ($LASTEXITCODE -ne $null) { [int]$LASTEXITCODE } else { 0 }
        }
    } -ArgumentList $Prompt, $WorkingDirectory, $LogPath, $sessionId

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
                $sessionTelemetry = Get-CopilotSessionTelemetry -SessionId $sessionId -MaxWaitSeconds 5
                return [PSCustomObject]@{
                    ExitCode              = 998
                    UnsupportedOptionHits = $unsupportedCount
                    BailedOut             = $true
                    BailOutCode           = $detectedCode
                    Context               = $Context
                    SessionId             = $sessionId
                    SessionPath           = $sessionPath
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

    $sessionTelemetry = Get-CopilotSessionTelemetry -SessionId $sessionId -MaxWaitSeconds 10

    return [PSCustomObject]@{
        ExitCode              = $jobExitCode
        UnsupportedOptionHits = $unsupportedCount
        BailedOut             = $false
        BailOutCode           = $null
        Context               = $Context
        SessionId             = $sessionId
        SessionPath           = $sessionPath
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

Write-Host "========================================="
Write-Host "  Full Eval Runner"
Write-Host "========================================="
Write-Host "  Test folder: $TestFolder"
Write-Host "========================================="

# Clean and copy eval framework
Get-ChildItem -Path $TestFolder -Recurse -Force | Remove-Item -Recurse -Force
Copy-Item -Path (Join-Path $evalSource "*") -Destination $TestFolder -Recurse -Force
Write-Host "Copied eval framework to: $TestFolder"

# Reinstall the local plugin
copilot plugin marketplace remove fabric-collection --force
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
Follow plan/00-overview.md and execute Phase 0.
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
    }
    cleanup       = $cleanupTelemetry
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

foreach ($plan in $evalPlans) {
    $planName = $plan.BaseName            # e.g. "eval-medallion"
    $planRelPath = $plan.FullName.Replace($TestFolder, "").TrimStart("\", "/")

    Write-Host "`n=========================================`n"
    Write-Host "  Running: $planName"
    Write-Host "  Plan:    $planRelPath"
    Write-Host "`n=========================================`n"

    # Execute plan according to canonical rules in 00-overview.md
    $skillPrompt = @"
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

    # Copy any result .md files produced
    $mdFiles = Get-ChildItem -Path $TestFolder -Filter "*-results.md" -File 2>$null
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
}
$runnerTelemetry.generatedAt = (Get-Date).ToString("o")
$runnerTelemetry | ConvertTo-Json -Depth 20 | Set-Content -Path $telemetryPath -Encoding UTF8
Write-Host "Telemetry written to: $telemetryPath"

if ($suiteBailOut) {
    Write-Error "${suiteBailOutCode}: $suiteBailOutReason"
    exit 10
}
