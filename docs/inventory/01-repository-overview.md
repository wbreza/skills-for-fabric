# Repository Overview — microsoft/skills-for-fabric

**Inventory date:** 2026-05-27 | **Package version:** 0.3.1

---

## Table of Contents

1. [Repository Purpose](#1-repository-purpose)
2. [High-Level Architecture](#2-high-level-architecture)
3. [Top-Level Directory Listing](#3-top-level-directory-listing)
4. [Root-Level Markdown Files](#4-root-level-markdown-files)
5. [Package Manifest](#5-package-manifest)
6. [Distribution Model](#6-distribution-model)
7. [Authentication Model](#7-authentication-model)
8. [License, Security, and Code of Conduct](#8-license-security-and-code-of-conduct)

---

## 1. Repository Purpose

`microsoft/skills-for-fabric` is a collection of **AI plugin skills and agents** for Microsoft Fabric — Microsoft's unified data analytics platform. The skills provide AI coding assistants (GitHub Copilot CLI, Claude Code, Cursor, Windsurf, Codex/Jules/OpenCode) with deep, authoritative knowledge of Fabric REST APIs, authentication patterns, CLI tooling, and best practices.

**What the repo provides:**

- **23 skills** — self-contained markdown knowledge files (SKILL.md) that teach an AI assistant how to perform specific Fabric operations
- **4 agents** — higher-level orchestrators that delegate to multiple skills for complex, cross-workload scenarios
- **4 plugin bundles** — pre-packaged subsets of skills scoped to developer, consumer, or operations personas
- **MCP integration** — optional scripts and templates for registering external Fabric MCP servers to enable live query execution
- **Cross-tool compatibility** — root-level dotfiles and markdown files that make skills accessible in AI tools that do not support the GitHub Copilot plugin marketplace

**What the repo does NOT provide:**

- MCP server implementations (only registration templates and scripts)
- A running Fabric backend (requires a Microsoft Fabric tenant)
- Authentication infrastructure (requires Azure AD / Entra ID access)

---

## 2. High-Level Architecture

The repo uses a **three-layer hybrid model**:

```
┌─────────────────────────────────────────────────┐
│                    AGENTS                        │
│  FabricDataEngineer, FabricAdmin,                │
│  FabricAppDev, FabricMigrationEngineer           │
│  Cross-workload orchestration, persona routing   │
└────────────────────┬────────────────────────────┘
                     │ delegates to
┌────────────────────▼────────────────────────────┐
│                    SKILLS                        │
│  23 individual SKILL.md files                    │
│  Grouped by workload + persona                   │
│  (authoring / consumption / operations)          │
└────────────────────┬────────────────────────────┘
                     │ reuses
┌────────────────────▼────────────────────────────┐
│                   COMMON                         │
│  Shared reference patterns, API conventions,     │
│  authentication templates, tool-stack guidance   │
└─────────────────────────────────────────────────┘
```

**Agents** are the entry point for broad scenarios ("set up a medallion lakehouse", "migrate our Synapse workspace"). They examine the request, choose the relevant skills, and invoke them in sequence.

**Skills** are the workload specialists. Each skill knows one Fabric component (e.g., Warehouse, Eventhouse, Eventstream) and one access pattern (authoring, consumption, or operations). Skills are self-contained — an AI assistant can follow a single SKILL.md without needing other files.

**Common** holds shared reference material that multiple skills use: authentication patterns, LRO polling boilerplate, base64 encoding conventions, workspace/item ID discovery patterns.

---

## 3. Top-Level Directory Listing

| Path | Type | Description |
|------|------|-------------|
| `.claude-plugin/` | Directory | Claude Code plugin manifest and marketplace configuration |
| `.github/` | Directory | GitHub Copilot instructions, plugin marketplace manifest, and CI configuration |
| `agents/` | Directory | Four cross-workload orchestration agents (`.agent.md` files) |
| `common/` | Directory | Shared reference patterns reused across skills |
| `docs/` | Directory | Repository documentation, including this inventory |
| `mcp-setup/` | Directory | Scripts and templates for registering external Fabric MCP servers |
| `plugins/` | Directory | Four installable plugin bundles, each with its own `plugin.json` manifest |
| `prompt_examples/` | Directory | Sample prompts demonstrating skill usage |
| `skills/` | Directory | 23 individual skill directories, each containing a `SKILL.md` |
| `.claude-plugin/marketplace.json` | File | Claude Code marketplace collection listing all 4 bundles |
| `.cursorrules` | File | Cursor compatibility file (~140 lines); auto-detected by Cursor |
| `.gitignore` | File | Standard git exclusions |
| `.gitleaks.toml` | File | Secret-scanning configuration |
| `.mcp.json` | File | Root-level MCP server config; registers `PowerBIQuery` server for the `fabric-skills` bundle |
| `.windsurfrules` | File | Windsurf compatibility file (~110 lines); auto-detected by Windsurf |
| `AGENTS.md` | File | Codex / Jules / OpenCode compatibility file (~80 lines) |
| `CHANGELOG.md` | File | Version history: 0.3.1 and 0.3.0 release notes; captures persona-split rationale |
| `CLAUDE.md` | File | Claude Code compatibility file (~1500 lines); most detailed cross-tool reference |
| `CODE_OF_CONDUCT.md` | File | Microsoft Open Source Code of Conduct |
| `LICENSE` | File | MIT License, Copyright Microsoft 2026 |
| `package.json` | File | npm package manifest: `@microsoft/skills-for-fabric` version 0.3.1 |
| `README.md` | File | Primary user-facing documentation: installation, usage, architecture overview |
| `SECURITY.md` | File | Microsoft security vulnerability reporting policy |

---

## 4. Root-Level Markdown Files

These files serve a dual purpose: they document the repository for human contributors **and** act as compatibility adapters so AI tools that don't support the plugin marketplace can still load skill knowledge automatically.

### README.md

**Audience:** All users (developers, consumers, operators, AI tool users)  
**Purpose:** Primary onboarding document. Covers:
- What the repo is and which AI tools it supports
- Installation commands for all 4 bundles and filtered installs
- Architecture overview (agents → skills → common)
- Authentication setup (`az login`, token audiences)
- Link to full skill documentation

### CLAUDE.md (~1,500 lines)

**Audience:** Claude Code users; also AI contributors  
**Purpose:** The most comprehensive cross-tool compatibility file. Contains:
- Complete skill documentation formatted for Claude Code's context loading
- All 23 skill descriptions with usage patterns
- Authentication patterns, API audiences, LRO polling
- Tool stack guidance (az rest, jq, base64, curl, sqlcmd, python)
- Workspace/item ID discovery patterns
- Cross-workload conventions

> Note: Claude Code auto-detects and loads `CLAUDE.md` from the repository root, giving all skills instant visibility without marketplace installation.

### AGENTS.md (~80 lines)

**Audience:** Codex / Jules / OpenCode users  
**Purpose:** Compact compatibility file for OpenAI-family tools. Provides a condensed version of the agent/skill catalog and key API patterns. Auto-detected by Codex and Jules.

### .cursorrules (~140 lines)

**Audience:** Cursor IDE users  
**Purpose:** Cursor-specific instruction file. Auto-detected by Cursor from the repository root. Contains Fabric-specific coding rules, API patterns, and tool guidance that Cursor incorporates into code generation context.

### .windsurfrules (~110 lines)

**Audience:** Windsurf IDE users  
**Purpose:** Windsurf-specific instruction file. Auto-detected by Windsurf from the repository root. Provides the same Fabric-aware guidance as `.cursorrules` in Windsurf's format.

### .github/copilot-instructions.md

**Audience:** GitHub Copilot in-repo developers (contributors to this repository)  
**Purpose:** Developer contribution guide. Contains:
- SKILL.md structure requirements (YAML frontmatter, check-updates block, must/prefer/avoid, examples)
- Naming conventions for skills (`-authoring-cli`, `-consumption-cli`, `-operations-cli`, `e2e-*`, `*-migration`)
- Two/three-persona model documentation
- Cross-tool compatibility maintenance rules

### CHANGELOG.md

**Audience:** All users  
**Purpose:** Version history. Key entries:
- **v0.3.1:** Minor corrections and additions
- **v0.3.0:** Introduction of plugin bundles (`fabric-authoring`, `fabric-consumption`, `fabric-operations` alongside the existing `fabric-skills`); persona-split rationale documented in release notes

---

## 5. Package Manifest

**File:** `package.json`  
**npm package name:** `@microsoft/skills-for-fabric`  
**Version:** `0.3.1`

The package manifest controls what gets included when the package is distributed via the plugin marketplace.

**Distributed file globs:**

| Glob | Contents |
|------|----------|
| `agents/**` | All 4 agent `.agent.md` files |
| `skills/**` | All 23 skill directories and their `SKILL.md` files |
| `mcp-setup/**` | MCP registration scripts and templates |

The `plugins/` directory is **not** distributed as a single package — each plugin bundle has its own `plugin.json` manifest and is installed independently from the marketplace.

---

## 6. Distribution Model

The repository supports four distinct distribution channels, one for each major AI tool ecosystem:

### 6.1 GitHub Copilot CLI (Marketplace)

**Marketplace manifest:** `.github/plugin/marketplace.json`  
**Collection name:** `fabric-collection`

Users install via Copilot CLI commands:

```bash
# Discover the collection
/plugin marketplace add microsoft/skills-for-fabric

# Install the complete bundle
/plugin install fabric-skills@fabric-collection

# Install a persona-scoped bundle
/plugin install fabric-authoring@fabric-collection
/plugin install fabric-consumption@fabric-collection
/plugin install fabric-operations@fabric-collection

# Filtered install (only SQL-related skills)
/plugin install fabric-skills@fabric-collection --filter "sqldw-*"
```

The marketplace manifest references all 4 bundles plus a legacy alias (`skills-for-fabric` → `fabric-skills` for backward compatibility).

### 6.2 Claude Code (Marketplace)

**Marketplace manifest:** `.claude-plugin/marketplace.json`  
**Collection name:** `fabric-collection`

Claude Code users install via an equivalent marketplace flow. The manifest references the same 4 bundles and the same legacy alias.

**Auto-detection fallback:** Claude Code also auto-detects and loads `CLAUDE.md` from the repository root, providing immediate skill context without marketplace installation.

### 6.3 Cursor

**File:** `.cursorrules`  
**Mechanism:** Auto-detected from the repository root when Cursor opens the workspace.  
**No installation required** — Cursor picks up the file automatically.

### 6.4 Windsurf

**File:** `.windsurfrules`  
**Mechanism:** Auto-detected from the repository root when Windsurf opens the workspace.  
**No installation required.**

### 6.5 Codex / Jules / OpenCode

**File:** `AGENTS.md`  
**Mechanism:** Auto-detected by Codex and Jules from the repository root.  
**No installation required.**

---

## 7. Authentication Model

All Fabric REST API calls require **Azure Active Directory (Entra ID) tokens**. The repo uses `az` CLI for token acquisition. There is no embedded authentication logic — each skill instructs the AI assistant to call `az account get-access-token` with the correct resource audience.

### Prerequisites

```bash
# Step 1: Log in to Azure
az login

# Step 2: Set the correct subscription (if you have multiple)
az account set --subscription "<subscription-id>"
```

### API Token Audiences

Different Fabric endpoints require different token audiences. The following table is exhaustive across all 23 skills:

| Service | Token Audience | Used By |
|---------|---------------|---------|
| Fabric REST API (control plane) | `https://api.fabric.microsoft.com` | All authoring skills, all consumption skills, migration skills |
| Power BI REST API | `https://analysis.windows.net/powerbi/api` | `powerbi-authoring-cli`, `powerbi-consumption-cli` |
| KQL / Kusto query API | `kusto.kusto.windows.net` | `eventhouse-authoring-cli`, `eventhouse-consumption-cli` |
| OneLake / ADLS Gen2 storage | `storage.azure.com` | `spark-authoring-cli` (file uploads via `curl`, not `az rest`) |
| SQL / TDS (Warehouse, SQL Endpoint) | `https://database.windows.net` | `sqldw-authoring-cli`, `sqldw-consumption-cli` |

> **Important:** The KQL audience is `kusto.kusto.windows.net` — not a full URL. The KQL Database query URI itself must be discovered dynamically via the Fabric REST API before making KQL requests.

### Token Acquisition Pattern

```bash
# Fabric REST API
TOKEN=$(az account get-access-token \
  --resource https://api.fabric.microsoft.com \
  --query accessToken -o tsv)

# Power BI REST API
TOKEN=$(az account get-access-token \
  --resource https://analysis.windows.net/powerbi/api \
  --query accessToken -o tsv)

# KQL / Eventhouse
TOKEN=$(az account get-access-token \
  --resource kusto.kusto.windows.net \
  --query accessToken -o tsv)
```

---

## 8. License, Security, and Code of Conduct

| File | Contents |
|------|----------|
| `LICENSE` | MIT License. Copyright © Microsoft Corporation 2026. Free use, modification, and distribution with attribution. |
| `SECURITY.md` | Microsoft Security Response Center (MSRC) vulnerability reporting policy. Do not create public GitHub issues for security vulnerabilities; use the MSRC portal instead. |
| `CODE_OF_CONDUCT.md` | Microsoft Open Source Code of Conduct. Links to the Microsoft Open Source Code of Conduct FAQ and contact address for additional questions or concerns. |
