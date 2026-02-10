# Microsoft Fabric Skills

AI coding assistant skills for Microsoft Fabric developers and consumers. Optimized for GitHub Copilot CLI, with cross-compatibility for Claude Code, VS Code Copilot, Cursor, and other AI coding tools.

## Installation

### GitHub Copilot CLI (Recommended)

**Full bundle (all skills):**
```bash
/plugin install bocrivat_microsoft/FabricSkills
```

**Install by persona:**
```bash
# Developers only - SDKs, APIs, automation, CI/CD
/plugin install bocrivat_microsoft/FabricSkills/authoring

# Consumers only - interactive queries, exploration, monitoring
/plugin install bocrivat_microsoft/FabricSkills/consumption
```

**Filter by endpoint/engine (within any plugin):**
```bash
/plugin install bocrivat_microsoft/FabricSkills --filter "sqldw-*"
/plugin install bocrivat_microsoft/FabricSkills --filter "spark-*"
```

### npm (Alternative)

```bash
npm install -g @bocrivat_microsoft/fabric-skills
cd $(npm root -g)/@bocrivat_microsoft/fabric-skills

# Windows
.\install.ps1

# macOS/Linux
./install.sh
```

### Manual Installation

1. Clone this repository
2. Run the installer for your platform:
   - Windows: `.\install.ps1`
   - macOS/Linux: `./install.sh`

## Skills Overview

### Authentication

All Fabric operations require Azure AD authentication:

```bash
az login
az account get-access-token --resource https://api.fabric.microsoft.com
```

### Cross-Artifact Skills (End-to-End Patterns)

| Skill | Description |
|-------|-------------|
| `e2e-medallion` | Bronze/Silver/Gold Medallion architecture patterns (TBD) |

### Developer Skills (`-authoring-`)

For developers writing code - uses REST APIs for management, protocol-specific connections for data access.

| Skill | Pattern |
|-------|---------|
| `sqlep-authoring-cli` | Author Warehouses, Lakehouse SQL Endpoints, and Mirrored Databases from CLI environments |

### Consumer Skills (`-consumption-`)

For interactive operations via MCP servers - no SDK/driver setup needed.

| Skill | Description |
|-------|-------------|
| `sqlep-consumption-cli` | Query Warehouses, Lakehouse SQL Endpoints, and Mirrored Databases from CLI environments |
| `spark-sql-odbc` | Query and analyze Microsoft Fabric Lakehouse tables via ODBC MCP server |

### Utility Skills

| Skill | Description |
|-------|-------------|
| `check-updates` | Automatically checks for marketplace updates at session start |

## Automatic Update Checking

FabricSkills includes automatic update checking. At the start of each session, the first skill invoked will:

1. Check the [GitHub releases](https://github.com/bocrivat_microsoft/FabricSkills/releases) for the latest version
2. Compare against your installed version (from `package.json`)
3. If an update is available, display the changelog and provide update commands

This check runs **once per session** and is non-blocking—you can continue using skills even if you choose not to update.

To manually check for updates:
```bash
# GitHub Copilot CLI
/skill check-updates
```

## Cross-Tool Compatibility

These skills work with multiple AI coding tools:

| Tool | Configuration |
|------|---------------|
| GitHub Copilot CLI | Automatic via plugin system |
| VS Code Copilot | Automatic via `.github/skills/` |
| Claude Code | Copy `compatibility/CLAUDE.md` to project root |
| Cursor | Copy `compatibility/.cursorrules` to project root |
| Codex/Jules | Copy `compatibility/AGENTS.md` to project root |
| Windsurf | Copy `compatibility/.windsurfrules` to project root |

The install scripts automate this setup.

## MCP Server Registration

If you have Fabric MCP servers (built separately), use the scripts in `mcp-setup/` to register them:

```bash
# Windows
.\mcp-setup\register-fabric-mcp.ps1

# macOS/Linux
./mcp-setup/register-fabric-mcp.sh
```

See [mcp-setup/README.md](mcp-setup/README.md) for details.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines on adding new skills.

## Reference Documentation

- [Fabric REST APIs](https://learn.microsoft.com/en-us/rest/api/fabric/articles/)
- [Microsoft Fabric Documentation](https://learn.microsoft.com/en-us/fabric/)

## License

MIT
