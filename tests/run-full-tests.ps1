param(
    [Parameter(Mandatory = $false)]
    [string]$TestFolder
)

$ErrorActionPreference = "Stop"

# Suppress Node.js deprecation warnings that leak from copilot internals
$env:NODE_NO_WARNINGS = "1"

# Resolve paths
$evalSource = Join-Path $PSScriptRoot "full-eval-tests"
$repoRoot   = Split-Path -Parent $PSScriptRoot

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
copilot plugin marketplace remove fabric-skills-marketplace --force
copilot plugin marketplace add $repoRoot
copilot plugin install fabric-skills@fabric-skills-marketplace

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
Write-Host "`n--- Phase 0: Workspace Cleanup ---"
$cleanupPrompt = @"
Follow plan/00-overview.md and execute Phase 0.
"@
Push-Location $TestFolder
try { & copilot --yolo -p $cleanupPrompt }
catch { Write-Warning "Cleanup error: $_" }
finally { Pop-Location }

# ---------------------------------------------------------------------------
# Result folder
# ---------------------------------------------------------------------------
$resultDest = Join-Path $evalSource "result"
if (-not (Test-Path $resultDest)) {
    New-Item -ItemType Directory -Path $resultDest -Force | Out-Null
}

# ---------------------------------------------------------------------------
# Run each eval plan as a SEPARATE copilot session
# ---------------------------------------------------------------------------
$summary = @()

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
"@

    $testStart = Get-Date
    $errorMsg  = $null

    Push-Location $TestFolder
    try {
        & copilot --yolo -p $skillPrompt
    }
    catch {
        $errorMsg = $_.ToString()
    }
    finally {
        Pop-Location
    }

    $testDuration = ((Get-Date) - $testStart).TotalSeconds
    Write-Host "  Finished: $planName — Duration: $([math]::Round($testDuration, 1)) s"
    if ($errorMsg) {
        Write-Warning "  $planName error: $errorMsg"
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
Write-Host "`n--- Generating merged summary ---"

# Build the list of individual result files that were produced
$resultFiles = Get-ChildItem -Path $resultDest -Filter "eval-*-results.md" -File `
    | Where-Object { $_.Name -ne "eval-results.md" }

if ($resultFiles.Count -gt 0) {
    $summaryPrompt = @"
Follow plan/00-overview.md and generate the merged summary in full-eval-tests/result/eval-results.md.
"@

    Push-Location $TestFolder
    try {
        & copilot --yolo -p $summaryPrompt
    }
    catch {
        Write-Warning "Summary generation error: $_"
    }
    finally {
        Pop-Location
    }

    # Copy the generated summary back (copilot writes into $TestFolder's copy)
    $summaryFile = Join-Path $TestFolder "full-eval-tests" "result" "eval-results.md"
    if (Test-Path $summaryFile) {
        Copy-Item -Path $summaryFile -Destination $resultDest -Force
        Write-Host "Merged summary: $resultDest\eval-results.md"
    }
    # Also check if copilot wrote it directly in the TestFolder root
    $summaryFileAlt = Get-ChildItem -Path $TestFolder -Filter "eval-results.md" -File 2>$null | Select-Object -First 1
    if ($summaryFileAlt -and $summaryFileAlt.FullName -ne $summaryFile) {
        Copy-Item -Path $summaryFileAlt.FullName -Destination $resultDest -Force
        Write-Host "Merged summary (alt): $resultDest\eval-results.md"
    }
}
else {
    Write-Warning "No individual result files found to summarize."
}

# ---------------------------------------------------------------------------
# Regression analysis
# ---------------------------------------------------------------------------
Write-Host "`n--- Regression Analysis ---"
$regressionsPrompt = @"
Follow plan/00-overview.md and generate full-eval-tests/result/regression_analysis.md.
"@
Push-Location $TestFolder
try {
    & copilot --yolo -p $regressionsPrompt
}
catch {
    Write-Warning "Regression analysis error: $_"
}
finally {
    Pop-Location
}

# Copy regression analysis back
$regressionFile = Get-ChildItem -Path $TestFolder -Filter "regression_analysis.md" -Recurse -File 2>$null | Select-Object -First 1
if ($regressionFile) {
    Copy-Item -Path $regressionFile.FullName -Destination $resultDest -Force
    Write-Host "Regression analysis: $resultDest\regression_analysis.md"
}
