# Contributor Kit

This guide is the practical checklist for adding or changing skills in `skills-for-fabric`.
Use it together with:

- [CONTRIBUTING.md](../CONTRIBUTING.md)
- [Skill Authoring Guide](skill-authoring-guide.md)
- [Testing Guide](testing-guide.md)

## Required artifacts for skill work

Every contributor-facing skill change should consider these four artifacts:

1. **Skill content**
   - `skills/{name}/SKILL.md`
   - Any `references/` or `resources/` files needed by the skill

2. **Ownership metadata**
   - `.github/skill-ownership.yml`
   - Every checked-in skill must have one ownership entry

3. **Fast validation coverage**
   - A smoke test case when the skill should be sanity-checked quickly

4. **Eval coverage**
   - An individual eval plan for the skill
   - A combined eval update only when the change participates in a documented paired or handoff workflow

## Ownership manifest

The ownership manifest lives at:

```text
.github/skill-ownership.yml
```

The manifest is the repository source of truth for **who owns what inside this repo**.
Its `owningTeam` values are repository ownership buckets. They do not need to match GitHub
teams or Azure AD groups one-to-one.

### Example entry

```yaml
skills:
  sqldw-authoring-cli:
    owningTeam: sqldw
    area: authoring
```

### When to update it

Update `.github/skill-ownership.yml` when you:

- add a new skill
- rename a skill
- move a skill between ownership buckets
- split one skill into multiple skills

## Coverage expectations

### Smoke coverage

Add or update smoke coverage when the skill should have a quick sanity check in the fast path.

### Individual eval coverage

Add or update an individual eval when the skill's core behavior changes or when a new skill is introduced.

### Combined eval coverage

Combined eval is **not automatic for every skill**.
Add or update combined eval only when the skill participates in a real multi-skill handoff or paired workflow that the repo intends to support.

## Commands to run locally

```bash
python .github/workflows/quality_checker.py
python -m unittest tests/test_skill_ownership_manifest.py -v
```

## Suggested PR shape

For a new skill or a meaningful behavior change, a good PR usually includes:

1. skill content updates
2. ownership manifest update
3. smoke coverage update
4. individual eval update
5. combined eval update if the workflow is paired/handoff-based
6. documentation updates if contributor expectations changed

## Reviewer checklist

Reviewers should be able to answer:

- Does the ownership manifest include this skill?
- Is the owning team bucket reasonable?
- Is smoke coverage present when a fast sanity check is appropriate?
- Is individual eval coverage present for the changed behavior?
- If the PR changes a paired workflow, was combined eval considered?
