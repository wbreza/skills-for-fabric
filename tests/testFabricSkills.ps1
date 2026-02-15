param(
    [Parameter(Mandatory = $false)]
    [string]$directoryPath
)

$ErrorActionPreference = "Stop"

# Resolve the repository root (script lives under tests/)
$repoRoot = Split-Path -Parent $PSScriptRoot

# Step 1-2: If directoryPath not provided, create a GUID-named temp directory
if (-not $directoryPath) {
    $guid = [System.Guid]::NewGuid().ToString()
    $directoryPath = Join-Path ([System.IO.Path]::GetTempPath()) $guid
    New-Item -ItemType Directory -Path $directoryPath -Force | Out-Null
    Write-Host "Created temp directory: $directoryPath"
}
else {
    if (-not (Test-Path $directoryPath)) {
        New-Item -ItemType Directory -Path $directoryPath -Force | Out-Null
    }
}

# Step 3: Create .github directory and copy skills + common (excluding check-updates)
$githubDir = Join-Path $directoryPath ".github"
New-Item -ItemType Directory -Path $githubDir -Force | Out-Null

$skillsSrc = Join-Path $repoRoot "skills"
$skillsDst = Join-Path $githubDir "skills"
Copy-Item -Path $skillsSrc -Destination $skillsDst -Recurse -Force

$checkUpdatesDir = Join-Path $skillsDst "check-updates"
if (Test-Path $checkUpdatesDir) {
    Remove-Item -Path $checkUpdatesDir -Recurse -Force
}

$commonSrc = Join-Path $repoRoot "common"
$commonDst = Join-Path $githubDir "common"
Copy-Item -Path $commonSrc -Destination $commonDst -Recurse -Force

Write-Host "Copied skills and common directories to: $githubDir"

# Step 4: Switch current directory to directoryPath
Push-Location $directoryPath
try {
    # Step 5: Read tests.json and run each test
    $testsJsonPath = Join-Path $repoRoot "tests" "tests.json"
    if (-not (Test-Path $testsJsonPath)) {
        Write-Error "tests.json not found at: $testsJsonPath"
        return
    }

    $tests = Get-Content $testsJsonPath -Raw | ConvertFrom-Json
    $results = @()
    $dtFormat = "yyyy-MM-dd HH:mm:ss.fff"
    $allTestsStart = Get-Date

    foreach ($test in $tests) {
        $testName = $test.name
        $safeName = $testName -replace '[^a-zA-Z0-9_-]', '_'
        $outputFile = Join-Path $directoryPath "${safeName}_output.txt"

        Write-Host ""
        Write-Host "=== Running test: $testName ===" -ForegroundColor Cyan
        $testStart = Get-Date
        Write-Host -NoNewline "  Starting test: $($testStart.ToString($dtFormat)) ..."

        # Run copilot as a separate process, capturing all output
        try {
            & copilot --yolo -p "$($test.prompt)" 2>&1 | Out-File -FilePath $outputFile -Encoding UTF8
        }
        catch {
            Write-Host "  WARNING: copilot process returned an error: $_" -ForegroundColor Yellow
        }

        $testEnd = Get-Date
        $testDuration = ($testEnd - $testStart).TotalSeconds
        Write-Host " finished: $($testEnd.ToString($dtFormat)) duration: $([math]::Round($testDuration, 1)) s"

        # Read the output
        $output = ""
        if (Test-Path $outputFile) {
            $output = Get-Content $outputFile -Raw -ErrorAction SilentlyContinue
            if (-not $output) { $output = "" }
        }

        # Check expected skills were activated
        $allSkillsFound = $true
        foreach ($skill in $test.expectedSkills) {
            if ($output -notmatch [regex]::Escape($skill)) {
                $allSkillsFound = $false
                Write-Host "  MISSING skill: $skill" -ForegroundColor Yellow
            }
            else {
                Write-Host "  Found skill: $skill" -ForegroundColor Green
            }
        }

        # Check expected results appear in the output
        $allResultsFound = $true
        foreach ($expected in $test.expectedResults) {
            if ($output -notmatch [regex]::Escape($expected)) {
                $allResultsFound = $false
                Write-Host "  MISSING result: $expected" -ForegroundColor Yellow
            }
            else {
                Write-Host "  Found result: $expected" -ForegroundColor Green
            }
        }

        $passed = if ($allSkillsFound -and $allResultsFound) { "Y" } else { "N" }
        $color = if ($passed -eq "Y") { "Green" } else { "Red" }
        Write-Host "  Test result: $passed" -ForegroundColor $color

        $results += @{
            name   = $testName
            passed = $passed
        }
    }

    # Save results to testsResults.json
    $resultsPath = Join-Path $directoryPath "testsResults.json"
    $results | ConvertTo-Json -Depth 10 | Set-Content $resultsPath -Encoding UTF8

    $allTestsEnd = Get-Date
    $allTestsDuration = ($allTestsEnd - $allTestsStart).TotalSeconds

    Write-Host ""
    Write-Host "==============================" -ForegroundColor Cyan
    Write-Host "Tests started: $($allTestsStart.ToString($dtFormat)) tests finished: $($allTestsEnd.ToString($dtFormat)) duration: $([math]::Round($allTestsDuration, 1)) s"
    $passedCount = @($results | Where-Object { $_.passed -eq "Y" }).Count
    $totalCount = $results.Count
    Write-Host "Tests passed: $passedCount / $totalCount" -ForegroundColor $(if ($passedCount -eq $totalCount) { "Green" } else { "Yellow" })
    Write-Host "Results saved to: $resultsPath" -ForegroundColor Green
    Write-Host "Test directory: $directoryPath"
}
finally {
    Pop-Location
}
