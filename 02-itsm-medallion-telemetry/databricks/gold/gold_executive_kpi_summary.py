# ==============================================================================
# METADATA HEADER: ENGINEERING & GOVERNANCE ALIGNMENT
# Artifact:        databricks/gold/gold_executive_kpi_summary.py
# Domain Scope:    site-mfg-01 | enclave-cui-prod | org-enterprise-it
# NIST SP 800-171: 3.3.1 (Audit Review & Analysis), 3.4.1 (CMDB Baseline),
#                  3.11.1 (Risk Assessment), 3.12.3 (Continuous Monitoring)
# ITIL 4 / PMI:    ITIL 4 Incident / Service Request / Change Enablement KPIs |
#                  PMI Week-1 Executive Quantification
#
# Databricks Gold layer: single-row Executive KPI Summary covering incident,
# catalog task, change, and CMDB/MID telemetry over the 90-day window. Ported
# from the summary_payload in 02-itsm-medallion-telemetry/pipeline.py
# (medallion_gold_summary.json). All inputs flow through the Silver layer.
# ==============================================================================

from pyspark import pipelines as dp
from pyspark.sql import functions as F


@dp.materialized_view(
    name="gold_executive_kpi_summary",
    comment="Gold: single-row executive KPI summary — incident, catalog task, change, and CMDB/MID telemetry over 90 days.",
)
@dp.expect_or_fail("non_empty_incident_window", "total_incidents_90d > 0")
@dp.expect_or_fail("kpi_rates_within_bounds", "ping_pong_rate_pct BETWEEN 0 AND 100 AND sla_breach_rate_pct BETWEEN 0 AND 100")
def gold_executive_kpi_summary():
    incidents = spark.read.table("silver_enriched_incidents")
    audit = spark.read.table("silver_sys_audit")
    ritm = spark.read.table("silver_sc_req_item")
    sc_task = spark.read.table("silver_sc_task")
    change = spark.read.table("silver_change_request")
    cmdb = spark.read.table("silver_cmdb_ci")

    # --- Incident KPIs (90d) ---------------------------------------------------
    incident_kpis = (
        incidents.agg(
            F.count(F.lit(1)).alias("total_incidents_90d"),
            F.sum(F.col("is_ping_pong_ticket").cast("int")).alias("ping_pong_ticket_count"),
            F.sum(F.col("sla_breached").cast("int")).alias("sla_breach_count"),
            F.round(F.avg("mttr_hours"), 2).alias("overall_avg_mttr_hours"),
            F.lit(1).alias("_k"),
        )
        .select(
            "_k",
            "total_incidents_90d",
            "ping_pong_ticket_count",
            F.round(F.col("ping_pong_ticket_count") / F.col("total_incidents_90d") * 100.0, 1).alias("ping_pong_rate_pct"),
            "sla_breach_count",
            F.round(F.col("sla_breach_count") / F.col("total_incidents_90d") * 100.0, 1).alias("sla_breach_rate_pct"),
            "overall_avg_mttr_hours",
        )
    )

    # --- Catalog task KPIs (RITM + sc_task) -----------------------------------
    catalog_kpis = (
        ritm.agg(
            F.count(F.lit(1)).alias("total_sc_req_items_90d"),
            F.round(F.avg(F.col("is_ping_pong_ritm").cast("double")) * 100.0, 1).alias("ping_pong_ritm_rate_pct"),
            F.lit(1).alias("_k"),
        )
        .join(
            sc_task.agg(
                F.count(F.lit(1)).alias("total_sc_tasks_90d"),
                F.round(F.avg(F.col("automation_candidate").cast("double")) * 100.0, 1).alias("automation_candidate_pct"),
                F.round(F.avg("fulfillment_hours"), 2).alias("avg_fulfillment_hours"),
                F.lit(1).alias("_k"),
            ),
            "_k",
        )
    )

    # --- Change KPIs (90d) -----------------------------------------------------
    change_kpis = change.agg(
        F.count(F.lit(1)).alias("total_changes_90d"),
        F.round(F.avg(F.when(F.col("change_type") == "Standard", F.lit(1)).otherwise(F.lit(0))) * 100.0, 1).alias("standard_change_pct"),
        F.round(F.avg(F.when(F.col("change_type") == "Normal", F.col("cab_lead_time_hours"))), 1).alias("normal_change_avg_cab_wait_hours"),
        F.round(F.avg(F.col("change_successful").cast("double")) * 100.0, 1).alias("change_success_rate_pct"),
        F.lit(1).alias("_k"),
    )

    # --- CMDB & MID Server KPIs ------------------------------------------------
    cmdb_kpis = (
        cmdb.agg(
            F.count(F.lit(1)).alias("total_server_cis"),
            F.sum(F.col("is_orphan_ci").cast("int")).alias("orphan_ci_count"),
            F.sum((F.col("mid_discovery_status") != "Success").cast("int")).alias("mid_discovery_failure_count"),
            F.sum(F.col("os_patch_compliant").cast("int")).alias("patch_compliant_cis"),
            F.lit(1).alias("_k"),
        )
        .select(
            "_k",
            "total_server_cis",
            "orphan_ci_count",
            F.round(F.col("orphan_ci_count") / F.col("total_server_cis") * 100.0, 1).alias("orphan_ci_rate_pct"),
            "mid_discovery_failure_count",
            F.round(F.col("mid_discovery_failure_count") / F.col("total_server_cis") * 100.0, 1).alias("mid_discovery_failure_rate_pct"),
            F.round(F.col("patch_compliant_cis") / F.col("total_server_cis") * 100.0, 1).alias("os_patch_compliance_pct"),
        )
    )

    # --- sys_audit volume KPI ---------------------------------------------------
    audit_volume = audit.agg(
        F.count(F.lit(1)).alias("sys_audit_transitions_logged"),
        F.lit(1).alias("_k"),
    )

    # --- Assemble single-row executive summary ---------------------------------
    return (
        incident_kpis
        .join(catalog_kpis, "_k")
        .join(change_kpis, "_k")
        .join(cmdb_kpis, "_k")
        .join(audit_volume, "_k")
        .drop("_k")
        .withColumn(
            "generated_at_utc",
            F.date_format(
                F.to_utc_timestamp(F.current_timestamp(), F.expr("current_timezone()")),
                "yyyy-MM-dd'T'HH:mm:ss'Z'",
            ),
        )
        .withColumn("adapter_source_mode", F.lit("servicenow-csv"))
        .withColumn("scope_organization", F.lit("org-enterprise-it"))
        .withColumn("scope_site_id", F.lit("site-mfg-01"))
        .withColumn("scope_enclave_id", F.lit("enclave-cui-prod"))
    )
