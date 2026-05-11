---
name: Pull Request
about: Submit changes to skills-for-fabric
title: ''
labels: ''
assignees: ''
---

## Description

<!-- Provide a clear and concise description of your changes -->

## Type of Change

<!-- Check all that apply -->

- [ ] New skill
- [ ] Skill enhancement/update
- [ ] Bug fix
- [ ] Documentation update
- [ ] CI/CD improvement
- [ ] Security fix

## Checklist

### General
- [ ] I have read [CONTRIBUTING.md](../../CONTRIBUTING.md)
- [ ] My code follows the project's coding standards
- [ ] I have updated relevant documentation
- [ ] I have added tests for my changes
- [ ] All tests pass locally
- [ ] I have updated CHANGELOG.md
- [ ] I updated `.github/skill-ownership.yml` for any added, renamed, or moved skill
- [ ] I updated `.github/coverage-policy.yml` if I added a new coverage exemption or paid down tracked coverage debt
- [ ] I added or updated smoke coverage when a fast sanity check is appropriate
- [ ] I added or updated individual eval coverage for new or changed skill behavior
- [ ] I evaluated whether combined eval coverage is needed for paired or handoff workflows
- [ ] I filled in the `Validation Results` section below
- [ ] I recorded manual smoke results there when smoke coverage is appropriate
- [ ] I recorded manual individual-eval results there for new or changed skill behavior
- [ ] I recorded manual combined-eval results there for paired or handoff workflows (if applicable)

### New Skill (If applicable)
<!--
  Complete this checklist if you're adding a brand-new skill. For enhancements
  to existing skills, skip this section.

  This is a soft gate — items here are not auto-enforced; they're a reminder of
  the manifest / ownership / coverage / docs surface that a new skill touches.
  CI will enforce a subset (skill-ownership, coverage-policy) via the
  `.github/workflows/quality-check.yml` workflow (which invokes
  `tests/coverage_enforcement.py`).
-->

- [ ] `SKILL.md` description follows the rubric: starts with an action verb, mentions specific technologies (SDKs, languages, tools), distinguishes from similar skills, stays under the **1023-character hard limit** (warning at 900) per `docs/quality-requirements.md`
- [ ] Use folded YAML (`description: >`) for multi-line descriptions per repo convention (see existing skills like `dataflows-authoring-cli` or `databricks-migration`)
- [ ] Description includes the standard "Use when the user wants to: (1) …, (2) …, (3) …" enumeration and a "Triggers: …" comma-separated list inline within the description text (not as separate blocks)
- [ ] Triggers don't overlap with neighboring skills (cross-checked with similar skills in the same area)
- [ ] Added entry to `.github/skill-ownership.yml` with named owner email
- [ ] Added entry to `.github/coverage-policy.yml` if the skill is intentionally exempt from smoke / eval at creation time
- [ ] Added smoke entry to `tests/tests.json` (or documented exemption above)
- [ ] Added individual eval plan under `tests/full-eval-tests/plan/03-individual-skills/`
- [ ] Evaluated whether a combined eval plan is appropriate (paired/handoff workflows under `tests/full-eval-tests/plan/04-combined-skills/`)
- [ ] `docs/skill-catalog.md` will regenerate on commit via the pre-commit hook (no manual edit needed)
- [ ] Skill stays under the 15,000-token budget per `docs/quality-requirements.md`

### Security (Required)
- [ ] No hardcoded secrets, API keys, or credentials
- [ ] I have reviewed [docs/RAI_THREAT_MODEL.md](../../docs/compliance/RAI_THREAT_MODEL.md)
- [ ] Input validation implemented for external data
- [ ] Output redaction for sensitive information
- [ ] No arbitrary code execution vulnerabilities
- [ ] Tool parameters validated and sanitized

### RAI/Prompt Security (If applicable)
- [ ] Skill uses clear delimiters for user content vs instructions
- [ ] No patterns that reveal system prompts
- [ ] No patterns that bypass security controls
- [ ] Added red-team test cases for prompt injection
- [ ] Tested against common injection attacks
- [ ] Tool calls require appropriate user confirmation

### Threat Model Impact

<!-- Assess impact on each threat category -->

| Threat Category | Impact | Mitigation |
|----------------|--------|------------|
| Prompt Injection | None / Low / Medium / High | <!-- Describe mitigation --> |
| Sensitive Info Disclosure | None / Low / Medium / High | <!-- Describe mitigation --> |
| Excessive Agency | None / Low / Medium / High | <!-- Describe mitigation --> |
| Supply Chain | None / Low / Medium / High | <!-- Describe mitigation --> |
| Data Exfiltration | None / Low / Medium / High | <!-- Describe mitigation --> |

## Testing

<!-- Automated PR validation already checks quality checker, semantic/unit tests,
ownership validation, and coverage enforcement. Use the Validation Results table
below for manual smoke/eval evidence and any other manual verification not covered
by CI. -->

### Validation Results
<!-- Fill this in with the exact manual commands or eval plans you used and a short
result summary. For manual runs, name the exact smoke test or eval plan you used.
Logs / pasted output are preferred; screenshots are optional supporting artifacts. -->

| Check | Command / Plan | Result | Notes / Artifact |
|---|---|---|---|
| Smoke | `powershell -File tests\testFabricSkills.ps1 ...` | PASS / FAIL / N/A | Include smoke test name |
| Individual eval | `tests/full-eval-tests/plan/03-individual-skills/eval-*.md` | PASS / FAIL / N/A | Include plan path and summary |
| Combined eval | `tests/full-eval-tests/plan/04-combined-skills/...` | PASS / FAIL / N/A | If applicable |
| Other manual validation | `<command or workflow>` | PASS / FAIL / N/A | Optional |

### Manual Testing Details
<!-- Paste the key commands, prompts, and outputs that support the rows above.
If the output is long, link to the artifact and include the short summary here. -->

### Automated Testing
<!-- List new tests added -->

### Red-Team Testing (for skills)
<!-- Describe prompt injection attempts tested -->

## Dependencies

<!-- List any new dependencies added and why they're needed -->

## Breaking Changes

<!-- List any breaking changes and migration guide -->

## Screenshots/Examples

<!-- Optional supporting screenshots or example outputs for items already listed in
the Validation Results section. Do not use this section as the only validation record. -->

## Additional Context

<!-- Any additional information reviewers should know -->

---

By submitting this pull request, I confirm that:
- My contribution is made under the project's license
- I have the right to submit this contribution
- I understand maintainers will review for security and quality
