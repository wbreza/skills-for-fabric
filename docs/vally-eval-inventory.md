# Vally CLI Evaluation Inventory

Generated date: 2026-05-27

TL;DR: `skills-for-fabric` currently has 13 Vally `eval.yaml` files covering 27 stimuli across consumption, authoring, operations, and one composition variant. Vally is invoked through `tests\run-vally-eval.ps1` with `@microsoft/vally-cli@0.5.0`; results are compared with `tests\compare-vally-results.ps1`. There is no GitHub Actions CI workflow yet; Phase B+2 is planned for nightly runs and dashboarding.

## Executive Summary

| Dimension | Current state |
|---|---:|
| Vally eval specs | 13 |
| Total stimuli | 27 |
| Personas covered | 3: consumption, authoring, operations |
| Composition variants | 1: `spark-consumption-cli-isolated` |
| Suites in `.vally.yaml` | 7 |
| Default CI-portable evals | 12; excludes MSIT-only `sqldw-operations-cli` |
| Vally CLI version | `@microsoft/vally-cli@0.5.0` |
| Executor / model | `copilot-sdk` / `claude-sonnet-4.6` |
| Runs / timeout default | 5 runs / 10 minutes per trial |
| CI workflow | Not implemented; manual local runs only |
| Recent merged PRs | [#199](https://github.com/gim-home/skills-for-fabric/pull/199), [#242](https://github.com/gim-home/skills-for-fabric/pull/242) |

Key coverage facts:

- Consumption is the broadest persona: 7 evals / 14 stimuli.
- Authoring has 3 evals / 9 stimuli: Activator, Eventhouse, Eventstream.
- Operations has 2 evals / 4 stimuli, but `sqldw-operations-cli` is MSIT-only.
- The one active quality signal is Spark routing overlap: `spark-consumption-cli` under all-skills loading vs `spark-consumption-cli-isolated`.
- Metric graders were added everywhere in [#242](https://github.com/gim-home/skills-for-fabric/pull/242): `wall-time`, `turn-count`, and `tool-call-count`, alongside existing token/error limits.

## Vally CLI Context

[Vally / microsoft/evaluate](https://github.com/microsoft/evaluate) is the AI evaluation framework used here to execute prompts against the Copilot SDK, capture trajectories, and grade outputs with built-in routing, output, and metric graders. In this repository it is consumed through `npx`, not vendored into the repo.

| Item | Value |
|---|---|
| Repository under inventory | `D:\dev\gim-home\skills-for-fabric` |
| Vally upstream | <https://github.com/microsoft/evaluate> |
| CLI package | `@microsoft/vally-cli@0.5.0` |
| Invocation wrapper | `tests\run-vally-eval.ps1` |
| Primary command shape | `npx --yes @microsoft/vally-cli@0.5.0 eval --eval-spec <staged-eval.yaml> --runs <n>` |
| Node requirement | Node 22+; required by the Copilot SDK path |
| Local Vally clone | Not required/verified; this repo invokes the published npm package |

## Verification Pass

The requested lightweight verification was performed against the working tree before writing this document.

| Check | Result |
|---|---|
| `glob` for `tests/evals/**/eval.yaml` | Found 13 files |
| `.vally.yaml` at repo root | Present |
| `tests\run-vally-eval.ps1` | Present |
| `tests\compare-vally-results.ps1` | Present |
| `tests\evals\README.md` | Present |
| Vally version in wrapper | `@microsoft/vally-cli@0.5.0` |

> Discrepancies: None found. The verified file paths match the local inventory source and PR summaries.

## Repository Structure

| Path | Role | Notes |
|---|---|---|
| `.vally.yaml` | Root Vally config | Defines path roots and 7 suites |
| `tests\evals\` | Eval catalog | One subdirectory per eval, each containing `eval.yaml` |
| `tests\evals\README.md` | Eval guide | Catalog, run instructions, metric grader docs, roadmap |
| `tests\run-vally-eval.ps1` | Local execution wrapper | Node 22 check, `{{WORKSPACE}}` substitution, staging, `npx vally` invocation, `-SkillDir` composition override |
| `tests\compare-vally-results.ps1` | Result comparison utility | Aggregates JSON/JSONL results by skill or suite; includes historical mode |
| `tests\.vally-results\` | Result output | Gitignored; contains Vally result artifacts |
| `tests\.vally-staging\` | Staged eval specs | Gitignored; contains workspace-substituted eval YAML copies |
| `.gitignore` | Ignore rules | Ignores Vally result/staging folders |

## Suites

Defined in `.vally.yaml`.

| Suite | Filter | Includes | Excludes / notes |
|---|---|---|---|
| `ci` | `tags.skill` list | 12 portable evals | Excludes `sqldw-operations-cli` because it is MSIT-only |
| `smoke` | `tags.tier: smoke` | Fastest smoke-tier stimuli | Intended for pre-PR and cheap validation |
| `consumption` | Consumption skill tags | 7 consumption evals | Dataflows, Spark, SQL DW, Eventhouse, Eventstream, Activator, Power BI |
| `authoring` | Authoring skill tags | 3 authoring evals | Activator, Eventhouse, Eventstream |
| `operations` | `spark-operations-cli` | 1 portable operations eval | Excludes `sqldw-operations-cli` |
| `composition` | `tags.type: composition` | `spark-consumption-cli-isolated` | Used to test isolated skill loading/routing overlap |
| `msit` | `tags.scope: msit-only` | `sqldw-operations-cli` | Requires MSSales workspace / MSIT Fabric access |

## Eval Inventory

### Consumption Persona

| Eval name | Path | Skill | Stimuli | Notable tags | What it validates |
|---|---|---|---:|---|---|
| `activator-consumption-cli` | `tests\evals\activator-consumption-cli\eval.yaml` | `activator-consumption-cli` | 3 | smoke/full | List/find `SkillsTestActivator`, show alerts, inspect alert details; negative routing away from authoring where applicable |
| `dataflows-consumption-cli` | `tests\evals\dataflows-consumption-cli\eval.yaml` | `dataflows-consumption-cli` | 1 | smoke | List dataflows and decode definition; expects `Section1` and `shared`; renamed from pilot path in [#242](https://github.com/gim-home/skills-for-fabric/pull/242) |
| `eventhouse-consumption-cli` | `tests\evals\eventhouse-consumption-cli\eval.yaml` | `eventhouse-consumption-cli` | 3 | smoke/full/routing | KQL row count, analytical aggregation, and a routing canary that distinguishes Eventstream from Eventhouse work |
| `eventstream-consumption-cli` | `tests\evals\eventstream-consumption-cli\eval.yaml` | `eventstream-consumption-cli` | 3 | smoke/full | List Eventstreams, inspect topology, check retention/throughput; routing/completion focused |
| `powerbi-consumption-cli` | `tests\evals\powerbi-consumption-cli\eval.yaml` | `powerbi-consumption-cli` | 1 | smoke | Semantic model discovery and DAX execution; elevated token/turn/tool thresholds |
| `spark-consumption-cli` | `tests\evals\spark-consumption-cli\eval.yaml` | `spark-consumption-cli` | 1 | smoke | Livy sanity calculation `123 + 589 = 712`; known routing-overlap failure in all-skills context |
| `sqldw-consumption-cli` | `tests\evals\sqldw-consumption-cli\eval.yaml` | `sqldw-consumption-cli` | 2 | smoke/full | Basic row count expecting `10,000`; advanced average trip distance regex near `2.8x` |

Consumption total: 7 evals / 14 stimuli.

### Authoring Persona

| Eval name | Path | Skill | Stimuli | Notable tags | What it validates |
|---|---|---|---:|---|---|
| `activator-authoring-cli` | `tests\evals\activator-authoring-cli\eval.yaml` | `activator-authoring-cli` | 3 | smoke/full | Create a basic Activator, create a temperature alert above 30, create workspace event notification |
| `eventhouse-authoring-cli` | `tests\evals\eventhouse-authoring-cli\eval.yaml` | `eventhouse-authoring-cli` | 1 | smoke | Idempotent KQL table creation with `.create-merge`, retention, and idempotency expectations |
| `eventstream-authoring-cli` | `tests\evals\eventstream-authoring-cli\eval.yaml` | `eventstream-authoring-cli` | 4 | smoke/full | Create Eventstream, add Event Hub source, add Filter operator, deploy source/filter/lakehouse topology |

Authoring total: 3 evals / 9 stimuli.

### Operations Persona

| Eval name | Path | Skill | Stimuli | Notable tags | What it validates |
|---|---|---|---:|---|---|
| `spark-operations-cli` | `tests\evals\spark-operations-cli\eval.yaml` | `spark-operations-cli` | 3 | smoke/full | Diagnose failed notebook run, failed pipeline Spark activity, and Livy session health |
| `sqldw-operations-cli` | `tests\evals\sqldw-operations-cli\eval.yaml` | `sqldw-operations-cli` | 1 | `scope: msit-only` | Queryinsights DMV-based slow query analysis in MSSales/MSIT; excluded from default `ci` and portable `operations` |

Operations total: 2 evals / 4 stimuli, of which 1 eval / 1 stimulus is MSIT-only.

### Composition Matrix

| Eval name | Path | Skill loading | Stimuli | Notable tags | What it validates |
|---|---|---|---:|---|---|
| `spark-consumption-cli-isolated` | `tests\evals\spark-consumption-cli-isolated\eval.yaml` | Only `skills\spark-consumption-cli` via wrapper `-SkillDir` | 1 | `type: composition`, smoke | Same Livy stimulus as `spark-consumption-cli`; isolates whether all-skills routing overlap causes failures |

Composition total: 1 eval / 1 stimulus.

## Current Eval File List

| # | Eval file |
|---:|---|
| 1 | `tests\evals\activator-authoring-cli\eval.yaml` |
| 2 | `tests\evals\activator-consumption-cli\eval.yaml` |
| 3 | `tests\evals\dataflows-consumption-cli\eval.yaml` |
| 4 | `tests\evals\eventhouse-authoring-cli\eval.yaml` |
| 5 | `tests\evals\eventhouse-consumption-cli\eval.yaml` |
| 6 | `tests\evals\eventstream-authoring-cli\eval.yaml` |
| 7 | `tests\evals\eventstream-consumption-cli\eval.yaml` |
| 8 | `tests\evals\powerbi-consumption-cli\eval.yaml` |
| 9 | `tests\evals\spark-consumption-cli-isolated\eval.yaml` |
| 10 | `tests\evals\spark-consumption-cli\eval.yaml` |
| 11 | `tests\evals\spark-operations-cli\eval.yaml` |
| 12 | `tests\evals\sqldw-consumption-cli\eval.yaml` |
| 13 | `tests\evals\sqldw-operations-cli\eval.yaml` |

## Graders in Use

All grader types are built-in Vally graders; no custom graders are present in the current inventory.

| Grader | Purpose | Default threshold / expectation | Per-eval overrides / notable usage |
|---|---|---|---|
| `skill-invocation` | Verifies the expected skill is invoked; can also disallow competing skills | Required target skill must be selected | Used for positive routing and negative routing canaries; `spark-consumption-cli-isolated` narrows loaded skill set via `-SkillDir` |
| `completed` | Verifies the agent completed and produced usable output | Completion/output expected | Present across evals as baseline task-completion signal |
| `output-contains` | Checks for required literal substrings | Expected literal appears | Used in pilot evals and selected simple checks; [#242](https://github.com/gim-home/skills-for-fabric/pull/242) moved many cases to regex word-boundary matches |
| `output-matches` | Checks required regex patterns | Expected regex matches output | Used for robust values and commands, e.g. `2\.8[0-9]?`, `.create-merge`, `ExecuteQuery`, `long_running_queries`, `elapsed_time` |
| `output-not-matches` | Fails on forbidden regex output | No fatal errors, unhandled exceptions, stack traces | Present broadly as an error-surface guardrail |
| `token-budget` | Caps total input + output token usage | 500K tokens | `powerbi-consumption-cli`: 1M; `sqldw-operations-cli`: 800K |
| `error-count` | Caps trajectory/runtime errors | 0 errors | Zero-tolerance baseline across evals |
| `wall-time` | Caps elapsed runtime | 5 minutes | Spark evals use 7 minutes for Livy startup; Power BI also documented with 7 minutes in the expansion summary |
| `turn-count` | Caps conversation turns | 20 turns | `powerbi-consumption-cli`: 30 |
| `tool-call-count` | Caps tool invocations | 25 tool calls | `powerbi-consumption-cli`: 40 |

Metric graders added in [#242](https://github.com/gim-home/skills-for-fabric/pull/242) are static/no-LLM-cost checks and establish a baseline for future regression dashboards.

## Execution and Results Flow

| Step | Mechanism |
|---|---|
| 1. Choose evals | `-Skill <eval-name>`, `-Suite <suite-name>`, or all evals |
| 2. Validate runtime | Wrapper checks Node 22+ |
| 3. Substitute workspace | `{{WORKSPACE}}` placeholders are replaced with the supplied workspace name |
| 4. Stage files | Staged YAML written under `tests\.vally-staging\` |
| 5. Execute Vally | `npx --yes @microsoft/vally-cli@0.5.0 eval ... --runs <n>` |
| 6. Store results | `tests\.vally-results\<run-name>\<timestamp>\` |
| 7. Compare results | `tests\compare-vally-results.ps1`, grouped by `skill` or `suite` |

Common commands documented in `tests\evals\README.md`:

```powershell
.\tests\run-vally-eval.ps1 -Workspace "skills-for-fabric-test-YYYYMMDD" -Skill eventhouse-consumption-cli -Runs 3
.\tests\run-vally-eval.ps1 -Workspace "skills-for-fabric-test-YYYYMMDD" -Suite smoke -Runs 1
.\tests\run-vally-eval.ps1 -Workspace "skills-for-fabric-test-YYYYMMDD" -DryRun
.\tests\compare-vally-results.ps1 -GroupBy suite
```

## CI Integration

Current state: no active GitHub Actions workflow runs Vally evaluations. The eval framework is configured and executable locally through the wrapper script.

| CI item | Status | Notes |
|---|---|---|
| `.vally.yaml` suites | Implemented | 7 suites provide filters that CI can call later |
| Local wrapper | Implemented | `tests\run-vally-eval.ps1` handles Node check, staging, and invocation |
| Result comparator | Implemented | `tests\compare-vally-results.ps1` supports skill/suite aggregation |
| Nightly GitHub Actions workflow | Deferred | Planned as Phase B+2: `.github\workflows\fabric-vally-nightly.yml` |
| Node 22 CI pinning | Deferred | Required before hosted CI executes Copilot SDK path reliably |
| Dashboarding | Deferred | Intended to consume metric grader baselines and historical results |

## Work in Flight / Recent PRs

### [#199](https://github.com/gim-home/skills-for-fabric/pull/199) — Merged Pilot

| Field | Value |
|---|---|
| Title | `feat(vally): pilot eval.yaml for 3 skills (#199)` |
| Author | Matan Schaumberg |
| State | Merged |
| Commit / date | `a987928`, 2026-05-25 |
| Scope | Phase B Vally grader pilot |

Added:

- `.vally.yaml` root config with path settings and 7 suite definitions.
- `.gitignore` entries for `tests\.vally-results\` and `tests\.vally-staging\`.
- `tests\evals\README.md` with prerequisites, local run commands, and suite guidance.
- Three pilot evals:
  - `dataflows-consumption-list-and-inspect` (renamed to `dataflows-consumption-cli` in [#242](https://github.com/gim-home/skills-for-fabric/pull/242))
  - `spark-consumption-cli`
  - `sqldw-consumption-cli`

Key decisions:

- Modeled on Wallace Breza's `microsoft/GitHub-Copilot-for-Azure` reference pattern in [PR #2235](https://github.com/microsoft/GitHub-Copilot-for-Azure/pull/2235).
- Used `@microsoft/vally-cli@0.4.0` before the [#242](https://github.com/gim-home/skills-for-fabric/pull/242) upgrade.
- Established `runs: 5`, `timeout: 10m`, `executor: copilot-sdk`, `model: claude-sonnet-4.6`, and `scoring.threshold: 0.8`.
- Kept CI out of scope; local/manual runs only.

Known limitations from the pilot:

- Dataflows pilot scored 68% due to missing workspace/auth context in eval environment.
- Template substitution for `{{WORKSPACE}}` was deferred.
- Simple `shared` substring matching could false-positive.
- Node version pinning in CI was not yet implemented.
- Spark showed routing risk when all skills were loaded.

### [#242](https://github.com/gim-home/skills-for-fabric/pull/242) — Merged Expansion + Metric Graders

| Field | Value |
|---|---|
| Title | `feat(vally): B+1 eval expansion -- 9 new eval.yaml + wrapper + metric graders` |
| Author | Matan Schaumberg |
| State | Merged |
| Commit / date | `fe75a6c`, 2026-05-27 |
| Scope | Phase B+1 expansion from pilot to broad eval catalog |

Added or changed:

- Expanded from 3 to 13 eval YAML files: 12 skill evals plus 1 composition variant.
- Expanded to 27 stimuli across consumption, authoring, and operations.
- Upgraded Vally CLI from `@microsoft/vally-cli@0.4.0` to `0.5.0`.
- Added 9 eval specs:
  - `activator-consumption-cli`
  - `activator-authoring-cli`
  - `eventhouse-authoring-cli`
  - `eventhouse-consumption-cli`
  - `eventstream-authoring-cli`
  - `eventstream-consumption-cli`
  - `powerbi-consumption-cli`
  - `spark-consumption-cli-isolated`
  - `spark-operations-cli`
  - `sqldw-operations-cli`
- Renamed `dataflows-consumption-list-and-inspect` to `dataflows-consumption-cli` for `tags.skill` consistency.
- Added `tests\run-vally-eval.ps1` and `tests\compare-vally-results.ps1`.
- Added metric graders per stimulus: `wall-time`, `turn-count`, `tool-call-count`.
- Improved output checks from brittle `output-contains` patterns to regex `output-matches` with word boundaries.

Key decisions:

- `sqldw-operations-cli` is MSIT-only and excluded from portable `ci` and `operations` suites.
- Spark evals get longer wall-time thresholds because of Livy startup.
- Power BI gets larger token, turn, and tool-call thresholds because semantic model / DAX exploration is heavier.
- Composition matrix validates the routing-overlap hypothesis by loading only the target Spark skill.

Reported live-run signal:

- 12 of 13 evals passed, approximately 92%.
- The one failure was `spark-consumption-cli` in all-skills mode, considered an honest routing-overlap signal.
- Isolated Spark scored higher than all-skills Spark in the PR summary, validating the diagnostic value of the composition variant.

## Known Gaps and Deferred Work

| Gap | Status | Notes |
|---|---|---|
| GitHub Actions Vally workflow | Deferred to Phase B+2 | Nightly cron, Node 22 setup, service principal login, dashboard output |
| Node 22 pinning in CI | Deferred | Required before hosted CI can run the Copilot SDK path reliably |
| LLM-judge graders | Deferred to Phase C | Would add semantic rubric scoring with `type: prompt` / `rubric` |
| Workload-team ownership | Deferred to Phase D | Quality checker rule and CODEOWNERS-style ownership handoff |
| Template substitution | Implemented in wrapper after pilot | `{{WORKSPACE}}` substitution now handled by `tests\run-vally-eval.ps1`; CI still needs adoption |
| False-positive string patterns | Partially addressed | [#242](https://github.com/gim-home/skills-for-fabric/pull/242) moved many checks to regex word boundaries; continue preferring `output-matches` |
| Spark all-skills routing overlap | Open quality signal | `spark-consumption-cli` vs `spark-consumption-cli-isolated` tracks this |
| Authoring coverage gaps | Open | `spark-authoring-cli`, `sqldw-authoring-cli`, `powerbi-authoring-cli`, `dataflows-authoring-cli`, `dataflows-save-as-authoring-cli` |
| Other coverage gaps | Open | `search-consumption-cli`, agents (`FabricDataEngineer`, `FabricAdmin`), utility/guidance skills such as `check-updates`, migration skills |
| MSIT-only portability | By design | `sqldw-operations-cli` requires MSSales/queryinsights; opt in with `msit` suite |

## Coverage Snapshot by Skill Area

| Area | Covered today | Not covered / remaining examples |
|---|---|---|
| Activator | `activator-authoring-cli`, `activator-consumption-cli` | None called out in source data |
| Dataflows | `dataflows-consumption-cli` | `dataflows-authoring-cli`, `dataflows-save-as-authoring-cli` |
| Eventhouse | `eventhouse-authoring-cli`, `eventhouse-consumption-cli` | None called out in source data |
| Eventstream | `eventstream-authoring-cli`, `eventstream-consumption-cli` | None called out in source data |
| Power BI | `powerbi-consumption-cli` | `powerbi-authoring-cli` |
| Spark | `spark-consumption-cli`, `spark-consumption-cli-isolated`, `spark-operations-cli` | `spark-authoring-cli` |
| SQL DW | `sqldw-consumption-cli`, `sqldw-operations-cli` | `sqldw-authoring-cli` |
| Search | None | `search-consumption-cli` |
| Agents | None | `FabricDataEngineer`, `FabricAdmin` |
| Utility/guidance | None | `check-updates`, migration guidance skills |

## Reference Links

| Resource | Link |
|---|---|
| Vally / evaluate repository | <https://github.com/microsoft/evaluate> |
| Built-in grader catalog | <https://literate-engine-r3wnl4v.pages.github.io/reference/graders/> |
| Trajectory reference | <https://literate-engine-r3wnl4v.pages.github.io/reference/trajectory/> |
| Reference implementation pattern | [microsoft/GitHub-Copilot-for-Azure#2235](https://github.com/microsoft/GitHub-Copilot-for-Azure/pull/2235) |
| Pilot PR | [#199](https://github.com/gim-home/skills-for-fabric/pull/199) |
| Expansion PR | [#242](https://github.com/gim-home/skills-for-fabric/pull/242) |
| Local eval README | `tests\evals\README.md` |
| Root Vally config | `.vally.yaml` |