# Changelog

All notable changes to the skills-for-fabric marketplace will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Mashup preview (`executeQuery` + `customMashupDocument`) for `dataflows-authoring-cli` — author-preview-save loop, eval cases, routing test
- Programmatic connection creation in `dataflows-authoring-cli` (`POST /v1/connections`, credential type matrix, Key Vault `passwordReference`)
- Query execution and Arrow stream parsing for `dataflows-consumption-cli` — `executeQuery` against persisted queries and `customMashupDocument`, embedded `{"Error":"…"}` failure detection, PowerShell + bash templates, quickref recipes
- **Pair-level trigger-overlap detector** — `quality_checker.py` now compares the `Triggers:` field token sets of every skill pair via `find_trigger_overlap()`. Pairs where the smaller set is more than half-contained in the other (overlap > 0.5, both sets ≥ 3 triggers, `check-updates` excluded) are reported under a new `trigger_overlaps` key in `quality-report.json` as advisory WARNINGs. Catches the routing-collision class that the whole-description Jaccard matrix and the phrase-level `find_ambiguous_triggers` check miss by construction. Heuristic provenance: Azure/azure-sdk-tools `.github/skills/sensei` — we intentionally adopt only this heuristic, not the Ralph loop or autonomous mutation. Tests in `tests/test_trigger_overlap.py`; docs in `docs/quality-requirements.md` § Anti-Trigger Overlap.
- **Structural `has_triggers_field` check** — `analyze_structural_compliance` now flags skills whose description omits the explicit `Triggers:` field that skill routers index on. Emitted as a normal structural WARNING (severity peer of `has_examples` / `has_must_prefer_avoid`); never blocks merge; `check-updates` exempted. Current catalogue passes uniformly.

### Changed
- **Expanded `synapse-migration` skill** — 11 new resource files covering full Synapse Spark → Fabric migration lifecycle (pool config, lake databases, HMS, notebooks, SJDs, libraries, validation, security, gotchas, orchestration, reporting). SKILL.md updated with API docs, gotcha quick-reference, post-migration guidance, and context loading guide.
- **Compatibility files consolidated** — `compatibility/CLAUDE.md`, `compatibility/.cursorrules`, `compatibility/.windsurfrules`, and `compatibility/AGENTS.md` are now the single source of truth for user-facing AI-tool configs. The release flow flattens them to the public repo root (mirroring the `public/README.md → README.md` pattern), so end users get them automatically when cloning the public repo.

### Removed
- **Stale root duplicates** — deleted internal-repo root `CLAUDE.md`, `.cursorrules`, `.windsurfrules`. They were drift-prone copies of `compatibility/`-equivalent files and served no contributor purpose. Root `AGENTS.md` is retained as a contributor-only file (see line 3 of `AGENTS.md`), matching the role of `.github/copilot-instructions.md` for Copilot.
- Dropped `compatibility/**` from `package.json` `files` since the folder is no longer part of the public package layout.
- **Deleted `.github/workflows/sync-to-public.yml`** — `ReleaseScripts/PublishToPublic.ps1` is now the single sync path. The workflow auto-fired on `release: published` while the PS1 (the documented "core-team responsibility" per `docs/plugins-guide.md`) is run manually, so both could race after `CreateFullRelease.ps1 -CommitAndPush` created a release tag. The PS1 also has `-DryRun` for safe preview, structured arrays, and clearer validation — none of which the workflow offered. One implementation eliminates both the race and the recurring drift between the two paths.
- **`quality-report.json`** is no longer tracked. It is a generated artifact from `python .github/workflows/quality_checker.py` and is now produced fresh by CI, avoiding the recurring "report out of sync with current branch state" review noise.

### Fixed
- **`skills/activator-authoring-cli/references/action-types.md` and `SKILL.md` — UDF action `parameterType` and dynamic-parameter shape.** Three doc gaps that caused 400s when authoring UDF Fabric item actions: (1) the binding's `parameterType` must use Activator's canonical values `String` / `Number` / `Boolean` rather than the Fabric function metadata's Python `dataType` (`str` / `float` / `int` / `bool`) — the rule validator rejects raw Python type names. The prior doc telling authors to pass metadata values through unchanged was never end-to-end verified. New conversion table and an updated worked UDF binding example. (2) `AttributeReference` envelope inside `FabricItemParameter.parameterValue` differs from its envelope inside `ScalarSelectStep` / `DimensionalFilterStep`: `type: "complexReference"` with no `name` field vs `type: "complex"` + `name: "attribute"`. Added a contrast table. (3) `AttributeReference.entityId` inside `parameterValue` must resolve to a `BasicEventAttribute`; `IdentityPartAttribute` returns `400 Invalid TimeSeriesView payload.` with no useful hint. Also collapsed Step 6 in `SKILL.md` to a pointer that defers UDF-specific details to `action-types.md`. Validated end-to-end against real Fabric in eval-activator-authoring-plus-consumption ACA-10: rule update returned 200 and the readback round-tripped with `parameterType: "String"` / `"Number"` and the `complexReference` envelope.
- **`skills/activator-authoring-cli/SKILL.md` and `skills/activator-consumption-cli/SKILL.md` — strengthen routing imperatives in both descriptions, expand trigger phrases.** Both descriptions changed from permissive *"Use when the user wants to: …"* to imperative `**Invoke this skill** whenever the user wants to: …`, and added an explicit `**Invoke this skill before asking clarifying questions / before answering questions**` directive so the agent delegates *before* it inlines the work itself. Authoring triggers expanded with `"create an activator"`, `"create a reflex"`, `"create an activator item"`, `"create an alert item"` to cover the `create-basic` smoke prompt's natural phrasing. Consumption triggers expanded with `"list alerts"`, `"list reflex items"`, `"show activator items"`, `"find activator named"` to cover the `list-baseline` smoke prompt's natural phrasing. The natural-language routing tests `activator-authoring-notify-me-routing`, `activator-authoring-create-basic`, and `activator-consumption-list-baseline` were intermittently failing because the agent recognized the request was Activator-related but answered inline or via direct `az rest` calls instead of formally invoking the skill (so the smoke harness's `expectedSkills` check saw no `● skill(activator-…-cli)` line). The previous permissive *"Use when"* phrasing read as *"this skill is suitable when X"* rather than *"you must invoke this skill when X"*; the new imperative phrasing biases the model toward delegation. No prompt-engineering workarounds in `tests/tests.json` — the tests keep user-realistic natural phrasing so they continue to verify routing health.
- **`tests/tests.json` — `activator-authoring-notify-me-routing` `expectedResults`.** Relaxed from `["Activator", "rule"]` to `["Activator"]`. The prompt explicitly allows the agent to ask for event/action clarification rather than authoring a rule, but the previous `expectedResults` required both strings; the agent's clarification response contains "Activator" but not "rule", so the test could fail despite correct routing. The skill-routing check (`expectedSkills: ["activator-authoring-cli"]`) still enforces the test's stated intent.
- **`tests/full-eval-tests/plan/03-individual-skills/eval-activator-authoring.md` — AAC-14 rubric.** Tightened the "dynamically sourced" assertion into explicit structural checks the LLM judge can verify from the decoded payload: canonical `parameterType` (`String` / `Number` / `Boolean`, not raw Python type names), `parameterValue.values` contains an `AttributeReference` / `EventFieldReference` part with `type: "complexReference"`, and the reference resolves to a `BasicEventAttribute` (not `IdentityPartAttribute`). Prevents a regression of the `str` / `float` claim landing without a deterministic eval signal again.
- **`skills/databricks-migration/SKILL.md` and `resources/dbutils-to-notebookutils.md`** — corrected several inaccurate `notebookutils` capability claims so porting guidance no longer pushes users to abandon working migrations or hand-roll workarounds for APIs that already ship in `notebookutils`. Key fixes: `fs.mount/unmount/mounts` are supported (not "use OneLake Shortcuts only"), `fs.mv`/`fs.head` signatures and defaults differ from `dbutils` (not "identical"), `session.restartPython()` is the `dbutils.library.restartPython()` equivalent, runtime context keys are `currentWorkspaceId`/`currentNotebookId`/`activityId` (no `parameters` key), `dbutils.widgets` maps to parameter cells (not `runtime.context["parameters"]`). Added missing rows for `fs.exists`/`fs.fastcp`/`fs.getMountPath`/`fs.getProperties`, `credentials.getToken`/`putSecret`/`isValidToken`, `notebook.runMultiple`/`validateDAG`/CRUD, and `session.stop`. Each row verified against current Microsoft Learn `notebookutils` docs.
- **`skills/check-updates/SKILL.md` — repair the broken update mechanism for 0.3.0+ users.** The Copilot CLI plugin install layout (`~/.copilot/installed-plugins/fabric-collection/fabric-skills/`) doesn't match what the skill assumed: it has no `package.json` (only `.github/plugin/plugin.json`) and no `.git/` directory, so Step 1 (read local version) and Method A (`git fetch origin main`) both silently fail there, forcing every plugin user through Methods B / C. The Update Commands section also pointed users at `./install.ps1` / `./install.sh`, which the 0.3.0 release intentionally removed from the public repo (excluded from the publish flow and stripped from the public `package.json`). Updated Step 1 to read whichever manifest is present, scoped Method A to git-clone installs only (with both `.git`-as-directory and `.git`-as-file working-tree shapes covered), replaced the install-script lines with `git pull`-only guidance, and added a "plugin renamed in 0.3.0" recovery note for users still on the old `skills-for-fabric@fabric-collection` plugin name (uninstall + reinstall as `fabric-skills@fabric-collection`).
- **`marketplace.json` — restore `skills-for-fabric@fabric-collection` as a deprecated alias of `fabric-skills@fabric-collection`.** Pre-0.3.0 users have an installed-plugin record whose `name` is `skills-for-fabric`, but 0.3.0's marketplace renamed that id to `fabric-skills`. Their `/plugin update skills-for-fabric@fabric-collection` therefore fails its name lookup against the current marketplace and silently no-ops — they can never receive the SKILL.md fix above (or any future fix) via the normal update path. Added an `aliases` block to `build/marketplace.config.json` and a corresponding emitter in `build/build_plugins.py:generate_marketplace` that produces a duplicate `skills-for-fabric` entry pointing at `./plugins/fabric-skills` (same source as the canonical `fabric-skills` entry, with a deprecation prefix on its description). Verified empirically against a local marketplace fixture (3-phase test simulating the rename): `/plugin update <legacy-id>` first fails with `Plugin "<legacy-id>" not found in marketplace`, then succeeds with `v0.1.0 → v0.3.0` once the alias entry is published. The Copilot CLI marketplace.json schema (per `docs.github.com/en/copilot/reference/cli-plugin-reference#marketplacejson-fields`) imposes no uniqueness constraint on plugin entry names, so multiple entries pointing at the same `source` is supported behavior. The emitter also fail-fasts on alias misconfigurations: an alias whose `of` references an unknown plugin, an alias name colliding with a canonical plugin, or duplicate alias names.
- **`package.json` — drop stale `install.ps1`, `install.sh`, `plugin.json` entries** from the `files` array (none of those files exist at the repo root anymore). Updated the `postinstall` message accordingly.
- **Single release path** — eliminated the silent drift between `ReleaseScripts/PublishToPublic.ps1` and `.github/workflows/sync-to-public.yml` (the latter has now been deleted; see Removed). Previously they disagreed on whether to ship the internal `compatibility/` folder and which `CLAUDE.md` / `.cursorrules` / `.windsurfrules` were copied.
- `tests/run-smoke-tests.ps1` and `tests/run-full-tests.ps1` — restored the full Azure Key Vault portal URL printed in the prerequisites banner. The `vaultResourceUri` and `vaultId` portal URL segments were missing from the `#view/...` fragment, causing the portal to return "missing the required parameter(s) 'vaultId, vaultResourceUri'" when contributors clicked the link to download the test certificate.
- `.github/coverage-policy.yml` — removed the stale `spark-operations-cli` smoke allow-missing entry. PR #138 added three smoke tests for `spark-operations-cli` in `tests/tests.json` (`spark-operations-failed-notebook`, `spark-operations-pipeline-diagnosis`, `spark-operations-session-health`) but did not remove the matching exemption, which `coverage_enforcement.py` flagged as a stale tracked allowance on every subsequent PR.
- **`tests/coverage_enforcement.py` — close stale-on-arrival exemption gap.** A new skill that ships with both coverage and an `allowMissing` entry would previously merge silently: the changed-skill path returned early on `has_coverage`, and the baseline stale check filtered out skills not present in `base_ref`. After merge, the now-visible stale entry then broke every subsequent PR until cleaned up. Added a violation in `_evaluate_coverage_requirement` that fires when `is_new_skill and skill_name in allow_missing_entries` and the skill has coverage, plus a regression test (`test_new_skill_with_coverage_cannot_keep_allow_missing_entry`) modeling PR #138's exact scenario (rename PR adding a new skill name, smoke tests, and a carried-forward exemption all in one change).

## [0.3.0] - 2026-05-06

### Changed
- **Public release documentation** — public publishing now uses curated `public/README.md`, `public/CHANGELOG.md`, and `public/SECURITY.md` sources for the Microsoft repo while keeping the internal contributor-focused files private.
- **Renamed `spark-diagnostics-cli` → `spark-operations-cli`** and expanded into comprehensive Spark diagnostics skill with automated 7-step triage workflow, Spark Monitoring API integration, pipeline run diagnosis (P1–P6), Tier 2 SHS escalation, and retention-expired fallback. 4 new reference files added: `diagnostic-workflow.md`, `pipeline-diagnosis.md`, `jobinsight-api.md`, `spark-history-server.md`.
- **Renamed `sqldw-monitoring-cli` → `sqldw-operations-cli`** to align with the three-category governance (`-authoring-`, `-consumption-`, `-operations-`). Folder, SKILL.md `name:`, ownership manifest, agents, README, docs, compatibility files, and tests updated.
- **Manifest-driven plugin builds (Stage 2 — partial)** — plugins are now declared via `plugins/<name>/plugin.json` manifests listing the skills, agents, and MCP servers each plugin includes. The materialized plugin trees (`plugins/<name>/{skills,agents,common,.mcp.json}`) are produced by `build/build_plugins.py` from the canonical `skills/`, `agents/`, `common/` sources and are gitignored — only the manifest is checked in. The `common/*.md` closure is auto-derived by parsing `../../common/X.md` references inside each included skill, so `common/` files no longer need to be hand-mirrored per plugin. CI workflow and marketplace generation deferred to a follow-up.
- **Plugin installation granularity (Stage 1)** — each plugin now ships from its own self-contained source directory under `plugins/<name>/`, instead of all plugins sharing `"source": "./"`. Installing `fabric-authoring` no longer copies consumption skills (and vice versa). Internal repo files (`tests/`, `docs/`, `compatibility/`, `ReleaseScripts/`, dev configs) are no longer shipped to users.
- Each plugin now carries its own `.mcp.json` scoped to the MCP servers it actually needs (`fabric-authoring` and `fabric-operations` are empty; `fabric-consumption` and `fabric-skills` keep `PowerBIQuery`).
- Both `.claude-plugin/marketplace.json` and `.github/plugin/marketplace.json` updated to the new per-plugin `source` paths and remain byte-identical.
- Version bumped to `0.3.0` to reflect the distribution change.
- Updated `common/COMMON-CLI.md` — Added Catalog Search API as item discovery method alongside existing list-and-filter pattern
- Updated `common/COMMON-CORE.md` — Added Catalog Search API spec and cross-workspace item resolution

### Added
- New `skills/activator-authoring-cli/` — Create and manage Fabric Activator (Reflex) items, sources, rules, conditions, and actions via Fabric REST APIs and `az rest`.
- New `skills/activator-consumption-cli/` — Inspect existing Fabric Activator items, definitions, sources, rules, conditions, and actions via read-only Fabric REST API calls.
- New Activator smoke, individual eval, and combined eval coverage under `tests/`.
- New `skills/dataflows-save-as-authoring-cli/` — Dataflows Gen1 → Gen2 CI/CD save-as authoring skill with 4-phase workflow (Readiness Assessment, Pre-flight Checks, Execute Save-As via `saveAsNativeArtifact` API, Post-Save-As Validation). Includes risk assessment framework for 7 signal types (incremental refresh, BYOSA storage, Power Automate triggers, pipeline dependencies, linked entities, DirectQuery, caller-not-owner), platform-specific gotchas (Windows az.cmd JSON output, envelope wrapping, idempotency), and end-to-end CLI recipes for tenant-wide and per-dataflow save-as operations. Included in `fabric-authoring` and `fabric-skills` plugin manifests.
- New `skills/dataflows-save-as-authoring-cli/references/risk-assessment-guide.md` — Detailed detection logic, API calls, and classification criteria for 7 risk signals evaluated during readiness scan.
- New `skills/dataflows-save-as-authoring-cli/references/upgrade-cli-quickref.md` — API reference for `saveAsNativeArtifact` (request/response, parameters, error codes), gotchas (inline body envelope wrapping, Windows az.cmd `-o json` failures, non-idempotency), and step-by-step save-as examples.
- New eval test plan `tests/full-eval-tests/plan/03-individual-skills/eval-dataflows-save-as-authoring.md` with coverage for readiness scan accuracy, save-as success paths, error handling, and tenant-wide Admin API workflows.
- New `fabric-operations` plugin — bundles `sqldw-operations-cli` (and `check-updates`) for users who only need diagnostics and performance investigation skills.
- `powerbi-authoring-cli` is now declared in `fabric-authoring` and `fabric-skills` (previously only existed canonically in `skills/`).
- `sqldw-operations-cli` is also included in the `fabric-skills` mega-bundle.
- New `skills/search-consumption-cli/` — Search the OneLake catalog to find Fabric items by name, description, workspace name, or type via `az rest`
- New `.github/skill-ownership.yml` manifest for repo ownership buckets across checked-in skills
- New `docs/contributor-kit.md` contributor guide for ownership and coverage expectations
- New `tests/test_skill_ownership_manifest.py` validation for keeping the ownership manifest in sync with checked-in skills
- New `skills/spark-operations-cli/` (originally `spark-diagnostics-cli`) — Diagnostic skill for Spark job failure triage, Livy session health monitoring, and performance bottleneck analysis using Fabric REST APIs and GA Spark Monitoring APIs
- New `common/SPARK-MONITORING-CORE.md` — Shared reference for GA Fabric Spark Monitoring APIs (Spark Advisor, Resource Usage, History Server, Driver/Executor Logs) used by all Spark skills
- Updated `agents/FabricDataEngineer.agent.md` with `spark-operations-cli` delegation
- Updated compatibility files (AGENTS.md, CLAUDE.md, .cursorrules, .windsurfrules) with diagnostic skill references
- New `skills/synapse-migration/` — Migration skill for Azure Synapse Analytics → Microsoft Fabric. Covers `mssparkutils` → `notebookutils` API mapping, Linked Services → Data Connections/OneLake Shortcuts, Dedicated SQL Pool → Fabric Warehouse (T-SQL gaps, COPY INTO), Synapse Pipelines → Fabric Pipelines, and Spark pool configuration differences.
- New `skills/hdinsight-migration/` — Migration skill for Azure HDInsight → Microsoft Fabric. Covers `HiveContext`/`SparkContext` → `SparkSession`, WASB/ABFS → OneLake path conversion, Hive DDL → Delta Lake / Lakehouse schemas, Oozie → Fabric Pipelines, and introducing `notebookutils` as net-new capability.
- New `skills/databricks-migration/` — Migration skill for Databricks → Microsoft Fabric. Covers exhaustive `dbutils` → `notebookutils` API mapping (`fs`, `secrets`, `notebook`), widget → parameter cell replacement, `dbutils.library` → Fabric Environments, Unity Catalog → Lakehouse schema migration, Databricks Jobs → SJD, MLflow → Fabric ML Experiments, and Delta Sharing → OneLake Shortcuts.
- New `agents/FabricMigrationEngineer.agent.md` — Migration orchestration agent for cross-platform workload migrations (Synapse/HDInsight/Databricks → Fabric). Defines 6-phase migration framework (Assessment → Architecture Mapping → Environment Setup → Code Migration → Validation → Cutover) and delegates to migration skills + authoring skills.
- Updated `agents/FabricDataEngineer.agent.md` with delegation to `FabricMigrationEngineer` for all workload migration requests.

- New `skills/eventhouse-consumption-cli/` — Read-only KQL queries against Fabric Eventhouse and KQL Databases via `az rest`
- New `skills/eventhouse-authoring-cli/` — KQL management commands (table management, ingestion, policies, materialized views, functions) via `az rest`
- New `common/EVENTHOUSE-CONSUMPTION-CORE.md` — KQL query patterns, operators, data types, performance best practices
- New `common/EVENTHOUSE-AUTHORING-CORE.md` — KQL management command reference, policies, ingestion patterns, schema evolution
- Updated `agents/FabricDataEngineer.agent.md` with KQL skill delegation
- Updated compatibility files (AGENTS.md, CLAUDE.md, .cursorrules, .windsurfrules) with KQL patterns and skill references
- New `agents/FabricDataEngineer.agent.md` data engineering orchestration agent for medallion resource guidance.
- New `agents/FabricAdmin.agent.md` administration orchestration agent for capacity, governance, cost optimization, and workspace documentation.
- New `agents/FabricAppDev.agent.md` application developer agents, for building applications connected to Fabric
- **Consumer Skills**: `powerbi-consumption-cli`
- **spark-authoring-cli**: New `resources/notebook-api-operations.md` resource — step-by-step CLI guide for reading and updating Fabric notebook content via REST API. Covers: `getDefinition`/`updateDefinition` full LRO flow, base64 encode/decode patterns, cell modification examples, and an end-to-end script.
- **spark-authoring-cli** SKILL.md: Added 9 new TOC entries pointing to `notebook-api-operations.md` sections.
- **SPARK-AUTHORING-CORE.md**: Added 4 new gotchas (#11–#14): HTTP 411 empty body, HTTP 400 `updateMetadata` flag, `getDefinition` `/result` suffix, and source line `\n` requirement. Added `getDefinition` read pattern to Quick Reference decision guide.
- Hybrid architecture documentation updates describing Agents → Skills → Common layering and the skill-vs-agent decision framework.
- New `skills/dataflows-authoring-cli/` — Create, update, and manage Fabric Dataflows Gen2 artifacts and Power Query M mashup definitions via CLI
- New `skills/dataflows-consumption-cli/` — Explore, monitor, and query Fabric Dataflows Gen2 artifacts via CLI
- New `common/DATAFLOWS-AUTHORING-CORE.md` — Dataflows Gen2 authoring patterns, REST API surface, definition structure, M code, connections, ALM
- New `common/DATAFLOWS-CONSUMPTION-CORE.md` — Dataflows Gen2 consumption patterns, monitoring, parameters, definition exploration
- New `skills/eventstream-authoring-cli/` — Create, configure, and deploy Fabric Eventstream real-time ingestion pipelines via CLI (20 source types, 7 operators, 4 destinations)
- New `skills/eventstream-consumption-cli/` — List, inspect, and monitor Fabric Eventstream pipelines and topologies via CLI
- New `common/EVENTSTREAM-AUTHORING-CORE.md` — Eventstream resource model, source/operator/destination catalogs, item definitions (base64 pattern), lifecycle APIs
- New `common/EVENTSTREAM-CONSUMPTION-CORE.md` — Eventstream discovery, topology inspection, health monitoring, validation checklists
- New `common/SPARK-NOTEBOOK-AUTHORING-CORE.md` — Shared Spark notebook authoring guidance: code generation approach, rules, module index with notebookutils API references
- New `common/notebook-authoring/` module folder — 9 modules (context resolution, lakehouse paths/tables, connections, library management, ML workflow, notebook resources, troubleshooting)
- New `docs/common-folder-guide.md` section documenting the module folder pattern for `common/`

### Changed
- Updated contributor and compatibility documentation to reflect agent-based orchestration in addition to skills.
- Updated `agents/FabricDataEngineer.agent.md` with Dataflows skill delegation and `dataflows-save-as-authoring-cli` save-as delegation
- Updated `agents/FabricAdmin.agent.md` with Dataflows skill delegation and Gen1→Gen2 save-as oversight delegation
- Updated `marketplace.json` plugin bundles with Dataflows skills (including `dataflows-save-as-authoring-cli`)
- Updated compatibility files (CLAUDE.md, .cursorrules, AGENTS.md, .windsurfrules) with Dataflows references (Gen1→Gen2 save-as patterns)
- Clarified the contributor validation workflow with explicit pre-merge commands, a structured `Validation Results` format for PRs, and guidance on when to use the coverage gap report versus the smoke / full-eval runners.
- Added blocking common-infra validation for shared auth/token guidance and shared `sqlcmd` setup guidance, plus encoding checks that now fail unreadable or mojibake-corrupted skill markdown files with matching semantic pytest coverage.
- Added enforced new-skill coverage policy via `.github/coverage-policy.yml`, a fast PR validation workflow with one sticky summary comment, required `Validation Results` gating for skill PRs, skill-catalog sync checks, and security-report artifact fixes that remove noisy PR comments.
- **spark-authoring-cli**: Added notebook cell code authoring capabilities (PySpark, Scala, SparkR, SQL) with new triggers and Rule 4 for notebook authoring
- Updated `agents/FabricDataEngineer.agent.md` with notebook code authoring delegation to `spark-authoring-cli`

## [0.1.6] - 2026-02-10

### Added
- Skills compatibility test for validating skill routing and disambiguation

### Changed
- Updated plugins to version 0.1.6

## [0.1.5] - 2026-02-09

### Added
- Functional tests for the project
- Skill routing tests replacing Fabric integration tests
- Check for updates in Spark consumption skill

### Changed
- Renamed data-engineering skills to Spark
- Refactored the plugins
- Stricter semantic similarity thresholds (30% error, 20% warning)
- Optimized skills with API parameterization and token reduction
- Updated quality check for content review

### Fixed
- Updated .gitignore to exclude pycache files
- Encoding issues and duplicate triggers
- Livy endpoints with versioned paths and MSIT authentication

## [0.1.4] - 2026-02-08
### Added
- Feature/data analyst odbc (#5)
- Fabric Data Agent skills (dev and eval) (#2)

### Changed
- Enhance Data Engineering Skills: Session Management & Notebook Execution (#8)
- Merge branch 'master' of https://github.com/gim-home/skills-for-fabric
- Rename skill to spark-sql-odbc (#7)
- Fabric Data Engineering Skills  + Comprehensive Security Infrastructure (#3)

### Fixed
- Repo path in README (#6)

## [0.1.3] - 2026-02-07

### Added
- Fixed update command

## [0.1.2] - 2026-02-07

### Added
- Automatic plugin updates

## [0.1.0] - 2026-02-04

### Added
- Initial release of Microsoft Fabric Skills marketplace
- **Developer Skills**: `sqldw-authoring-cli`
- **Consumer Skills**: `sqldw-consumption-cli`
- **End-to-End Skills**: tbd
- **Update Checking**: Automatic update notifications at session start
- Cross-tool compatibility (GitHub Copilot CLI, VS Code, Claude Code, Cursor, Windsurf, Codex/Jules)
- Installation scripts for Windows (`install.ps1`) and Unix (`install.sh`)
- MCP server registration scripts

[Unreleased]: https://github.com/gim-home/skills-for-fabric/compare/v0.3.0...HEAD
[0.3.0]: https://github.com/gim-home/skills-for-fabric/compare/v0.1.6...v0.3.0
[0.1.6]: https://github.com/gim-home/skills-for-fabric/compare/v0.1.5...v0.1.6
[0.1.5]: https://github.com/gim-home/skills-for-fabric/compare/v0.1.4...v0.1.5
[0.1.4]: https://github.com/gim-home/skills-for-fabric/compare/v0.1.0...v0.1.4
[0.1.3]: https://github.com/gim-home/skills-for-fabric/compare/v0.1.0...v0.1.3
[0.1.2]: https://github.com/gim-home/skills-for-fabric/compare/v0.1.0...v0.1.2
[0.1.0]: https://github.com/gim-home/skills-for-fabric/releases/tag/v0.1.0
