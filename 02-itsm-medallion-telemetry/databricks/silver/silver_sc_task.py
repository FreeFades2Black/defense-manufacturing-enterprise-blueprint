# ==============================================================================
# METADATA HEADER: ENGINEERING & GOVERNANCE ALIGNMENT
# Artifact:        databricks/silver/silver_sc_task.py
# Domain Scope:    site-mfg-01 | enclave-cui-prod | org-enterprise-it
# NIST SP 800-171: 3.4.1 (CMDB Baseline)
# ITIL 4 / PMI:    ITIL 4 Service Request Fulfillment | PMI Data Quality Gate
#
# Databricks Silver layer: deduplicated and type-cast Catalog Tasks.
# Guarantees for downstream Gold aggregates:
#   - Exactly one row per sc_task_number (dropDuplicates)
#   - Null primary keys removed (a task without a number cannot be counted)
#   - Explicit casting: reassignment_count / manual_approval_steps -> int,
#     fulfillment_hours -> double, sla_breached / automation_candidate -> boolean
# ==============================================================================

from pyspark import pipelines as dp
from pyspark.sql import functions as F


@dp.materialized_view(
    name="silver_sc_task",
    comment="Silver: deduplicated, type-cast catalog tasks — one row per sc_task_number with clean metric types.",
)
def silver_sc_task():
    return (
        spark.read.table("bronze_sc_task")
        .dropDuplicates(["sc_task_number"])
        .na.drop(subset=["sc_task_number"])
        .withColumn("opened_at", F.col("opened_at").cast("timestamp"))
        .withColumn("reassignment_count", F.coalesce(F.col("reassignment_count").cast("int"), F.lit(0)))
        .withColumn("manual_approval_steps", F.coalesce(F.col("manual_approval_steps").cast("int"), F.lit(0)))
        .withColumn("fulfillment_hours", F.col("fulfillment_hours").cast("double"))
        .withColumn("sla_breached", F.col("sla_breached").cast("boolean"))
        .withColumn("automation_candidate", F.col("automation_candidate").cast("boolean"))
    )
