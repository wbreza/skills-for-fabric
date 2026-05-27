# skills-for-fabric Documentation Inventory

**Inventory date:** 2026-05-27  
**Repository:** `microsoft/skills-for-fabric`  
**Package version snapshotted:** `0.3.1`

> ⚠️ **Snapshot notice:** This inventory is a point-in-time snapshot of the repository as of 2026-05-27. The canonical source of truth for every skill's capabilities, API patterns, and usage guidance is each individual `SKILL.md` file and the corresponding `plugin.json` manifest. Schema may drift between this inventory and those files as the repository evolves.

---

## What Is This Inventory?

This inventory synthesizes three independent audit reports of the `microsoft/skills-for-fabric` repository into a single, authoritative reference. It covers:

- Every AI plugin skill and agent in the repository
- How skills are organized into installable plugin bundles
- Why the bundling strategy was designed the way it was
- How skills map to specific Microsoft Fabric workloads and components
- Gaps (Fabric components with no skill coverage) and overlaps (areas where multiple skills touch the same scope)
- Cross-cutting conventions all skills follow

---

## Documents in This Inventory

| File | Title | Contents |
|------|-------|----------|
| [`01-repository-overview.md`](01-repository-overview.md) | Repository Overview | Repo purpose, high-level architecture, top-level directory listing, root markdown files, package manifest, distribution model, authentication model, license/security pointers |
| [`02-skills-catalog.md`](02-skills-catalog.md) | Skills Catalog | Exhaustive catalog of all 23 skills and 4 agents; grouped by category; master table; per-skill descriptions, Fabric workload mapping, access method, and bundle membership |
| [`03-plugin-bundles.md`](03-plugin-bundles.md) | Plugin Bundles | Detailed breakdown of all 4 plugin bundles; per-bundle skill lists, agent lists, MCP servers, install commands, and persona rationale; compatibility files; MCP setup; marketplace files |
| [`04-fabric-coverage-matrix.md`](04-fabric-coverage-matrix.md) | Fabric Coverage Matrix | Full matrix of every Microsoft Fabric component vs. skill types (authoring/consumption/operations/e2e/migration/agent); explicit GAP and OVERLAP flagging; analyst notes |
| [`05-gaps-and-overlaps.md`](05-gaps-and-overlaps.md) | Gaps and Overlaps | Executive summary of coverage gaps grouped by severity; potential consolidation candidates; recommended new skills (Priority 1–3) |
| [`06-conventions-and-patterns.md`](06-conventions-and-patterns.md) | Conventions and Patterns | Mandatory update-check pattern; workspace/item ID discovery; API audience table; LRO polling; base64 encoding; tool stack; SKILL.md structure; naming conventions; persona model; cross-tool compatibility |

---

## Source Reports Used

| # | Source | Description |
|---|--------|-------------|
| 1 | Fabric-mapping explore agent output | Skills-to-Fabric-component mapping, coverage matrix, gaps, overlaps, bundling philosophy, CHANGELOG quotes |
| 2 | Plugins/bundles inventory | Verbatim audit of plugin.json manifests, compatibility files, MCP setup scripts, distribution commands, marketplace files |
| 3 | Skills inventory | Verbatim catalog of all agents and skills with delegation maps and key conventions |

---

## Quick-Reference: Bundle Install Commands

```bash
# Complete bundle (all 23 skills + 3 agents + MCP)
/plugin install fabric-skills@fabric-collection

# Developer bundle (authoring only)
/plugin install fabric-authoring@fabric-collection

# Consumer/analyst bundle (read-only)
/plugin install fabric-consumption@fabric-collection

# Operations/SRE bundle (diagnostics)
/plugin install fabric-operations@fabric-collection

# Filtered install (e.g., SQL only)
/plugin install fabric-skills@fabric-collection --filter "sqldw-*"
```

---

## Quick-Reference: Skill Count by Category

| Category | Count |
|----------|-------|
| Authoring (`-authoring-cli`) | 9 |
| Consumption (`-consumption-cli`) | 8 |
| Operations (`-operations-cli`) | 2 |
| E2E / Architecture (`e2e-*`) | 1 |
| Migration (`*-migration`) | 3 |
| Meta / Utility | 1 |
| **Total Skills** | **23** |
| Agents | 4 |
