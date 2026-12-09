# ==============================================================================
# METADATA HEADER: ENGINEERING & GOVERNANCE ALIGNMENT
# Artifact:        databricks/silver/silver_enriched_incidents.py
# Domain Scope:    site-mfg-01 | enclave-cui-prod | org-enterprise-it
# NIST SP 800-171: 3.3.1 (Audit Review & Analysis), 3.4.1 (CMDB Baseline)
# ITIL 4 / PMI:    ITIL 4 Incident Management | PMI Week-1 Bottleneck Quantification
#
# Databricks Silver layer: enriches incident telemetry with CMDB CI metadata
# and sys_audit verified hop counts / queue dwell hours (audit rollup sourced
# from silver_sys_audit, not bronze). Flags multi-hop "ping-pong" tickets
# (reassignment_count >= 3).
# Ported from 02-itsm-medallion-telemetry/pipeline.py (pandas -> PySpark).
# ==============================================================================

from pyspark import pipelines as dp
from pyspark.sql import functions as F


@dp.materialized_view(
    name="silver_enriched_incidents",
    comment="Silver: incidents enriched with CMDB metadata, verified audit hops, dwell hours, and ping-pong flag.",
)
@dp.expect_or_drop("incident_pk_not_null", "number IS NOT NULL")
@dp.expect_or_drop("valid_mttr_hours", "mttr_hours > 0")
@dp.expect("ping_pong_flag_consistent", "(reassignment_count >= 3) = is_ping_pong_ticket")
def silver_enriched_incidents():
    incidents = spark.read.table("bronze_incident").alias("inc")
    cmdb = (
        spark.read.table("silver_cmdb_ci")
        .select("ci_name", "is_orphan_ci", "mid_discovery_status", "os_patch_compliant")
        .alias("cmdb")
    )

    audit_hop_rollup = (
        spark.read.table("silver_sys_audit")
        .groupBy("documentkey")
        .agg(
            F.count("audit_sys_id").alias("verified_audit_hops"),
            F.sum("dwell_hours_before_transfer").alias("audit_dwell_hours"),
        )
        .alias("rollup")
    )

    joined = (
        incidents.join(cmdb, F.col("inc.cmdb_ci") == F.col("cmdb.ci_name"), "left")
        .join(audit_hop_rollup, F.col("inc.number") == F.col("rollup.documentkey"), "left")
        .drop("cmdb.ci_name", "rollup.documentkey")
    )

    return (
        joined.withColumn(
            "verified_audit_hops",
            F.coalesce(F.col("verified_audit_hops").cast("int"), F.lit(0)),
        )
        .withColumn(
            "audit_dwell_hours",
            F.round(F.coalesce(F.col("audit_dwell_hours"), F.lit(0.0)), 2),
        )
        .withColumn("is_ping_pong_ticket", F.col("reassignment_count") >= 3)
    )
