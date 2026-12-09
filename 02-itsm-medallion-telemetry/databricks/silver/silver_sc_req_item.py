# ==============================================================================
# METADATA HEADER: ENGINEERING & GOVERNANCE ALIGNMENT
# Artifact:        databricks/silver/silver_sc_req_item.py
# Domain Scope:    site-mfg-01 | enclave-cui-prod | org-enterprise-it
# NIST SP 800-171: 3.4.1 (CMDB Baseline)
# ITIL 4 / PMI:    ITIL 4 Service Request Fulfillment | PMI Data Quality Gate
#
# Databricks Silver layer: deduplicated and type-cast Requested Items (RITM).
# Guarantees for downstream Gold aggregates:
#   - Exactly one row per ritm_number (dropDuplicates)
#   - Null primary keys removed
#   - Explicit casting: reassignment_count -> int, total_delivery_hours -> double,
#     is_ping_pong_ritm / sla_breached / powershell_rest_automatable -> boolean
# ==============================================================================

from pyspark import pipelines as dp
from pyspark.sql import functions as F


@dp.materialized_view(
    name="silver_sc_req_item",
    comment="Silver: deduplicated, type-cast requested items (RITM) — one row per ritm_number with clean metric types.",
)
@dp.expect_or_drop("ritm_pk_not_null", "ritm_number IS NOT NULL")
@dp.expect_or_drop("valid_reassignment_count", "reassignment_count >= 0")
@dp.expect_or_drop("valid_total_delivery_hours", "total_delivery_hours >= 0")
def silver_sc_req_item():
    return (
        spark.read.table("bronze_sc_req_item")
        .dropDuplicates(["ritm_number"])
        .na.drop(subset=["ritm_number"])
        .withColumn("opened_at", F.col("opened_at").cast("timestamp"))
        .withColumn("reassignment_count", F.coalesce(F.col("reassignment_count").cast("int"), F.lit(0)))
        .withColumn("is_ping_pong_ritm", F.col("is_ping_pong_ritm").cast("boolean"))
        .withColumn("total_delivery_hours", F.col("total_delivery_hours").cast("double"))
        .withColumn("sla_breached", F.col("sla_breached").cast("boolean"))
        .withColumn("powershell_rest_automatable", F.col("powershell_rest_automatable").cast("boolean"))
    )
