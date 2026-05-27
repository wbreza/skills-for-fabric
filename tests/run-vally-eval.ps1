<#
.SYNOPSIS
    Run Vally evaluations for skills-for-fabric with workspace substitution.

.DESCRIPTION
    Automates the local Vally eval workflow:
    1. Checks Node >= 22 is available
    2. Substitutes {{WORKSPACE}} placeholders in eval.yaml files
    3. Stages substituted copies to tests/.vally-staging/ (gitignored)
    4. Invokes npx @microsoft/vally-cli eval

.PARAMETER Workspace
    The Fabric workspace name to substitute into prompts. If not provided,
    prompts for it interactively.

.PARAMETER Skill
    Run only the eval for a specific skill (directory name under tests/evals/).
    Example: -Skill eventhouse-consumption-cli

.PARAMETER Suite
    Run a named suite from .vally.yaml (e.g., smoke, consumption, authoring, operations).
    Ignored if -Skill is specified.

.PARAMETER Runs
    Number of trials per stimulus. Default: 5.

.PARAMETER DryRun
    Only stage files (substitute {{WORKSPACE}}) without running Vally. Useful
    for inspecting the staged eval.yaml before spending tokens.

.PARAMETER SkillDir
    Override the skill discovery root. Use for composition matrix tests where
    you want to limit which skills are loaded. Path relative to repo root.

.EXAMPLE
    .\tests\run-vally-eval.ps1 -Workspace "skills-for-fabric-test-20260524" -Skill eventhouse-consumption-cli -Runs 3

.EXAMPLE
    .\tests\run-vally-eval.ps1 -Workspace "skills-for-fabric-test-20260524" -Suite smoke -Runs 1

.EXAMPLE
    .\tests\run-vally-eval.ps1 -Workspace "skills-for-fabric-test-20260524" -DryRun
#>

[CmdletBinding()]
param(
    [Parameter(Mandatory = $false)]
    [string]$Workspace,

    [Parameter(Mandatory = $false)]
    [string]$Skill,

    [Parameter(Mandatory = $false)]
    [string]$Suite,

    [Parameter(Mandatory = $false)]
    [int]$Runs = 5,

    [Parameter(Mandatory = $false)]
    [switch]$DryRun,

    [Parameter(Mandatory = $false)]
    [string]$SkillDir
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$gitRoot = git rev-parse --show-toplevel 2>$null
if ($gitRoot) {
    $RepoRoot = Convert-Path $gitRoot
} else {
    $RepoRoot = Split-Path -Parent $PSScriptRoot
}

# --- Step 1: Node version check ---
$nodeVersion = (node --version 2>$null)
if (-not $nodeVersion) {
    Write-Error "Node.js not found. Install Node 22+ (fnm install 22 && fnm use 22)."
    exit 1
}
$major = [int]($nodeVersion -replace '^v(\d+)\..*', '$1')
if ($major -lt 22) {
    Write-Error "Node $nodeVersion found but Node 22+ required (copilot-sdk needs Promise.withResolvers). Use: fnm use 22"
    exit 1
}
Write-Host "[OK] Node $nodeVersion" -ForegroundColor Green

# --- Step 2: Workspace ---
if (-not $Workspace) {
    $Workspace = Read-Host "Enter Fabric workspace name (e.g., skills-for-fabric-test-YYYYMMDD-HHmmss)"
    if (-not $Workspace) {
        Write-Error "Workspace name is required."
        exit 1
    }
}
Write-Host "[OK] Workspace: $Workspace" -ForegroundColor Green

# --- Step 3: Discover eval.yaml files ---
$evalsDir = Join-Path (Join-Path $RepoRoot "tests") "evals"
$stagingDir = Join-Path (Join-Path $RepoRoot "tests") ".vally-staging"

if ($Skill) {
    $evalFiles = @(Get-ChildItem -Path (Join-Path $evalsDir $Skill) -Filter "eval.yaml" -ErrorAction Stop)
    if ($evalFiles.Count -eq 0) {
        Write-Error "No eval.yaml found for skill '$Skill' at $evalsDir\$Skill\"
        exit 1
    }
} else {
    $evalFiles = @(Get-ChildItem -Path $evalsDir -Recurse -Filter "eval.yaml")
    if ($evalFiles.Count -eq 0) {
        Write-Error "No eval.yaml files found under $evalsDir"
        exit 1
    }
}
Write-Host "[OK] Found $($evalFiles.Count) eval.yaml file(s)" -ForegroundColor Green

# --- Step 4: Stage with {{WORKSPACE}} substitution ---
if (Test-Path $stagingDir) {
    Remove-Item -Recurse -Force $stagingDir
}

$stagedFiles = @()
foreach ($evalFile in $evalFiles) {
    $relativePath = $evalFile.FullName.Substring($evalsDir.Length + 1)
    $destPath = Join-Path $stagingDir $relativePath
    $destDir = Split-Path -Parent $destPath

    New-Item -ItemType Directory -Path $destDir -Force | Out-Null

    $content = Get-Content $evalFile.FullName -Raw -Encoding utf8
    $substituted = $content.Replace('{{WORKSPACE}}', $Workspace)
    [System.IO.File]::WriteAllText($destPath, $substituted, [System.Text.UTF8Encoding]::new($false))

    $stagedFiles += $destPath
}
Write-Host "[OK] Staged $($stagedFiles.Count) file(s) to tests/.vally-staging/" -ForegroundColor Green

if ($DryRun) {
    Write-Host "`n[DRY RUN] Staging complete. Inspect files at:" -ForegroundColor Yellow
    foreach ($f in $stagedFiles) {
        Write-Host "  $f" -ForegroundColor Gray
    }
    exit 0
}

# --- Step 5: Build vally command ---
$vallyVersion = "@microsoft/vally-cli@0.5.0"
$baseArgs = @("--yes", $vallyVersion, "eval")

if ($Skill) {
    # Single skill mode: pass --eval-spec directly
    $baseArgs += "--eval-spec"
    $baseArgs += $stagedFiles[0]
} else {
    # All mode: pass each staged eval.yaml as a separate --eval-spec
    foreach ($staged in $stagedFiles) {
        $baseArgs += "--eval-spec"
        $baseArgs += $staged
    }
    if ($Suite) {
        $baseArgs += "--suite"
        $baseArgs += $Suite
    }
}

$baseArgs += "--runs"
$baseArgs += $Runs.ToString()

if ($SkillDir) {
    $skillDirPath = Join-Path $RepoRoot $SkillDir
    if (-not (Test-Path $skillDirPath)) {
        Write-Error "SkillDir not found: $skillDirPath"
        exit 1
    }
    $baseArgs += "--skill-dir"
    $baseArgs += $skillDirPath
}

# --- Step 6: Execute ---
Write-Host "`n[RUN] npx $($baseArgs -join ' ')" -ForegroundColor Cyan
Write-Host "      Runs: $Runs | Model: claude-sonnet-4.6 | Timeout: 10m per trial" -ForegroundColor Gray
Write-Host ""

& npx @baseArgs

$exitCode = $LASTEXITCODE
if ($exitCode -ne 0) {
    Write-Warning "Vally exited with code $exitCode"
}

Write-Host "`n[DONE] Results at: tests/.vally-results/" -ForegroundColor Green
exit $exitCode
