from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from heat_formulas import relative_humidity, heat_index_c

SILVER_FILE = "data/silver/era5_gcc_202407.parquet"
DANGER_C = 39.4          # NWS "Danger" starts at 103 °F
EXTREME_DANGER_C = 51.7  # NWS "Extreme danger" starts at 125 °F

spark = (
    SparkSession.builder
    .appName("gha-heat-index")
    .master("local[*]")
    .config("spark.driver.memory", "4g")
    .getOrCreate()
)
spark.sparkContext.setLogLevel("WARN")

# ---------- 1. Test on known values ----------
tests = spark.createDataFrame(
    [
        (25.0, 50.0, 24.9),    # mild: simple formula is used
        (32.22, 50.0, 34.8),   # 90 °F, 50% -> NWS table ~95 °F
        (35.0, 50.0, 40.7),    # 95 °F, 50% -> NWS table ~105 °F
    ],
    ["t2m_c", "rh_pct", "expected_hi_c"],
)
tests = tests.withColumn("hi_c", heat_index_c(F.col("t2m_c"), F.col("rh_pct")))
print("Formula check:")
tests.show()

# ---------- 2. Apply to Silver ----------
df = spark.read.parquet(SILVER_FILE)
df = (
    df.withColumn("rh_pct", relative_humidity(F.col("t2m_c"), F.col("d2m_c")))
      .withColumn("hi_c", heat_index_c(F.col("t2m_c"), F.col("rh_pct")))
)

print("July 2024 summary:")
df.agg(
    F.max("t2m_c").alias("max_temp_c"),
    F.max("hi_c").alias("max_hi_c"),
    F.sum((F.col("hi_c") >= DANGER_C).cast("int")).alias("danger_point_hours"),
    F.sum((F.col("hi_c") >= EXTREME_DANGER_C).cast("int")).alias("extreme_point_hours"),
).show()

print("Hottest 'feels like' moments:")
df.orderBy(F.col("hi_c").desc()).show(5)

spark.stop()