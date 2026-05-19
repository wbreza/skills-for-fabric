---
applyTo: "tests/**"
---

# Test Coverage Review Guidelines

## Purpose

Apply when reviewing changes under `tests/`. CI (`coverage_enforcement.py`, `test_semantic.py`, `test_skill_ownership_manifest.py`) already enforces eval-plan presence and ownership-manifest validity. Do NOT re-flag those. Focus on substantive coverage gaps below and cite the CONTRIBUTING.md section per finding.

## Eval plan minimum (5 cases)

For a new or renamed skill, `tests/full-eval-tests/plan/03-individual-skills/eval-<skill>.md` MUST contain at least 5 cases. Each case MUST have all four fields:

- Case ID (unique, e.g. `SA-01`)
- Prompt (exact user prompt)
- Expected Result (what a correct response looks like)
- Pass Criteria (objective pass/fail rule)

Flag plans with fewer than 5 cases or cases missing any of the four fields.

## Baseline (no-skill) validation

Required for NEW skills only. The PR `Validation Results` section MUST record a without-skill vs. with-skill delta proving the skill adds value. NOT required for renames or expansions of existing skills (CONTRIBUTING.md scopes this to "Before submitting a new skill"). Do not flag baseline missing on a rename.

## Rename consistency

When a skill is renamed, every reference to the old name embedded in eval artifacts MUST be updated:

- Case ID prefixes (e.g. `SD-01` → `SO-01`)
- Fixture / sample-data names (e.g. `spark_diagnostics_failing_notebook` → `spark_operations_failing_notebook`)
- References in Data Setup, Pass Criteria, and Data Teardown sections
- File names of supporting artifacts under `tests/full-eval-tests/data/` if any

Flag any eval-plan file in this PR whose Case ID prefix or fixture name still embeds the old skill name.

## Routing parity for new triggers

Whenever `SKILL.md` adds or removes trigger phrases (the YAML `description`, "When to use", or any "Triggers" list), the test surface MUST match:

- `tests/test_routing.py` — the per-skill prompt class (e.g. `Test<Skill>Routing`) or its `*_PROMPTS` constant should include at least one prompt for each new trigger surface.
- `tests/tests.json` — at least one entry with `expectedSkills: ["<skill-name>"]` for each new trigger surface.

If new triggers are added without matching test entries, routing regressions will not be caught nightly. Flag explicitly which trigger has no test coverage and propose a concrete prompt for it.

## tests.json schema

Each entry in `tests/tests.json` should include:

- `prompt` (the exact user input)
- `expectedSkills` (list of canonical skill folder names)

Flag entries whose `expectedSkills` reference a folder that no longer exists in `skills/` (rename leftover) or whose `prompt` is empty / placeholder.

## Prompt anti-patterns

Prompts in `tests/tests.json` MUST read like a real user would phrase them. A prompt MUST NOT name a skill by its folder name with a verb of invocation. CI fails on `(using|use|via|through|invoke)\s+(?:the\s+)?<skill-name>\s+skill` where `<skill-name>` matches an existing `skills/<name>/` folder (see `.github/scripts/check_test_prompt_anti_patterns.py`).

WRONG: `Using the activator-authoring-cli skill, create an Activator named X.`

Why: naming the skill explicitly short-circuits routing verification — the smoke catalog stops measuring whether `description` / triggers route for natural phrasings, and a regression goes unnoticed. The fix is on the skill side (strengthen `description`, add disambiguation triggers), not the prompt side.

## test_routing.py rename leftovers

When a skill is renamed, ensure:

- The class is renamed (e.g. `TestSparkDiagnosticsRouting` → `TestSparkOperationsRouting`).
- Constants embedding the old name are renamed.
- Imports / fixture references match the new name.

Flag any class, constant, or fixture name still embedding the old skill name.
