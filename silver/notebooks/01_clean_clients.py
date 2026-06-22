# Fabric Notebook — Silver Layer: Clean Clients
# Run this in Microsoft Fabric (Spark 3.x runtime)
# Input:  Bronze Lakehouse → raw/clients/
# Output: Silver Lakehouse → silver_clients (Delta table)

# ── IMPORTS ──────────────────────────────────────────────────
from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import DateType, IntegerType, StringType
from datetime import datetime

spark = SparkSession.builder.appName("silver_clean_clients").getOrCreate()

BRONZE_PATH = "abfss://bronze@onelake.dfs.fabric.microsoft.com/<workspace>/clients/"
SILVER_TABLE = "silver_clients"
LOG_TABLE    = "silver_quality_log"

run_ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# ── STEP 1: READ RAW BRONZE DATA ─────────────────────────────
print("Reading raw clients from Bronze...")
df_raw = spark.read.option("header", True).csv(BRONZE_PATH)
raw_count = df_raw.count()
print(f"  Raw rows: {raw_count:,}")


# ── STEP 2: CAST + RENAME COLUMNS ────────────────────────────
df = (df_raw
    .withColumn("client_id",          F.col("client_id").cast(StringType()))
    .withColumn("company_name",        F.trim(F.col("company_name")))
    .withColumn("industry",            F.trim(F.upper(F.col("industry"))))
    .withColumn("state",               F.trim(F.upper(F.col("state"))))
    .withColumn("is_active",           F.col("is_active").cast(IntegerType()))
    .withColumn("joined_date",         F.to_date(F.col("joined_date"), "yyyy-MM-dd"))
    .withColumn("churn_date",          F.to_date(F.col("churn_date"),  "yyyy-MM-dd"))
    .withColumn("annual_revenue_est",  F.col("annual_revenue_est").cast("double"))
)


# ── STEP 3: REMOVE DUPLICATES ────────────────────────────────
df = df.dropDuplicates(["client_id"])
dedup_count = df.count()
duplicates_removed = raw_count - dedup_count
print(f"  Duplicates removed: {duplicates_removed}")


# ── STEP 4: NULL / QUALITY CHECKS ────────────────────────────
null_client_id = df.filter(F.col("client_id").isNull()).count()
null_joined    = df.filter(F.col("joined_date").isNull()).count()
invalid_churn  = df.filter(
    F.col("churn_date").isNotNull() &
    (F.col("churn_date") < F.col("joined_date"))
).count()

print(f"\nData quality checks:")
print(f"  Null client_id:     {null_client_id}")
print(f"  Null joined_date:   {null_joined}")
print(f"  Invalid churn_date: {invalid_churn}")

# Remove records that fail critical quality rules
df_clean = df.filter(
    F.col("client_id").isNotNull() &
    F.col("joined_date").isNotNull()
)

clean_count = df_clean.count()


# ── STEP 5: ADD DERIVED COLUMNS ───────────────────────────────
df_clean = (df_clean
    .withColumn("days_as_client",
        F.when(F.col("is_active") == 0,
               F.datediff(F.col("churn_date"), F.col("joined_date")))
         .otherwise(
               F.datediff(F.current_date(), F.col("joined_date")))
    )
    .withColumn("client_tenure_band",
        F.when(F.col("days_as_client") < 90,   "0-3 months")
         .when(F.col("days_as_client") < 365,  "3-12 months")
         .when(F.col("days_as_client") < 730,  "1-2 years")
         .otherwise("2+ years")
    )
    .withColumn("silver_load_ts", F.lit(run_ts))
)


# ── STEP 6: WRITE TO SILVER DELTA TABLE ──────────────────────
print(f"\nWriting {clean_count:,} clean records to Silver...")
df_clean.write.format("delta").mode("overwrite").saveAsTable(SILVER_TABLE)
print(f"  ✅ Written to Delta table: {SILVER_TABLE}")


# ── STEP 7: LOG QUALITY METRICS ──────────────────────────────
quality_log = spark.createDataFrame([{
    "run_timestamp":       run_ts,
    "table_name":          SILVER_TABLE,
    "raw_count":           raw_count,
    "clean_count":         clean_count,
    "duplicates_removed":  duplicates_removed,
    "null_failures":       null_client_id + null_joined,
    "business_rule_fails": invalid_churn,
}])

quality_log.write.format("delta").mode("append").saveAsTable(LOG_TABLE)
print(f"  ✅ Quality log written to: {LOG_TABLE}")
