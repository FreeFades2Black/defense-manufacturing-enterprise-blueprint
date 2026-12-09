# ==============================================================================
# METADATA HEADER: ENGINEERING & GOVERNANCE ALIGNMENT
# Artifact:        databricks/silver/silver_cmdb_ci.py
# Domain Scope:    site-mfg-01 | enclave-cui-prod | org-enterprise-it
# NIST SP 800-171: 3.4.1 (CMDB Baseline Inventory), 3.12.3 (Continuous Monitoring)
# ITIL 4 / PMI:    ITIL 4 Service Configuration Mgmt / Orphan CI Drift Detection
#
# Databricks Silver layer: deduplicated and type-cast CMDB server CIs.
# Guarantees for downstream Gold aggregates:
#   - Exactly one row per ci_sys_id (dropDuplicates)
#   - Null primary keys / join keys removed (ci_name drives incident joins)
#   - Explicit casting: is_orphan_ci / os_patch_compliant -> boolean
#   - mid_discovery_status standardized for failure-rate KPIs
# ==============================================================================

from pyspark import pipelines as dp
from pyspark.sql import functions as F


@dp.materialized_view(
    name="silver_cmdb_ci",
    comment="Silver: deduplicated, type-cast CMDB server CIs — one row per ci_sys_id with clean discovery/patch flags.",
)
@dp.expect_or_drop("ci_pk_not_null", "ci_sys_id IS NOT NULL AND ci_name IS NOT NULL")
@dp.expect_or_drop("patch_compliance_recorded", "os_patch_compliant IS NOT NULL")
@dp.expect_or_drop("mid_discovery_status_recorded", "mid_discovery_status IS NOT NULL")
def silver_cmdb_ci():
    return (
        spark.read.table("bronze_cmdb_ci")
        .dropDuplicates(["ci_sys_id"])
        .na.drop(subset=["ci_sys_id", "ci_name"])
        .withColumn("is_orphan_ci", F.col("is_orphan_ci").cast("boolean"))
        .withColumn("os_patch_compliant", F.col("os_patch_compliant").cast("boolean"))
        .withColumn("mid_discovery_status", F.trim(F.col("mid_discovery_status")))
    )
