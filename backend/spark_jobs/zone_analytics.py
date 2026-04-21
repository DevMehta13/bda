"""PySpark Job: Zone Analytics

Reads cleaned delivery logs from HDFS, computes per-zone metrics:
- Total deliveries
- Average delay (minutes)
- Peak hour (hour with most deliveries)
- Zone overload score (deliveries per hour exceeding threshold of 10)

Output: JSON to /logistics/results/zone_analytics/
"""
from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import IntegerType, FloatType

CLEANED_PATH = "hdfs://namenode:8020/logistics/cleaned/run_*/part-00000"
OUTPUT_PATH = "hdfs://namenode:8020/logistics/results/zone_analytics"

spark = SparkSession.builder.appName("ZoneAnalytics").getOrCreate()
spark.sparkContext.setLogLevel("WARN")

df = (
    spark.read
    .option("header", "true")
    .csv(CLEANED_PATH)
    .withColumn("DelayTime", F.col("DelayTime").cast(IntegerType()))
    .withColumn("Hour", F.hour(F.to_timestamp("Timestamp")))
)

# Per-zone aggregations
zone_stats = (
    df.groupBy("Zone")
    .agg(
        F.count("*").alias("total_deliveries"),
        F.round(F.avg("DelayTime"), 2).alias("avg_delay_min"),
        F.sum("DelayTime").alias("total_delay_min"),
        F.sum(F.when(F.col("Status") == "delayed", 1).otherwise(0)).alias("delayed_count"),
    )
)

# Peak hour per zone
hourly = (
    df.groupBy("Zone", "Hour")
    .agg(F.count("*").alias("hourly_count"))
)
from pyspark.sql.window import Window
w = Window.partitionBy("Zone").orderBy(F.desc("hourly_count"))
peak_hours = (
    hourly
    .withColumn("rank", F.row_number().over(w))
    .filter(F.col("rank") == 1)
    .select("Zone", F.col("Hour").alias("peak_hour"), F.col("hourly_count").alias("peak_hour_deliveries"))
)

# Zone overload: count of hours where deliveries > 10
overload = (
    hourly
    .filter(F.col("hourly_count") > 10)
    .groupBy("Zone")
    .agg(F.count("*").alias("overloaded_hours"))
)

# Join all metrics
result = (
    zone_stats
    .join(peak_hours, "Zone", "left")
    .join(overload, "Zone", "left")
    .fillna(0, subset=["overloaded_hours"])
)

# Write JSON output
result.coalesce(1).write.mode("overwrite").json(OUTPUT_PATH)

print("Zone Analytics complete:")
result.show(truncate=False)

spark.stop()
