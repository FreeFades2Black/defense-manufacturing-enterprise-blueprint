# ==============================================================================
# METADATA HEADER: ENGINEERING & GOVERNANCE ALIGNMENT
# Artifact:        databricks/bronze/bronze_sc_task.py
# Domain Scope:    site-mfg-01 | enclave-cui-prod | org-enterprise-it
# NIST SP 800-171: 3.3.1 (Audit Review & Analysis)
# ITIL 4 / PMI:    ITIL 4 Service Request Fulfillment
#
# Databricks Bronze layer: 90-day ServiceNow Catalog Tasks (sc_task).
# ==============================================================================

from pyspark import pipelines as dp


@dp.materialized_view(
    name="bronze_sc_task",
    comment="Bronze: 90-day ServiceNow sc_task (Catalog Tasks) telemetry.",
)
def bronze_sc_task():
    return (
        spark.read.format("csv")
        .option("header", "true")
        .option("inferSchema", "true")
        .load("/Volumes/workspace/defense_mfg/raw_files/servicenow_sc_tasks_90d.csv")
    )
