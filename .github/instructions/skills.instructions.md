---
applyTo: "skills/**/*.md"
---

# Skill Content Review Guidelines

## Purpose

Apply when reviewing changes to `skills/**/*.md`. CI (`quality_checker.py`) enforces YAML frontmatter, update-notice blockquote, encoding, link validity, trigger uniqueness, Jaccard < 30%, and common-infra leakage — do NOT re-flag those. Cite the CONTRIBUTING.md section per finding.

## Fabric REST API accuracy

When a skill or `references/` file refers to a Fabric REST API, verify against https://learn.microsoft.com/en-us/rest/api/fabric (full checklist in [`core-team-only.instructions.md`](core-team-only.instructions.md)).

## SKILL.md structure

Warning-only or unenforced in CI; flag when missing:

- CRITICAL NOTES on workspace/item resolution (list workspaces/items, then JMESPath filter)
- `Must` / `Prefer` / `Avoid` sections
- At least one `Examples` block (code or prompt/response)

## Naming convention

Skill folders MUST match one of:

- `{endpoint}-authoring-{access_method}` (developer workflows)
- `{endpoint}-consumption-{access_method}` (interactive query)
- `{endpoint}-operations-{access_method}` (workload operator)
- `e2e-{name}` (cross-workload end-to-end)
- Exceptions: `databricks-migration`, `hdinsight-migration`, `synapse-migration`

Flag new top-level skills with `-admin-` (use `FabricAdmin` agent), `-monitoring-` (use `-operations-`), `-security-` (use `{endpoint}-{spec}-{authoring|consumption|operations}-cli`).

## Description quality

The frontmatter `description` MUST start with an action verb, name specific technologies/SDKs/tools, and distinguish from siblings. Flag vague phrasing like "Helps with X" or "Use this skill for Y".

## Anti-patterns from other tools

Flag patterns from other ecosystems leaking in:

- `dbutils.widgets` (Databricks) — Fabric uses `notebookutils` parameter cells.
- `dbfs:/` URIs (Databricks) — Fabric uses `abfss://` OneLake URIs.
- `mssparkutils.credentials.getToken('keyvault'...)` (Synapse) — replace with `notebookutils`.
- HDInsight cluster CLI in skills not under `hdinsight-*`.

## Content that belongs in `common/`

`SKILL.md` MUST NOT inline `az login` flows, `az account get-access-token` recipes, `sqlcmd` setup / connection strings, tool-install commands (`pip install`, `npm install`, download links), or workspace/item resolution via REST. These belong in `common/COMMON-CLI.md` / `common/COMMON-CORE.md`; flag the offending block with the specific common file it should reference.

More broadly: if a PR adds the same paragraph or checklist to 3+ `SKILL.md` files (verbatim or paraphrased), recommend extracting it to `common/<TOPIC>-CORE.md` (shape: existing `common/SPARK-CONSUMPTION-CORE.md`, `common/COMMON-CLI.md`) and replacing each duplicate with a one-line link; each SKILL.md keeps only its skill-specific delta. Candidates: prereqs, default-function rules, NULL / content-filter behavior, multimodal links, language tables. Suggest the proposed `common/` filename in the comment. `common/` additions need core-team approval per [`core-team-only.instructions.md`](core-team-only.instructions.md); a follow-up PR is acceptable.

## Size and copy-paste templates

`SKILL.md` over ~15,000 tokens (rough proxy: > 60 KB) is blocking — split into `references/` or move shared content to `common/`. Flag long verbatim code blocks (> 30 lines) the user is meant to paste verbatim; skills should guide the LLM to generate code, not ship templates.

## PR body Validation Results — substantive content

Verify the PR body's `## Validation Results` section is filled in (CI checks heading presence only):

- Smoke / Individual eval / Combined eval rows present with real `PASS` / `FAIL` / `N/A` (rationale for `N/A`), not template strings.
- `Command / Plan` cell names a real plan path (e.g. `tests/full-eval-tests/plan/03-individual-skills/eval-<skill>.md`) or smoke command, not the placeholder.
- Manual Testing Details has pasted output, a gist, or concrete prompts that exercise the new code paths.
