# ==============================================================================
# METADATA HEADER: ENGINEERING & GOVERNANCE ALIGNMENT
# Artifact:        databricks/bronze/bronze_change_request.py
# Domain Scope:    site-mfg-01 | enclave-cui-prod | org-enterprise-it
# NIST SP 800-171: 3.4.3 (System Change Control)
# ITIL 4 / PMI:    ITIL 4 Change Enablement & Release Management
#
# Databricks Bronze layer: 90-day ServiceNow Change Requests (change_request).
# ==============================================================================

from pyspark import pipelines as dp


@dp.materialized_view(
    name="bronze_change_request",
    comment="Bronze: 90-day ServiceNow change_request telemetry. NIST 800-171 3.4.3.",
)
def bronze_change_request():
    return (
        spark.read.format("csv")
        .option("header", "true")
        .option("inferSchema", "true")
        .load("/Volumes/workspace/defense_mfg/raw_files/servicenow_change_requests_90d.csv")
    )
