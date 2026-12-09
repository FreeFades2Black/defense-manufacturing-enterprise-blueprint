# ==============================================================================
# METADATA HEADER: ENGINEERING & GOVERNANCE ALIGNMENT
# Artifact:        databricks/gold/gold_evm_program_metrics.py
# Domain Scope:    site-mfg-01 | enclave-cui-prod | org-enterprise-it
# NIST SP 800-171: 3.12.3 (Continuous Monitoring) | PMI-EVM Program Controls
# ITIL 4 / PMI:    PMI Earned Value Management (CPI/SPI/CV/SV) | CMMC Readiness
#
# Databricks Gold layer: program-level Earned Value Management metrics rolled
# up from the workstreams in program_evm_raid_cutover.json (staged in the
# defense_mfg.raw_files volume), plus the CMMC Level 2 enclave readiness
# score (verified NIST SP 800-171 controls / 110 total). Ported from the
# EVM block in 02-itsm-medallion-telemetry/pipeline.py (dashboard-data.json).
# ==============================================================================

from pyspark import pipelines as dp
from pyspark.sql import functions as F


@dp.materialized_view(
    name="gold_evm_program_metrics",
    comment="Gold: program EVM rollup (CPI/SPI/CV/SV from workstream PV/EV/AC) and CMMC Level 2 readiness score.",
)
def gold_evm_program_metrics():
    program = (
        spark.read.format("json")
        .option("multiLine", "true")
        .load("/Volumes/workspace/defense_mfg/raw_files/program_evm_raid_cutover.json")
    )
    workstreams = program.select(F.explode("workstreams").alias("ws")).select("ws.*")

    totals = workstreams.agg(
        F.sum("planned_value_usd").alias("total_planned_value_usd"),
        F.sum("earned_value_usd").alias("total_earned_value_usd"),
        F.sum("actual_cost_usd").alias("total_actual_cost_usd"),
    )

    nist_total_controls = 110
    active_poam_count = 4
    verified_nist_controls = nist_total_controls - active_poam_count

    program_meta = program.select("program_name", "reporting_period").limit(1)

    return (
        totals.crossJoin(program_meta)
        .select(
            "program_name",
            "reporting_period",
            "total_planned_value_usd",
            "total_earned_value_usd",
            "total_actual_cost_usd",
            F.round(F.col("total_earned_value_usd") / F.col("total_actual_cost_usd"), 2).alias("cpi"),
            F.round(F.col("total_earned_value_usd") / F.col("total_planned_value_usd"), 2).alias("spi"),
            (F.col("total_earned_value_usd") - F.col("total_actual_cost_usd")).alias("cost_variance_usd"),
            F.round(
                (F.col("total_earned_value_usd") - F.col("total_actual_cost_usd"))
                / F.col("total_actual_cost_usd") * 100.0,
                1,
            ).alias("cost_variance_pct"),
            F.round(
                (F.col("total_earned_value_usd") - F.col("total_planned_value_usd"))
                / F.col("total_planned_value_usd") * 100.0,
                1,
            ).alias("schedule_variance_pct"),
            F.lit(nist_total_controls).alias("nist_800_171_total_controls"),
            F.lit(active_poam_count).alias("active_poam_count"),
            F.lit(verified_nist_controls).alias("verified_nist_controls"),
            F.round(F.lit(verified_nist_controls) / F.lit(nist_total_controls) * 100.0, 1).alias("cmmc_score_pct"),
        )
    )
