"""PySpark Job: Route Efficiency

Reads cleaned delivery logs from HDFS, computes:
- Average delay by zone (proxy for route efficiency)
- Identifies slowest zone-driver combinations
- Efficiency score: lower delay = higher score (100 - normalized delay)

Output: JSON to /logistics/results/route_efficiency/
"""
from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import IntegerType, FloatType

CLEANED_PATH = "hdfs://namenode:8020/logistics/cleaned/run_*/part-00000"
OUTPUT_PATH = "hdfs://namenode:8020/logistics/results/route_efficiency"

spark = SparkSession.builder.appName("RouteEfficiency").getOrCreate()
spark.sparkContext.setLogLevel("WARN")

df = (
    spark.read
    .option("header", "true")
    .csv(CLEANED_PATH)
    .withColumn("DelayTime", F.col("DelayTime").cast(IntegerType()))
    .withColumn("Lat", F.col("Lat").cast(FloatType()))
    .withColumn("Lng", F.col("Lng").cast(FloatType()))
)

# Global max delay for normalization
max_delay = df.agg(F.max("DelayTime")).collect()[0][0] or 1

# Per zone-driver route efficiency
route_stats = (
    df.groupBy("Zone", "DriverID")
    .agg(
        F.count("*").alias("deliveries"),
        F.round(F.avg("DelayTime"), 2).alias("avg_delay_min"),
        F.max("DelayTime").alias("max_delay_min"),
        F.round(F.avg("Lat"), 6).alias("avg_lat"),
        F.round(F.avg("Lng"), 6).alias("avg_lng"),
    )
    .withColumn(
        "efficiency_score",
        F.round((1 - F.col("avg_delay_min") / F.lit(float(max_delay))) * 100, 1),
    )
    .orderBy("Zone", F.asc("efficiency_score"))
)

route_stats.coalesce(1).write.mode("overwrite").json(OUTPUT_PATH)

print("Route Efficiency complete:")
route_stats.show(truncate=False)

spark.stop()
