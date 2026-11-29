# Fabric notebook source
# Notebook: 03_gold_model
# Default lakehouse: ROW_Lakehouse
#
# Builds the two gold tables the Power BI semantic model reads in Direct Lake mode:
#   gold_parcel_status    one row per parcel with stage, spend, variance and construction readiness
#   gold_project_summary  one row per project
# Parameters are set in the first cell so a pipeline can pass a different snapshot date.

# PARAMETERS CELL ********************

snapshot_date = "2026-10-31"
risk_window_days = 60

# CELL ********************

from pyspark.sql import Window
from pyspark.sql import functions as F

parcels = spark.table("silver_parcels")
milestones = spark.table("silver_milestones")
payments = spark.table("silver_payments")
projects = spark.table("bronze_projects").select(
    "project_id", "project_name", "program", F.to_date("construction_start").alias("construction_start")
)

latest = (
    milestones
    .withColumn("rn", F.row_number().over(Window.partitionBy("parcel_number").orderBy(F.desc("stage_order"))))
    .filter("rn = 1")
    .select("parcel_number", F.col("stage").alias("current_stage"), "stage_order",
            F.col("event_date").alias("last_milestone_date"))
)
paid = payments.groupBy("parcel_number").agg(F.sum("amount").alias("amount_paid"))

# CELL ********************

status = (
    parcels.join(latest, "parcel_number", "left").join(paid, "parcel_number", "left")
    .fillna({"current_stage": "Not started", "stage_order": 0})
    .withColumn("amount_paid", F.round(F.coalesce("amount_paid", F.lit(0)), 2))
    .withColumn("days_until_needed", F.datediff("possession_needed_by", F.lit(snapshot_date)))
    .withColumn("budget_variance",
                F.when(F.col("amount_paid") > 0, F.round(F.col("amount_paid") - F.col("approved_budget"), 2)))
    .withColumn("is_over_budget", (F.col("amount_paid") > F.col("approved_budget")).cast("int"))
    .withColumn("readiness",
        F.when(F.col("stage_order") >= 3, "Rights secured")
         .when(F.col("days_until_needed") < 0, "Past need date")
         .when(F.col("days_until_needed") <= risk_window_days, "At risk")
         .otherwise("On track"))
)
status.write.mode("overwrite").format("delta").option("overwriteSchema", True).saveAsTable("gold_parcel_status")

# CELL ********************

secured = F.col("readiness") == "Rights secured"
summary = (
    status.join(projects, "project_id")
    .groupBy("project_id", "project_name", "program", "construction_start")
    .agg(
        F.count("*").alias("parcels"),
        F.sum(secured.cast("int")).alias("rights_secured"),
        F.round(100 * F.avg(secured.cast("double")), 1).alias("pct_secured"),
        F.sum(F.col("readiness").isin("At risk", "Past need date").cast("int")).alias("parcels_at_risk"),
        F.round(F.sum(F.when(F.col("amount_paid") > 0, F.col("approved_budget")).otherwise(0)), 2)
         .alias("budget_for_paid_parcels"),
        F.round(F.sum("amount_paid"), 2).alias("amount_paid"),
        F.round(F.sum(F.coalesce("budget_variance", F.lit(0))), 2).alias("net_variance"),
        F.sum("is_over_budget").alias("parcels_over_budget"),
    )
    .orderBy("project_id")
)
summary.write.mode("overwrite").format("delta").option("overwriteSchema", True).saveAsTable("gold_project_summary")
display(summary)
