function Get-CopilotSessionStateRoot {
    return Join-Path $HOME ".copilot\session-state"
}

function Get-CopilotSessionEventsPath {
    param(
        [Parameter(Mandatory = $true)]
        [string]$SessionId
    )

    return Join-Path (Join-Path (Get-CopilotSessionStateRoot) $SessionId) "events.jsonl"
}

function Get-CopilotSessionTelemetry {
    param(
        [Parameter(Mandatory = $true)]
        [string]$SessionId,
        [int]$MaxWaitSeconds = 5
    )

    $sessionPath = Join-Path (Get-CopilotSessionStateRoot) $SessionId
    $eventsPath = Get-CopilotSessionEventsPath -SessionId $SessionId
    $deadline = (Get-Date).AddSeconds($MaxWaitSeconds)

    while (-not (Test-Path $eventsPath) -and (Get-Date) -lt $deadline) {
        Start-Sleep -Milliseconds 250
    }

    if (-not (Test-Path $eventsPath)) {
        return [PSCustomObject]@{
            found                = $false
            sessionId            = $SessionId
            sessionPath          = $sessionPath
            eventsPath           = $eventsPath
            shutdownRecorded     = $false
            eventCount           = 0
            assistantTurnCount   = 0
            toolCallCount        = 0
            skillInvocationCount = 0
            skillsUsed           = @()
            skillInvocations     = @()
            tokenUsage           = $null
        }
    }

    $events = [System.Collections.Generic.List[object]]::new()
    foreach ($line in Get-Content -Path $eventsPath -Encoding UTF8) {
        if ([string]::IsNullOrWhiteSpace($line)) {
            continue
        }

        try {
            [void]$events.Add(($line | ConvertFrom-Json))
        }
        catch {
            continue
        }
    }

    $sessionStart = $events | Where-Object { $_.type -eq "session.start" } | Select-Object -First 1
    $sessionShutdown = $events | Where-Object { $_.type -eq "session.shutdown" } | Select-Object -Last 1

    $firstTimestamp = $null
    $lastTimestamp = $null
    if ($events.Count -gt 0) {
        try {
            $firstTimestamp = [DateTimeOffset]::Parse($events[0].timestamp)
        }
        catch {
        }

        try {
            $lastTimestamp = [DateTimeOffset]::Parse($events[$events.Count - 1].timestamp)
        }
        catch {
        }
    }

    $durationSeconds = $null
    if ($firstTimestamp -and $lastTimestamp) {
        $durationSeconds = [math]::Round(($lastTimestamp - $firstTimestamp).TotalSeconds, 1)
    }

    $skillEvents = @($events | Where-Object { $_.type -eq "skill.invoked" })
    $skillCounts = @{}
    foreach ($event in $skillEvents) {
        $skillName = $event.data.name
        if (-not $skillName) {
            continue
        }

        if (-not $skillCounts.ContainsKey($skillName)) {
            $skillCounts[$skillName] = @{
                name  = $skillName
                path  = $event.data.path
                count = 0
            }
        }

        $skillCounts[$skillName].count++
    }

    $skillsUsed = @($skillCounts.Keys | Sort-Object)
    $skillInvocations = @()
    foreach ($skillName in $skillsUsed) {
        $skillInvocations += [PSCustomObject]$skillCounts[$skillName]
    }

    $sessionContext = $null
    if ($sessionStart) {
        $sessionContext = $sessionStart.data.context
    }

    $tokenUsage = $null
    if ($sessionShutdown) {
        $tokenUsage = [PSCustomObject]@{
            currentModel          = $sessionShutdown.data.currentModel
            currentTokens         = $sessionShutdown.data.currentTokens
            systemTokens          = $sessionShutdown.data.systemTokens
            conversationTokens    = $sessionShutdown.data.conversationTokens
            toolDefinitionsTokens = $sessionShutdown.data.toolDefinitionsTokens
            totalPremiumRequests  = $sessionShutdown.data.totalPremiumRequests
            totalApiDurationMs    = $sessionShutdown.data.totalApiDurationMs
            modelMetrics          = $sessionShutdown.data.modelMetrics
        }
    }

    return [PSCustomObject]@{
        found                = $true
        sessionId            = $SessionId
        sessionPath          = $sessionPath
        eventsPath           = $eventsPath
        shutdownRecorded     = [bool]$sessionShutdown
        eventCount           = $events.Count
        copilotVersion       = if ($sessionStart) { $sessionStart.data.copilotVersion } else { $null }
        workingDirectory     = if ($sessionContext) { $sessionContext.cwd } else { $null }
        repository           = if ($sessionContext) { $sessionContext.repository } else { $null }
        branch               = if ($sessionContext) { $sessionContext.branch } else { $null }
        startTime            = if ($sessionStart) { $sessionStart.data.startTime } elseif ($firstTimestamp) { $firstTimestamp.ToString("o") } else { $null }
        endTime              = if ($lastTimestamp) { $lastTimestamp.ToString("o") } else { $null }
        durationSeconds      = $durationSeconds
        assistantTurnCount   = @($events | Where-Object { $_.type -eq "assistant.turn_start" }).Count
        toolCallCount        = @($events | Where-Object { $_.type -eq "tool.execution_start" }).Count
        skillInvocationCount = $skillEvents.Count
        skillsUsed           = $skillsUsed
        skillInvocations     = $skillInvocations
        tokenUsage           = $tokenUsage
    }
}

function Get-EvalResultTelemetry {
    param(
        [Parameter(Mandatory = $true)]
        [string]$ResultPath
    )

    if (-not (Test-Path $ResultPath)) {
        return $null
    }

    $content = Get-Content -Path $ResultPath -Raw -Encoding UTF8

    $workspaceName = $null
    $workspaceId = $null
    $workspaceWithIdMatch = [regex]::Match($content, '(?im)^\*\*Workspace:\*\*\s*(.+?)\s*\(([^()\r\n]+)\)\s*$')
    if ($workspaceWithIdMatch.Success) {
        $workspaceName = $workspaceWithIdMatch.Groups[1].Value.Trim()
        $workspaceId = $workspaceWithIdMatch.Groups[2].Value.Trim()
    }
    else {
        $workspaceOnlyMatch = [regex]::Match($content, '(?im)^\*\*Workspace:\*\*\s*(.+?)\s*$')
        if ($workspaceOnlyMatch.Success) {
            $workspaceName = $workspaceOnlyMatch.Groups[1].Value.Trim()
        }
    }

    $runDate = $null
    $runDateMatch = [regex]::Match($content, '(?im)^\*\*Run Date:\*\*\s*(.+?)\s*$')
    if ($runDateMatch.Success) {
        $runDate = $runDateMatch.Groups[1].Value.Trim()
    }

    $statusCounts = [ordered]@{
        PASS  = $null
        FAIL  = $null
        ERROR = $null
        SKIP  = $null
    }

    $totalCount = $null
    $totalsMatch = [regex]::Match($content, '(?ims)^## Totals\s*(.+?)(?:^##\s|\z)')
    if ($totalsMatch.Success) {
        $totalsSection = $totalsMatch.Groups[1].Value

        foreach ($status in @("PASS", "FAIL", "ERROR", "SKIP")) {
            $statusMatch = [regex]::Match($totalsSection, "(?im)^\|\s*$status\s*\|\s*(\d+)\s*\|")
            if ($statusMatch.Success) {
                $statusCounts[$status] = [int]$statusMatch.Groups[1].Value
            }
        }

        $totalMatch = [regex]::Match($totalsSection, '(?im)^\|\s*Total\s*\|\s*(\d+)\s*\|')
        if ($totalMatch.Success) {
            $totalCount = [int]$totalMatch.Groups[1].Value
        }
    }

    $attemptCounts = New-Object System.Collections.Generic.List[int]
    foreach ($match in [regex]::Matches($content, '(?im)Attempt Count[^0-9]*(\d+)')) {
        [void]$attemptCounts.Add([int]$match.Groups[1].Value)
    }
    foreach ($match in [regex]::Matches($content, '(?im)failed after\s+(\d+)\s+attempts')) {
        [void]$attemptCounts.Add([int]$match.Groups[1].Value)
    }

    $knownRetryCount = 0
    $maxAttemptCount = $null
    if ($attemptCounts.Count -gt 0) {
        $maxAttemptCount = ($attemptCounts | Measure-Object -Maximum).Maximum
        foreach ($attemptCount in $attemptCounts) {
            if ($attemptCount -gt 1) {
                $knownRetryCount += ($attemptCount - 1)
            }
        }
    }

    return [PSCustomObject]@{
        resultPath    = $ResultPath
        runDate       = $runDate
        workspaceName = $workspaceName
        workspaceId   = $workspaceId
        statusCounts  = [PSCustomObject]$statusCounts
        totalCount    = $totalCount
        retrySignals  = [PSCustomObject]@{
            retryMentions        = ([regex]::Matches($content, '(?im)\bretry\b')).Count
            attemptCountMentions = @($attemptCounts)
            maxAttemptCount      = $maxAttemptCount
            knownRetryCount      = $knownRetryCount
            maxRetryBailoutCount = ([regex]::Matches($content, 'EVAL-BAIL-003')).Count
        }
    }
}
