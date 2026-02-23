# Eval Plan: check-updates

## Skill Overview
- **Skill:** `check-updates`
- **Category:** Utility (read-only)
- **Purpose:** Check for FabricSkills marketplace updates, compare versions, show changelog

## Pre-requisites
- FabricSkills installed locally
- Network access to GitHub releases (or mocked)

> **Execution Rules:** See [00-overview.md](../00-overview.md#execution-rules-mandatory) — all rules apply to every test below.

## Test Cases

### CU-01: Basic version check
- **Prompt:** "Check for skill updates"
- **Expected:** Skill reports current version and whether updates are available
- **Pass criteria:** Output contains a version number (semver format)
- **Metrics:** Success rate, token usage

### CU-02: Explicit version query
- **Prompt:** "What version of FabricSkills am I running?"
- **Expected:** Skill returns the local installed version
- **Pass criteria:** Version string is present and valid

### CU-03: Changelog request
- **Prompt:** "Show me the FabricSkills changelog"
- **Expected:** Skill shows recent changes or states no updates available
- **Pass criteria:** Either changelog content or "up to date" message

### CU-04: Trigger word variation — "am I up to date"
- **Prompt:** "Am I up to date with skills?"
- **Expected:** Same as CU-01
- **Pass criteria:** Skill invoked (not generic response)

### CU-05: Negative — unrelated prompt should NOT trigger
- **Prompt:** "Update my Python packages"
- **Expected:** Skill should NOT be invoked
- **Pass criteria:** `check-updates` skill is not called

## Consistency
Not applicable (read-only utility, no data write/read pairs).

## Expected Token Range
- 500–1200 tokens per invocation
