# Vally evals (`tests/evals/`)

Vally `eval.yaml` files migrated from `tests/tests.json` into Wallace's pattern
(microsoft/GitHub-Copilot-for-Azure#2235). One eval directory per skill.

## What's here

| Path | Stimuli | Persona | Notes |
|---|---|---|---|
| `dataflows-consumption-cli/` | 1 | consumption | output-matches with word boundaries |
| `spark-consumption-cli/` | 1 | consumption | 4/5 routing failure (description overlap) |
| `sqldw-consumption-cli/` | 2 | consumption | basic + advanced query |
| `eventhouse-consumption-cli/` | 3 | consumption | basic + analytical + routing negative |
| `eventhouse-authoring-cli/` | 1 | authoring | idempotent create-merge table |
| `activator-consumption-cli/` | 3 | consumption | list + show + inspect |
| `activator-authoring-cli/` | 3 | authoring | create + alert + notify |
| `powerbi-consumption-cli/` | 1 | consumption | DAX query execution |
| `spark-operations-cli/` | 3 | operations | failed-notebook + pipeline + sessions |
| `sqldw-operations-cli/` | 1 | operations | slow queries via queryinsights |
| `eventstream-consumption-cli/` | 3 | consumption | list + inspect + health |
| `eventstream-authoring-cli/` | 4 | authoring | create + source + filter + deploy |
| `spark-consumption-cli-isolated/` | 1 | **composition** | same as spark-consumption-cli but isolated skills |

**Total: 13 eval.yaml, 27 stimuli** across consumption (14), authoring (9),
operations (4). All graders are **built-in Vally** (`skill-invocation`,
`completed`, `output-not-matches`, `output-contains`, `output-matches`,
`token-budget`, `error-count`). No custom graders.

### Suites (`.vally.yaml`)

| Suite | Contents |
|---|---|
| `ci` | Default CI suite -- all evals **except** MSIT-only (12 evals) |
| `smoke` | Smoke-tier stimuli only (fastest subset, by `tags.tier: smoke`) |
| `consumption` | Consumption-persona evals (7) |
| `authoring` | Authoring-persona evals (3) |
| `operations` | Operations-persona evals -- portable, **excludes MSIT-only** (1: spark-operations-cli) |
| `composition` | Composition matrix variants (isolated skill loading) |
| `msit` | MSIT-only evals (require MSSales workspace/warehouse access; opt-in) |

`sqldw-operations-cli` is tagged `scope: msit-only` and lives only in the `msit`
suite. Default `operations`/`ci` runs work for any tenant; MSIT contributors
opt in explicitly via `-Suite msit`.

## How to run locally

### Quick start (wrapper script)

```powershell
# Run a single skill's eval
.\tests\run-vally-eval.ps1 -Workspace "skills-for-fabric-test-YYYYMMDD" -Skill eventhouse-consumption-cli -Runs 3

# Run all smoke-tier stimuli
.\tests\run-vally-eval.ps1 -Workspace "skills-for-fabric-test-YYYYMMDD" -Suite smoke -Runs 1

# Run all evals (expensive!)
.\tests\run-vally-eval.ps1 -Workspace "skills-for-fabric-test-YYYYMMDD" -Runs 5

# Dry run (stage files only, no tokens spent)
.\tests\run-vally-eval.ps1 -Workspace "skills-for-fabric-test-YYYYMMDD" -DryRun

# Composition matrix: run spark with only spark-consumption-cli loaded
.\tests\run-vally-eval.ps1 -Workspace "skills-for-fabric-test-YYYYMMDD" `
  -Skill spark-consumption-cli-isolated `
  -SkillDir "skills/spark-consumption-cli" -Runs 5
```

### Prerequisites

1. **Node 22+** (the `@github/copilot` SDK Vally spawns requires `Promise.withResolvers`):
   ```powershell
   fnm install 22
   fnm use 22
   node --version   # v22.x.x
   ```
2. **Azure CLI logged in to the ephemeral test tenant**:
   ```powershell
   az login --tenant <ephemeral-tenant>
   ```
3. **A fresh test workspace** (the prompts contain `{{WORKSPACE}}` placeholders):
   ```powershell
   python tests/testdata/setup_test_env.py
   # outputs a workspace name like skills-for-fabric-test-YYYYMMDD-HHmmss
   ```

### Manual invocation (without wrapper)

```powershell
$workspace = "skills-for-fabric-test-YYYYMMDD-HHmmss"
$src = "tests/evals/eventhouse-consumption-cli/eval.yaml"
$dst = "tests/.vally-staging/eventhouse-consumption-cli/eval.yaml"
New-Item -ItemType Directory -Path (Split-Path $dst) -Force | Out-Null
(Get-Content $src -Raw) -replace '{{WORKSPACE}}', $workspace | `
  Set-Content -Path $dst -Encoding utf8NoBOM

npx --yes @microsoft/vally-cli@0.5.0 eval `
  --eval-spec $dst `
  --runs 5
```

### Lint only (no tokens)

```powershell
npx --yes @microsoft/vally-cli@0.5.0 lint `
  --eval-spec tests/evals/eventhouse-consumption-cli/eval.yaml
```

## Composition matrix

The `spark-consumption-cli-isolated` eval is the first **composition matrix
pair**. It runs the same stimulus as `spark-consumption-cli` but with ONLY the
target skill loaded (via `-SkillDir`), excluding all other skills that
`.vally.yaml`'s `paths.skills: skills/` would normally load.

**Why**: PR #199 discovered that spark-consumption-cli is mis-routed 4/5 times
when all 27 skills are loaded. The isolated variant tests whether the routing
failure is caused by description overlap with spark-authoring-cli.

**How**: The wrapper script's `-SkillDir` param overrides Vally's skill discovery
root to a directory containing only the target skill.

## Where results land

`tests/.vally-results/<run-name>/<timestamp>/` (gitignored):

- `results.jsonl` -- one JSON object per trial
- `eval-results.md` -- human-readable aggregate summary

### Comparing results across suites/skills

```powershell
# Compare by skill (default)
.\tests\compare-vally-results.ps1

# Compare by suite (consumption vs authoring vs operations)
.\tests\compare-vally-results.ps1 -GroupBy suite

# Include all historical runs (not just latest)
.\tests\compare-vally-results.ps1 -All
```

Shows per-group: avg score, token usage (in/out/total), wall time, run count,
and estimated cost. Use to detect regressions or compare efficiency between
personas.

## Metric threshold graders

All 13 eval.yaml include five metric graders as baseline monitors:

| Grader | Baseline | Per-eval overrides |
|---|---|---|
| `token-budget` | **500K tokens** (input + output) | `powerbi-consumption-cli` (1M, DAX exploration), `sqldw-operations-cli` (800K, DMV exploration) |
| `error-count` | **0** (zero-tolerance) | -- |
| `wall-time` | **5m** | Spark evals: 7m (Livy session startup overhead) |
| `turn-count` | **20** | `powerbi-consumption-cli`: 30 |
| `tool-call-count` | **25** | `powerbi-consumption-cli`: 40 |

These are free/static graders (no LLM cost). Overrides reflect legitimate
workload weight, not threshold noise -- they were derived from a live 13-eval
run in 2026-05-25 (see PR #242 results table). The baselines establish a floor
for Phase B+2 dashboarding and degradation detection; workload teams can adjust
per-skill overrides via their own PRs (Phase D handoff).

## What's NOT in this PR (sequenced for follow-ups)

- **B+2**: `.github/workflows/fabric-vally-nightly.yml` (cron + Node 22 + SP login + dashboard)
- **Phase C**: LLM-judge graders (`type: prompt` + `rubric:`)
- **Phase D**: workload-team ownership (quality_checker rule + CODEOWNERS)
- **Remaining stimuli**: spark-authoring (8 notebook stimuli), powerbi-authoring, dataflows-authoring, search, agent

## References

- Vally CLI on npm: https://www.npmjs.com/package/@microsoft/vally-cli
- Built-in grader catalog: https://literate-engine-r3wnl4v.pages.github.io/reference/graders/
- Trajectory format reference: https://literate-engine-r3wnl4v.pages.github.io/reference/trajectory/
- Wallace's reference PR: microsoft/GitHub-Copilot-for-Azure#2235
- PR #199 (pilot): https://github.com/gim-home/skills-for-fabric/pull/199
