# Infrastructure Provisioning — CLI Resource

Essential CLI patterns for Fabric workspace and lakehouse provisioning using Infrastructure as Code.

## Tool Stack

| Tool | Role | Install |
|---|---|---|
| `az` CLI | **Primary**: Azure resource management and Fabric REST operations | Pre-installed in most environments |
| `ARM Templates` | Declarative infrastructure definitions | Built into Azure CLI |
| `jq` | JSON processing for API responses | `apt install jq` / `brew install jq` |

## Must

1. **Always use version control** for all infrastructure definitions and deployment scripts
2. **Implement environment isolation** - separate dev/test/prod configurations clearly
3. **Use parameterized templates** to avoid hardcoding environment-specific values
4. **Validate templates before deployment** using dry-run or validation commands

## Prefer

1. **ARM templates over manual CLI commands** for reproducible infrastructure deployments
2. **Parameterized configurations** over environment-specific hardcoded templates
3. **Automated CI/CD pipelines** over manual deployment processes

## Avoid

1. **Don't hardcode credentials or secrets** in infrastructure templates
2. **Don't skip testing** infrastructure changes before production deployment
3. **Don't ignore access control requirements** - implement proper RBAC and security policies

---

## 1. Workspace and Resource Provisioning

### Basic Workspace Creation

```bash
# Create Fabric workspace with lakehouse via CLI
create_fabric_workspace() {
    local workspace_name="$1"
    local lakehouse_name="${2:-MainLakehouse}"
    
    # Apply environment detection pattern (COMMON-CORE.md §2.4)
    # This sets fabric_endpoint and resource_scope for MSIT vs Public
    fabric_endpoint="https://api.fabric.microsoft.com"
    resource_scope="https://api.fabric.microsoft.com"
    [[ $(az account show --query "user.name" -o tsv) =~ @microsoft\.com$ ]] && {
        fabric_endpoint="https://api.msit.fabric.microsoft.com"
        resource_scope="https://api.msit.fabric.microsoft.com"
    }
    
    # Create workspace
    workspace_id=$(az rest --method post \
        --resource "$resource_scope" \
        --url "$fabric_endpoint/v1/workspaces" \
        --body "{\"displayName\": \"$workspace_name\"}" \
        --query "id" -o tsv)
    
    if [[ -n "$workspace_id" ]]; then
        echo "✅ Workspace created: $workspace_name ($workspace_id)"
        
        # Create lakehouse
        lakehouse_id=$(az rest --method post \
            --resource "$resource_scope" \
            --url "$fabric_endpoint/v1/workspaces/$workspace_id/items" \
            --body "{\"displayName\": \"$lakehouse_name\", \"type\": \"Lakehouse\"}" \
            --query "id" -o tsv)
        
        if [[ -n "$lakehouse_id" ]]; then
            echo "✅ Lakehouse created: $lakehouse_name ($lakehouse_id)"
            echo "{\"workspaceId\":\"$workspace_id\",\"lakehouseId\":\"$lakehouse_id\"}"
        fi
    fi
}
```

## 2. ARM Template for Infrastructure as Code

### Basic ARM Template

```json
{
    "$schema": "https://schema.management.azure.com/schemas/2019-04-01/deploymentTemplate.json#",
    "contentVersion": "1.0.0.0",
    "parameters": {
        "workspaceName": {"type": "string"},
        "environment": {"type": "string", "allowedValues": ["dev", "test", "prod"]},
        "location": {"type": "string", "defaultValue": "East US 2"}
    },
    "variables": {
        "workspaceDisplayName": "[concat(parameters('workspaceName'), '-', parameters('environment'))]"
    },
    "resources": [
        {
            "type": "Microsoft.Fabric/workspaces",
            "apiVersion": "2023-11-01", 
            "name": "[variables('workspaceDisplayName')]",
            "location": "[parameters('location')]",
            "properties": {
                "displayName": "[variables('workspaceDisplayName')]"
            }
        }
    ],
    "outputs": {
        "workspaceId": {"type": "string", "value": "[resourceId('Microsoft.Fabric/workspaces', variables('workspaceDisplayName'))]"},
        "workspaceName": {"type": "string", "value": "[variables('workspaceDisplayName')]"}
    }
}
```

### Deployment Script

```bash
# Deploy ARM template with parameters
deploy_infrastructure() {
    local environment="$1"
    local resource_group="$2"
    local workspace_name="$3"
    
    # Validate template
    az deployment group validate \
        --resource-group "$resource_group" \
        --template-file "templates/fabric-infrastructure.json" \
        --parameters workspaceName="$workspace_name" environment="$environment"
    
    # Deploy template
    deployment_result=$(az deployment group create \
        --resource-group "$resource_group" \
        --template-file "templates/fabric-infrastructure.json" \
        --parameters workspaceName="$workspace_name" environment="$environment" \
        --name "fabric-deploy-$(date +%Y%m%d-%H%M%S)" \
        --output json)
    
    if [[ $? -eq 0 ]]; then
        workspace_id=$(echo "$deployment_result" | jq -r '.properties.outputs.workspaceId.value')
        echo "✅ Infrastructure deployed: $workspace_id"
        
        # Create lakehouse via Fabric API (ARM doesn't support Fabric items yet)
        create_fabric_lakehouse "$workspace_id" "MainLakehouse-$environment"
    else
        echo "❌ Deployment failed"
        return 1
    fi
}

create_fabric_lakehouse() {
    local workspace_id="$1"
    local lakehouse_name="$2"
    
    # Apply environment detection (COMMON-CORE.md §2.4)
    fabric_endpoint="https://api.fabric.microsoft.com"; resource_scope="https://api.fabric.microsoft.com"
    [[ $(az account show --query "user.name" -o tsv) =~ @microsoft\.com$ ]] && {
        fabric_endpoint="https://api.msit.fabric.microsoft.com"; resource_scope="https://api.msit.fabric.microsoft.com"
    }
    
    lakehouse_id=$(az rest --method post \
        --resource "$resource_scope" \
        --url "$fabric_endpoint/v1/workspaces/$workspace_id/items" \
        --body "{\"displayName\": \"$lakehouse_name\", \"type\": \"Lakehouse\"}" \
        --query "id" -o tsv)
    
    echo "✅ Lakehouse created: $lakehouse_name ($lakehouse_id)"
}
```

---

## 3. CI/CD Pipeline Integration

### GitHub Actions Workflow

```yaml
name: Deploy Fabric Infrastructure
on:
  push:
    branches: [ main, develop ]
    paths: [ 'infrastructure/**' ]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v4
    - uses: azure/login@v1
      with: { creds: '${{ secrets.AZURE_CREDENTIALS }}' }
    
    - name: Validate Template
      run: |
        az deployment group validate \
          --resource-group ${{ secrets.RESOURCE_GROUP }} \
          --template-file templates/fabric-infrastructure.json \
          --parameters @parameters/dev-parameters.json
    
    - name: Deploy Infrastructure  
      run: |
        chmod +x scripts/deploy-infrastructure.sh
        ./scripts/deploy-infrastructure.sh dev ${{ secrets.RESOURCE_GROUP }} DataEng-Dev
```

### Environment Configuration

```bash
# Create environment-specific parameter files
mkdir -p parameters

# Dev environment
cat > parameters/dev-parameters.json << 'EOF'
{
    "parameters": {
        "workspaceName": {"value": "DataEng-Dev"},
        "environment": {"value": "dev"},
        "location": {"value": "East US 2"}
    }
}
EOF

# Production environment
cat > parameters/prod-parameters.json << 'EOF'
{
    "parameters": {
        "workspaceName": {"value": "DataEng-Prod"},
        "environment": {"value": "prod"},
        "location": {"value": "East US 2"}
    }
}
EOF
```

---

## 4. Validation and Testing

### Infrastructure Validation

```bash
# Validate infrastructure deployment
validate_infrastructure() {
    local workspace_id="$1"
    
    # Apply environment detection (COMMON-CORE.md §2.4) 
    fabric_endpoint="https://api.fabric.microsoft.com"; resource_scope="https://api.fabric.microsoft.com"
    [[ $(az account show --query "user.name" -o tsv) =~ @microsoft\.com$ ]] && {
        fabric_endpoint="https://api.msit.fabric.microsoft.com"; resource_scope="https://api.msit.fabric.microsoft.com"
    }

    # Check workspace accessibility
    workspace_info=$(az rest --method get \
        --resource "$resource_scope" \
        --url "$fabric_endpoint/v1/workspaces/$workspace_id" \
        --query "{id:id, name:displayName, state:state}" -o json)
    
    if [[ $(echo "$workspace_info" | jq -r '.state') == "Active" ]]; then
        echo "✅ Workspace is active: $(echo "$workspace_info" | jq -r '.name')"
    else
        echo "❌ Workspace validation failed"
        return 1
    fi
    
    # Check for lakehouses
    lakehouses=$(az rest --method get \
        --resource "$resource_scope" \
        --url "$fabric_endpoint/v1/workspaces/$workspace_id/items?type=Lakehouse" \
        --query "value[].displayName" -o tsv)
    
    if [[ -n "$lakehouses" ]]; then
        echo "✅ Lakehouses found: $lakehouses"
    else
        echo "❌ No lakehouses found"
        return 1
    fi
}
```

### Multi-Environment Deployment

```bash
# Deploy to multiple environments
deploy_all_environments() {
    local workspace_base_name="$1"
    
    for env in dev test prod; do
        echo "🚀 Deploying $env environment"
        
        deploy_infrastructure "$env" "rg-fabric-$env" "$workspace_base_name"
        
        if [[ $? -eq 0 ]]; then
            echo "✅ $env deployment completed"
        else
            echo "❌ $env deployment failed"
            return 1
        fi
        
        echo "---"
    done
    
    echo "🎉 All environments deployed successfully!"
}
```

---

## 5. Essential Patterns

### Project Structure Setup

```bash
# Create infrastructure project structure
mkdir -p fabric-infrastructure/{templates,parameters,scripts,tests}
cd fabric-infrastructure

# Initialize with basic files
cat > README.md << 'EOF'
# Fabric Infrastructure

Infrastructure as Code for Microsoft Fabric data engineering environments.

## Usage
1. Customize parameters in `parameters/` directory
2. Run `scripts/deploy-infrastructure.sh <env> <resource-group> <workspace-name>`
3. Validate deployment with `scripts/validate-deployment.sh <workspace-id>`
EOF

git init
git add .
git commit -m "Initial infrastructure setup"
```

### Environment Management

```bash
# Environment-specific deployment wrapper
deploy_environment() {
    local env="$1"
    
    case "$env" in
        dev)
            deploy_infrastructure "dev" "rg-fabric-dev" "DataEng-Development"
            ;;
        test)
            deploy_infrastructure "test" "rg-fabric-test" "DataEng-Testing"  
            ;;
        prod)
            deploy_infrastructure "prod" "rg-fabric-prod" "DataEng-Production"
            ;;
        *)
            echo "❌ Unknown environment: $env"
            echo "Valid environments: dev, test, prod"
            return 1
            ;;
    esac
}
```

### Rollback Capabilities

```bash
# Simple rollback functionality
rollback_deployment() {
    local workspace_id="$1"
    local backup_workspace_name="$2"
    
    echo "🔄 Rolling back workspace: $workspace_id"
    
    # Create backup workspace with current configuration
    workspace_config=$(az rest --method get \
        --url "https://api.fabric.microsoft.com/v1/workspaces/$workspace_id")
    
    # Delete current workspace (this should be more sophisticated in production)
    az rest --method delete \
        --url "https://api.fabric.microsoft.com/v1/workspaces/$workspace_id"
    
    echo "⚠️  Workspace deleted. Manual recreation required."
    echo "   Use saved configuration for restoration."
}
```

---

## 6. Troubleshooting

### Common Issues

| Issue | Solution |
|-------|----------|
| **ARM template validation fails** | Check parameter types and allowed values |
| **Workspace creation fails** | Verify Fabric permissions and capacity availability |
| **Lakehouse creation fails** | Ensure workspace is active before creating items |
| **Deployment timeout** | Check Azure resource limits and retry |

### Diagnostic Commands

```bash
# Check deployment status
az deployment group show --resource-group <rg> --name <deployment-name> --query "{state:properties.provisioningState, error:properties.error}"

# List recent deployments
az deployment group list --resource-group <rg> --query "[].{name:name, state:properties.provisioningState, timestamp:properties.timestamp}" --output table

# Validate workspace access
# Apply environment detection (COMMON-CORE.md §2.4)
fabric_endpoint="https://api.fabric.microsoft.com"; resource_scope="https://api.fabric.microsoft.com"
[[ $(az account show --query "user.name" -o tsv) =~ @microsoft\.com$ ]] && {
    fabric_endpoint="https://api.msit.fabric.microsoft.com"; resource_scope="https://api.msit.fabric.microsoft.com"
}

az rest --method get --resource "$resource_scope" --url "$fabric_endpoint/v1/workspaces/<workspace-id>" --query "{name:displayName, state:state}"
```

---

**Focus**: Essential CLI patterns for Fabric infrastructure provisioning and management. For complex implementations, agents should generate detailed code on-demand using these foundational patterns.
