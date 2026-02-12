# Testing & Quality Assurance

This document provides comprehensive testing frameworks and quality assurance patterns for Spark data engineering workflows in Microsoft Fabric.

## Unit Testing Framework

```python
# test_data_pipelines.py
import pytest
from pyspark.sql import SparkSession
from pyspark.sql.types import StructType, StructField, StringType, IntegerType, DoubleType
import sys
import os

# Add src directory to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'src'))

from pipelines.data_ingestion import DataIngestionPipeline
from pipelines.data_transformation import DataTransformationPipeline

@pytest.fixture(scope="session")
def spark():
    """Create Spark session for testing."""
    return SparkSession.builder \
        .appName("DataPipelineTests") \
        .config("spark.sql.warehouse.dir", "/tmp/spark-warehouse") \
        .getOrCreate()

@pytest.fixture
def sample_sales_data(spark):
    """Create sample sales data for testing."""
    schema = StructType([
        StructField("order_id", StringType(), False),
        StructField("customer_id", StringType(), False),
        StructField("product_id", StringType(), False),
        StructField("quantity", IntegerType(), True),
        StructField("amount", DoubleType(), True)
    ])
    
    data = [
        ("ORD001", "CUST001", "PROD001", 2, 100.0),
        ("ORD002", "CUST002", "PROD002", 1, 50.0),
        ("ORD003", "CUST001", "PROD003", 3, 150.0),
        ("ORD004", "CUST003", "PROD001", 1, 50.0),
        ("ORD005", None, "PROD002", 2, 100.0)  # Invalid record with null customer_id
    ]
    
    return spark.createDataFrame(data, schema)

class TestDataIngestionPipeline:
    
    def test_data_cleaning_removes_nulls(self, spark, sample_sales_data):
        """Test that data cleaning removes records with null required fields."""
        pipeline = DataIngestionPipeline(spark)
        
        cleaned_df = pipeline.clean_and_validate_data(
            sample_sales_data, 
            required_columns=["order_id", "customer_id"]
        )
        
        # Should remove 1 record with null customer_id
        assert cleaned_df.count() == 4
        assert cleaned_df.filter(col("customer_id").isNull()).count() == 0
    
    def test_metadata_columns_added(self, spark, sample_sales_data):
        """Test that metadata columns are added during cleaning."""
        pipeline = DataIngestionPipeline(spark)
        
        cleaned_df = pipeline.clean_and_validate_data(
            sample_sales_data, 
            required_columns=["order_id", "customer_id"]
        )
        
        # Check metadata columns exist
        assert "ingestion_timestamp" in cleaned_df.columns
        assert "data_source" in cleaned_df.columns
        
        # Check data_source value
        data_source_values = cleaned_df.select("data_source").distinct().collect()
        assert len(data_source_values) == 1
        assert data_source_values[0]["data_source"] == "external_system"

class TestDataTransformationPipeline:
    
    def test_customer_segmentation_logic(self, spark):
        """Test customer segmentation business logic."""
        # Create test customer metrics
        test_data = [
            ("CUST001", "Alice", 15000.0),
            ("CUST002", "Bob", 7500.0),
            ("CUST003", "Charlie", 3000.0),
            ("CUST004", "Diana", 500.0)
        ]
        
        schema = StructType([
            StructField("customer_id", StringType()),
            StructField("customer_name", StringType()),
            StructField("total_spent", DoubleType())
        ])
        
        df = spark.createDataFrame(test_data, schema)
        
        # Apply segmentation logic
        segmented_df = df.withColumn(
            "customer_segment",
            when(col("total_spent") > 10000, "Premium")
            .when(col("total_spent") > 5000, "Gold")
            .when(col("total_spent") > 1000, "Silver")
            .otherwise("Bronze")
        )
        
        # Verify segments
        segments = segmented_df.select("customer_id", "customer_segment").collect()
        segment_dict = {row["customer_id"]: row["customer_segment"] for row in segments}
        
        assert segment_dict["CUST001"] == "Premium"
        assert segment_dict["CUST002"] == "Gold"
        assert segment_dict["CUST003"] == "Silver"
        assert segment_dict["CUST004"] == "Bronze"

def test_data_quality_basic(spark, sample_sales_data):
    """Test basic data quality validation."""
    assert sample_sales_data.count() > 0
    assert len(sample_sales_data.columns) > 0

if __name__ == "__main__":
    pytest.main([__file__])
```

## Integration Testing

```powershell
# integration-tests.ps1
param(
    [Parameter(Mandatory=$true)]
    [string]$WorkspaceId
)

Write-Host "🧪 Running integration tests for workspace: $WorkspaceId" -ForegroundColor Cyan

# Apply environment detection (COMMON-CORE.md §2.4) to set $FabricApiUrl and $FabricResourceScope

# Test 1: Verify workspace accessibility
try {
    $workspace = az rest --resource "$FabricResourceScope" --url "$FabricApiUrl/workspaces/$WorkspaceId" --query "{name:displayName}" | ConvertFrom-Json
    Write-Host "✅ Workspace accessible: $($workspace.displayName)" -ForegroundColor Green
}
catch {
    Write-Error "❌ Cannot access workspace: $($_.Exception.Message)"
    exit 1
}

# Test 2: Verify lakehouse exists
try {
    $items = az rest --uri "https://api.fabric.microsoft.com/v1/workspaces/$WorkspaceId/items?type=Lakehouse" | ConvertFrom-Json
    if ($items.value.Count -eq 0) {
        Write-Error "❌ No lakehouses found in workspace"
        exit 1
    }
    
    $lakehouse = $items.value[0]
    Write-Host "✅ Lakehouse found: $($lakehouse.displayName)" -ForegroundColor Green
}
catch {
    Write-Error "❌ Cannot list lakehouses: $($_.Exception.Message)"
    exit 1
}

# Test 3: Verify notebooks deployed
try {
    $notebooks = az rest --uri "https://api.fabric.microsoft.com/v1/workspaces/$WorkspaceId/items?type=Notebook" | ConvertFrom-Json
    if ($notebooks.value.Count -eq 0) {
        Write-Warning "⚠️  No notebooks found in workspace"
    } else {
        Write-Host "✅ Found $($notebooks.value.Count) notebooks deployed" -ForegroundColor Green
        $notebooks.value | ForEach-Object { Write-Host "   • $($_.displayName)" -ForegroundColor Yellow }
    }
}
catch {
    Write-Error "❌ Cannot list notebooks: $($_.Exception.Message)"
    exit 1
}

# Test 4: Test Livy session creation
try {
    $sessionPayload = @{
        name = "integration-test-session"
        conf = @{}
    } | ConvertTo-Json
    
    $session = az rest --uri "$fabricEndpoint/v1/workspaces/$WorkspaceId/lakehouses/$($lakehouse.id)/livyapi/versions/2023-12-01/sessions" --resource "$resourceScope" --method POST --body "$sessionPayload" | ConvertFrom-Json
    
    Write-Host "✅ Livy session created: $($session.id)" -ForegroundColor Green
    
    # Clean up session
    Start-Sleep -Seconds 5
    az rest --uri "$fabricEndpoint/v1/workspaces/$WorkspaceId/lakehouses/$($lakehouse.id)/livyapi/versions/2023-12-01/sessions/$($session.id)" --resource "$resourceScope" --method DELETE
    Write-Host "✅ Test session cleaned up" -ForegroundColor Green
}
catch {
    Write-Warning "⚠️  Livy session test failed: $($_.Exception.Message)"
}

Write-Host "🎉 Integration tests completed!" -ForegroundColor Green
```
