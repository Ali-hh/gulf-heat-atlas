from pyspark.sql import SparkSession
from pyspark.sql import functions as F

SILVER_FILE = "data/silver/era5_gcc_202407.parquet"

# Magnus formula coefficients
MAGNUS_A = 17.62
MAGNUS_B = 243.12   # °C
E0 = 6.112          # hPa


def saturation_vp(temp_col):
    """Saturation vapour pressure (hPa) for a temperature column in °C."""
    return E0 * F.exp(MAGNUS_A * temp_col / (MAGNUS_B + temp_col))


spark = (
    SparkSession.builder
    .appName("gha-humidity")
    .master("local[*]")
    .config("spark.driver.memory", "4g")
    .getOrCreate()
)
spark.sparkContext.setLogLevel("WARN")

df = spark.read.parquet(SILVER_FILE)

df = df.withColumn(
    "rh_pct",
    100 * saturation_vp(F.col("d2m_c")) / saturation_vp(F.col("t2m_c")),
)

df.show(5)

df.agg(
    F.min("rh_pct").alias("rh_min"),
    F.mean("rh_pct").alias("rh_mean"),
    F.max("rh_pct").alias("rh_max"),
    F.sum((F.col("rh_pct") > 100).cast("int")).alias("rows_above_100"),
).show()

spark.stop()