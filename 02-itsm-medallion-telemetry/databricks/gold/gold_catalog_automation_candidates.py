# ==============================================================================
# METADATA HEADER: ENGINEERING & GOVERNANCE ALIGNMENT
# Artifact:        databricks/gold/gold_catalog_automation_candidates.py
# Domain Scope:    site-mfg-01 | enclave-cui-prod | org-enterprise-it
# NIST SP 800-171: 3.4.1 (CMDB Baseline), 3.11.1 (Risk Assessment)
# ITIL 4 / PMI:    ITIL 4 Service Request Automation Potential | PMI Continual Improvement
#
# Databricks Gold layer: Catalog Task automation-potential summary grouped by
# catalog item, category, and automation candidacy flag. Reads from
# silver_sc_task (deduplicated, type-cast) — never directly from bronze.
# Ported from 02-itsm-medallion-telemetry/pipeline.py (pandas -> PySpark).
# ==============================================================================

from pyspark import pipelines as dp
from pyspark.sql import functions as F


@dp.materialized_view(
    name="gold_catalog_automation_candidates",
    comment="Gold: catalog task automation-potential candidates ranked by avg fulfillment hours.",
)
def gold_catalog_automation_candidates():
    return (
        spark.read.table("silver_sc_task")
        .groupBy("catalog_item", "category", "automation_candidate")
        .agg(
            F.count("sc_task_number").alias("request_count"),
            F.round(F.avg("reassignment_count"), 2).alias("avg_hops"),
            F.round(F.avg("fulfillment_hours"), 2).alias("avg_fulfillment_hours"),
            F.sum(F.col("sla_breached").cast("int")).alias("sla_breach_count"),
        )
        .orderBy(F.desc("avg_fulfillment_hours"))
    )
