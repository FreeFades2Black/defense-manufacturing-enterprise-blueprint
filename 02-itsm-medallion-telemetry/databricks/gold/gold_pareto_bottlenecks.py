# ==============================================================================
# METADATA HEADER: ENGINEERING & GOVERNANCE ALIGNMENT
# Artifact:        databricks/gold/gold_pareto_bottlenecks.py
# Domain Scope:    site-mfg-01 | enclave-cui-prod | org-enterprise-it
# NIST SP 800-171: 3.11.1 (Risk Assessment), 3.12.3 (Continuous Monitoring)
# ITIL 4 / PMI:    PMI Pareto Prioritization — top ~20% of ticket subcategories
#                  driving ~80% of total queue friction (MTTR hours).
#
# Databricks Gold layer: Pareto 80/20 bottleneck analysis with cumulative MTTR
# share and top-driver flag (cumulative share <= 82%).
# Ported from 02-itsm-medallion-telemetry/pipeline.py (pandas -> PySpark).
# ==============================================================================

from pyspark import pipelines as dp
from pyspark.sql import Window, functions as F


@dp.materialized_view(
    name="gold_pareto_bottlenecks",
    comment="Gold: Pareto 80/20 bottleneck analysis — subcategories ranked by total MTTR friction.",
)
def gold_pareto_bottlenecks():
    silver = spark.read.table("silver_enriched_incidents")

    agg = silver.groupBy("category", "subcategory", "assignment_group_path").agg(
        F.count("number").alias("ticket_count"),
        F.round(F.avg("reassignment_count"), 2).alias("avg_hops"),
        F.round(F.avg("mttr_hours"), 2).alias("avg_mttr_hours"),
        F.round(F.sum("mttr_hours"), 2).alias("total_mttr_hours"),
        F.sum(F.col("sla_breached").cast("int")).alias("sla_breach_count"),
        F.sum(F.when(F.col("is_ping_pong_ticket"), F.lit(1)).otherwise(F.lit(0))).alias("ping_pong_count"),
    )

    w_ordered = Window.orderBy(F.desc("total_mttr_hours"))
    w_grand_total = Window.orderBy(F.lit(1))

    return (
        agg.withColumn("grand_total_mttr", F.sum("total_mttr_hours").over(w_grand_total))
        .withColumn(
            "sla_breach_rate_pct",
            F.round(F.col("sla_breach_count") / F.col("ticket_count") * 100.0, 1),
        )
        .withColumn(
            "share_of_total_mttr_pct",
            F.round(F.col("total_mttr_hours") / F.col("grand_total_mttr") * 100.0, 1),
        )
        .withColumn(
            "cumulative_mttr_pct",
            F.round(F.sum("total_mttr_hours").over(w_ordered) / F.col("grand_total_mttr") * 100.0, 1),
        )
        .withColumn("is_top_pareto_driver", F.col("cumulative_mttr_pct") <= 82.0)
        .drop("grand_total_mttr")
        .orderBy(F.desc("total_mttr_hours"))
    )
