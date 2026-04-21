"""PySpark Job: Driver Utilization

Reads cleaned delivery logs from HDFS, computes per-driver metrics:
- Total deliveries
- Deliveries per hour (based on time range in data)
- Total delay accumulated
- Utilization % (deliveries with status != idle / total)

Output: JSON to /logistics/results/driver_utilization/
"""
from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import IntegerType

CLEANED_PATH = "hdfs://namenode:8020/logistics/cleaned/run_*/part-00000"
OUTPUT_PATH = "hdfs://namenode:8020/logistics/results/driver_utilization"

spark = SparkSession.builder.appName("DriverUtilization").getOrCreate()
spark.sparkContext.setLogLevel("WARN")

df = (
    spark.read
    .option("header", "true")
    .csv(CLEANED_PATH)
    .withColumn("DelayTime", F.col("DelayTime").cast(IntegerType()))
    .withColumn("ts", F.to_timestamp("Timestamp"))
)

# Time range in data for rate calculations
time_range = df.agg(
    F.min("ts").alias("min_ts"),
    F.max("ts").alias("max_ts"),
).collect()[0]

total_hours = max(
    (time_range["max_ts"] - time_range["min_ts"]).total_seconds() / 3600.0,
    1.0,
)

# Per-driver metrics
driver_stats = (
    df.groupBy("DriverID")
    .agg(
        F.count("*").alias("total_deliveries"),
        F.round(F.avg("DelayTime"), 2).alias("avg_delay_min"),
        F.sum("DelayTime").alias("total_delay_min"),
        F.sum(F.when(F.col("Status") == "delivered", 1).otherwise(0)).alias("delivered_count"),
        F.sum(F.when(F.col("Status") == "delayed", 1).otherwise(0)).alias("delayed_count"),
        F.first("Zone").alias("primary_zone"),
    )
    .withColumn("deliveries_per_hour", F.round(F.col("total_deliveries") / F.lit(total_hours), 2))
    .withColumn(
        "on_time_pct",
        F.round(F.col("delivered_count") / F.col("total_deliveries") * 100, 1),
    )
    .orderBy(F.desc("total_deliveries"))
)

driver_stats.coalesce(1).write.mode("overwrite").json(OUTPUT_PATH)

print("Driver Utilization complete:")
driver_stats.show(truncate=False)

spark.stop()
