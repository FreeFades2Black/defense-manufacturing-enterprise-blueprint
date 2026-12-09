# ==============================================================================
# METADATA HEADER: ENGINEERING & GOVERNANCE ALIGNMENT
# Artifact:        databricks/silver/silver_sys_audit.py
# Domain Scope:    site-mfg-01 | enclave-cui-prod | org-enterprise-it
# NIST SP 800-171: 3.3.1 (Audit Log Extraction), 3.3.5 (Audit Record Retention)
# ITIL 4 / PMI:    ITIL 4 Continual Improvement Audit Trail | PMI Data Quality Gate
#
# Databricks Silver layer: deduplicated and type-cast sys_audit assignment-group
# transfer trail. Guarantees for downstream Gold aggregates:
#   - Exactly one row per audit_sys_id (dropDuplicates)
#   - Null primary keys / document keys removed
#   - Explicit casting: sys_created_on -> timestamp, hop_sequence -> int,
#     dwell_hours_before_transfer -> double
# ==============================================================================

from pyspark import pipelines as dp
from pyspark.sql import functions as F


@dp.materialized_view(
    name="silver_sys_audit",
    comment="Silver: deduplicated, type-cast sys_audit transfer trail — one row per audit_sys_id with clean dwell/hop types.",
)
@dp.expect_or_drop("audit_pk_not_null", "audit_sys_id IS NOT NULL AND documentkey IS NOT NULL")
@dp.expect_or_drop("valid_hop_sequence", "hop_sequence >= 1")
@dp.expect_or_drop("valid_dwell_hours", "dwell_hours_before_transfer >= 0")
def silver_sys_audit():
    return (
        spark.read.table("bronze_sys_audit")
        .dropDuplicates(["audit_sys_id"])
        .na.drop(subset=["audit_sys_id", "documentkey"])
        .withColumn("sys_created_on", F.col("sys_created_on").cast("timestamp"))
        .withColumn("hop_sequence", F.col("hop_sequence").cast("int"))
        .withColumn("dwell_hours_before_transfer", F.col("dwell_hours_before_transfer").cast("double"))
    )
