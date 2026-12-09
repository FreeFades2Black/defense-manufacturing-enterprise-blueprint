# ==============================================================================
# METADATA HEADER: ENGINEERING & GOVERNANCE ALIGNMENT
# Artifact:        databricks/bronze/bronze_sys_audit.py
# Domain Scope:    site-mfg-01 | enclave-cui-prod | org-enterprise-it
# NIST SP 800-171: 3.3.1 (Audit Log Extraction), 3.3.5 (Audit Record Retention)
# ITIL 4 / PMI:    ITIL 4 Continual Improvement Audit Trail
#
# Databricks Bronze layer: 90-day ServiceNow sys_audit assignment-group
# transfer trail (queue hop + dwell telemetry).
# ==============================================================================

from pyspark import pipelines as dp


@dp.materialized_view(
    name="bronze_sys_audit",
    comment="Bronze: 90-day ServiceNow sys_audit assignment-group transfer trail. NIST 800-171 3.3.1.",
)
def bronze_sys_audit():
    return (
        spark.read.format("csv")
        .option("header", "true")
        .option("inferSchema", "true")
        .load("/Volumes/workspace/defense_mfg/raw_files/servicenow_sys_audit_90d.csv")
    )
