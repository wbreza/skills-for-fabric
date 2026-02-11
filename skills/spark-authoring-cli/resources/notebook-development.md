# Notebook Development — CLI Resource

Essential CLI patterns for Spark notebook development and testing in Microsoft Fabric.

## Tool Stack

| Tool | Role | Install |
|---|---|---|
| `az` CLI | **Primary**: All Fabric REST API operations via `az rest` | Pre-installed in most dev environments |
| `Python` | PySpark development, notebook validation, testing | `python --version` or install from python.org |
| `jupyter` | Local notebook development and testing | `pip install jupyter pyspark` |

## Must

1. **Always validate notebook structure** - check JSON format before deployment
2. **Use base64 encoding** for notebook content in Fabric API calls
3. **Test locally first** with sample data before deploying to Fabric
4. **Use parameterized notebooks** for reusability across environments
5. **Follow PySpark best practices** - proper DataFrame operations, optimized joins

## Prefer

1. **Local development workflow** - develop in Jupyter, then deploy to Fabric
2. **Session reuse** over creating new sessions for development iterations
3. **Incremental development** - test small changes before full deployments

## Avoid

1. **Don't hardcode connection strings** - use parameters and configuration
2. **Don't skip local testing** - always validate logic before deploying
3. **Don't commit secrets** - use secure parameter passing patterns

---

## 1. Notebook Deployment

### Deploy Notebook to Fabric
```bash
mkdir -p fabric-notebooks/{src,tests,config}
cd fabric-notebooks

# Initialize notebook template
cat > src/data_processing_template.ipynb << 'EOF'
{
  "cells": [
    {
      "cell_type": "markdown",
      "metadata": {},
      "source": ["# Data Processing Notebook\n", "\n", "## Parameters"]
    },
    {
      "cell_type": "code",
      "execution_count": null,
      "metadata": {},
      "source": [
        "# Notebook parameters (will be injected by Fabric)\n",
        "source_path = \"/lakehouse/default/Files/raw/\"\n",
        "target_table = \"processed_data\"\n",
        "processing_date = \"2024-01-01\""
      ],
      "outputs": []
    },
    {
      "cell_type": "markdown",
      "metadata": {},
      "source": ["## Setup and Configuration"]
    },
    {
      "cell_type": "code",
      "execution_count": null,
      "metadata": {},
      "source": [
        "from pyspark.sql import SparkSession\n",
        "from pyspark.sql.functions import *\n",
        "from pyspark.sql.types import *\n",
        "from delta.tables import DeltaTable\n",
        "import logging\n",
        "\n",
        "# Configure logging\n",
        "logging.basicConfig(level=logging.INFO)\n",
        "logger = logging.getLogger(__name__)\n",
        "\n",
        "# Spark session (automatically available in Fabric)\n",
        "# spark = SparkSession.builder.appName(\"DataProcessing\").getOrCreate()"
      ],
      "outputs": []
    }
  ],
  "metadata": {
    "kernelspec": {
      "display_name": "Python 3",
      "language": "python",
      "name": "python3"
    }
  },
  "nbformat": 4,
  "nbformat_minor": 4
}
EOF
```

### Notebook Validation and Testing

```python
# tests/test_notebook_logic.py
import pytest
from pyspark.sql import SparkSession
from pyspark.sql.functions import *
from pyspark.sql.types import *

@pytest.fixture(scope="session")
def spark():
    """Create Spark session for testing."""
    return SparkSession.builder \
        .appName("NotebookTesting") \
        .master("local[2]") \
        .config("spark.sql.adaptive.enabled", "true") \
        .getOrCreate()

@pytest.fixture
def sample_data(spark):
    """Create sample data for testing."""
    schema = StructType([
        StructField("id", IntegerType(), True),
        StructField("name", StringType(), True),
        StructField("amount", DoubleType(), True),
        StructField("date", DateType(), True)
    ])
    
    data = [
        (1, "Product A", 100.0, "2024-01-01"),
        (2, "Product B", 200.0, "2024-01-02"),
        (3, "Product C", 150.0, "2024-01-03")
    ]
    
    return spark.createDataFrame(data, schema)

def test_data_transformation(spark, sample_data):
    """Test data transformation logic."""
    # This would contain the core logic from your notebook
    result_df = sample_data.withColumn("amount_doubled", col("amount") * 2) \
                          .filter(col("amount") > 50)
    
    assert result_df.count() == 3
    assert "amount_doubled" in result_df.columns
    
    # Test specific transformation
    doubled_amounts = result_df.select("amount_doubled").collect()
    expected_amounts = [200.0, 400.0, 300.0]
    actual_amounts = [row.amount_doubled for row in doubled_amounts]
    
    assert actual_amounts == expected_amounts

def test_data_validation(spark, sample_data):
    """Test data quality validation logic."""
    # Test for null values
    null_count = sample_data.filter(col("name").isNull()).count()
    assert null_count == 0
    
    # Test for valid amounts
    invalid_amounts = sample_data.filter(col("amount") <= 0).count()
    assert invalid_amounts == 0
```

### Run Local Tests

```bash
# Run notebook tests locally
cd fabric-notebooks
python -m pytest tests/ -v

# Expected output:
# tests/test_notebook_logic.py::test_data_transformation PASSED
# tests/test_notebook_logic.py::test_data_validation PASSED
```

---

## 2. Notebook Deployment

### Deploy Notebook to Fabric Workspace

```bash
# Deploy notebook with proper encoding and error handling
deploy_notebook() {
    local workspace_id="$1"
    local notebook_path="$2"
    local notebook_name="$3"
    
    # Validate inputs and notebook JSON format
    if [[ ! -f "$notebook_path" ]] || ! jq empty "$notebook_path" 2>/dev/null; then
        echo "❌ Invalid notebook file: $notebook_path"
        return 1
    fi
    
    # Apply environment detection (COMMON-CORE.md §2.4)
    fabric_endpoint="https://api.fabric.microsoft.com"; resource_scope="https://api.fabric.microsoft.com"
    [[ $(az account show --query "user.name" -o tsv) =~ @microsoft\.com$ ]] && {
        fabric_endpoint="https://api.msit.fabric.microsoft.com"; resource_scope="https://api.msit.fabric.microsoft.com"
    }
    
    # Livy-specific endpoint handling for MSIT (uses msitapi instead of api.msit)
    livy_endpoint="$fabric_endpoint"
    [[ "$fabric_endpoint" == "https://api.msit.fabric.microsoft.com" ]] && {
        livy_endpoint="https://msitapi.fabric.microsoft.com"
    }
    
    # Base64 encode and deploy
    encoded_content=$(base64 -w 0 < "$notebook_path")
    
    az rest --method post \
        --resource "$resource_scope" \
        --url "$fabric_endpoint/v1/workspaces/$workspace_id/items" \
        --body "{
            \"displayName\": \"$notebook_name\",
            \"type\": \"Notebook\",
            \"definition\": {
                \"format\": \"ipynb\",
                \"parts\": [{
                    \"path\": \"notebook-content.ipynb\",
                    \"payload\": \"$encoded_content\",
                    \"payloadType\": \"InlineBase64\"
                }]
            }
        }" --query "id" -o tsv && echo "✅ Deployed: $notebook_name"
}
```

## 2. Livy Session Management

### Create Development Session

```bash
# Create Livy session for interactive development
create_dev_session() {
    local workspace_id="$1"
    local lakehouse_id="$2"
    local session_name="${3:-dev-session-$(date +%s)}"
    
    # Apply environment detection (COMMON-CORE.md §2.4)
    fabric_endpoint="https://api.fabric.microsoft.com"; resource_scope="https://api.fabric.microsoft.com"
    [[ $(az account show --query "user.name" -o tsv) =~ @microsoft\.com$ ]] && {
        fabric_endpoint="https://api.msit.fabric.microsoft.com"; resource_scope="https://api.msit.fabric.microsoft.com"
    }
    
    # Livy-specific endpoint handling for MSIT (uses msitapi instead of api.msit)
    livy_endpoint="$fabric_endpoint"
    [[ "$fabric_endpoint" == "https://api.msit.fabric.microsoft.com" ]] && {
        livy_endpoint="https://msitapi.fabric.microsoft.com"
    }
    
    # Create session with development configuration + STARTER POOL
    session_id=$(az rest --method post \
        --resource "$resource_scope" \
        --url "$livy_endpoint/v1/workspaces/$workspace_id/lakehouses/$lakehouse_id/livyapi/versions/2023-12-01/sessions" \
        --body "{
            \"name\": \"$session_name\",
            \"driverMemory\": \"4g\",
            \"executorMemory\": \"4g\",
            \"numExecutors\": 2,
            \"conf\": {
                \"spark.rpc.askTimeout\": \"300s\",
                \"spark.network.timeout\": \"300s\", 
                \"spark.sql.adaptive.enabled\": \"true\",
                \"spark.sql.adaptive.coalescePartitions.enabled\": \"true\", 
                \"spark.fabric.pool.enabled\": \"true\",
                \"spark.fabric.pool.priority\": \"high\"
            }
        }" --query "id" -o tsv)
    
    echo "⏳ Waiting for starter pool session..."
    timeout=30
    while [ $timeout -gt 0 ]; do
        state=$(az rest --resource "$resource_scope" --url "$livy_endpoint/v1/workspaces/$workspace_id/lakehouses/$lakehouse_id/livyapi/versions/2023-12-01/sessions/$session_id" --query "state" -o tsv)
        if [[ "$state" == "idle" ]]; then
            echo "✅ Session ready: $session_name ($session_id)"
            break
        fi
        echo "   Session state: $state (${timeout}s remaining)"
        sleep 3
        timeout=$((timeout - 3))
    done
}
```

### Execute Code in Session

```bash
# Execute PySpark code in active session
execute_in_session() {
    local workspace_id="$1"
    local lakehouse_id="$2"
    local session_id="$3"
    local code="$4"
    
    # Submit statement
    statement_id=$(az rest --method post \
        --resource "$resource_scope" \
        --url "$livy_endpoint/v1/workspaces/$workspace_id/lakehouses/$lakehouse_id/livyapi/versions/2023-12-01/sessions/$session_id/statements" \
        --body "{\"code\": \"$code\", \"kind\": \"pyspark\"}" \
        --query "id" -o tsv)
    
    # Poll for results
    while true; do
        result=$(az rest --method get \
            --resource "$resource_scope" \
            --url "$livy_endpoint/v1/workspaces/$workspace_id/lakehouses/$lakehouse_id/livyapi/versions/2023-12-01/sessions/$session_id/statements/$statement_id")
        
        state=$(echo "$result" | jq -r '.state')
        case "$state" in
            "available")
                echo "$result" | jq -r '.output.data."text/plain" // "No output"'
                return 0;;
            "error")
                echo "❌ Error: $(echo "$result" | jq -r '.output.traceback // "Unknown error"')"
                return 1;;
            *) sleep 2;;
        esac
    done
}
```

---

## 3. Validation and Testing

### Notebook Structure Validation

```bash
# Validate notebook JSON structure
validate_notebook() {
    local notebook_path="$1"
    
    if [[ ! -f "$notebook_path" ]]; then
        echo "❌ File not found: $notebook_path"
        return 1
    fi
    
    # Check JSON format
    if ! jq empty "$notebook_path" 2>/dev/null; then
        echo "❌ Invalid JSON format"
        return 1
    fi
    
    # Check required notebook structure
    local cell_count=$(jq '.cells | length' "$notebook_path")
    local code_cells=$(jq '[.cells[] | select(.cell_type == "code")] | length' "$notebook_path")
    
    echo "✅ Notebook validation passed"
    echo "   Cells: $cell_count total ($code_cells code)"
    
    # Check for potential issues
    if jq -r '.cells[].source[]?' "$notebook_path" | grep -q "\.collect()"; then
        echo "⚠️  Warning: Found .collect() calls - may cause memory issues"
    fi
    
    if jq -r '.cells[].source[]?' "$notebook_path" | grep -qi "password\|secret\|key="; then
        echo "⚠️  Warning: Potential hardcoded secrets detected"
    fi
}
```

### Batch Operations

```bash
# Deploy multiple notebooks with validation
batch_deploy_notebooks() {
    local workspace_id="$1"
    local notebooks_dir="$2"
    
    local success_count=0
    local total_count=0
    
    for notebook_file in "$notebooks_dir"/*.ipynb; do
        if [[ -f "$notebook_file" ]]; then
            total_count=$((total_count + 1))
            notebook_name=$(basename "$notebook_file" .ipynb)
            
            echo "[$total_count] Processing: $notebook_name"
            
            if validate_notebook "$notebook_file"; then
                if deploy_notebook "$workspace_id" "$notebook_file" "$notebook_name"; then
                    success_count=$((success_count + 1))
                fi
            fi
        fi
    done
    
    echo "Batch complete: $success_count/$total_count successful"
}
```

---

## 4. Essential Patterns

### Local Testing Setup

```bash
# Set up local PySpark environment for testing
pip install pyspark[sql] delta-spark pytest jupyter

# Create test directory structure
mkdir -p fabric-notebooks/{notebooks,tests,data}
```

### Parameterized Notebook Template

```bash
# Create parameterized notebook structure
cat > notebook_template.ipynb << 'EOF'
{
  "cells": [
    {
      "cell_type": "code",
      "metadata": {"tags": ["parameters"]},
      "source": [
        "# Parameters (will be injected by Fabric)\n",
        "source_path = \"/lakehouse/default/Files/input/\"\n",
        "target_table = \"processed_data\"\n",
        "processing_date = \"2024-01-01\""
      ]
    },
    {
      "cell_type": "code",
      "source": [
        "from pyspark.sql import SparkSession\n",
        "from pyspark.sql.functions import *\n",
        "from delta.tables import DeltaTable\n",
        "\n",
        "# Your processing logic here\n",
        "df = spark.read.csv(source_path, header=True)\n",
        "df.write.format('delta').mode('overwrite').saveAsTable(target_table)"
      ]
    }
  ],
  "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"}},
  "nbformat": 4,
  "nbformat_minor": 4
}
EOF
```

### Data Quality Patterns

```bash
# Essential CLI patterns for data quality validation
# Use Livy session for quality checks
execute_in_session "$workspace_id" "$lakehouse_id" "$session_id" "
df = spark.table('your_table')
print(f'Records: {df.count()}')
print(f'Columns: {len(df.columns)}')
df.summary().show()  # Basic quality metrics
"

# Quality check with SQL
execute_in_session "$workspace_id" "$lakehouse_id" "$session_id" "
spark.sql('SELECT COUNT(*) as total, COUNT(DISTINCT id) as unique FROM table').show()
"
```

---

## 5. Troubleshooting

### Common Issues

| Issue | Solution |
|-------|----------|
| **JSON validation fails** | Check notebook file format with `jq empty notebook.ipynb` |
| **Base64 encoding errors** | Ensure no line breaks: `base64 -w 0 < file.ipynb` |
| **Session creation fails** | Verify workspace/lakehouse IDs and permissions |
| **Statement execution timeout** | Check Spark session state and resource allocation |
| **Memory errors with .collect()** | Use .show() or .limit() for large datasets |

### Diagnostic Commands

```bash
# Check notebook structure
jq '.cells | length' notebook.ipynb
jq '[.cells[] | .cell_type] | group_by(.) | map({type: .[0], count: length})' notebook.ipynb

# List active sessions
az rest --method get \
    --resource "$resource_scope" \
    --url "$livy_endpoint/v1/workspaces/$workspace_id/lakehouses/$lakehouse_id/livyapi/versions/2023-12-01/sessions" \
    --query "items[].{id:id, name:name, state:state}" --output table

# Check session details
az rest --method get \
    --resource "$resource_scope" \
    --url "$livy_endpoint/v1/workspaces/$workspace_id/lakehouses/$lakehouse_id/livyapi/versions/2023-12-01/sessions/$session_id" \
    --query "{state:state, startTime:startTime}" --output json
```

---

**Focus**: Essential CLI patterns for Spark notebook development, deployment, and testing. For complex implementations, agents should generate detailed code on-demand using these foundational patterns.