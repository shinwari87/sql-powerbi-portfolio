# Fabric notebook source
# Notebook: 02_silver_clean
# Default lakehouse: ROW_Lakehouse
#
# Standardises parcel numbers, removes duplicate parcel exports, maps the many spellings of each
# milestone stage to one name, drops events with no date, and logs how many rows each rule touched.
# The same rules are reproduced in local/pipeline.sql so the results can be checked without Fabric.

# CELL ********************

from pyspark.sql import Window
from pyspark.sql import functions as F

def normalize_parcel(col):
    """'148001760', ' 148-001-760 ' and '148-001-760' all become '148-001-760'."""
    digits = F.regexp_replace(F.upper(F.trim(col)), r"[^0-9]", "")
    return F.concat_ws("-", digits.substr(1, 3), digits.substr(4, 3), digits.substr(7, 3))

STAGE_MAP = {
    "owner contact": ("Owner contact", 1), "initial contact": ("Owner contact", 1),
    "offer delivered": ("Offer delivered", 2), "offer sent": ("Offer delivered", 2),
    "agreement signed": ("Agreement signed", 3), "signed agreement": ("Agreement signed", 3),
    "payment issued": ("Payment issued", 4), "paid": ("Payment issued", 4),
    "recorded": ("Recorded", 5), "recorded with county": ("Recorded", 5),
}
stage_map = spark.createDataFrame(
    [(k, v[0], v[1]) for k, v in STAGE_MAP.items()], "raw_stage string, stage string, stage_order int"
)

# CELL ********************  Parcels: one row per parcel, ROW tracker wins over the GIS export

bronze_parcels = spark.table("bronze_parcels")
budgets = spark.table("bronze_parcel_budgets").select(
    "project_id", "parcel_number", F.col("approved_budget").cast("decimal(12,2)").alias("approved_budget")
)
w = Window.partitionBy("project_id", "parcel_number").orderBy(
    F.when(F.col("source_system") == "ROW tracker", 0).otherwise(1)
)
silver_parcels = (
    bronze_parcels
    .withColumn("parcel_number", normalize_parcel(F.col("parcel_number")))
    .withColumn("rn", F.row_number().over(w))
    .filter("rn = 1")
    .select(
        "project_id", "parcel_number", "owner_name", "interest_type",
        F.col("acres").cast("decimal(8,2)").alias("acres"),
        F.to_date("possession_needed_by").alias("possession_needed_by"),
    )
    .join(budgets, ["project_id", "parcel_number"], "left")
)
silver_parcels.write.mode("overwrite").format("delta").option("overwriteSchema", True).saveAsTable("silver_parcels")

# CELL ********************  Milestones: canonical stage names, earliest dated event per stage

events = (
    spark.table("bronze_milestone_events")
    .withColumn("parcel_number", normalize_parcel(F.col("parcel_number")))
    .withColumn("raw_stage", F.lower(F.trim("stage")))
    .withColumn("event_date", F.to_date(F.nullif(F.trim("event_date"), F.lit(""))))
    .drop("stage")
    .join(stage_map, "raw_stage", "left")
)
silver_milestones = (
    events.filter("event_date IS NOT NULL AND stage IS NOT NULL")
    .groupBy("parcel_number", "stage", "stage_order")
    .agg(F.min("event_date").alias("event_date"))
)
silver_milestones.write.mode("overwrite").format("delta").option("overwriteSchema", True).saveAsTable("silver_milestones")

# CELL ********************  Payments

silver_payments = spark.table("bronze_payments").select(
    normalize_parcel(F.col("parcel_number")).alias("parcel_number"),
    "voucher_number",
    F.to_date("payment_date").alias("payment_date"),
    F.col("amount").cast("decimal(12,2)").alias("amount"),
)
silver_payments.write.mode("overwrite").format("delta").option("overwriteSchema", True).saveAsTable("silver_payments")

# CELL ********************  Data quality log

pattern = r"^[0-9]{3}-[0-9]{3}-[0-9]{3}$"
raw_events = spark.table("bronze_milestone_events").withColumn("raw_stage", F.lower(F.trim("stage")))
checks = [
    ("Parcel rows removed as duplicates", bronze_parcels.count() - silver_parcels.count()),
    ("Parcel numbers reformatted", bronze_parcels.filter(~F.col("parcel_number").rlike(pattern)).count()),
    ("Milestone stage names standardised",
     raw_events.join(stage_map.withColumnRenamed("stage", "canonical_stage"), "raw_stage")
     .filter(F.col("stage") != F.col("canonical_stage")).count()),
    ("Milestone events dropped for a blank date", events.filter("event_date IS NULL").count()),
    ("Payments with no matching parcel", silver_payments.join(silver_parcels, "parcel_number", "left_anti").count()),
]
spark.createDataFrame(checks, "check_name string, rows_affected long") \
    .write.mode("overwrite").format("delta").saveAsTable("data_quality_log")
display(spark.table("data_quality_log"))
