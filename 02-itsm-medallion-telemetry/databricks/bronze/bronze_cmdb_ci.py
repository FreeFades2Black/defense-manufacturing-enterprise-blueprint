# ==============================================================================
# METADATA HEADER: ENGINEERING & GOVERNANCE ALIGNMENT
# Artifact:        databricks/bronze/bronze_cmdb_ci.py
# Domain Scope:    site-mfg-01 | enclave-cui-prod | org-enterprise-it
# NIST SP 800-171: 3.4.1 (CMDB Baseline Inventory)
# ITIL 4 / PMI:    ITIL 4 Service Configuration Management
#
# Databricks Bronze layer: CMDB CI inventory with orphan-CI and MID Server
# discovery status (NIST 3.4.1 baseline drift detection source).
# ==============================================================================

from pyspark import pipelines as dp


@dp.materialized_view(
    name="bronze_cmdb_ci",
    comment="Bronze: CMDB CI inventory with orphan/MID discovery status. NIST 800-171 3.4.1.",
)
def bronze_cmdb_ci():
    return (
        spark.read.format("csv")
        .option("header", "true")
        .option("inferSchema", "true")
        .load("/Volumes/workspace/defense_mfg/raw_files/cmdb_ci_inventory.csv")
    )
