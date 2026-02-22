param(
    [Parameter(Mandatory = $false)]
    [string]$TestFolder,
    [Parameter(Mandatory = $false)]
    [string]$Prompt = "Run all the evals inside the FabricCLITest workspace and output the result in a .md file"
)

$ErrorActionPreference = "Stop"

# Resolve the repository root (script lives under tests/)
$evalSource = Join-Path $PSScriptRoot "full-eval-tests"

# Resolve the repository root (script lives under tests/)
$repoRoot = Split-Path -Parent $PSScriptRoot

# Create or resolve TestFolder
if (-not $TestFolder) {
    $guid = [System.Guid]::NewGuid().ToString()
    $TestFolder = Join-Path ([System.IO.Path]::GetTempPath()) $guid
}

if (-not (Test-Path $TestFolder)) {
    New-Item -ItemType Directory -Path $TestFolder -Force | Out-Null
}

Write-Host "Test folder: $TestFolder"
Write-Host "Prompt: $Prompt"


# Clean the test folder before copying eval data
Get-ChildItem -Path $TestFolder -Recurse -Force | Remove-Item -Recurse -Force

# Copy eval framework content into the test folder
Copy-Item -Path (Join-Path $evalSource "*") -Destination $TestFolder -Recurse -Force
Write-Host "Copied eval framework to: $TestFolder"

# Reinstall the local plugin
copilot plugin marketplace remove fabric-skills-marketplace --force
copilot plugin marketplace add $repoRoot
copilot plugin install fabric-skills@fabric-skills-marketplace



# Run copilot from inside the test folder
Push-Location $TestFolder
try {
    # $outputFile = Join-Path $TestFolder "eval_output.txt"

    $testStart = Get-Date
    # $lines = @()
    $errorMsg = $null

    # Run copilot as a separate process, capturing all output
    try {
        & copilot --yolo -p "$Prompt"
    }
    catch {
        $errorMsg = $_.ToString()
    }

    $testEnd = Get-Date
    $testDuration = ($testEnd - $testStart).TotalSeconds

    $startText = "  Test finished. Duration: $([math]::Round($testDuration, 1)) s"
    $lines += @{ Text = $startText; Color = "White" }
    if ($errorMsg) {
        $lines += @{ Text = "  WARNING: copilot process returned an error: $errorMsg"; Color = "Yellow" }
    }
    Write-Host $lines

    # Copy result markdown files back to the checked-in result folder
    $resultDest = Join-Path $evalSource "result"
    if (-not (Test-Path $resultDest)) {
        New-Item -ItemType Directory -Path $resultDest -Force | Out-Null
    }
    $mdFiles = Get-ChildItem -Path $TestFolder -Filter "*.md" -File | Where-Object { $_.Name -ne "README.md" }
    if ($mdFiles) {
        foreach ($f in $mdFiles) {
            Copy-Item -Path $f.FullName -Destination $resultDest -Force
        }
        Write-Host "Copied $($mdFiles.Count) result file(s) to: $resultDest"
    }
    else {
        Write-Host "No result markdown files found to copy."
    }
    
}
finally {
    Pop-Location
}


## Check for regressions

$regressionsPrompt = "Check if a previous set of results is available at this URL: https://github.com/gim-home/FabricSkills/blob/main/tests/full-eval-tests/result/eval-results.md
If not, you are done (this is the first run).
Compare the local eval-results.md (inside full-eval-tests/result) with the remote one.
Summarize the comparison results: is this run better than the checked in run? Are there any regressions? If so, highlight them. Did the pass rate increase, decrease or stayed the same?
Write the regression analysis into full-eval-tests/result/regression_analysis.md"
try {
    # $outputFile = Join-Path $TestFolder "eval_output.txt"

    $testStart = Get-Date
    # $lines = @()
    $errorMsg = $null

    # Run copilot as a separate process, capturing all output
    try {
        & copilot --yolo -p "$regressionsPrompt"
    }
    catch {
        $errorMsg = $_.ToString()
    }

    $testEnd = Get-Date
    $testDuration = ($testEnd - $testStart).TotalSeconds

    $startText = "  Regression analysis finished. Duration: $([math]::Round($testDuration, 1)) s"
    $lines += @{ Text = $startText; Color = "White" }
    if ($errorMsg) {
        $lines += @{ Text = "  WARNING: copilot process returned an error: $errorMsg"; Color = "Yellow" }
    }
    
}
finally {
    Pop-Location
}
