---
applyTo: "skills/**/*.md"
---

# Skill Content Review Guidelines

## Purpose

Apply when reviewing changes to `skills/**/*.md`. CI (`quality_checker.py`) already enforces YAML frontmatter, update-notice blockquote, encoding, link validity, trigger uniqueness, Jaccard < 30%, and common-infra leakage. Do NOT re-flag those. Focus on the items below and cite the CONTRIBUTING.md section + file path per finding.

## Fabric REST API accuracy

When a skill or `references/` file refers to a Fabric REST API, verify against https://learn.microsoft.com/en-us/rest/api/fabric (full checklist in [`core-team-only.instructions.md`](core-team-only.instructions.md)).

## SKILL.md structure

CI (`quality_checker.py`) already blocks on missing YAML frontmatter and missing update-check blockquote — do NOT re-flag those. The following items are warning-only or unenforced in CI; flag them when missing:

- CRITICAL NOTES on workspace/item resolution (list workspaces/items, then JMESPath filter)
- `Must` / `Prefer` / `Avoid` sections
- At least one `Examples` block (code or prompt/response)

Flag any of these missing.

## Naming convention

Skill folder names MUST match one of:

- `{endpoint}-authoring-{access_method}` (developer workflows)
- `{endpoint}-consumption-{access_method}` (interactive query)
- `{endpoint}-operations-{access_method}` (workload operator: monitoring, diagnostics, troubleshooting)
- `e2e-{name}` (cross-workload end-to-end)
- Sanctioned exceptions: `databricks-migration`, `hdinsight-migration`, `synapse-migration`

Flag any new top-level skill with `-admin-` (use the `FabricAdmin` agent), `-monitoring-` (use `-operations-`), or `-security-` as a top-level suffix (use compound endpoint `{endpoint}-{specialization}-{authoring|consumption|operations}-cli`).

## Description quality

The frontmatter `description` MUST start with an action verb, mention specific technologies/SDKs/tools, and distinguish from sibling skills. Flag vague descriptions like "Helps with X" or "Use this skill for Y."

## Anti-patterns from other tools

Fabric uses `notebookutils` parameter cells, OneLake, and `mssparkutils`. Flag the following tool-specific patterns leaking into Fabric skills:

- `dbutils.widgets` (Databricks) — Fabric uses parameter cells via `notebookutils`.
- `dbfs:/` URIs (Databricks) — Fabric uses OneLake `abfss://` URIs.
- `mssparkutils.credentials.getToken('keyvault'...)` Synapse pattern — replace with `notebookutils` patterns.
- HDInsight cluster CLI commands in skills not under `hdinsight-*`.

## Auth/tooling delegation

`SKILL.md` MUST NOT include any of:

- `az login` flows
- `az account get-access-token` recipes
- `sqlcmd` setup or connection-string templates
- Tool-install commands (`pip install`, `npm install`, download links)
- Workspace/item resolution via REST as inline recipes

These belong in `common/COMMON-CLI.md` and `common/COMMON-CORE.md`. Flag the offending block with the specific common file it should reference.

## Size cap

`SKILL.md` over ~15,000 tokens (rough proxy: > 60 KB markdown) is blocking. Suggest splitting into `references/` or moving shared content to `common/`.

## Copy-paste templates

Skills should guide the LLM to generate code on demand, not ship copy-pasteable templates. Flag long verbatim code blocks (> 30 lines) that the user is meant to paste verbatim.

## PR body Validation Results — substantive content

When this PR touches `skills/`, verify the PR body's `## Validation Results` section is substantively filled in (CI checks heading presence only):

- Smoke / Individual eval / Combined eval rows present.
- Each row has a real `PASS` / `FAIL` / `N/A` (with rationale for `N/A`), not the literal template strings.
- The `Command / Plan` cell names a real plan path (e.g. `tests/full-eval-tests/plan/03-individual-skills/eval-<skill>.md`) or a real smoke command, not the placeholder.
- Manual Testing Details includes pasted output, a gist link, or concrete prompts that exercise the new code paths.
