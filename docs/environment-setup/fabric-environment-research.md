I now have comprehensive data from all official Microsoft Learn sources. Let me compile the full structured report.

---

# Microsoft Fabric Test Environment Setup: Comprehensive Research Report

*Based on official Microsoft Learn documentation, fetched July 2025. Flagged items reflect recent changes.*

---

## 1. Identity & Tenant Prerequisites

### Microsoft Entra ID Tenant Requirements

Microsoft Fabric runs entirely within a **Microsoft Entra ID (formerly Azure AD) tenant**. Every Fabric tenant is associated with one primary DNS domain; additional custom domains can be added. A tenant is created automatically when you acquire any Microsoft online service license, or you can create one manually.

> **Source:** [learn.microsoft.com/en-us/fabric/enterprise/licenses](https://learn.microsoft.com/en-us/fabric/enterprise/licenses)

Key points for a test setup:
- **One tenant is sufficient.** Do not mix test and production in the same tenant if you have production data. For a greenfield AI skill dev/test, a dedicated test tenant (via a Microsoft 365 Developer subscription or an MSDN/Visual Studio subscription) is ideal.
- You cannot create multiple OneLakes — every tenant gets exactly one.
- Power BI is now fully part of Microsoft Fabric. The "Power BI admin portal" is the "Microsoft Fabric admin portal."

### Power BI / Fabric Tenant Relationship

Power BI is a workload inside Fabric. A Power BI admin and Fabric admin are the same portal role. You do not need a separate Power BI license to use Fabric — Fabric has its own per-user free license tier for consumers, but creators of non-Power BI items (Lakehouses, Warehouses, Notebooks, etc.) need the workspace backed by an F or P capacity.

### Required Admin Roles

| Role | Where Assigned | What It Controls |
|---|---|---|
| **Global administrator** | Microsoft 365 admin center | Unlimited access to all management features, assign all roles |
| **Billing administrator** | Microsoft 365 admin center | Manage subscriptions, purchase licenses |
| **License administrator** | Microsoft 365 admin center | Assign/remove per-user licenses |
| **Power Platform administrator** or **Fabric administrator** | Microsoft 365 admin center | Full access to Fabric Admin Portal; enable/disable tenant-wide Fabric features, audit, usage — **but not licensing** |
| **Capacity administrator** | Assigned at capacity creation time (Azure portal) | Assign workspaces to capacity, manage user permissions on that capacity, manage workload memory |

> **Source:** [learn.microsoft.com/en-us/fabric/admin/roles](https://learn.microsoft.com/en-us/fabric/admin/roles)

> ⚠️ **Note:** Global admin is NOT required for most Fabric operations. For a test environment, assign yourself Fabric administrator + Capacity administrator. B2B guest users **cannot** be Capacity administrators.

### Tenant Settings That Must Be Enabled

All settings are in: Fabric portal → Settings (gear) → Admin portal → Tenant settings

| Setting | Default | Required For | Source |
|---|---|---|---|
| **Users can create Fabric items** | Must be explicitly enabled | All Fabric item creation (Lakehouses, Warehouses, Notebooks, Pipelines, etc.) | [fabric-switch](https://learn.microsoft.com/en-us/fabric/admin/fabric-switch) |
| **Users can try Microsoft Fabric paid features** | ON | Self-service trial activation | [tenant-settings-index](https://learn.microsoft.com/en-us/fabric/admin/tenant-settings-index) |
| **Users can use Copilot and other features powered by Azure OpenAI** | **ON by default** | Copilot, Data Agents, AI functions | [service-admin-portal-copilot](https://learn.microsoft.com/en-us/fabric/admin/service-admin-portal-copilot) |
| **Capacities can be designated as Fabric Copilot capacities** | Enabled by default | Routing Copilot billing from Pro/PPU workspaces to an F capacity | [service-admin-portal-copilot](https://learn.microsoft.com/en-us/fabric/admin/service-admin-portal-copilot) |
| **Data sent to Azure OpenAI can be processed outside your capacity's geographic region** | **OFF by default** | Required if your capacity is NOT in US or EU data boundary | [service-admin-portal-copilot](https://learn.microsoft.com/en-us/fabric/admin/service-admin-portal-copilot) |
| **Data sent to Azure OpenAI can be stored outside your capacity's geographic region** | **OFF by default** | Required for Copilot in Notebooks + Data Agents if capacity is outside US/EU | [service-admin-portal-copilot](https://learn.microsoft.com/en-us/fabric/admin/service-admin-portal-copilot) |
| **Conversation history stored outside your capacity's geographic region** | **OFF by default** | Required for Data Agents (conversational) if capacity is outside US/EU | [service-admin-portal-copilot](https://learn.microsoft.com/en-us/fabric/admin/service-admin-portal-copilot) |
| **Service principals can call Fabric public APIs** | **ON by default (new customers)** | Automation, CI/CD, MCP server for skills-for-fabric | [service-admin-portal-developer](https://learn.microsoft.com/en-us/fabric/admin/service-admin-portal-developer) |
| **Service principals can create workspaces, connections, and deployment pipelines** | **OFF by default** | Automation that creates workspaces via API | [service-admin-portal-developer](https://learn.microsoft.com/en-us/fabric/admin/service-admin-portal-developer) |

> 💡 **Developer Mode note:** The "developer mode" toggle in Fabric admin settings controls debugging of Power BI custom visuals only — it is NOT the same as enabling Fabric for development workloads. All workload capabilities are controlled by capacity assignment and the settings above.

---

## 2. Azure Resources Required

### Azure Subscription Requirements

You need an Azure subscription where you have **Owner** or **Contributor** role to create a Fabric capacity resource. Alternatively, a custom Azure RBAC role with these permissions is sufficient:

```
Microsoft.Fabric/capacities/read
Microsoft.Fabric/capacities/write
Microsoft.Fabric/capacities/suspend/action
Microsoft.Fabric/capacities/resume/action
```

> **Source:** [learn.microsoft.com/en-us/fabric/enterprise/buy-subscription](https://learn.microsoft.com/en-us/fabric/enterprise/buy-subscription), [learn.microsoft.com/en-us/fabric/enterprise/pause-resume](https://learn.microsoft.com/en-us/fabric/enterprise/pause-resume)

The Azure subscription must be in the **same Microsoft Entra tenant** as your Fabric tenant. You cannot provision Fabric capacities in B2B or B2C tenants.

---

### Fabric Capacity (F-SKU) — The Core Resource: `Microsoft.Fabric/capacities`

#### SKU Sizing Table

| SKU | Capacity Units (CUs) | Equivalent Power BI | Approx. Monthly Pay-Go (East US, ~2025) | Notes |
|---|---|---|---|---|
| **F2** | 2 | — | ~$262/mo | Minimum for all Fabric features incl. Copilot + Data Agent |
| **F4** | 4 | — | ~$524/mo | Default trial tier |
| **F8** | 8 | EM/A1 (1 vcore) | ~$1,048/mo | Good for moderate Spark jobs |
| **F16** | 16 | EM2/A2 (2 vcores) | ~$2,096/mo | |
| **F32** | 32 | EM3/A3 (4 vcores) | ~$4,193/mo | |
| **F64** | 64 | P1/A4 (8 vcores) | ~$8,386/mo | Free-license consumers can view Power BI content at this tier |
| **F128+** | 128+ | P2+ | Higher | Production scale |

> **Source:** [learn.microsoft.com/en-us/fabric/enterprise/licenses#capacity](https://learn.microsoft.com/en-us/fabric/enterprise/licenses#capacity)

> ⚠️ **IMPORTANT — P SKUs retiring:** Microsoft is retiring Power BI Premium P SKUs for new purchases. New and existing customers should use F SKUs. P SKUs remain available only to customers with active Enterprise Agreements.

#### Pause/Resume to Save Cost

F SKUs support **pause/resume** via Azure portal or API — this is one of the most important cost-saving features for a test environment. Billing is **per-second with a 1-minute minimum**; when paused, no compute charges accrue. When paused, workspace items remain but become inactive.

> **Source:** [learn.microsoft.com/en-us/fabric/enterprise/pause-resume](https://learn.microsoft.com/en-us/fabric/enterprise/pause-resume)

Pause/resume is available via:
- Azure portal (manual)
- [REST API: suspend](https://learn.microsoft.com/en-us/rest/api/microsoftfabric/fabric-capacities/suspend) / [resume](https://learn.microsoft.com/en-us/rest/api/microsoftfabric/fabric-capacities/resume)
- Azure Automation runbook (search "Fabric" in runbook gallery for scheduling)

⚠️ **P SKUs do NOT support pause/resume.** Only F SKUs do.

#### Region Selection

All Fabric workloads are available in these recommended US/EU regions (best for AI):
- **Americas:** East US, East US 2, South Central US, West US, West US 2, West US 3, Central US, Canada Central
- **Europe:** North Europe, West Europe, UK South, France Central, Germany West Central, Norway East, Sweden Central, Switzerland North

Capacity region is **permanent** — moving workspaces with Fabric items to a different region requires deleting all existing Fabric items first. **Choose carefully upfront.**

> **Source:** [learn.microsoft.com/en-us/fabric/admin/region-availability](https://learn.microsoft.com/en-us/fabric/admin/region-availability)

#### Capacity Admin Assignment

The capacity administrator is set at creation time and must:
- Belong to the Entra tenant where the capacity is provisioned
- NOT be a B2B guest user

---

### Trial vs PPU vs Paid F-SKU — Comparison for a Test Environment

| Option | Duration | Cost | Copilot | Data Agent | Pause/Resume | ARM/Terraform | Recommended? |
|---|---|---|---|---|---|---|---|
| **Fabric Trial** | 60 days | Free | ❌ NOT supported | ❌ NOT supported | ❌ | ❌ | For basic Fabric feature testing only |
| **Power BI PPU** | Monthly license | ~$20/user/mo | ⚠️ Only via Copilot Capacity redirect | ⚠️ Only via Copilot Capacity | ❌ | ❌ | Retiring; avoid for new setups |
| **F2 paid** | Pay-as-you-go | ~$0.36/hr (paused = $0) | ✅ | ✅ | ✅ | ✅ | ✅ **Best for AI skill testing** |
| **F4 paid** | Pay-as-you-go | ~$0.72/hr | ✅ | ✅ | ✅ | ✅ | Good if you want more headroom |

> **Source (Trial limitations):** [learn.microsoft.com/en-us/fabric/get-started/fabric-trial](https://learn.microsoft.com/en-us/fabric/get-started/fabric-trial) — explicitly states: *"Copilot and Trusted Workspace Access aren't supported. AI Experiences such as Data agent, AI functions and AI services aren't supported."*

> **Source (Feature parity):** [learn.microsoft.com/en-us/fabric/enterprise/fabric-features](https://learn.microsoft.com/en-us/fabric/enterprise/fabric-features)

**Bottom line for skills-for-fabric testing:** Use a **paid F2 or F4 SKU** and pause it when not in use. The trial is NOT suitable for testing Copilot, Data Agents, or AI services.

---

### Optional Supporting Azure Resources

| Resource | Purpose | Required? |
|---|---|---|
| **Azure Storage / ADLS Gen2** | OneLake shortcuts to external data, external source tables | Optional; OneLake provides storage natively |
| **Azure Key Vault** | Storing connection secrets, service principal credentials | Recommended for production-like test setups |
| **Azure OpenAI / Azure AI Foundry** | BYOK (Bring Your Own Key) for AI services if prebuilt Fabric models insufficient | Optional — Fabric has prebuilt AOAI (GPT-4.1, GPT-5, etc.) charged to CUs |
| **Log Analytics Workspace** | Monitoring, diagnostics, Azure Monitor integration | Optional; Fabric Capacity Metrics app covers most needs |
| **Microsoft Entra App Registration / Service Principal** | Automation, MCP server, CI/CD pipelines calling Fabric APIs | Recommended for skills-for-fabric automation |

> For AI skill testing using skills-for-fabric's MCP server approach, you will want a **service principal** with the right permissions. The app registration is free in Entra.

> **Source (Prebuilt AI in Fabric):** [learn.microsoft.com/en-us/fabric/data-science/ai-services/ai-services-overview](https://learn.microsoft.com/en-us/fabric/data-science/ai-services/ai-services-overview) — Fabric natively provides Azure OpenAI (GPT-4.1, GPT-5, GPT-5-mini, text-embedding-ada-002), Text Analytics, and Translator, billed to your Fabric capacity CUs. No separate Azure OpenAI resource needed for basic testing.

---

## 3. Fabric-Side Setup

### Creating a Workspace and Assigning It to Capacity

1. Fabric portal (app.fabric.microsoft.com) → **Workspaces** (left nav) → **New workspace**
2. Give a unique name and optional description
3. Under **Advanced** → **Workspace type**: select **Fabric capacity** and choose your F-SKU capacity
4. The workspace is now backed by your capacity and can host all Fabric item types

You can reassign a workspace to a different capacity post-creation via Workspace Settings → Workspace type → Edit.

> **Source:** [learn.microsoft.com/en-us/fabric/get-started/create-workspaces](https://learn.microsoft.com/en-us/fabric/get-started/create-workspaces)

### Workspace Roles

| Role | Key Capabilities |
|---|---|
| **Admin** | Full control: update/delete workspace, add/remove all members including other admins, create workspace identity, connect to Git |
| **Member** | Add people with lower permissions, allow resharing, create/modify/delete all items |
| **Contributor** | Create/modify/delete all items (Lakehouses, Warehouses, Notebooks, Pipelines, Eventhouses, KQL, etc.), execute jobs |
| **Viewer** | Read-only: view/read pipelines, notebooks, KQL, real-time dashboards; can connect to SQL analytics endpoints |

> **Source:** [learn.microsoft.com/en-us/fabric/get-started/roles-workspaces](https://learn.microsoft.com/en-us/fabric/get-started/roles-workspaces)

> 💡 **Service principals can be assigned to workspace roles** and inherit the same permissions as users for API-based operations (Items REST API, Job Scheduler API).

### Creating Initial Items

From within the workspace (+ New button), you can create:
- **Lakehouse** — Delta Parquet store, SQL analytics endpoint auto-generated
- **Warehouse** — Full T-SQL data warehouse on OneLake
- **Eventhouse** / **KQL Database** — Real-time analytics, hot data store
- **Notebook** — Spark/Python/SQL interactive development
- **Pipeline** — Data Factory orchestration (Data Factory workload)
- **Dataflow Gen2** — Low-code ETL
- **Eventstream** — Real-time event ingestion
- **Activator** — Alerting/automation on real-time data
- **Semantic Model** — Power BI analytical model
- **Data Agent** — Conversational Q&A over your Fabric data

All items are stored in **OneLake** automatically.

### OneLake Basics

- Every tenant gets **one and only one OneLake** — automatically provisioned, no setup required
- Built on **ADLS Gen2** APIs; Delta Parquet format for tabular data
- Addressed like one big ADLS account: `onelake.dfs.fabric.microsoft.com/{workspace}/{item}/`
- **Shortcuts** allow virtual links to external storage (ADLS Gen2, AWS S3, Dataverse) without data movement
- **Soft delete** for 7 days on deleted files
- **Zone-redundant storage (ZRS)** where available; optional BCDR geo-replication

> **Source:** [learn.microsoft.com/en-us/fabric/onelake/onelake-overview](https://learn.microsoft.com/en-us/fabric/onelake/onelake-overview)

### Domain / Governance Setup

Domains are optional for a test environment. Fabric supports Fabric Domains (logical groupings of workspaces) configured in Admin portal → Domains. For a test env, skip this unless you want to practice governance configuration.

---

## 4. AI/Copilot-Specific Requirements

### Minimum Capacity SKU for Copilot

> ⚠️ **IMPORTANT RECENT CHANGE — The old F64 minimum requirement is gone.**

The current documentation (July 2025) states:

> *"Copilot in Microsoft Fabric is rolling out gradually, ensuring all customers with paid Fabric capacities (F2 or higher) gain access."*

**Minimum for Copilot: F2 (paid).** Trial capacities explicitly do NOT support Copilot. The old F64 minimum was the original launch requirement and has been progressively rolled down.

The special **"Fabric Copilot Capacity"** feature (which lets you bill Copilot from Pro/PPU workspaces to a single capacity) requires F2 or P1 minimum.

> **Source:** [learn.microsoft.com/en-us/fabric/get-started/copilot-enable-fabric](https://learn.microsoft.com/en-us/fabric/get-started/copilot-enable-fabric), [learn.microsoft.com/en-us/fabric/enterprise/fabric-copilot-capacity](https://learn.microsoft.com/en-us/fabric/enterprise/fabric-copilot-capacity)

### Region Availability for Copilot

The Azure OpenAI Service powering Fabric Copilot is hosted in **US datacenters (East US, East US2, South Central US, West US)** and the **EU data boundary** only. This is different from standard Azure OpenAI regional availability.

| Your Capacity Region | Azure OpenAI Location | Cross-Geo Required? | Action Required |
|---|---|---|---|
| US (any) | US | No | Just enable Copilot tenant setting |
| EU Data Boundary (West Europe, North Europe, France Central, Germany, etc.) | EU Data Boundary | No | Just enable Copilot tenant setting |
| UK South, UK West | EU Data Boundary | Yes | Enable Copilot + enable cross-geo processing |
| Australia, Brazil, Canada, India, Japan, Korea, SE Asia, South Africa, UAE | US | Yes | Enable Copilot + enable cross-geo processing |

> 💡 **Recommendation for a test environment:** Provision your capacity in **East US**, **East US 2**, or **West Europe** to avoid cross-geo configuration requirements.

> **Source:** [learn.microsoft.com/en-us/fabric/get-started/copilot-fabric-overview#available-regions](https://learn.microsoft.com/en-us/fabric/get-started/copilot-fabric-overview#available-regions)

### Tenant Switches to Enable Copilot and AI Features

The full checklist from the docs (in order):

1. **Azure portal**: Provision F2+ capacity in a supported region ✓
2. **Azure portal**: Verify capacity region supports Copilot (US or EU data boundary = native; others need cross-geo enabled) ✓
3. **M365 admin center**: Create security group(s) for Copilot users (best practice; not strictly required for test) ✓
4. **Fabric tenant settings**: Ensure **"Users can use Copilot and other features powered by Azure OpenAI"** is ON (default: ON) ✓
5. **Fabric tenant settings** (if outside US/EU): Enable **"Data sent to Azure OpenAI can be processed outside your capacity's geographic region"** ✓
6. **Fabric capacity settings**: If tenant settings are delegated, enable in capacity-level delegated settings ✓
7. **Workspace**: Assign workspace to the F2+ capacity and grant access to users/SPs ✓

> **Source:** [learn.microsoft.com/en-us/fabric/get-started/copilot-enable-fabric](https://learn.microsoft.com/en-us/fabric/get-started/copilot-enable-fabric)

### Data Agents Prerequisites

Data Agents are **generally available** (not preview) as of current docs.

Requirements:
1. **Paid F2 or higher** Fabric capacity (or P1+) with Fabric enabled
2. **Cross-geo tenant settings** enabled if capacity is outside US/EU (same as Copilot)
3. **At least one data source** with data in the workspace: Lakehouse, Warehouse, Semantic Model, KQL Database, Mirrored Database, or Ontology
4. **Read access** to the data source for the querying user
5. If using Purview policies: DLP and access restriction policies will constrain agent access

> **Source:** [learn.microsoft.com/en-us/fabric/data-science/concept-data-agent](https://learn.microsoft.com/en-us/fabric/data-science/concept-data-agent), [learn.microsoft.com/en-us/fabric/data-science/data-agent-tenant-settings](https://learn.microsoft.com/en-us/fabric/data-science/data-agent-tenant-settings)

---

## 5. Best Practices for a TEST Environment

### Smallest Viable Capacity + Pause

| Scenario | Recommended SKU | Reasoning |
|---|---|---|
| Basic Fabric items only (Lakehouse, Warehouse, Pipelines, Notebooks) | **F2** | Minimum supported; all items work |
| + Copilot + Data Agents | **F2** | Copilot now available at F2+ |
| + Parallel Spark jobs / heavy notebooks | **F4 or F8** | More CUs = more concurrency, less throttling |
| + Free-license consumers viewing Power BI | **F64** | F64 is minimum for free-user PBI consumption |

**Always pause when not using.** At F2 rates (~$0.36/hr), even 8 hours/day = ~$87/month max. Paused = $0 compute (you still pay for OneLake storage: $0.023/GB/month).

> ⚠️ Set up an **Azure Automation runbook** or **az CLI script** to auto-pause the capacity at end of day. The runbook gallery in Azure Automation has Fabric-specific runbooks.

### Single Workspace vs. Multi-Workspace Medallion

For a test environment:
- **Single workspace** is sufficient. Put Bronze/Silver/Gold Lakehouses, Warehouse, Eventhouse, Notebooks, Pipelines, and Semantic Models all in one workspace.
- The skills-for-fabric repo likely expects a single workspace or has instructions per skill.
- Multi-workspace medallion (Bronze WS → Silver WS → Gold WS) is production best practice but adds governance overhead not needed in test.

### Region Selection

**Recommended:** `East US` or `East US 2` (or `West Europe` for EU-based users)

Rationale:
- Azure OpenAI for Copilot is natively available (no cross-geo settings needed)
- Most Azure AI Foundry / Azure OpenAI production deployments are also in East US, minimizing latency
- Collocate your capacity, any Azure OpenAI BYOK resource, and ADLS Gen2 in the same region to avoid egress charges

### Service Principal vs. User Identity for Automation

| Aspect | Service Principal | User Identity |
|---|---|---|
| MCP server / skills-for-fabric automation | ✅ Recommended | ❌ Requires MFA, token refresh |
| Unattended pipelines | ✅ | ❌ |
| Interactive development | ❌ | ✅ |
| Workspace role assignment | Admin, Member, Contributor, or Viewer | Same |
| Required tenant setting | "Service principals can call Fabric public APIs" (ON by default) | N/A |

**Service Principal setup steps:**
1. Azure portal → Entra ID → App registrations → New registration
2. Create a client secret (or certificate)
3. Create a Security Group in Entra, add the SP as a member
4. Fabric Admin portal → Developer settings → "Service principals can call Fabric public APIs" → apply to that security group
5. If SP needs to create workspaces: also enable "Service principals can create workspaces, connections, and deployment pipelines"
6. Assign SP to the workspace with Contributor or Member role

> **Source:** [learn.microsoft.com/en-us/fabric/admin/enable-service-principal-admin-apis](https://learn.microsoft.com/en-us/fabric/admin/enable-service-principal-admin-apis), [learn.microsoft.com/en-us/fabric/admin/service-admin-portal-developer](https://learn.microsoft.com/en-us/fabric/admin/service-admin-portal-developer)

### Naming Conventions (Recommended)

```
Capacity:    fabric-test-[region]-[initials]    e.g. fabric-test-eus-jd
Resource Group: rg-fabric-test-[region]
Workspace:   ws-skills-test
Lakehouse:   lh_bronze / lh_silver / lh_gold (or just lh_test)
Warehouse:   wh_test
Eventhouse:  eh_test
```
- Capacity name: 3–63 chars, lowercase letters and digits only, must start with a letter (regex: `^[a-z][a-z0-9]*$`)

### Cost Guardrails

1. **Azure Budget Alert**: Resource group scope → Budget → Alert at 80% and 100% of monthly threshold → email notification
2. **Pause automation**: Azure Automation runbook or az CLI script on a schedule
3. **Fabric Capacity Metrics app**: Install from AppSource to monitor CU utilization and throttling
4. **Capacity overload prevention**: Don't leave large Spark jobs running overnight; set notebook session timeouts

### What to AVOID in a Test Environment

| ❌ Avoid | ✅ Do Instead |
|---|---|
| Using Fabric Trial for AI skill testing | Use paid F2+ and pause when done |
| F64+ for a test environment | Start with F2 or F4; scale up if needed |
| Leaving capacity running 24/7 | Schedule pause via runbook or az CLI |
| Mixing test items in your production tenant workspace | Dedicated test workspace, ideally dedicated test tenant |
| Using your personal admin account for automation | Create a service principal |
| Picking a non-US/non-EU region if you want Copilot without cross-geo settings | Use East US, East US2, West Europe, etc. |
| Building a complex multi-workspace medallion for initial testing | Single workspace is fine for skill dev/test |
| P SKU for new test environments | F SKU — P SKUs are retiring |

---

## 6. Provisioning Approach Options

### Option A: Azure Portal (Manual) — ✅ Recommended for Quick Start

1. Azure portal → search "Microsoft Fabric" → **Create Fabric Capacity**
2. Fill in: Subscription, Resource Group, Capacity name, Region, Size (F2), Capacity Admin UPN
3. Review + Create (~1–2 minutes to provision)
4. Fabric portal → Admin portal → "Users can create Fabric items" → Enable
5. Fabric portal → New workspace → Assign to the new capacity
6. Done — create items from the workspace

> **Source:** [learn.microsoft.com/en-us/fabric/enterprise/buy-subscription](https://learn.microsoft.com/en-us/fabric/enterprise/buy-subscription)

---

### Option B: Azure CLI (`az fabric capacity`)

**Extension:** `microsoft-fabric` — requires Azure CLI **2.61.0 or higher**. The extension auto-installs on first `az fabric` command.

```bash
# Install extension (optional — auto-installs)
az extension add --name microsoft-fabric

# Create F2 capacity in East US
az fabric capacity create \
  --resource-group rg-fabric-test \
  --capacity-name fabrictest01 \
  --administration '{"members":["admin@contoso.com"]}' \
  --sku '{"name":"F2","tier":"Fabric"}' \
  --location eastus

# Pause when done
az fabric capacity suspend \
  --resource-group rg-fabric-test \
  --capacity-name fabrictest01

# Resume when needed
az fabric capacity resume \
  --resource-group rg-fabric-test \
  --capacity-name fabrictest01
```

> **Source:** [learn.microsoft.com/en-us/cli/azure/fabric/capacity](https://learn.microsoft.com/en-us/cli/azure/fabric/capacity)

---

### Option C: Bicep / ARM Template

**Resource type:** `Microsoft.Fabric/capacities`
**Stable API version:** `2023-11-01`
**Latest preview API:** `2025-01-15-preview`
**Azure Verified Module (AVM):** `azure/bicep-registry-modules/avm/res/fabric/capacity`

```bicep
resource fabricCapacity 'Microsoft.Fabric/capacities@2025-01-15-preview' = {
  name: 'fabrictest01'       // 3–63 chars, lowercase letters+digits, starts with letter
  location: 'eastus'
  sku: {
    name: 'F2'               // F2, F4, F8, F16, F32, F64, F128, F256, F512, F1024, F2048
    tier: 'Fabric'           // must be 'Fabric'
  }
  properties: {
    administration: {
      members: [
        'admin@contoso.com'  // UPN of capacity admin; must be in same tenant; no B2B guests
      ]
    }
  }
  tags: {
    environment: 'test'
    project: 'skills-for-fabric'
  }
}
```

> **Source:** [learn.microsoft.com/en-us/azure/templates/microsoft.fabric/capacities](https://learn.microsoft.com/en-us/azure/templates/microsoft.fabric/capacities)

---

### Option D: Terraform

**Provider:** `hashicorp/azurerm` includes `azurerm_fabric_capacity`
**Alternative:** AzAPI provider using `Microsoft.Fabric/capacities@2025-01-15-preview` (more current API)

```hcl
# Using AzAPI provider (most current)
resource "azapi_resource" "fabric_capacity" {
  type      = "Microsoft.Fabric/capacities@2025-01-15-preview"
  name      = "fabrictest01"
  parent_id = azurerm_resource_group.test.id
  location  = "East US"

  body = {
    properties = {
      administration = {
        members = ["admin@contoso.com"]
      }
    }
    sku = {
      name = "F2"
      tier = "Fabric"
    }
  }

  tags = {
    environment = "test"
  }
}
```

> **Source (AzAPI):** [learn.microsoft.com/en-us/azure/templates/microsoft.fabric/capacities](https://learn.microsoft.com/en-us/azure/templates/microsoft.fabric/capacities) — AzAPI definition
> **Source (azurerm):** [registry.terraform.io/providers/hashicorp/azurerm/latest/docs/resources/fabric_capacity](https://registry.terraform.io/providers/hashicorp/azurerm/latest/docs/resources/fabric_capacity)

Note: The `azurerm_fabric_capacity` resource in the standard azurerm provider is also available but the AzAPI approach tracks the latest API versions more closely.

---

### Option E: Fabric REST API (Workspace + Items)

After the capacity is provisioned via any Azure-level method, use the **Fabric REST APIs** to create workspaces and items programmatically:

```
POST https://api.fabric.microsoft.com/v1/workspaces
POST https://api.fabric.microsoft.com/v1/workspaces/{workspaceId}/items
```

Authentication: Bearer token (user or service principal).

> **Source:** [learn.microsoft.com/en-us/rest/api/fabric/articles/using-fabric-apis](https://learn.microsoft.com/en-us/rest/api/fabric/articles/using-fabric-apis), [learn.microsoft.com/en-us/rest/api/microsoftfabric/fabric-capacities](https://learn.microsoft.com/en-us/rest/api/microsoftfabric/fabric-capacities)

---

### Recommended Approach for a Quick Test Environment

**For a human doing one-time setup:** Azure Portal (Option A) — fastest, no scripting, 5 minutes to a running capacity.

**For repeatable/shared test environments (e.g., CI testing skills-for-fabric):**

```
Bicep/az CLI  →  F2 capacity
                  ↓
Fabric Portal  →  Workspace → assign to capacity → create initial items
                  ↓
Service Principal  →  assign to workspace as Contributor
                  ↓
skills-for-fabric MCP server  →  authenticates as SP → exercises skills
```

A simple **az CLI one-liner** (Option B) is the fastest scriptable path.

---

## Summary & Quick-Start Checklist

```
PREREQUISITES (one-time, ~30 minutes)
□ Azure subscription with Owner/Contributor access
□ Microsoft Entra tenant (new or existing test tenant)
□ Assign yourself: Fabric administrator role (M365 admin center)
□ Azure subscription collocated with Fabric tenant

AZURE CAPACITY (~5 minutes)
□ Create Microsoft.Fabric/capacities — F2 SKU — East US (or West Europe)
□ Set yourself as Capacity administrator
□ Note: F2 supports ALL Fabric workloads including Copilot + Data Agents

FABRIC TENANT SETTINGS (~10 minutes)
□ Admin portal → "Users can create Fabric items" → Enable for your tenant
□ Verify "Users can use Copilot and other features powered by Azure OpenAI" = ON (default)
□ If outside US/EU: enable cross-geo processing settings
□ Developer settings: ensure "Service principals can call Fabric public APIs" = ON (default)
□ If using SP for workspace creation: enable "Service principals can create workspaces..."

WORKSPACE + ITEMS (~10 minutes)
□ Create workspace → assign to F2 capacity
□ Create Lakehouse (for Lakehouse/Notebook/Pipeline skills)
□ Create Warehouse (for Warehouse skills)
□ Create Eventhouse + KQL Database (for KQL/Real-Time Intelligence skills)
□ Create Semantic Model or link from Lakehouse (for Data Agent + Power BI skills)

SERVICE PRINCIPAL (for automation, ~15 minutes)
□ Entra app registration → client secret
□ Security group in Entra → add SP as member
□ Fabric developer settings → "Service principals can call Fabric public APIs" → scope to SG
□ Workspace → assign SP as Contributor role

COST CONTROLS
□ Azure Budget alert on resource group ($50–$100/month threshold)
□ Schedule az fabric capacity suspend at end of workday
```

---

## Key Recent Changes (Flagged)

| Item | Old State | Current State (July 2025) |
|---|---|---|
| **Minimum SKU for Copilot** | F64 (at launch) | **F2** — rolling out to all paid F SKUs |
| **Data Agent GA status** | Preview | **Generally Available** |
| **P SKU availability** | Available to all | Only for existing Enterprise Agreement customers; **retiring for new purchases** |
| **Trial + AI features** | Some AI in trial | **No** Copilot, Data Agent, AI functions, or AI services on trial capacity (explicitly documented) |
| **Copilot enabled by default** | Required explicit opt-in | **Enabled by default** for tenants; admins can disable |
| **Bicep API version** | `2023-11-01` stable | `2025-01-15-preview` now available with latest features |
| **Prebuilt AI models** | GPT-4 | Now includes **GPT-5, GPT-5.1, GPT-4.1, GPT-4.1-mini, GPT-5-mini** |

---

## Key Source URLs (All Official Microsoft Learn)

| Topic | URL |
|---|---|
| Trial capacity | https://learn.microsoft.com/en-us/fabric/get-started/fabric-trial |
| Enable Fabric switch | https://learn.microsoft.com/en-us/fabric/admin/fabric-switch |
| Tenant settings index | https://learn.microsoft.com/en-us/fabric/admin/tenant-settings-index |
| Copilot overview | https://learn.microsoft.com/en-us/fabric/get-started/copilot-fabric-overview |
| Enable Copilot | https://learn.microsoft.com/en-us/fabric/get-started/copilot-enable-fabric |
| Copilot tenant settings | https://learn.microsoft.com/en-us/fabric/admin/service-admin-portal-copilot |
| Licenses & SKUs | https://learn.microsoft.com/en-us/fabric/enterprise/licenses |
| Buy subscription (F SKU) | https://learn.microsoft.com/en-us/fabric/enterprise/buy-subscription |
| Region availability | https://learn.microsoft.com/en-us/fabric/admin/region-availability |
| Pause/resume capacity | https://learn.microsoft.com/en-us/fabric/enterprise/pause-resume |
| Feature parity by SKU | https://learn.microsoft.com/en-us/fabric/enterprise/fabric-features |
| Workspace creation | https://learn.microsoft.com/en-us/fabric/get-started/create-workspaces |
| Workspace roles | https://learn.microsoft.com/en-us/fabric/get-started/roles-workspaces |
| OneLake overview | https://learn.microsoft.com/en-us/fabric/onelake/onelake-overview |
| Admin roles | https://learn.microsoft.com/en-us/fabric/admin/roles |
| Fabric admin overview | https://learn.microsoft.com/en-us/fabric/admin/microsoft-fabric-admin |
| Developer/SP settings | https://learn.microsoft.com/en-us/fabric/admin/service-admin-portal-developer |
| Enable SP for APIs | https://learn.microsoft.com/en-us/fabric/admin/enable-service-principal-admin-apis |
| Data Agent concept | https://learn.microsoft.com/en-us/fabric/data-science/concept-data-agent |
| Data Agent tenant settings | https://learn.microsoft.com/en-us/fabric/data-science/data-agent-tenant-settings |
| Copilot Capacity feature | https://learn.microsoft.com/en-us/fabric/enterprise/fabric-copilot-capacity |
| AI Services (Foundry Tools) | https://learn.microsoft.com/en-us/fabric/data-science/ai-services/ai-services-overview |
| Bicep/ARM for capacities | https://learn.microsoft.com/en-us/azure/templates/microsoft.fabric/capacities |
| az CLI fabric capacity | https://learn.microsoft.com/en-us/cli/azure/fabric/capacity |
| Fabric REST API | https://learn.microsoft.com/en-us/rest/api/microsoftfabric/fabric-capacities |
| Fabric REST API usage guide | https://learn.microsoft.com/en-us/rest/api/fabric/articles/using-fabric-apis |