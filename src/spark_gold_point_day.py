"""
Gold job: one row per land point per day (July 2024).
Silver (point x hour) -> add RH / Heat Index / wet-bulb -> aggregate -> Parquet.
Run from the repo root:  python src/spark_gold_point_day.py
"""
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

from heat_formulas import relative_humidity, heat_index_c, wet_bulb_c

SILVER_PATH = "data/silver/era5_gcc_2024_07.parquet"  # <- use the same path as in spark_read_silver.py
GOLD_PATH = "data/gold/point_day/2024_07"

HI_DANGER_C = 39.4   # NWS "Danger" (103 F)
WB_LIMIT_C = 31.0    # wet-bulb lab limit

spark = (
    SparkSession.builder
    .appName("gold_point_day")
    .master("local[*]")
    .config("spark.driver.memory", "4g")
    .config("spark.sql.session.timeZone", "UTC")
    .getOrCreate()
)
spark.sparkContext.setLogLevel("WARN")

# 1. Read Silver: one row per land point per hour
silver = spark.read.parquet(SILVER_PATH)

# 2. Add heat metrics + the day column
hourly = (
    silver
    .withColumn("rh", relative_humidity(F.col("t2m_c"), F.col("d2m_c")))
    .withColumn("hi_c", heat_index_c(F.col("t2m_c"), F.col("rh")))
    .withColumn("wb_c", wet_bulb_c(F.col("t2m_c"), F.col("rh")))
    .withColumn("day", F.to_date("time"))
)

# 3. Aggregate: one row per point per day
gold = (
    hourly
    .groupBy("latitude", "longitude", "day")
    .agg(
        F.count("*").alias("n_hours"),
        F.max("t2m_c").alias("max_temp_c"),
        F.max("hi_c").alias("max_hi_c"),
        F.max("wb_c").alias("max_wb_c"),
        F.sum(F.when(F.col("hi_c") >= HI_DANGER_C, 1).otherwise(0)).alias("hours_hi_danger"),
        F.sum(F.when(F.col("wb_c") >= WB_LIMIT_C, 1).otherwise(0)).alias("hours_wb_31"),
    )
)

# 4. Shrink doubles to float32, counts to int
gold = gold.select(
    F.col("latitude").cast("float"),
    F.col("longitude").cast("float"),
    "day",
    F.col("n_hours").cast("int"),
    F.col("max_temp_c").cast("float"),
    F.col("max_hi_c").cast("float"),
    F.col("max_wb_c").cast("float"),
    F.col("hours_hi_danger").cast("int"),
    F.col("hours_wb_31").cast("int"),
)

gold.cache()  # keep it in memory: we use it several times below

# 5. Checks
print("rows:", gold.count(), "(expected 31 x 5,854 = 181,474)")
print("hours per point-day (should all be 24):")
gold.groupBy("n_hours").count().show()
print("totals (should match the hourly counts: 852,883 and 1,256):")
gold.agg(F.sum("hours_hi_danger"), F.sum("hours_wb_31")).show()
print("top 5 point-days by max wet-bulb:")
gold.orderBy(F.desc("max_wb_c")).show(5)
gold.printSchema()

# 6. Write
gold.write.mode("overwrite").parquet(GOLD_PATH)
print("written to", GOLD_PATH)

spark.stop()