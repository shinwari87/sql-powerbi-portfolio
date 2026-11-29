# Fabric notebook source
# Notebook: 01_bronze_ingest
# Default lakehouse: ROW_Lakehouse
#
# Loads the five raw CSV extracts from Files/raw/ into bronze Delta tables exactly as received.
# Every column stays a string so nothing is lost before the silver layer decides how to clean it.

# CELL ********************

from pyspark.sql import functions as F

RAW_PATH = "Files/raw"
SOURCES = {
    "bronze_projects": "projects.csv",
    "bronze_parcels": "parcels.csv",
    "bronze_parcel_budgets": "parcel_budgets.csv",
    "bronze_milestone_events": "milestone_events.csv",
    "bronze_payments": "payments.csv",
}

# CELL ********************

for table, filename in SOURCES.items():
    df = (
        spark.read.option("header", True)
        .option("inferSchema", False)   # keep raw text; typing happens in silver
        .option("ignoreLeadingWhiteSpace", False)
        .option("ignoreTrailingWhiteSpace", False)
        .csv(f"{RAW_PATH}/{filename}")
        .withColumn("_source_file", F.lit(filename))
        .withColumn("_ingested_at", F.current_timestamp())
    )
    df.write.mode("overwrite").format("delta").option("overwriteSchema", True).saveAsTable(table)
    print(f"{table}: {df.count()} rows")
