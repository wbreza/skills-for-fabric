#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Publishes a release to the public microsoft/skills-for-fabric repo.

.DESCRIPTION
    Builds plugin packages, scrubs internal references, and creates a PR on the
    public repo (microsoft/skills-for-fabric). Does NOT push directly to main.

    Prerequisites:
      - git, python, gh CLI installed
      - Authenticated to GitHub with push access to microsoft/skills-for-fabric
      - Run from the gim-home/skills-for-fabric repo root

    Flow:
      1. Build plugin packages (build_plugins.py --clean)
      2. Clone the public repo to a temp directory
      3. Sync publishable content (plugins/, marketplace, package.json, etc.)
      4. Scrub internal references (MSIT URLs, gim-home org, test tenant)
      5. Create a branch, commit, push, and open a PR on the public repo

.PARAMETER PublicRepo
    The public GitHub repo (default: microsoft/skills-for-fabric)

.PARAMETER Version
    Version tag to use in the PR title. If not provided, reads from package.json.

.PARAMETER DryRun
    Show what would be synced without making any changes to the public repo.

.EXAMPLE
    .\PublishToPublic.ps1                           # Full publish
    .\PublishToPublic.ps1 -DryRun                   # Preview only
    .\PublishToPublic.ps1 -PublicRepo myorg/myrepo   # Different target
#>

param(
    [string]$PublicRepo = "microsoft/skills-for-fabric",
    [string]$Version = "",
    [switch]$DryRun
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

# ── Helpers ──────────────────────────────────────────────────────────────────

function Write-Step  { param([string]$msg) Write-Host "`n▶ $msg" -ForegroundColor Cyan }
function Write-Ok    { param([string]$msg) Write-Host "  ✅ $msg" -ForegroundColor Green }
function Write-Warn  { param([string]$msg) Write-Host "  ⚠️  $msg" -ForegroundColor Yellow }
function Write-Fail  { param([string]$msg) Write-Host "  ❌ $msg" -ForegroundColor Red; exit 1 }

# ── Configuration ────────────────────────────────────────────────────────────

# Files/folders to sync to public repo
$SyncItems = @(
    "plugins/",
    ".github/plugin/",
    ".github/copilot-instructions.md",
    ".claude-plugin/",
    ".mcp.json",
    "agents/",
    "common/",
    "skills/",
    "docs/",
    "mcp-setup/",
    "prompt_examples/",
    "package.json",
    "LICENSE",
    "CODE_OF_CONDUCT.md",
    ".gitignore",
    ".gitleaks.toml"
)

# Compatibility files: live under compatibility/ in the internal repo, but get
# flattened to the public repo root so downstream tools (Claude Code, Cursor,
# Codex/Jules, Windsurf) pick them up automatically. The internal AGENTS.md is
# contributor-focused and never shipped (see $ExcludePatterns); the user-facing
# version is compatibility/AGENTS.md and replaces it at the public root.
$CompatibilityFlattens = @(
    @{ Source = "compatibility/CLAUDE.md";       Target = "CLAUDE.md" },
    @{ Source = "compatibility/.cursorrules";    Target = ".cursorrules" },
    @{ Source = "compatibility/.windsurfrules";  Target = ".windsurfrules" },
    @{ Source = "compatibility/AGENTS.md";       Target = "AGENTS.md" }
)

# Files/folders to EXCLUDE (never sync)
$ExcludePatterns = @(
    "tests/",
    "ReleaseScripts/",
    "build/",
    ".github/workflows/",
    ".github/scripts/",
    ".github/skills/",
    ".github/acl/",
    ".github/instructions/",
    ".github/coverage-policy.yml",
    ".github/skill-ownership.yml",
    ".github/ISSUE_TEMPLATE/",
    ".github/CODEOWNERS",
    ".github/SECURITY-WORKFLOW.md",
    ".github/compliance/",
    ".github/dependabot.yml.disabled",
    ".github/hooks/",
    ".github/policies/",
    "testdata/",
    "quality-report.json",
    "skill_validation.py",
    "pytest.ini",
    "install.ps1",
    "install.sh",
    "plugin.json",
    "docs/skill-authoring-guide.md",
    "docs/step-by-step-create-a-skill.md",
    "docs/contributor-kit.md",
    "docs/quality-requirements.md",
    "docs/common-folder-guide.md",
    "docs/testing-guide.md",
    "docs/compliance/",
    "CONTRIBUTING.md",
    "SUPPORT.md",
    ".github/PULL_REQUEST_TEMPLATE/",
    "AGENTS.md",
    "SECURITY.md",
    "SECURITY-GUIDELINES.md",
    "compatibility/",
    "public/",
    "docs/architecture-overview.md",
    "docs/plugins-guide.md",
    "docs/README.md",
    "docs/skill-catalog.md"
)

# Internal references to scrub
# NOTE: Order matters — specific patterns before general ones (e.g.,
# 'gim-home/skills-for-fabric' before bare 'gim-home') to avoid partial replacements.
$Scrubs = @(
    @{ Find = "msitapi.fabric.microsoft.com";  Replace = "api.fabric.microsoft.com" },
    @{ Find = "gim-home/skills-for-fabric";    Replace = "microsoft/skills-for-fabric" },
    @{ Find = "gim-home";                      Replace = "microsoft" }
)

# Patterns to detect (warn but don't auto-scrub — may need manual review)
$WarnPatterns = @(
    "E2EAPIMSIT2",
    "e2eapimsit2-ga.vault.azure.net",
    "apitestadmin",
    "pbitestusera"
)

# ── 1. Pre-flight checks ────────────────────────────────────────────────────

Write-Step "Pre-flight checks"

foreach ($tool in @('git', 'python', 'gh')) {
    if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) {
        Write-Fail "'$tool' is not installed or not in PATH."
    }
}

if (-not (Test-Path 'package.json')) {
    Write-Fail "Run this script from the gim-home/skills-for-fabric repo root."
}

if (-not (Test-Path 'build/build_plugins.py')) {
    Write-Fail "build/build_plugins.py not found. Are you running from the repo root?"
}

if (-not (Test-Path 'public/README.md')) {
    Write-Fail "public/README.md not found. This file is required as the public repo README source."
}

if (-not (Test-Path 'public/CHANGELOG.md')) {
    Write-Fail "public/CHANGELOG.md not found. This file is required as the public repo changelog source."
}

if (-not (Test-Path 'public/SECURITY.md')) {
    Write-Fail "public/SECURITY.md not found. This file is required as the public repo security policy source."
}

# Read version
if (-not $Version) {
    $pkg = Get-Content 'package.json' -Raw | ConvertFrom-Json
    $Version = $pkg.version
}
Write-Ok "Version: $Version"
Write-Ok "Target: $PublicRepo"

$branchName = "release/v$Version"

# ── 2. Build plugin packages ────────────────────────────────────────────────

Write-Step "Building plugin packages"

python build/build_plugins.py --clean
if ($LASTEXITCODE -ne 0) { Write-Fail "build_plugins.py failed." }
Write-Ok "Plugins built"

# ── 3. Clone public repo ────────────────────────────────────────────────────

Write-Step "Cloning public repo"

$tempDir = Join-Path ([System.IO.Path]::GetTempPath()) "publish-public-$(Get-Random)"
$publicDir = Join-Path $tempDir "public"

gh repo clone $PublicRepo $publicDir 2>&1 | Out-Null
if ($LASTEXITCODE -ne 0) { Write-Fail "Failed to clone $PublicRepo" }
Write-Ok "Cloned to $publicDir"

# Check out the target branch before syncing so retries update the existing
# public release branch instead of discarding copied content afterward.
Push-Location $publicDir
$remoteBranch = git ls-remote --heads origin $branchName 2>$null
if ($LASTEXITCODE -ne 0) { Write-Fail "Failed to check for branch $branchName on origin" }
if ($remoteBranch) {
    git fetch origin $branchName 2>&1 | Out-Null
    if ($LASTEXITCODE -ne 0) { Write-Fail "Failed to fetch branch $branchName from origin" }
    git checkout -f $branchName
    if ($LASTEXITCODE -ne 0) { Write-Fail "Failed to check out existing branch $branchName" }
} else {
    git checkout -b $branchName
    if ($LASTEXITCODE -ne 0) { Write-Fail "Failed to create and check out branch $branchName" }
}
Pop-Location

# ── 4. Sync content ─────────────────────────────────────────────────────────

Write-Step "Syncing publishable content"

$internalRoot = Get-Location

# Clear existing generated/public content in public repo (will be replaced)
$clearDirs = @("plugins", "skills", "agents", "common", "compatibility", "docs", ".github", ".claude-plugin", "mcp-setup", "prompt_examples")
foreach ($dir in $clearDirs) {
    $target = Join-Path $publicDir $dir
    if (Test-Path $target) {
        Remove-Item $target -Recurse -Force
        Write-Host "  Cleared: $dir" -ForegroundColor DarkGray
    }
}

# Copy each sync item
foreach ($item in $SyncItems) {
    $src = Join-Path $internalRoot $item
    $dst = Join-Path $publicDir $item

    if (-not (Test-Path $src)) {
        Write-Host "  Skip (not found): $item" -ForegroundColor DarkGray
        continue
    }

    # Create parent directory
    $dstParent = Split-Path $dst -Parent
    if (-not (Test-Path $dstParent)) {
        New-Item -ItemType Directory -Path $dstParent -Force | Out-Null
    }

    if ((Get-Item $src).PSIsContainer) {
        Copy-Item $src $dst -Recurse -Force
    } else {
        Copy-Item $src $dst -Force
    }
    Write-Host "  Synced: $item" -ForegroundColor DarkGray
}

# Remove excluded items that may have been copied as part of a parent directory
foreach ($pattern in $ExcludePatterns) {
    $target = Join-Path $publicDir $pattern
    if (Test-Path $target) {
        Remove-Item $target -Recurse -Force
        Write-Host "  Excluded: $pattern" -ForegroundColor DarkGray
    }
}

$publicReadmeSource = Join-Path $internalRoot "public/README.md"
$publicReadmeTarget = Join-Path $publicDir "README.md"
Copy-Item $publicReadmeSource $publicReadmeTarget -Force
Write-Host "  Published: public/README.md -> README.md" -ForegroundColor DarkGray

$publicChangelogSource = Join-Path $internalRoot "public/CHANGELOG.md"
$publicChangelogTarget = Join-Path $publicDir "CHANGELOG.md"
Copy-Item $publicChangelogSource $publicChangelogTarget -Force
Write-Host "  Published: public/CHANGELOG.md -> CHANGELOG.md" -ForegroundColor DarkGray

$publicSecuritySource = Join-Path $internalRoot "public/SECURITY.md"
$publicSecurityTarget = Join-Path $publicDir "SECURITY.md"
Copy-Item $publicSecuritySource $publicSecurityTarget -Force
Write-Host "  Published: public/SECURITY.md -> SECURITY.md" -ForegroundColor DarkGray

# Flatten compatibility/ files to public repo root. compatibility/ itself is in
# $ExcludePatterns, so the folder will not be shipped — only these flattened
# copies remain at the root. AGENTS.md here intentionally overwrites the
# excluded internal contributor AGENTS.md with the user-facing version.
foreach ($flatten in $CompatibilityFlattens) {
    $compatSource = Join-Path $internalRoot $flatten.Source
    $compatTarget = Join-Path $publicDir $flatten.Target
    if (-not (Test-Path $compatSource)) {
        Write-Fail "$($flatten.Source) not found. This file is required for the public repo."
    }
    Copy-Item $compatSource $compatTarget -Force
    Write-Host "  Published: $($flatten.Source) -> $($flatten.Target)" -ForegroundColor DarkGray
}

$publicPackagePath = Join-Path $publicDir "package.json"
if (Test-Path $publicPackagePath) {
    $publicPackage = Get-Content $publicPackagePath -Raw | ConvertFrom-Json
    if ($publicPackage.PSObject.Properties.Name -contains "files") {
        $removedPackageFiles = @("compatibility/**", "install.ps1", "install.sh", "plugin.json")
        $originalPackageFiles = @($publicPackage.files)
        $filteredPackageFiles = @($originalPackageFiles | Where-Object { $removedPackageFiles -notcontains $_ })
        if ($filteredPackageFiles.Count -ne $originalPackageFiles.Count) {
            $publicPackage.files = $filteredPackageFiles
            $publicPackage | ConvertTo-Json -Depth 10 | Set-Content $publicPackagePath -NoNewline
            Write-Host "  Removed stale files entries from package.json" -ForegroundColor DarkGray
        }
    }
}

Write-Ok "Content synced"

# ── 4b. Strip plugin gitignore lines ─────────────────────────────────────────
# The internal repo gitignores materialized plugin content (build artifacts).
# The public repo needs these committed so `copilot plugin install` works
# from a GitHub URL (git clone only gets tracked files).

$gitignorePath = Join-Path $publicDir ".gitignore"
if (Test-Path $gitignorePath) {
    $lines = Get-Content $gitignorePath
    $filtered = $lines | Where-Object {
        $_ -notmatch '^plugins/\*/' -and
        $_ -notmatch '^# Plugin build artifacts' -and
        $_ -notmatch '^# by build/build_plugins\.py\. Internal repo' -and
        $_ -notmatch '^# manifests \+ canonical sources/' -and
        $_ -notmatch '^# today\) runs the build'
    }
    Set-Content $gitignorePath $filtered
    Write-Host "  Stripped plugin gitignore lines from .gitignore" -ForegroundColor DarkGray
}

# ── 5. Scrub internal references ────────────────────────────────────────────

Write-Step "Scrubbing internal references"

$scrubCount = 0
$textExtensions = @("*.json", "*.md", "*.yml", "*.yaml", "*.ps1", "*.sh", "*.py", "*.txt")
$textFileNames = @(".cursorrules", ".windsurfrules", ".gitignore", ".gitleaks.toml")

function Get-PublicTextFiles {
    $filesByPath = @{}

    foreach ($ext in $textExtensions) {
        $files = Get-ChildItem $publicDir -Recurse -Force -Filter $ext -File -ErrorAction SilentlyContinue
        foreach ($f in $files) {
            $filesByPath[$f.FullName] = $f
        }
    }

    $namedFiles = Get-ChildItem $publicDir -Recurse -Force -File -ErrorAction SilentlyContinue |
        Where-Object { $textFileNames -contains $_.Name }
    foreach ($f in $namedFiles) {
        $filesByPath[$f.FullName] = $f
    }

    return $filesByPath.Values
}

$textFiles = @(Get-PublicTextFiles)

foreach ($scrub in $Scrubs) {
    foreach ($f in $textFiles) {
        $content = Get-Content $f.FullName -Raw -ErrorAction SilentlyContinue
        if ($content -and $content.Contains($scrub.Find)) {
            $content = $content.Replace($scrub.Find, $scrub.Replace)
            Set-Content $f.FullName $content -NoNewline
            $scrubCount++
            Write-Host "  Scrubbed '$($scrub.Find)' in: $($f.FullName.Replace($publicDir, '.'))" -ForegroundColor DarkGray
        }
    }
}
Write-Ok "$scrubCount file(s) scrubbed"

# ── 6. Warn about remaining internal references ─────────────────────────────

Write-Step "Checking for remaining internal references"

$warnings = 0
foreach ($pattern in $WarnPatterns) {
    foreach ($f in $textFiles) {
        $content = Get-Content $f.FullName -Raw -ErrorAction SilentlyContinue
        if ($content -and $content.Contains($pattern)) {
            $warnings++
            Write-Warn "Found '$pattern' in: $($f.FullName.Replace($publicDir, '.'))"
        }
    }
}

if ($warnings -eq 0) {
    Write-Ok "No remaining internal references found"
} else {
    Write-Warn "$warnings file(s) still contain internal references — review before merging the PR"
}

# ── 7. Validate markdown links ───────────────────────────────────────────────

Write-Step "Validating markdown links (no broken references to excluded files)"

$brokenLinks = 0
$mdFiles = Get-ChildItem $publicDir -Recurse -Force -Filter "*.md" -File
foreach ($md in $mdFiles) {
    $content = Get-Content $md.FullName -Raw -ErrorAction SilentlyContinue
    if (-not $content) { continue }

    # Match markdown links: [text](path) — skip http/https/mailto
    $linkPattern = '\[([^\]]*?)\]\((?!https?://|mailto:)([^)#]+?)(?:#[^)]*)?\)'
    $matches_found = [regex]::Matches($content, $linkPattern)

    foreach ($m in $matches_found) {
        $linkPath = $m.Groups[2].Value.Trim()
        if ($linkPath.StartsWith('/')) { continue }  # absolute paths

        $resolvedPath = Join-Path (Split-Path $md.FullName) $linkPath
        $resolvedPath = [System.IO.Path]::GetFullPath($resolvedPath)

        if (-not (Test-Path $resolvedPath)) {
            $relFile = $md.FullName.Replace($publicDir, '.')
            $brokenLinks++
            Write-Warn "Broken link in $relFile -> $linkPath"
        }
    }
}

if ($brokenLinks -eq 0) {
    Write-Ok "All markdown links are valid"
} else {
    Write-Warn "$brokenLinks broken link(s) found — these reference files not included in the public repo"
}

# ── 8. Dry run summary ──────────────────────────────────────────────────────

if ($DryRun) {
    Write-Step "Dry run complete"

    Push-Location $publicDir
    $changes = git status --short
    Pop-Location

    Write-Host "`nChanges that would be committed:" -ForegroundColor Yellow
    $changes | ForEach-Object { Write-Host "  $_" -ForegroundColor DarkGray }
    Write-Host "`nPublic repo clone at: $publicDir" -ForegroundColor Green
    Write-Host "Review the content, then re-run without -DryRun to publish.`n"
    exit 0
}

# ── 9. Create PR on public repo ─────────────────────────────────────────────

Write-Step "Creating PR on $PublicRepo"

Push-Location $publicDir
git add -A
git add -f plugins/ 2>&1 | Out-Null  # force-add gitignored plugin content
$changes = git diff --cached --stat
if (-not $changes) {
    Write-Warn "No changes to commit — public repo is already up to date."
    Pop-Location
    exit 0
}

git commit -m "Release v$Version from internal repo"
git push origin $branchName 2>&1
$pushExit = $LASTEXITCODE

# Bail immediately if `git push` failed. Continuing here is dangerous: if the PR
# already exists from a previous attempt, `gh pr list` will return its URL and
# the script will declare "PR ready" even though this attempt's commit never
# reached the remote branch.
if ($pushExit -ne 0) {
    Pop-Location
    Write-Warn "git push origin $branchName returned a non-zero exit code ($pushExit)."
    Write-Host "  The release commit did not reach $PublicRepo. Inspect the push output above" -ForegroundColor Yellow
    Write-Host "  and re-run this script once the push succeeds." -ForegroundColor Yellow
    Write-Fail "Public branch was not updated. Aborting before PR creation."
}

# Capture the public-repo PR URL. `gh pr list` returns "" when no PR yet exists, so
# `$prUrl` may be empty even after a successful `gh pr create` — we treat empty +
# zero-exit as a failure and exit non-zero with a clear actionable message. The
# common cause is Enterprise Managed User (EMU) `gh` tokens: they have push rights
# but no GraphQL `createPullRequest` access against external orgs, so the script
# can land the branch but not open the PR. The branch URL printed by `git push`
# is the manual fallback.
$prUrl = gh pr list --repo $PublicRepo --head $branchName --state open --json url --jq '.[0].url // empty'
$prCreateExit = 0
if (-not $prUrl) {
    $prUrl = gh pr create `
        --repo $PublicRepo `
        --title "Release v$Version" `
        --body "Auto-synced from internal repo release v$Version.`n`nChanges:`n$changes" `
        --base main `
        --head $branchName
    $prCreateExit = $LASTEXITCODE
}

Pop-Location

if ($prCreateExit -ne 0 -or [string]::IsNullOrWhiteSpace($prUrl)) {
    Write-Warn "Could not create the PR on $PublicRepo via the API."
    Write-Host "  The branch was pushed successfully. Open the PR manually:" -ForegroundColor Yellow
    Write-Host "    https://github.com/$PublicRepo/compare/main...${branchName}?expand=1" -ForegroundColor Yellow
    Write-Host "  (Common cause: Enterprise Managed User 'gh' tokens cannot createPullRequest" -ForegroundColor Yellow
    Write-Host "   across orgs from CLI — use the web UI for this step.)" -ForegroundColor Yellow
    Write-Fail "Public PR was not created. See the URL above to finish manually."
}

Write-Ok "PR ready: $prUrl"

# ── 10. Cleanup ───────────────────────────────────────────────────────────────

Write-Step "Cleanup"
# Leave temp dir for review — user can delete manually
Write-Host "  Public repo clone at: $publicDir" -ForegroundColor Green
Write-Host "  Delete when done: Remove-Item '$tempDir' -Recurse -Force`n"

Write-Host "🎉 Publish to $PublicRepo complete!" -ForegroundColor Green
