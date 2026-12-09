<!--
================================================================================
METADATA HEADER: ENGINEERING & GOVERNANCE ALIGNMENT
Artifact:        docs/CONTINUOUS_MONITORING_EVIDENCE.md
Domain Scope:    site-mfg-01 | enclave-cui-prod | org-enterprise-it
NIST SP 800-171: 3.12.1 (Security Assessment), 3.12.2 (POA&M Management),
                 3.12.3 (Continuous Monitoring), 3.12.4 (SSP Evidence),
                 3.3.1 (Audit Review & Analysis), 3.4.1 (Baseline Inventory)
ITIL 4 / PMI:    ITIL 4 Continual Improvement & Information Security Mgmt |
                 PMI Continuous Audit Readiness & C3PAO Objective Evidence
================================================================================
-->

# CMMC Level 2 & NIST SP 800-171 Continuous-Monitoring Evidence Architecture

## Why Continuous-Monitoring Evidence Matters

In DoD-regulated manufacturing (**32 CFR Part 170 / CMMC 2.0 Level 2** and **NIST SP 800-171 Rev 2**), passing a point-in-time C3PAO assessment is only the starting line. Compliance fails in the real world when organizations treat evidence collection as a manual, pre-audit screenshot scramble:

1. **Point-in-Time Snapshots Decay Immediately:** A manually assembled spreadsheet or static VM screenshot proves only that a control existed on one afternoon. Configuration drift, expiring TLS certificates, bypassed firewall rules, or unmonitored ITSM ticket backlogs silently erode enclave posture within weeks.
2. **Annual Affirmation Under 32 CFR Part 170:** CMMC Level 2 requires ongoing sustainment and **annual affirmation** by a senior official that controls remain continuously enforced across `enclave-cui-prod`, not merely checked once every three years.
3. **NIST SP 800-171 `3.12.3` (CA.L2-3.12.3) Is a Core Control:** Organizations must *"monitor security controls on an ongoing basis to ensure the continued effectiveness of the controls."* Under **NIST SP 800-171A**, assessors evaluate this via **`Examine`** (immutable logs, dossiers, lineage tables, CI run history) and **`Test`** (automated policy-as-code and configuration gates).
4. **180-Day POA&M Closure Accountability (`3.12.2`):** Conditional CMMC Level 2 status permits limited Plans of Action & Milestones (POA&Ms) with strict **180-day closeout windows**. Continuous telemetry proves both forward progress on open POA&Ms and zero regression on already-verified controls.

This repository demonstrates how to engineer **compliance-as-a-byproduct**: every pull request, infrastructure change, Databricks medallion pipeline run, and closed-loop relay execution automatically emits **time-stamped, deterministic, machine-verifiable objective evidence**.

---

## End-to-End Continuous-Monitoring Evidence Chain

```mermaid
flowchart LR
    subgraph SRC["1. Authoritative Enclave Sources"]
        IAC["Module 01: Terraform + PowerShell DSC\n(enclave-cui-prod / 192.0.2.0/24)"]
        ITSM["ServiceNow & CMDB Telemetry\n(incident, sys_audit, change_request, cmdb_ci)"]
    end

    subgraph VERIFY["2. Automated Verification & Governed Lakehouse"]
        CI["GitHub Actions CI Gate\n(OPA/Rego + Infracost + Sanitization + Pytest)"]
        DBX["Module 02: Databricks SDP + Unity Catalog\n(workspace.defense_mfg Delta Lineage)"]
        DOS["Module 03: Automated Security Dossier\n(SECURITY_COMPLIANCE_DOSSIER.md + .json)"]
    end

    subgraph EVID["3. Immutable C3PAO & Executive Evidence Trail"]
        JSON["Live Telemetry & Predictive Risk JSON\n(docs/data/live-telemetry.json)"]
        RELAY["Module 05: Zero-Trust n8n Relay\n(Automated sc_task / POA&M Escalation)"]
        C3PAO["C3PAO / ISSM Evidence Bundle\n(Examine + Test Artifacts + Annual Affirmation)"]
    end

    IAC --> CI --> DOS
    ITSM --> DBX --> DOS
    DOS --> JSON --> C3PAO
    DOS --> RELAY --> C3PAO
    DBX --> C3PAO
    CI --> C3PAO
```

---

## Control-to-Evidence Traceability Matrix (`NIST SP 800-171A`)

Every module in this blueprint maps directly to concrete objective evidence artifacts suitable for **C3PAO assessment (`Examine` / `Test`)** and **Enclave ISSM continuous monitoring**:

| NIST SP 800-171 / CMMC Practice | Continuous-Monitoring Objective | Automated Evidence Artifact(s) in Repo | Collection Cadence | 800-171A Method | Immutability / Governance Control |
| :--- | :--- | :--- | :--- | :---: | :--- |
| **`3.12.3`** (`CA.L2-3.12.3`) | Ongoing monitoring of security control effectiveness | `.github/workflows/ci-compliance-gate.yml`, `docs/data/live-telemetry.json`, `02-itsm-medallion-telemetry/databricks/` | Every push, PR, and Databricks SDP pipeline run | `Examine`, `Test` | Git commit SHA + GitHub Actions audit log + Unity Catalog lineage |
| **`3.12.1 / 3.12.4`** (`CA.L2-3.12.1`, `3.12.4`) | Periodic & automated control assessments feeding the SSP | `03-policy-as-code-governance/generate_security_dossier.py`, `data/gold/SECURITY_COMPLIANCE_DOSSIER.md`, `data/gold/security_compliance_dossier.json` | Every CI run (`make pipeline`) | `Examine`, `Test` | Timestamped UTC JSON/Markdown dossier tied to IaC + SDP state |
| **`3.12.2`** (`CA.L2-3.12.2`) | Active POA&M tracking & 180-day closeout governance | `two_tier_reconciliation` in `security_compliance_dossier.json`, `docs/data/predictive_topology.json`, `05-workflow-orchestration-relay/workflows/` | Continuous per run & webhook event | `Examine` | Explicit Layer 1 (`100.0%` IaC) vs. Layer 2 (`96.4%`, `4` POA&Ms) reconciliation |
| **`3.3.1 / 3.3.2`** (`AU.L2-3.3.1`, `3.3.2`) | Audit log creation, >=365-day retention & user/queue action traceability | `01-cmmc-enclave-iac/main.tf`, `bronze_sys_audit`, `gold_sys_audit_handoff_matrix` | Continuous SIEM ingestion + SDP refresh | `Examine`, `Test` | OPA retention gate (`>=365d`, no public ingestion) + Delta Lake ACID log |
| **`3.4.1 / 3.4.2 / 3.4.3`** (`CM.L2-3.4.1–3.4.3`) | CMDB baseline accuracy, server hardening drift prevention & change control | `01-cmmc-enclave-iac/powershell/EnclaveServerBaselineDSC.ps1`, `bronze_cmdb_ci`, `silver_enriched_incidents`, `bronze_change_request` | Daily DSC check + PR gate + SDP refresh | `Examine`, `Test` | PR-enforced change control + DSC enforcement + CMDB orphan tracking |
| **`3.11.1 / 3.11.2`** (`RA.L2-3.11.1`, `3.11.2`) | Ongoing operational risk & vulnerability/friction quantification | `gold_pareto_bottlenecks`, `01-cmmc-enclave-iac/powershell/Invoke-EnclaveReadOnlyDiscovery.ps1`, `scripts/export_predictive_topology.py` | Scheduled SDP refresh + CI export | `Examine` | Reproducible 80/20 Pareto friction ranking + drift risk topology |
| **`3.13.1 / 3.13.6 / 3.13.11`** (`SC.L2-3.13.1`, `3.13.6`, `3.13.11`) | Enclave boundary micro-segmentation & FIPS 140-2/3 cryptographic enforcement | `01-cmmc-enclave-iac/network_enclave.tf`, `01-cmmc-enclave-iac/keyvault_tls.tf`, `Test-TlsCertificateLifecycle.ps1`, `cmmc_enclave_guardrails.rego` | Every PR + scheduled TLS expiry sweep | `Examine`, `Test` | OPA deny rules block `0.0.0.0/0` ingress and non-HSM Key Vault SKUs |
| **`3.1.22`** (`AC.L2-3.1.22`) | Prevention of CUI / proprietary data leakage in public or shared artifacts | `scripts/verify_sanitization.py` (RFC-5737 IPv4 + git log hygiene + metadata header audit) | Every push & PR (`make audit`) | `Test` | Automated CI gate fails build on any non-RFC-5737 IP or missing control header |

---

## Databricks Unity Catalog & Delta Lake as a Continuous-Monitoring Evidence Store

Deploying Module 02 (`02-itsm-medallion-telemetry/databricks/`) as a **Databricks Spark Declarative Pipeline (SDP)** publishing to **Unity Catalog (`workspace.defense_mfg`)** elevates ITSM and CMDB telemetry from local diagnostic CSVs into **assessor-grade continuous-monitoring evidence**:

- **End-to-End Lineage (`3.3.1` / `3.12.3`):** Unity Catalog automatically records table- and column-level lineage from raw staged ServiceNow files in the `defense_mfg.raw_files` UC volume through 6 Bronze materialized views, 1 Silver enriched view (`silver_enriched_incidents`), and 3 Gold analytical views (`gold_sys_audit_handoff_matrix`, `gold_pareto_bottlenecks`, `gold_catalog_automation_candidates`). An assessor can trace any executive KPI back to its exact raw ingestion record.
- **Delta Lake ACID Transaction History:** Every SDP update is versioned in the Delta transaction log, providing an immutable chronological audit trail of how queue friction, CMDB orphan rates, and `sys_audit` handoff dwell hours evolved over time — supporting **time-travel queries** during C3PAO reviews.
- **Governed Access Controls (`3.1.1` / `3.1.5`):** Unity Catalog enforces least-privilege grants across catalog, schema, volume, and table boundaries so Enclave ISSMs, auditors, and engineering teams read governed views without touching raw operational credentials.
- **Deterministic Parity Verification:** Every Gold table in `workspace.defense_mfg` is validated 1:1 against the local analytical pipeline outputs (`make pipeline`), proving transformation integrity across both air-gapped local enclave execution and managed Databricks serverless compute.

---

## Two-Tier Reconciliation: Separating CI Guardrails from Live Enclave Readiness

A common anti-pattern in compliance dashboards is inflating readiness scores by conflating **code-level CI passes** with **full 110-control enclave certification**. This blueprint enforces strict **two-tier reconciliation** across all generated evidence (`generate_security_dossier.py`, `dashboard-data.json`, and `docs/index.html`):

| Governance Layer | What It Proves Continuously | Current Baseline | Why Both Layers Are Required for C3PAO Evidence |
| :--- | :--- | :---: | :--- |
| **Layer 1: CI / Policy-as-Code Gate** | Every IaC, DSC, OPA, sanitization, and Databricks pipeline control encoded in the repository passes automated checks on every commit. | **`100.0%` (`PASSED`)** | Proves **preventive continuous control** — non-compliant infrastructure or missing governance metadata cannot merge into `main`. |
| **Layer 2: Live Enclave Posture (`enclave-cui-prod`)** | Full posture across all **110 NIST SP 800-171 Rev 2 controls**, including physical, personnel, and procedural controls outside Terraform/CI. | **`96.4%` (`106/110` Verified, `4` Active POA&Ms)** | Maintains honest **32 CFR Part 170** visibility into open operational POA&Ms tracked for 180-day closeout. |

---

## ISSM / C3PAO Evidence Collection & Annual Affirmation Checklist

To assemble an objective-evidence package for a C3PAO assessment or annual CMMC Level 2 affirmation from this architecture:

1. **Execute the Deterministic Verification Gate (`make bootstrap && make pipeline && make audit`):**
   - Captures fresh timestamps in `data/gold/SECURITY_COMPLIANCE_DOSSIER.md` and `data/gold/security_compliance_dossier.json`.
   - Confirms `scripts/verify_sanitization.py` passes (RFC-5737 hygiene + 100% NIST SP 800-171 metadata header coverage).
   - Confirms `pytest` suite verifies two-tier score math, Module 05 loopback/hardening invariants, and telemetry schemas.
2. **Export CI/CD Gate Run History:**
   - Retain GitHub Actions execution logs for `.github/workflows/ci-compliance-gate.yml` (showing unbroken `PASS` history across commits and PRs, plus `docs/data/live-telemetry.json` heartbeats).
3. **Snapshot Databricks Unity Catalog Evidence (`workspace.defense_mfg`):**
   - Export Delta table `DESCRIBE HISTORY` and Unity Catalog lineage graphs for `bronze_*`, `silver_enriched_incidents`, and `gold_*` views alongside the SDP update event log.
4. **Reconcile Open Operational POA&Ms (`3.12.2`):**
   - Pair Layer 1 automated dossier outputs with Layer 2 operational POA&M closure evidence (`4` open items) and Module 05 ServiceNow `sc_task` remediation audit trails.
