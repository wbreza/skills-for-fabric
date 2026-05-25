# Vally evals (`tests/evals/`)

Vally `eval.yaml` files migrated from `tests/tests.json` into Wallace's pattern
(microsoft/GitHub-Copilot-for-Azure#2235). One eval directory per skill.

## What's here

| Path | Source stimulus (tests.json) | Stimuli count |
|---|---|---|
| `dataflows-consumption-list-and-inspect/eval.yaml` | `dataflows-consumption-list-and-inspect` | 1 |
| `spark-consumption-cli/eval.yaml` | `spark-consumption-livy-sanity` | 1 |
| `sqldw-consumption-cli/eval.yaml` | `sqldw-consumption-basic-query` + `sqldw-consumption-advanced-query` | 2 |

All graders are **built-in Vally** (`skill-invocation`, `completed`,
`output-not-matches`, `output-contains`). No custom graders.

## How to run locally

> **Today there is NO CI workflow running these.** Automation lands in Phase B+2.
> Local manual invocation is the only way to exercise them right now.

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

### Lint (fast, no executor — ~2-3 min cold from `npx`, then cached)

```powershell
npx --yes @microsoft/vally-cli@0.4.0 lint `
  --eval tests/evals/spark-consumption-cli/eval.yaml
```

### Run real eval (spawns `@github/copilot` SDK, costs tokens)

Vally has **no built-in `{{WORKSPACE}}` substitution** today. Stage a substituted
copy under `tests/.vally-staging/` (gitignored) before invoking:

```powershell
$workspace = "skills-for-fabric-test-YYYYMMDD-HHmmss"
$src = "tests/evals/spark-consumption-cli/eval.yaml"
$dst = "tests/.vally-staging/spark-consumption-cli/eval.yaml"
New-Item -ItemType Directory -Path (Split-Path $dst) -Force | Out-Null
(Get-Content $src -Raw) -replace '{{WORKSPACE}}', $workspace | `
  Set-Content -Path $dst -Encoding utf8NoBOM

npx --yes @microsoft/vally-cli@0.4.0 eval `
  --eval-spec $dst `
  --runs 5
```

A wrapper script that automates the staging + workspace provisioning is **Phase
B+1 work** (not in PR #199).

## Where results land

`tests/.vally-results/<run-name>/<timestamp>/` (gitignored):

- `results.jsonl` -- one JSON object per trial; each contains `trajectory.events[]`,
  `trajectory.output`, `gradeResult.details[]` (one entry per grader with
  `passed`/`score`/`evidence`/`metadata`), and `timestamp`.
- `eval-results.md` -- human-readable aggregate summary.

A real passing run from this pilot lives at
`tests/.vally-results/outer-loop-dataflows-tenant-fix/2026-05-14T12-48-03-470Z/`
(5/5 trials, score 100%, ~484s wall-clock, ~178k tokens total).

## Repo-level config

`.vally.yaml` at the repo root sets the paths Vally uses:

```yaml
paths:
  skills:  skills/
  evals:   tests/evals/
  results: tests/.vally-results/

suites:
  ci:
    description: All evals -- used by CI
    filter: {}
```

## What's NOT in PR #199 (sequenced for follow-ups)

- **B+1**: `tests/run-vally-eval.ps1` wrapper (Node check + `{{WORKSPACE}}` substitution + workspace provisioning + invocation). Author next 9 eval.yaml across persona triad.
- **B+2**: `.github/workflows/fabric-vally-nightly.yml` (cron, Node 22 setup, SP login, `vally eval --suite ci`, translate `results.jsonl` to PR #203 dashboard schema, upload artifact).
- **Phase C**: LLM-judge graders (`type: prompt` + `rubric:`) migrating full-eval `Pass criteria:` prose into machine-graded rubrics.
- **Phase D**: workload-team ownership via `quality_checker.py` rule + CODEOWNERS routing.

## References

- Vally CLI source: `C:\Repos\evaluate\packages\cli\`
- Built-in grader catalog: https://literate-engine-r3wnl4v.pages.github.io/reference/graders/
- Wallace's reference PR: microsoft/GitHub-Copilot-for-Azure#2235
- PR #199 thread: https://github.com/gim-home/skills-for-fabric/pull/199
