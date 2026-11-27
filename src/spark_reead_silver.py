from pyspark.sql import SparkSession

SILVER_FILE = "data/silver/era5_gcc_202407.parquet"

spark = (
    SparkSession.builder
    .appName("gha-read-silver")
    .master("local[*]")
    .config("spark.driver.memory", "4g")
    .getOrCreate()
)
spark.sparkContext.setLogLevel("WARN")

df = spark.read.parquet(SILVER_FILE)

df.printSchema()
print("Rows:", df.count())
df.show(5)

spark.stop()