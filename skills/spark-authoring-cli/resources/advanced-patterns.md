# Advanced PySpark Development Patterns

This document provides advanced PySpark development patterns for data ingestion, transformation, and analytics in Microsoft Fabric.

## Data Ingestion Pattern

```python
# Data Ingestion Template
from pyspark.sql import SparkSession
from pyspark.sql.functions import *
from pyspark.sql.types import *
from delta.tables import DeltaTable
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DataIngestionPipeline:
    def __init__(self, spark_session):
        self.spark = spark_session
        self.source_path = "abfss://container@storage.dfs.core.windows.net/raw/"
        self.target_path = "abfss://lakehouse@onelake.dfs.fabric.microsoft.com/Tables/"
        
    def read_source_data(self, file_pattern, schema=None):
        """Read data from source with error handling."""
        try:
            if schema:
                df = self.spark.read.schema(schema).option("header", "true").csv(f"{self.source_path}{file_pattern}")
            else:
                df = self.spark.read.option("header", "true").option("inferSchema", "true").csv(f"{self.source_path}{file_pattern}")
            
            logger.info(f"Successfully read {df.count()} records from {file_pattern}")
            return df
        except Exception as e:
            logger.error(f"Failed to read data from {file_pattern}: {str(e)}")
            raise
    
    def clean_and_validate_data(self, df, required_columns):
        """Apply data quality checks and cleaning."""
        # Basic validation and cleaning
        df_cleaned = df.filter(col(required_columns[0]).isNotNull()) \
                      .withColumn("ingestion_timestamp", current_timestamp())
        
        logger.info(f"Data cleaning completed: {df_cleaned.count()} records")
        return df_cleaned
    
    def write_to_delta(self, df, table_name, mode="merge", merge_key=None):
        """Write data to Delta table with ACID guarantees."""
        target_table_path = f"{self.target_path}{table_name}"
        
        try:
            if mode == "merge" and merge_key:
                # Perform merge operation
                if DeltaTable.isDeltaTable(self.spark, target_table_path):
                    delta_table = DeltaTable.forPath(self.spark, target_table_path)
                    
                    delta_table.alias("target").merge(
                        df.alias("source"),
                        f"target.{merge_key} = source.{merge_key}"
                    ).whenMatchedUpdateAll() \
                     .whenNotMatchedInsertAll() \
                     .execute()
                    
                    logger.info(f"Merged data into {table_name}")
                else:
                    # First time write
                    df.write.format("delta").mode("overwrite").save(target_table_path)
                    logger.info(f"Created new Delta table {table_name}")
            else:
                # Simple write
                df.write.format("delta").mode(mode).save(target_table_path)
                logger.info(f"Written data to {table_name} in {mode} mode")
                
        except Exception as e:
            logger.error(f"Failed to write data to {table_name}: {str(e)}")
            raise

# Usage example
pipeline = DataIngestionPipeline(spark)

# Define schema for better performance
sales_schema = StructType([
    StructField("order_id", StringType(), False),
    StructField("customer_id", StringType(), False),
    StructField("product_id", StringType(), False),
    StructField("quantity", IntegerType(), True),
    StructField("amount", DoubleType(), True),
    StructField("order_date", DateType(), True)
])

# Process sales data
sales_df = pipeline.read_source_data("sales_*.csv", sales_schema)
cleaned_sales = pipeline.clean_and_validate_data(sales_df, ["order_id", "customer_id"])
pipeline.write_to_delta(cleaned_sales, "sales", mode="merge", merge_key="order_id")
```

## Data Transformation Pattern

```python
# Data Transformation Pipeline
from pyspark.sql import Window
from pyspark.sql.functions import *

class DataTransformationPipeline:
    def __init__(self, spark_session):
        self.spark = spark_session
        
    def create_customer_analytics(self):
        """Create customer analytics from raw transaction data."""
        
        # Read transaction data
        transactions = self.spark.table("sales")
        customers = self.spark.table("customers")
        products = self.spark.table("products")
        
        # Customer segmentation logic
        customer_window = Window.partitionBy("customer_id")
        
        customer_metrics = transactions.join(customers, "customer_id") \
            .join(products, "product_id") \
            .withColumn("total_spent", sum("amount").over(customer_window)) \
            .withColumn("transaction_count", count("*").over(customer_window)) \
            .withColumn("avg_order_value", avg("amount").over(customer_window)) \
            .withColumn("first_purchase_date", min("order_date").over(customer_window)) \
            .withColumn("last_purchase_date", max("order_date").over(customer_window)) \
            .withColumn("days_since_last_purchase", 
                       datediff(current_date(), col("last_purchase_date"))) \
            .select(
                "customer_id", "customer_name", "total_spent", 
                "transaction_count", "avg_order_value", 
                "first_purchase_date", "last_purchase_date", "days_since_last_purchase"
            ).distinct()
        
        # Customer segmentation
        customer_segments = customer_metrics.withColumn(
            "customer_segment",
            when(col("total_spent") > 10000, "Premium")
            .when(col("total_spent") > 5000, "Gold")
            .when(col("total_spent") > 1000, "Silver")
            .otherwise("Bronze")
        ).withColumn(
            "customer_status",
            when(col("days_since_last_purchase") <= 30, "Active")
            .when(col("days_since_last_purchase") <= 90, "At Risk")
            .otherwise("Inactive")
        )
        
        return customer_segments
    
    def create_product_analytics(self):
        """Create product performance analytics."""
        
        transactions = self.spark.table("sales")
        products = self.spark.table("products")
        
        product_metrics = transactions.join(products, "product_id") \
            .groupBy("product_id", "product_name", "category") \
            .agg(
                sum("quantity").alias("total_quantity_sold"),
                sum("amount").alias("total_revenue"),
                count("*").alias("total_orders"),
                avg("amount").alias("avg_order_value"),
                countDistinct("customer_id").alias("unique_customers")
            ) \
            .withColumn("revenue_per_customer", col("total_revenue") / col("unique_customers"))
        
        # Product ranking within category
        category_window = Window.partitionBy("category").orderBy(desc("total_revenue"))
        
        product_ranking = product_metrics.withColumn(
            "category_rank", 
            row_number().over(category_window)
        ).withColumn(
            "category_revenue_percentile",
            percent_rank().over(category_window)
        )
        
        return product_ranking

# Execute transformations
transformer = DataTransformationPipeline(spark)

# Create analytics tables
customer_analytics = transformer.create_customer_analytics()
customer_analytics.write.format("delta").mode("overwrite").saveAsTable("customer_analytics")

product_analytics = transformer.create_product_analytics()
product_analytics.write.format("delta").mode("overwrite").saveAsTable("product_analytics")

# Data quality validation
print("Customer Analytics Summary:")
customer_analytics.groupBy("customer_segment", "customer_status").count().show()

print("Product Analytics Summary:")
product_analytics.groupBy("category").agg(
    sum("total_revenue").alias("category_revenue"),
    avg("avg_order_value").alias("avg_aov")
).show()
```
