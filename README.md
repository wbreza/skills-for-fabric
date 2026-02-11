# Microsoft Fabric Skills

AI coding assistant skills for Microsoft Fabric developers and consumers. Optimized for GitHub Copilot CLI, with cross-compatibility for Claude Code, VS Code Copilot, Cursor, and other AI coding tools.


## How you can use Fabric Skills (CLI/Claude Code/VSCode prompts)
 - **[Analytics PDF report](prompt_examples/skills-user/NYC_AnalyzeExistingDataCreatePDF.txt)** — Analyzes Fabric data and produces a PDF report
- **[Create Fabric Project](prompt_examples/skills-user/NYC_CreateFullFabricWorkspace.txt)** — Downloads a public dataset, prepares it in Spark and creates T-SQL views for consumption

## Installation

### GitHub Copilot CLI (Recommended)

**ALWAYS START WITH THIS: connect to the Fabric Skills Marketplace:**
```bash
/plugin marketplace add gim-home/FabricSkills
```

**Full bundle (all skills):**
```bash
/plugin install fabric-skills@fabric-skills-marketplace 
```

**Install by persona:**
```bash
# Developers only - SDKs, APIs, automation, CI/CD
/plugin install fabric-authoring@fabric-skills-marketplace 

# Consumers only - interactive queries, exploration, monitoring
/plugin install fabric-consumption@fabric-skills-marketplace 
```

**Filter by endpoint/engine (within any plugin):**
```bash
/plugin install fabric-skills@fabric-skills-marketplace  --filter "sqldw-*"
/plugin install fabric-skills@fabric-skills-marketplace  --filter "spark-*"
```

### npm (Alternative) _ NOT YET TESTED

```bash
npm install -g @gim-home/fabric-skills
cd $(npm root -g)/@gim-home/fabric-skills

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


### Developer Skills (`-authoring-`)

For developers writing code - uses REST APIs for management, protocol-specific connections for data access.

| Skill | Pattern |
|-------|---------|
| `sqldw-authoring-cli` | Author Warehouses, Lakehouse SQL Endpoints, and Mirrored Databases from CLI environments |
| `spark-authoring-cli` | Develop Microsoft Fabric Spark/data engineering workflows with intelligent routing to specialized resources |

### Consumer Skills (`-consumption-`)

For interactive operations via MCP servers - no SDK/driver setup needed.

| Skill | Description |
|-------|-------------|
| `sqldw-consumption-cli` | Query Warehouses, Lakehouse SQL Endpoints, and Mirrored Databases from CLI environments |
| `spark-consumption-cli` | Query and analyze Microsoft Fabric Lakehouse tables  |

### Utility Skills

| Skill | Description |
|-------|-------------|
| `check-updates` | Automatically checks for marketplace updates at session start |

## Automatic Update Checking

FabricSkills includes automatic update checking. At the start of each session, the first skill invoked will:

1. Check the [GitHub releases](https://github.com/gim-home/FabricSkills/releases) for the latest version
2. Compare against your installed version (from `package.json`)
3. If an update is available, display the changelog and provide update commands

This check runs **once per session** and is non-blocking—you can continue using skills even if you choose not to update.

To manually check for updates:
```bash
# GitHub Copilot CLI
/fabric-skills:check-updates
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
