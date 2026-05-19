param(
    [Parameter(Mandatory = $false)]
    [string]$directoryPath,
    [Parameter(Mandatory = $false)]
    [string]$testName,
    [Parameter(Mandatory = $false)]
    [string]$workspace,
    [Parameter(Mandatory = $false)]
    [int]$timeoutSeconds = 300,
    [Parameter(Mandatory = $false)]
    [int]$throttleLimit = 10,
    [Parameter(Mandatory = $false)]
    [string]$model = "claude-sonnet-4.5"
)

$ErrorActionPreference = "Stop"

# Load Copilot session telemetry helper (for per-test token usage capture).
. (Join-Path $PSScriptRoot "copilot-session-telemetry.ps1")

# Validate -throttleLimit. A value < 1 makes the parallel-jobs throttling loop
# (`while ... -ge $throttleLimit`) never progress and the run hangs indefinitely.
if ($throttleLimit -lt 1) {
    Write-Error "-throttleLimit must be >= 1 (got '$throttleLimit'). Use 1 for serial execution; 10 is the default."
    return
}

# Resolve the repository root (script lives under tests/)
$repoRoot = Split-Path -Parent $PSScriptRoot

# Validate that build_plugins.py has been run (materializes skills into plugin directories)
$pluginSkillsDir = Join-Path $repoRoot "plugins" "fabric-skills" "skills"
if (-not (Test-Path $pluginSkillsDir)) {
    Write-Host "ERROR: Plugin skills not materialized. Run 'python build/build_plugins.py' first." -ForegroundColor Red
    Write-Host "  Expected directory not found: $pluginSkillsDir" -ForegroundColor Red
    Write-Error "build_plugins.py must be run before executing tests."
    return
}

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
# Step 3 : Reinstall the local plugin (remove only if already registered)
$marketplaceList = copilot plugin marketplace list 2>&1 | Out-String
if ($marketplaceList -match 'fabric-collection') {
    copilot plugin marketplace remove fabric-collection --force
}
copilot plugin marketplace add $repoRoot
copilot plugin install fabric-skills@fabric-collection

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
    if ($testName -and $testName -ne 'all') {
        # Support comma-separated names: "a,b,c" runs just a, b, and c.
        $requested = $testName -split ',' | ForEach-Object { $_.Trim() } | Where-Object { $_ }
        $tests = @($tests | Where-Object { $requested -contains $_.name })
        if ($tests.Count -eq 0) {
            Write-Error "No tests in tests.json matched -testName '$testName' (parsed as: $($requested -join ', '))"
            return
        }
        $missing = @($requested | Where-Object { $_ -notin ($tests.name) })
        if ($missing.Count -gt 0) {
            Write-Warning "Requested tests not found in tests.json (will be skipped): $($missing -join ', ')"
        }
        Write-Host "Running $($tests.Count) test(s): $((@($tests).name) -join ', ')" -ForegroundColor Cyan
    } else {
        Write-Host "Running all $($tests.Count) tests from tests.json" -ForegroundColor Cyan
    }

    # Resolve workspace name and ID for {{WORKSPACE}} / {{WORKSPACE_ID}} substitution
    $resolvedWorkspace = $workspace
    $resolvedWorkspaceId = $null
    $lastSetupPath = Join-Path $repoRoot "tests" "testdata" "last_setup.json"
    if (Test-Path $lastSetupPath) {
        $setupInfo = Get-Content $lastSetupPath -Raw | ConvertFrom-Json
        $resolvedWorkspaceId = $setupInfo.workspace_id
        if (-not $resolvedWorkspace) {
            $resolvedWorkspace = $setupInfo.workspace_name
        }
        Write-Host "Using workspace: $resolvedWorkspace (ID: $resolvedWorkspaceId)" -ForegroundColor Cyan
    }
    if (-not $resolvedWorkspace -and $env:FABRIC_TEST_WORKSPACE_NAME) {
        $resolvedWorkspace = $env:FABRIC_TEST_WORKSPACE_NAME
        Write-Host "Using workspace from env FABRIC_TEST_WORKSPACE_NAME: $resolvedWorkspace" -ForegroundColor Cyan
    }
    if (-not $resolvedWorkspace) {
        Write-Warning "No workspace specified. Tests with {{WORKSPACE}} placeholder will use it literally."
        Write-Warning "Provide -workspace, set FABRIC_TEST_WORKSPACE_NAME, or run setup_test_env.py first."
    }
    $dtFormat = "yyyy-MM-dd HH:mm:ss.fff"
    $allTestsStart = Get-Date
    Write-Host "Parallel throttle limit: $throttleLimit (concurrent copilot processes)" -ForegroundColor Cyan
    # Pass the path to copilot-session-telemetry.ps1 into each thread job so the
    # job can re-dot-source it in its own runspace.
    $telemetryHelperPath = Join-Path $PSScriptRoot "copilot-session-telemetry.ps1"

    # Thread-safe collections for results and output
    $resultsBag = [System.Collections.Concurrent.ConcurrentBag[hashtable]]::new()
    $outputLock = [object]::new()

    # Launch all tests in parallel using thread jobs with throttling
    $jobs = @()
    foreach ($test in $tests) {
        $currentTestName = $test.name
        $safeName = $currentTestName -replace '[^a-zA-Z0-9_-]', '_'
        $outputFile = Join-Path $directoryPath "${safeName}_output.txt"
        $prompt = $test.prompt
        if ($resolvedWorkspace) {
            $prompt = $prompt -replace '{{WORKSPACE}}', $resolvedWorkspace
        }
        if ($resolvedWorkspaceId) {
            $prompt = $prompt -replace '{{WORKSPACE_ID}}', $resolvedWorkspaceId
        }
        # Instruct the agent to use 'az rest' (Azure CLI) for authentication, not PowerShell Az module
        $prompt += " IMPORTANT: For authentication, use 'az rest' with '--resource https://api.fabric.microsoft.com' (Azure CLI). Do NOT use Get-AzAccessToken or the PowerShell Az module."
        $expectedSkills = $test.expectedSkills
        $expectedResults = @($test.expectedResults | ForEach-Object {
            $r = $_
            if ($resolvedWorkspaceId) { $r = $r -replace '{{WORKSPACE_ID}}', $resolvedWorkspaceId }
            $r
        })
        $flakyIssue = if ($test.flaky) { $test.flaky.githubIssue } else { $null }

        # Wait if we've hit the throttle limit
        while (@($jobs | Where-Object { $_.State -eq 'Running' }).Count -ge $throttleLimit) {
            Start-Sleep -Milliseconds 200
        }

        $job = Start-ThreadJob -ScriptBlock {
            param($testName, $prompt, $outputFile, $expectedSkills, $expectedResults, $dtFormat, $dirPath, $timeoutSeconds, $flakyIssue, $model, $telemetryHelperPath)

            $testStart = Get-Date
            $lines = @()
            $errorMsg = $null
            $timedOut = $false

            # Generate a deterministic session ID per test so the runner can
            # read the exact Copilot session events.jsonl after completion to
            # capture token usage. Pattern borrowed from
            # tests/run-full-tests.ps1::Invoke-CopilotMonitored which uses
            # `--resume=<guid>` to pin the session ID.
            $sessionId = [System.Guid]::NewGuid().ToString()

            # Run copilot as a separate process with a timeout.
            # --model pins the AI model so CI runs are reproducible and comparable across runs.
            # --resume=<id> pins the session ID so per-test telemetry can be read back.
            $modelFlag = if ([string]::IsNullOrWhiteSpace($model)) { "" } else { "--model `"$model`" " }
            try {
                $proc = Start-Process -FilePath "cmd.exe" `
                    -ArgumentList "/c", "copilot --yolo --resume=$sessionId $modelFlag-p `"$prompt`" > `"$outputFile`" 2>&1" `
                    -NoNewWindow -PassThru
                if (-not $proc.WaitForExit($timeoutSeconds * 1000)) {
                    $timedOut = $true
                    # Kill the entire process tree (cmd.exe + child copilot/node)
                    try { & taskkill /T /F /PID $proc.Id 2>&1 | Out-Null } catch {}
                    $errorMsg = "TIMEOUT: test exceeded ${timeoutSeconds}s limit"
                }
            }
            catch {
                $errorMsg = $_.ToString()
            }

            $testEnd = Get-Date
            $testDuration = ($testEnd - $testStart).TotalSeconds

            # Read the output
            $output = ""
            if (Test-Path $outputFile) {
                $output = Get-Content $outputFile -Raw -ErrorAction SilentlyContinue
                if (-not $output) { $output = "" }
            }

            # Build the display lines as structured objects (text + color)
            $lines += @{ Text = ""; Color = "White" }
            $lines += @{ Text = "=== Running test: $testName ==="; Color = "Cyan" }
            $startText = "  Starting test: $($testStart.ToString($dtFormat)) ... finished: $($testEnd.ToString($dtFormat)) duration: $([math]::Round($testDuration, 1)) s"
            $lines += @{ Text = $startText; Color = "White" }

            if ($errorMsg) {
                $lines += @{ Text = "  WARNING: copilot process returned an error: $errorMsg"; Color = "Yellow" }
            }

            # If timed out, mark as failed immediately
            if ($timedOut) {
                if ($flakyIssue) {
                    $lines += @{ Text = "  Test result: F (TIMEOUT — KNOWN FLAKY: $flakyIssue)"; Color = "Yellow" }
                    return @{
                        TestName   = $testName
                        Passed     = "F"
                        FlakyIssue = $flakyIssue
                        Lines      = $lines
                    }
                }
                $lines += @{ Text = "  Test result: N (TIMEOUT)"; Color = "Red" }
                return @{
                    TestName = $testName
                    Passed   = "N"
                    Lines    = $lines
                }
            }

            # Check expected skills
            $allSkillsFound = $true
            foreach ($skill in $expectedSkills) {
                if ($output -notmatch [regex]::Escape($skill)) {
                    $allSkillsFound = $false
                    $lines += @{ Text = "  MISSING skill: $skill"; Color = "Yellow" }
                }
                else {
                    $lines += @{ Text = "  Found skill: $skill"; Color = "Green" }
                }
            }

            # Check expected results
            $allResultsFound = $true
            foreach ($expected in $expectedResults) {
                if ($output -notmatch [regex]::Escape($expected)) {
                    $allResultsFound = $false
                    $lines += @{ Text = "  MISSING result: $expected"; Color = "Yellow" }
                }
                else {
                    $lines += @{ Text = "  Found result: $expected"; Color = "Green" }
                }
            }

            $passed = if ($allSkillsFound -and $allResultsFound) { "Y" } else { "N" }

            # If test failed but is marked flaky, downgrade to "F" (flaky failure)
            if ($passed -eq "N" -and $flakyIssue) {
                $passed = "F"
                $lines += @{ Text = "  KNOWN FLAKY — tracked at: $flakyIssue"; Color = "Yellow" }
            }
            elseif ($passed -eq "Y" -and $flakyIssue) {
                $lines += @{ Text = "  NOTE: test is marked flaky but passed this run ($flakyIssue)"; Color = "DarkYellow" }
            }

            $resultColor = switch ($passed) { "Y" { "Green" } "F" { "Yellow" } default { "Red" } }
            $lines += @{ Text = "  Test result: $passed"; Color = $resultColor }

            # Best-effort: read Copilot session telemetry for per-test token
            # usage. Re-dot-source the helper inside the thread job (each
            # ThreadJob has its own runspace).
            $tokenUsage = $null
            try {
                if ($telemetryHelperPath -and (Test-Path $telemetryHelperPath)) {
                    . $telemetryHelperPath
                    $telemetry = Get-CopilotSessionTelemetry -SessionId $sessionId -MaxWaitSeconds 5
                    if ($telemetry -and $telemetry.found -and $telemetry.tokenUsage) {
                        $tu = $telemetry.tokenUsage
                        # session-shutdown event records cumulative totals.
                        # Map to the schema's token-summary.jsonl field names
                        # (inputTokens/outputTokens/cacheReadTokens/cacheWriteTokens).
                        # The Copilot CLI shutdown event uses different names;
                        # see tests/copilot-session-telemetry.ps1 for the raw
                        # shape. We map conservatively: input = systemTokens +
                        # conversationTokens + toolDefinitionsTokens (the
                        # prompt-side budget), output = currentTokens minus the
                        # prompt-side (rough; CLI doesn't break down completion
                        # tokens explicitly), cache counters default to 0 when
                        # the shutdown event doesn't carry them.
                        $inputTokens  = 0
                        $outputTokens = 0
                        if ($null -ne $tu.systemTokens)          { $inputTokens += [int]$tu.systemTokens }
                        if ($null -ne $tu.conversationTokens)    { $inputTokens += [int]$tu.conversationTokens }
                        if ($null -ne $tu.toolDefinitionsTokens) { $inputTokens += [int]$tu.toolDefinitionsTokens }
                        if ($null -ne $tu.currentTokens) {
                            $outputTokens = [Math]::Max(0, [int]$tu.currentTokens - $inputTokens)
                        }
                        $tokenUsage = @{
                            inputTokens       = $inputTokens
                            outputTokens      = $outputTokens
                            cacheReadTokens   = 0
                            cacheWriteTokens  = 0
                            totalApiDurationMs = $tu.totalApiDurationMs
                            sessionId         = $sessionId
                        }
                    }
                }
            } catch {
                # Telemetry capture is best-effort; never fail a test on it.
                $lines += @{ Text = "  (telemetry capture skipped: $($_.Exception.Message))"; Color = "DarkGray" }
            }

            return @{
                TestName   = $testName
                Passed     = $passed
                FlakyIssue = $flakyIssue
                Lines      = $lines
                TokenUsage = $tokenUsage
            }
        } -ArgumentList $currentTestName, $prompt, $outputFile, $expectedSkills, $expectedResults, $dtFormat, $directoryPath, $timeoutSeconds, $flakyIssue, $model, $telemetryHelperPath

        $jobs += $job
    }

    # Collect results as jobs complete, printing and recording one at a time
    $results = @()
    $completedJobIds = @{}

    while ($completedJobIds.Count -lt $jobs.Count) {
        foreach ($job in $jobs) {
            if ($completedJobIds.ContainsKey($job.Id)) { continue }
            if ($job.State -eq 'Completed' -or $job.State -eq 'Failed') {
                # Critical section: lock so only one test prints/records at a time
                [System.Threading.Monitor]::Enter($outputLock)
                try {
                    $completedJobIds[$job.Id] = $true

                    if ($job.State -eq 'Completed') {
                        $jobResult = Receive-Job -Job $job

                        # Print all buffered lines for this test atomically
                        foreach ($line in $jobResult.Lines) {
                            Write-Host $line.Text -ForegroundColor $line.Color
                        }

                        $resultEntry = @{
                            name   = $jobResult.TestName
                            passed = $jobResult.Passed
                        }
                        if ($jobResult.FlakyIssue) {
                            $resultEntry.flakyIssue = $jobResult.FlakyIssue
                        }
                        if ($jobResult.TokenUsage) {
                            $resultEntry.tokenUsage = $jobResult.TokenUsage
                        }
                        $results += $resultEntry
                    }
                    else {
                        $errInfo = Receive-Job -Job $job -ErrorAction SilentlyContinue
                        Write-Host ""
                        Write-Host "=== Test job FAILED ===" -ForegroundColor Red
                        Write-Host "  Error: $errInfo" -ForegroundColor Red
                    }
                }
                finally {
                    [System.Threading.Monitor]::Exit($outputLock)
                }

                Remove-Job -Job $job -Force
            }
        }
        Start-Sleep -Milliseconds 200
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
    $flakyCount = @($results | Where-Object { $_.passed -eq "F" }).Count
    $failedCount = @($results | Where-Object { $_.passed -eq "N" }).Count
    $totalCount = $results.Count
    $summaryText = "Tests passed: $passedCount / $totalCount"
    if ($flakyCount -gt 0) {
        $summaryText += " ($flakyCount known-flaky failure$(if ($flakyCount -gt 1) { 's' }))"
    }
    # Exit status: flaky failures do not count as hard failures
    $allNonFlakyPassed = ($failedCount -eq 0)
    Write-Host $summaryText -ForegroundColor $(if ($allNonFlakyPassed) { "Green" } else { "Yellow" })
    Write-Host "Results saved to: $resultsPath" -ForegroundColor Green
    Write-Host "Test directory: $directoryPath"
}
finally {
    Pop-Location
}
