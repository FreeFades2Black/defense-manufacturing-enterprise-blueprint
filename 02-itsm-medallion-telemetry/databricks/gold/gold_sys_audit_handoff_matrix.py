# ==============================================================================
# METADATA HEADER: ENGINEERING & GOVERNANCE ALIGNMENT
# Artifact:        databricks/gold/gold_sys_audit_handoff_matrix.py
# Domain Scope:    site-mfg-01 | enclave-cui-prod | org-enterprise-it
# NIST SP 800-171: 3.3.1 (Audit Review & Analysis)
# ITIL 4 / PMI:    ITIL 4 Incident Management | PMI Queue Handoff Friction Analysis
#
# Databricks Gold layer: Queue Handoff Matrix — assignment-group transfer
# counts and dwell hours lost per hop pair, from the sys_audit trail. Reads
# from silver_sys_audit (deduplicated, type-cast) — never directly from bronze.
# Ported from 02-itsm-medallion-telemetry/pipeline.py (pandas -> PySpark).
# ==============================================================================

from pyspark import pipelines as dp
from pyspark.sql import functions as F


@dp.materialized_view(
    name="gold_sys_audit_handoff_matrix",
    comment="Gold: queue handoff matrix — transfer counts and dwell hours lost per assignment-group hop pair.",
)
def gold_sys_audit_handoff_matrix():
    return (
        spark.read.table("silver_sys_audit")
        .groupBy("oldvalue", "newvalue")
        .agg(
            F.count("audit_sys_id").alias("transfer_count"),
            F.round(F.avg("dwell_hours_before_transfer"), 2).alias("avg_dwell_hours_before_transfer"),
            F.round(F.sum("dwell_hours_before_transfer"), 2).alias("total_dwell_hours_lost"),
        )
        .orderBy(F.desc("total_dwell_hours_lost"))
    )
