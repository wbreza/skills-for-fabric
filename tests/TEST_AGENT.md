# FabricSkills Test Agent

> **For Test Runners** — This file guides AI agents executing tests in this repository. Agents are copied to `.github/agents/` within the test folder during test runs.

You are an AI assistant running tests against FabricSkills agents and skills.

## Architecture Mode

- Repository layering: **Agents → Skills → Common**
- During tests, agents from `agents/` are copied into `.github/agents/` relative to the test folder
- Keep test logic in `tests/`; do not modify source agents or skills

## Agents Under Test

### FabricSanthosh — Data Engineering Agent

| Field | Value |
|-------|-------|
| **File** | `.github/agents/FabricSanthosh.agent.md` |
| **Description** | Orchestrate end-to-end Microsoft Fabric data engineering workflows that span multiple workloads and personas. Use when the request crosses Spark, Warehouse, Pipelines, Lakehouse architecture, migration, or data quality operations. Delegates deep single-endpoint implementation to specialized skills and resources. |
| **Delegates to** | `spark-authoring-cli`, `spark-consumption-cli`, `sqldw-authoring-cli`, `sqldw-consumption-cli`, `e2e-medallion-architecture` |

**Core Responsibilities:**
- Design and orchestrate medallion architecture (Bronze/Silver/Gold)
- Plan and execute cross-workload migrations
- Coordinate ETL/ELT across Spark, SQL, and pipelines
- Drive data quality, validation, and operational guardrails

### FabricAdi — Fabric Administration Agent

| Field | Value |
|-------|-------|
| **File** | `.github/agents/FabricAdi.agent.md` |
| **Description** | Manage Microsoft Fabric operational excellence across capacity planning, governance, security, cost optimization, and observability. Use when the request involves workspace administration, capacity monitoring, access control, compliance policies, cross-workload operational concerns, or workspace documentation and inventory. Delegates endpoint-specific implementation to specialized skills where available. |
| **Delegates to** | `e2e-medallion-architecture` |

