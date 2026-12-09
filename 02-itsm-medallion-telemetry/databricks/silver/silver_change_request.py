# ==============================================================================
# METADATA HEADER: ENGINEERING & GOVERNANCE ALIGNMENT
# Artifact:        databricks/silver/silver_change_request.py
# Domain Scope:    site-mfg-01 | enclave-cui-prod | org-enterprise-it
# NIST SP 800-171: 3.4.1 (Configuration Management), 3.4.2 (Change Control)
# ITIL 4 / PMI:    ITIL 4 Change Enablement / CAB Gate | PMI Data Quality Gate
#
# Databricks Silver layer: deduplicated and type-cast Change Requests.
# Guarantees for downstream Gold aggregates:
#   - Exactly one row per chg_number (dropDuplicates)
#   - Null primary keys removed
#   - Explicit casting: cab_lead_time_hours -> double,
#     nist_800_171_impact_assessed / change_successful -> boolean
# ==============================================================================

from pyspark import pipelines as dp
from pyspark.sql import functions as F


@dp.materialized_view(
    name="silver_change_request",
    comment="Silver: deduplicated, type-cast change requests — one row per chg_number with clean CAB/success types.",
)
@dp.expect_or_drop("chg_pk_not_null", "chg_number IS NOT NULL")
@dp.expect_or_drop("valid_cab_lead_time", "cab_lead_time_hours >= 0")
@dp.expect_or_drop("nist_impact_assessment_recorded", "nist_800_171_impact_assessed IS NOT NULL")
def silver_change_request():
    return (
        spark.read.table("bronze_change_request")
        .dropDuplicates(["chg_number"])
        .na.drop(subset=["chg_number"])
        .withColumn("opened_at", F.col("opened_at").cast("timestamp"))
        .withColumn("cab_lead_time_hours", F.col("cab_lead_time_hours").cast("double"))
        .withColumn("nist_800_171_impact_assessed", F.col("nist_800_171_impact_assessed").cast("boolean"))
        .withColumn("change_successful", F.col("change_successful").cast("boolean"))
    )
