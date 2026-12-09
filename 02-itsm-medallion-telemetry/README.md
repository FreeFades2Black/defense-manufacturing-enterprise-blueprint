<!--
================================================================================
METADATA HEADER: ENGINEERING & GOVERNANCE ALIGNMENT
Artifact:        02-itsm-medallion-telemetry/README.md
Domain Scope:    site-mfg-01 | enclave-cui-prod | org-enterprise-it
NIST SP 800-171: 3.3.1 (Audit Review & Analysis), 3.4.1 (CMDB Inventory Baseline),
                 3.11.1 (Risk Assessment), 3.12.3 (Continuous Monitoring)
ITIL 4 / PMI:    ITIL 4 Incident Mgmt, Service Request Mgmt, Continual Improvement |
                 PMI Week-1 Bottleneck Quantification & Pareto Prioritization
================================================================================
-->

# Module 02: ITSM Queue & Bottleneck Lakehouse (`02-itsm-medallion-telemetry`)

This module implements the **Bronze / Silver / Gold Medallion Lakehouse** ingestion and analytical pipeline for Week-1 ground-truth verification across ServiceNow queues (`incident`, `sc_task`, `change_request`) and CMDB / MID Server telemetry (`cmdb_ci_server`).

## Medallion Architecture Layers

```mermaid
flowchart LR
    RAW["Raw 90-Day Exports\n(ServiceNow CSV / Table API)"] --> B["Bronze Layer\nImmutable Schema Enforcement\n& Ingestion Audit Metadata"]
    B --> S["Silver Layer\nMulti-Hop Ping-Pong Classification\n(>=3 Hops) & CMDB Orphan Joins"]
    S --> G["Gold Layer\n80/20 Pareto Friction Ranking,\nSLA Breach KPIs & Day-10 Briefing JSON"]
```

1. **Bronze Layer (`bronze_*`)**:
   - Ingests raw 90-day ServiceNow exports (`incident`, `sc_task`, `change_request`) and `cmdb_ci_inventory` with schema validation and ingestion timestamps.
2. **Silver Layer (`silver_*`)**:
   - Joins Incident telemetry against CMDB Configuration Items (`cmdb_ci`), flags **"Ping-Pong" tickets** (`reassignment_count >= 3`), and isolates MID Server WinRM discovery failures (`WinRM-5986-Credential-Timeout`).
3. **Gold Layer (`gold_*`)**:
   - Computes the **Pareto 80/20 Friction Ranking** (identifying the exact subcategories driving the majority of total MTTR hours and SLA breaches) and exports `data/gold/medallion_gold_summary.json` consumed directly by the [`04-program-command-gateway/`](../04-program-command-gateway/) control plane.

## Databricks SDP + Unity Catalog (Continuous-Monitoring Evidence Store)

In addition to local pandas execution, [`databricks/`](databricks/) deploys the exact same Bronze / Silver / Gold logic as a **Databricks Spark Declarative Pipeline (SDP)** publishing 10 `@dp.materialized_view` Delta tables to Unity Catalog (`workspace.defense_mfg`) from the `defense_mfg.raw_files` UC volume:

- **Bronze (6):** `bronze_incident`, `bronze_sys_audit`, `bronze_cmdb_ci`, `bronze_sc_task`, `bronze_sc_req_item`, `bronze_change_request`
- **Silver (1):** `silver_enriched_incidents`
- **Gold (3):** `gold_sys_audit_handoff_matrix`, `gold_pareto_bottlenecks`, `gold_catalog_automation_candidates`

Running Module 02 on Databricks with Unity Catalog elevates ITSM and CMDB analytics into **C3PAO-grade continuous-monitoring evidence** (`NIST SP 800-171 3.3.1, 3.4.1, 3.11.1, 3.12.3`): Unity Catalog captures end-to-end lineage and least-privilege access grants, while Delta Lake ACID transaction logs preserve an immutable, time-travel-queryable record of queue friction and CMDB baseline drift. See [`docs/CONTINUOUS_MONITORING_EVIDENCE.md`](../docs/CONTINUOUS_MONITORING_EVIDENCE.md) for the full assessor traceability matrix.

## Execution

```bash
# Run standalone out-of-the-box Medallion pipeline
python 02-itsm-medallion-telemetry/pipeline.py
```
