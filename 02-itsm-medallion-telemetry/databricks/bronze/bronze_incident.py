# ==============================================================================
# METADATA HEADER: ENGINEERING & GOVERNANCE ALIGNMENT
# Artifact:        databricks/bronze/bronze_incident.py
# Domain Scope:    site-mfg-01 | enclave-cui-prod | org-enterprise-it
# NIST SP 800-171: 3.3.1 (Audit Review & Analysis)
# ITIL 4 / PMI:    ITIL 4 Incident Management | PMI Week-1 Baseline Telemetry
#
# Databricks Bronze layer: ingests 90-day ServiceNow incident telemetry from
# the defense_mfg.raw_files Unity Catalog volume into a governed Delta table.
# Source: FreeFades2Black/defense-manufacturing-enterprise-blueprint
# ==============================================================================

from pyspark import pipelines as dp


@dp.materialized_view(
    name="bronze_incident",
    comment="Bronze: 90-day ServiceNow incident telemetry (site-mfg-01, enclave-cui-prod). NIST 800-171 3.3.1.",
)
def bronze_incident():
    return (
        spark.read.format("csv")
        .option("header", "true")
        .option("inferSchema", "true")
        .load("/Volumes/workspace/defense_mfg/raw_files/servicenow_incidents_90d.csv")
    )
