from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from heat_formulas import relative_humidity, wet_bulb_c

SILVER_FILE = "data/silver/era5_gcc_202407.parquet"
TW_LAB_LIMIT_C = 31.0      # lab-measured limit for healthy young adults
TW_THEORY_LIMIT_C = 35.0   # theoretical survivability limit

spark = (
    SparkSession.builder
    .appName("gha-wet-bulb")
    .master("local[*]")
    .config("spark.driver.memory", "4g")
    .getOrCreate()
)
spark.sparkContext.setLogLevel("WARN")

# ---------- 1. Test on known values ----------
tests = spark.createDataFrame(
    [
        (20.0, 50.0, 13.7),          # worked example from Stull (2011)
        (35.733826, 84.155536, 33.3),  # hottest Heat Index row, UAE coast, 20 Jul
    ],
    ["t2m_c", "rh_pct", "expected_tw_c"],
)
tests = tests.withColumn("tw_c", wet_bulb_c(F.col("t2m_c"), F.col("rh_pct")))
print("Formula check:")
tests.show()

# ---------- 2. Apply to Silver ----------
df = spark.read.parquet(SILVER_FILE)
df = (
    df.withColumn("rh_pct", relative_humidity(F.col("t2m_c"), F.col("d2m_c")))
      .withColumn("tw_c", wet_bulb_c(F.col("t2m_c"), F.col("rh_pct")))
)

print("July 2024 summary:")
df.agg(
    F.max("tw_c").alias("max_tw_c"),
    F.sum((F.col("tw_c") >= TW_LAB_LIMIT_C).cast("int")).alias("point_hours_tw_31"),
    F.sum((F.col("tw_c") >= TW_THEORY_LIMIT_C).cast("int")).alias("point_hours_tw_35"),
).show()

print("Highest wet-bulb moments:")
df.orderBy(F.col("tw_c").desc()).show(5)

spark.stop()