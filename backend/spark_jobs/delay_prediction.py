"""PySpark Job: Delay Prediction (Heuristic)

Reads cleaned delivery logs from HDFS, computes delay risk scores:
- Per zone-hour combination
- HIGH risk if: zone overload (>10 deliveries/hour) AND avg delay > 15 min
- MEDIUM risk if: avg delay > 10 min OR deliveries > 8/hour
- LOW risk otherwise

Output: JSON to /logistics/results/delay_prediction/
"""
from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import IntegerType

CLEANED_PATH = "hdfs://namenode:8020/logistics/cleaned/run_*/part-00000"
OUTPUT_PATH = "hdfs://namenode:8020/logistics/results/delay_prediction"

spark = SparkSession.builder.appName("DelayPrediction").getOrCreate()
spark.sparkContext.setLogLevel("WARN")

df = (
    spark.read
    .option("header", "true")
    .csv(CLEANED_PATH)
    .withColumn("DelayTime", F.col("DelayTime").cast(IntegerType()))
    .withColumn("Hour", F.hour(F.to_timestamp("Timestamp")))
)

# Aggregate per zone-hour
zone_hour = (
    df.groupBy("Zone", "Hour")
    .agg(
        F.count("*").alias("delivery_count"),
        F.round(F.avg("DelayTime"), 2).alias("avg_delay_min"),
        F.max("DelayTime").alias("max_delay_min"),
        F.sum(F.when(F.col("Status") == "delayed", 1).otherwise(0)).alias("delayed_count"),
    )
)

# Apply heuristic risk scoring
risk_scored = zone_hour.withColumn(
    "risk_level",
    F.when(
        (F.col("delivery_count") > 10) & (F.col("avg_delay_min") > 15), "HIGH"
    ).when(
        (F.col("avg_delay_min") > 10) | (F.col("delivery_count") > 8), "MEDIUM"
    ).otherwise("LOW"),
).withColumn(
    "risk_score",
    F.when(F.col("risk_level") == "HIGH", 3)
    .when(F.col("risk_level") == "MEDIUM", 2)
    .otherwise(1),
).orderBy("Zone", "Hour")

risk_scored.coalesce(1).write.mode("overwrite").json(OUTPUT_PATH)

print("Delay Prediction complete:")
risk_scored.show(50, truncate=False)

spark.stop()
