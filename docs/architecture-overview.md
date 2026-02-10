# Architecture Overview

This document explains the FabricSkills repository structure and how all the pieces fit together.

## Repository Structure

```
FabricSkills/
├── skills/                    # Individual skill definitions
│   ├── check-updates/
│   ├── spark-authoring-cli/
│   ├── spark-consumption-cli/
│   ├── sqldw-authoring-cli/
│   └── sqldw-consumption-cli/
├── common/                    # Shared reference documents
│   ├── COMMON-CORE.md
│   ├── COMMON-CLI.md
│   └── {ENDPOINT}-{AUTHORING|CONSUMPTION}-CORE.md
├── plugins/                   # Skill bundles for distribution
│   ├── authoring/
│   └── consumption/
├── mcp-setup/                 # MCP server registration scripts
├── compatibility/             # Cross-tool configuration files
├── tests/                     # Quality and routing tests
├── docs/                      # Contributor documentation
└── .github/                   # CI/CD, hooks, meta-skills
```

## Folder Purposes

### `skills/` — Skill Definitions

Each subfolder contains one skill with a `SKILL.md` file that defines what the AI assistant should know when that skill is invoked.

```
skills/
└── sqldw-authoring-cli/
    ├── SKILL.md              # Main skill definition (required)
    └── references/           # Optional supporting files
        └── script-templates.md
```

**Key points:**
- One folder = one skill
- Folder name must match the `name` field in SKILL.md frontmatter
- Skills should be focused on a specific use case, not comprehensive reference manuals

See: [Skill Authoring Guide](skill-authoring-guide.md)

### `common/` — Shared Reference Documents

Contains language-agnostic and implementation-specific reference material that multiple skills can include.

| File Pattern | Purpose | Example |
|--------------|---------|---------|
| `COMMON-CORE.md` | Fabric-wide concepts (topology, auth, APIs) | Token audiences, REST patterns |
| `COMMON-CLI.md` | CLI implementation patterns | `az rest`, `curl`, `jq` recipes |
| `{ENDPOINT}-AUTHORING-CORE.md` | Authoring reference for an endpoint | T-SQL DDL/DML, transactions |
| `{ENDPOINT}-CONSUMPTION-CORE.md` | Consumption reference for an endpoint | SELECT patterns, DMVs |

**Why common/?**
- Avoids duplication across skills
- Keeps skills focused on "how to invoke" rather than comprehensive API docs
- Single source of truth for core patterns

See: [Common Folder Guide](common-folder-guide.md)

### `plugins/` — Skill Bundles

Groups skills into installable bundles for different user personas.

```
plugins/
├── authoring/
│   └── plugin.json           # References developer-focused skills
└── consumption/
    └── plugin.json           # References consumer-focused skills
```

**plugin.json** defines which skills are included in each bundle:
```json
{
  "name": "fabric-authoring",
  "skills": [
    "../../skills/check-updates",
    "../../skills/sqldw-authoring-cli",
    "../../skills/spark-authoring-cli"
  ]
}
```

See: [Plugins Guide](plugins-guide.md)

### `mcp-setup/` — MCP Server Registration

Contains scripts and templates for registering Model Context Protocol (MCP) servers.

```
mcp-setup/
├── README.md
├── mcp-config-template.json
├── register-fabric-mcp.ps1
└── register-fabric-mcp.sh
```

**Key points:**
- MCP servers provide live data connections (databases, APIs)
- Skills provide knowledge and patterns; MCP servers provide data access
- MCP configuration goes here, NOT in skills

See: [MCP Servers Guide](mcp-servers-guide.md)

### `compatibility/` — Cross-Tool Configuration

Configuration files for AI coding tools other than GitHub Copilot CLI.

| File | Tool |
|------|------|
| `CLAUDE.md` | Claude Code |
| `.cursorrules` | Cursor |
| `AGENTS.md` | Codex, Jules, OpenCode |
| `.windsurfrules` | Windsurf |

These files are copied to project roots to enable skill-like behavior in other tools.

### `tests/` — Quality and Routing Tests

Automated tests to validate skill quality and correct routing.

| File | Purpose |
|------|---------|
| `test_semantic.py` | Validates naming conventions, description similarity, triggers |
| `test_skill_routing.py` | Verifies prompts route to correct skills |
| `conftest.py` | Shared pytest fixtures |

See: [Testing Guide](testing-guide.md)

### `docs/` — Contributor Documentation

You are here! Documentation for skill authors and contributors.

### `.github/` — CI/CD and Automation

| Folder/File | Purpose |
|-------------|---------|
| `workflows/quality-check.yml` | PR quality checks |
| `workflows/quality_checker.py` | Quality validation script |
| `workflows/security-audit.yml` | Security scanning |
| `hooks/pre-commit` | Local pre-commit hook |
| `skills/` | Meta-skills for repo contributors |
| `copilot-instructions.md` | Repository-wide Copilot instructions |

## Cross-References

Skills reference common documents using relative paths:

```markdown
## Prerequisite Knowledge

Read these companion documents:
- [COMMON-CORE.md](../../common/COMMON-CORE.md) — Fabric REST API patterns
- [COMMON-CLI.md](../../common/COMMON-CLI.md) — CLI implementation
```

**Rules:**
- All relative links are validated by the quality checker
- Broken references block PR merges
- Use `../../common/` to reference common docs from skills

## File Organization Principles

1. **One concept, one file** — Don't mix unrelated topics
2. **Skills are focused** — Specific use case, not encyclopedic
3. **Common is shared** — If 2+ skills need it, put it in common/
4. **Plugins are bundles** — Group skills by persona
5. **MCP is separate** — Data connections go in mcp-setup/, not skills
6. **Tests validate quality** — Every PR runs quality checks

## Next Steps

- [Skill Authoring Guide](skill-authoring-guide.md) — How to create a skill
- [Common Folder Guide](common-folder-guide.md) — When to add to common/
- [Quality Requirements](quality-requirements.md) — What makes a good skill
