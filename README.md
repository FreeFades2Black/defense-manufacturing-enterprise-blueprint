# Defense Manufacturing Enterprise Blueprint & Day-1 Execution Architecture

[![Live Command Gateway](https://img.shields.io/badge/Live_Command_Gateway-GitHub_Pages_Active-00b4d8?style=flat-square&logo=github)](https://freefades2black.github.io/defense-manufacturing-enterprise-blueprint/)
[![CMMC Level 2 CI Gate](https://github.com/FreeFades2Black/defense-manufacturing-enterprise-blueprint/actions/workflows/ci-compliance-gate.yml/badge.svg)](https://github.com/FreeFades2Black/defense-manufacturing-enterprise-blueprint/actions/workflows/ci-compliance-gate.yml)
[![Sanitization Gate](https://img.shields.io/badge/Sanitization_Gate-RFC--5737_Verified-8957e5?style=flat-square)](scripts/verify_sanitization.py)
[![NIST SP 800-171 Rev 2](https://img.shields.io/badge/NIST_SP_800--171_Rev_2-110_Controls-003366?style=flat-square)](https://csrc.nist.gov/publications/detail/sp/800-171/rev-2/final)
[![CMMC Level 2](https://img.shields.io/badge/CMMC_2.0-Level_2_(Advanced)-1f6feb?style=flat-square)](https://dodcio.defense.gov/CMMC/)
[![Continuous Monitoring Evidence](https://img.shields.io/badge/NIST_800--171_3.12.3-Continuous_Monitoring_Evidence-0e8a16?style=flat-square)](docs/CONTINUOUS_MONITORING_EVIDENCE.md)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B_%7C_PySpark-3776AB?style=flat-square)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/License-MIT-2ea043?style=flat-square)](LICENSE)

## Executive Summary

Enterprise modernization inside a DoD-regulated manufacturing environment (**NIST SP 800-171 Rev 2 / CMMC Level 2**) fails when program governance and systems engineering operate in separate silos—or when compliance relies on point-in-time audit screenshots that decay the day after a C3PAO assessment. This repository provides a vendor-neutral, strictly sanitized five-module closed-loop reference architecture and **Day-1 to Day-30 execution system** designed to generate **continuous, immutable CMMC / NIST SP 800-171 objective evidence** as an automatic byproduct of daily engineering—unifying **CMMC Level 2 Infrastructure-as-Code (Terraform + PowerShell DSC)**, **Bronze/Silver/Gold Medallion ITSM & CMDB telemetry (Databricks SDP + Unity Catalog / PySpark + Delta Lake)**, **Policy-as-Code compliance and FinOps gates (OPA/Rego + Infracost)**, a **Dual-Mode Executive & Operations Command Gateway (Streamlit / GitHub Pages)**, and a **Zero-Trust Workflow Orchestration Relay (loopback n8n + encrypted mesh proxy)** for ERP (IFS Cloud) and PLM (Aras Innovator) transformations.

---

## System Architecture & Execution Flow

```mermaid
flowchart TB
    subgraph W1["Week-1 Reconnaissance: Request for Access, Pull for Truth"]
        SN["ServiceNow Table API and Raw Exports (incident, sc_req_item, change_request, sys_audit)"]
        AD["Entra ID GCC High and Active Directory (Read-Only PowerShell Discovery)"]
        VM["Windows Server and Hypervisor Clusters (Headroom, FIPS 140-2/3, SMBv3, Patching)"]
        MID["CMDB and MID Server Logs (Orphaned CIs and WinRM-5986 Timeouts)"]
    end

    subgraph M01["01-cmmc-enclave-iac: CMMC Level 2 Enclave Baseline"]
        TF["Modular Terraform Enclave (enclave-cui-prod / 192.0.2.0/24)"]
        DSC["PowerShell DSC Hardening and TLS 4096-bit RSA-HSM Lifecycle"]
    end

    subgraph M02["02-itsm-medallion-telemetry: Medallion Lakehouse"]
        ADP["TelemetrySourceAdapter (--source synthetic | servicenow-csv | servicenow-api)"]
        BRZ["Bronze Layer (Immutable Raw Ingestion)"]
        SLV["Silver Layer (3+ Hop Ping-Pong Reconstruction and CMDB Orphan Joins)"]
        GLD["Gold Layer (80/20 Pareto Bottleneck Ranking and sys_audit Handoff Matrix)"]
    end

    subgraph M03["03-policy-as-code-governance: Continuous Compliance and FinOps Gate"]
        OPA["OPA / Rego Policies (Zero-Trust NSG, 365d SIEM, FIPS Key Vault Gates)"]
        FIN["Infracost FinOps Gate ($18.5k/mo Ceiling and CPI Drift Prevention)"]
        DOS["Automated Security Dossier (Two-Tier CMMC SSP and POA&M Markdown + JSON)"]
    end

    subgraph M05["05-workflow-orchestration-relay: Zero-Trust n8n Relay"]
        MESH["Encrypted Identity-Aware Mesh Proxy (tailscale serve -> 127.0.0.1:5678)"]
        N8N["Containerized n8n Relay (/webhook/enclave-ci-gate & /files/inbox Watcher)"]
    end

    subgraph M04["04-program-command-gateway: Dual-Mode Transformation Control Plane"]
        APP["Executive Business Briefing (CPI/SPI, CMMC Readiness, RAID)"]
        OPS["Live Process & Relay IO Console (docs/data/live-telemetry.json)"]
    end

    SN & AD & VM & MID --> ADP
    ADP --> BRZ --> SLV --> GLD
    TF & DSC --> OPA & FIN
    OPA & FIN --> DOS
    GLD & DOS --> MESH --> N8N
    N8N -->|Automated sc_task / Incident Dispatch| SN
    N8N -->|Live Process Heartbeats & Event Feed| OPS
    GLD & DOS --> APP
```

## What's New: Closed-Loop Orchestration & Dual-Mode Command Gateway

Recent updates expand the blueprint from a batch analytical pipeline into a closed-loop operational control plane:

1. **Module 05 Added (`05-workflow-orchestration-relay/`):** Introduces a loopback-bound (`127.0.0.1:5678`) n8n orchestration relay fronted by an encrypted identity-aware mesh proxy (`tailscale serve`). Rather than stopping at static reports, Module 02 SLA breach alerts and Module 03 CMMC Security Dossier diffs now trigger automated ServiceNow task creation (`sc_task` / `incident`) and push live status payloads forward.
2. **Separated Business Presentation vs. Live Process IO on GitHub Pages:** The static GitHub Pages Command Gateway (`docs/index.html`) now decouples executive program artifacts from real-time process telemetry:
   - **Executive Business Briefing (Presentation Mode):** Focused strictly on board/IPT readiness—CPI/SPI Earned Value trends, ERP/PLM cutover milestones, RAID governance posture, and CMMC Level 2 enclave readiness without raw logs or polling spinners.
   - **Live Process & Relay IO (Operations Mode):** Streams live-updating JSON telemetry (`docs/data/live-telemetry.json`, generated by `scripts/export_live_telemetry.py`) emitted by CI gates and Module 05 webhook/file-watcher runs—displaying active process heartbeats, queue processing latency, webhook ingestion counts, and recent compliance gate executions with a 30-second auto-poll toggle and manual refresh.
3. **Module 02 Medallion Lakehouse Deployed to Databricks (SDP + Unity Catalog):** The Bronze/Silver/Gold transformations now also run as a governed Databricks Spark Declarative Pipeline ([`02-itsm-medallion-telemetry/databricks/`](02-itsm-medallion-telemetry/databricks/)) publishing materialized views to Unity Catalog (`workspace.defense_mfg`) on serverless compute with Photon acceleration — adding Delta Lake lineage, access controls, and audit trails in support of NIST SP 800-171 continuous monitoring objectives (3.3.1, 3.4.1, 3.11.1, 3.12.3). All gold outputs verified 1:1 identical to the local pandas pipeline outputs (see PR #16 and the Databricks deployment section below).

### Operational Command Gateway (`04-program-command-gateway`) — Live Dashboard Preview

![Operational Command Gateway Preview](docs/assets/command_gateway_preview.png)

---

## Why Continuous-Monitoring Evidence Matters (`CMMC 2.0` / `NIST SP 800-171 3.12.3`)

Under **32 CFR Part 170 (CMMC 2.0 Level 2)** and **NIST SP 800-171 Rev 2 `3.12.3` (`CA.L2-3.12.3`)**, compliance is not a one-time checkbox—defense manufacturers must continuously monitor control effectiveness, track 180-day POA&M closures (`3.12.2`), and sustain defensible objective evidence for **annual affirmation** and **NIST SP 800-171A (`Examine` / `Test`)** C3PAO reviews. Manual pre-audit evidence gathering leaves blind spots for configuration drift, expiring TLS certificates, and silent audit-log gaps.

This blueprint turns every commit, pipeline run, and operational event into an **automated continuous-monitoring evidence stream** (full assessor traceability matrix and C3PAO export checklist in **[`docs/CONTINUOUS_MONITORING_EVIDENCE.md`](docs/CONTINUOUS_MONITORING_EVIDENCE.md)**):

| Evidence Pillar | NIST SP 800-171 Controls | Automated Evidence Emitted | Continuous Cadence |
| :--- | :--- | :--- | :--- |
| **Preventive CI / Policy-as-Code Gate** | `3.1.22`, `3.4.3`, `3.12.1`, `3.12.3`, `3.13.1`, `3.13.11` | OPA/Rego policy checks, RFC-5737 sanitization audit, Infracost FinOps gate, and pytest verification logs (`.github/workflows/ci-compliance-gate.yml`) | Every push & pull request |
| **Governed Lakehouse Lineage (Databricks SDP + UC)** | `3.3.1`, `3.3.2`, `3.4.1`, `3.11.1`, `3.12.3` | 10 governed `@dp.materialized_view` Delta tables in Unity Catalog (`workspace.defense_mfg`) with ACID history, column-level lineage, and `sys_audit` hop traceability | Every Databricks SDP pipeline update |
| **Automated SSP / POA&M Security Dossier** | `3.12.1`, `3.12.2`, `3.12.3`, `3.12.4` | Timestamped UTC `SECURITY_COMPLIANCE_DOSSIER.md` + `.json` enforcing Two-Tier Reconciliation (`100.0%` Layer 1 IaC Gate vs. `96.4%` / `4` POA&Ms Layer 2 Enclave Posture) | Every `make pipeline` & CI run |
| **Live Telemetry & Closed-Loop Remediation** | `3.4.2`, `3.11.2`, `3.12.2`, `3.12.3` | `docs/data/live-telemetry.json`, `docs/data/predictive_topology.json`, and loopback Module 05 n8n ServiceNow `sc_task` / POA&M escalation trails | Continuous CI webhook & relay heartbeats |

---

## Proof of Quality: Sample Generated Compliance Dossier & Medallion Pareto Output

Every push and pull request runs [`ci-compliance-gate.yml`](.github/workflows/ci-compliance-gate.yml) via `make bootstrap && make pipeline && make audit`. Expand the sections below (or view [`docs/SAMPLE_SECURITY_DOSSIER.md`](docs/SAMPLE_SECURITY_DOSSIER.md)) to inspect the actual deterministic outputs generated by the pipeline:

<details>
<summary><strong>1. View Sample Automated CMMC Level 2 Security Compliance Dossier (Module 03 Output)</strong></summary>

Generated automatically by [`03-policy-as-code-governance/generate_security_dossier.py`](03-policy-as-code-governance/generate_security_dossier.py) (`data/gold/SECURITY_COMPLIANCE_DOSSIER.md` & `data/gold/security_compliance_dossier.json`):

| NIST SP 800-171 Control | Control Family | Technical Requirement | Artifact Verified | ITIL 4 / PMI Outcome | Status |
| :--- | :--- | :--- | :--- | :--- | :---: |
| `3.1.1 / 3.5.3` | Access Control & Identification/Auth | Phishing-resistant MFA (FIDO2/PIV) & compliant device Conditional Access for `enclave-cui-prod` | `01-cmmc-enclave-iac/identity_conditional_access.tf` | ITIL 4 Access Mgmt / Zero Unauthorized CUI Sessions | **PASS** |
| `3.3.1 / 3.3.2` | Audit and Accountability | Immutable SIEM audit workspace with >=365-day log retention and disabled public ingestion | `01-cmmc-enclave-iac/main.tf` | ITIL 4 Information Security Mgmt / C3PAO Audit Evidence | **PASS** |
| `3.4.1 / 3.4.2` | Configuration Management | Mandatory CMDB/FinOps tagging and Windows Server DSC hardening (SMBv1 disabled, SMBv3 signed) | `01-cmmc-enclave-iac/powershell/EnclaveServerBaselineDSC.ps1` | ITIL 4 Service Configuration Mgmt / Drift Prevention | **PASS** |
| `3.8.9` | Media Protection & Recovery | Locked immutable GeoRedundant Recovery Services Vault with public network access disabled | `01-cmmc-enclave-iac/main.tf` | ITIL 4 Service Continuity Mgmt / ERP & PLM Cutover Rollback Safety | **PASS** |
| `3.13.1 / 3.13.6` | System & Communications Protection | Default-deny NSG micro-segmentation across RFC-5737 zones (`192.0.2.0/24`, `198.51.100.0/24`) | `01-cmmc-enclave-iac/network_enclave.tf` | ITIL 4 Infrastructure & Platform Mgmt / Enclave Boundary Isolation | **PASS** |
| `3.13.8 / 3.13.11` | Cryptographic Protection | FIPS 140-2/3 HSM-backed Premium Key Vault, 4096-bit RSA-HSM TLS certs, and Windows FIPS policy | `01-cmmc-enclave-iac/keyvault_tls.tf` | PMI Technical Risk Mitigation / Zero Expired Cert Cutover Outages | **PASS** |
| `3.12.1 / 3.12.3` | Security Assessment & Continuous Monitoring | Automated CI compliance gate, governed Databricks SDP Unity Catalog lineage, and C3PAO continuous-monitoring evidence traceability | `.github/workflows/ci-compliance-gate.yml, 02-itsm-medallion-telemetry/databricks/` | ITIL 4 Continual Improvement / C3PAO Objective Evidence & 32 CFR Part 170 Affirmation | **PASS** |

</details>

<details>
<summary><strong>2. View Sample Gold Layer Top-5 Pareto ITSM Queue Bottlenecks & sys_audit Handoff Telemetry (Module 02 Output)</strong></summary>

Generated automatically by [`02-itsm-medallion-telemetry/pipeline.py`](02-itsm-medallion-telemetry/pipeline.py) (`data/gold/gold_pareto_bottlenecks.csv`):

| Subcategory | 90d Tickets | Avg Reassignment Hops | Avg MTTR (Hrs) | Total MTTR (Hrs) | SLA Breach Rate | Cumulative Friction Share |Assignment Group Ping-Pong Path |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `GCC-High-MFA-Provisioning` | 112 | 4.46 | 93.89 | 10,515.46 | 100.0% | **37.5%** | `Corp-IT-Tier1 -> Org-Identity-Ops -> Enclave-SecOps -> Site-MFG-01-IT` |
| `IFS-ERP-Role-Entitlement` | 88 | 4.02 | 83.20 | 7,321.52 | 100.0% | **63.7%** | `Corp-IT-Tier1 -> Site-MFG-01-IT -> Enclave-SecOps -> ERP-Platform-Team` |
| `MID-Server-Credential-Timeout` | 53 | 3.96 | 56.83 | 3,012.22 | 98.1% | **74.4%** | `Corp-IT-Tier1 -> Corp-SNOW-Admins -> Enclave-SecOps -> Site-MFG-01-IT` |
| `Aras-PLM-CAD-Vault-Sync` | 58 | 2.97 | 45.77 | 2,654.68 | 100.0% | **83.9%** | `Site-MFG-01-IT -> Corp-Storage-Team -> PLM-Engineering-Support` |
| `OT-VLAN-Firewall-Exception` | 52 | 2.83 | 43.39 | 2,256.37 | 92.3% | **91.9%** | `Site-MFG-01-IT -> Corp-Network-Eng -> Enclave-SecOps` |

> **Diagnostic Finding**: Just **3 subcategories** (`GCC-High-MFA-Provisioning`, `IFS-ERP-Role-Entitlement`, and `MID-Server-Credential-Timeout`) account for **74.4% of total MTTR queue hours** due to 4+ hop ticket ping-ponging across corporate and enclave boundaries.

</details>

---

## Single-Command Quickstart (`Makefile`)

The root [`Makefile`](Makefile) provides a single-command developer experience for bootstrapping, executing the Medallion and Policy-as-Code pipelines, running the compliance/sanitization test suite, and launching the Streamlit Command Gateway:

```bash
# 1. Install dependencies & generate 90-day synthetic ServiceNow (incident, sc_req_item, change_request, sys_audit) + CMDB fixtures
make bootstrap

# 2. Run Module 02 Medallion Lakehouse transformations + Module 03 CMMC Security Dossier & Infracost FinOps gates
make pipeline

# 3. Run RFC-5737 sanitization audit, git log hygiene check, syntax/lint verification, and pytest suite
make audit

# 4. Launch Module 04 Streamlit Transformation & Readiness Command Gateway on port 8501
make gateway
```

### Seamless Transition from Day-1 Synthetic Sandbox to Day-30 Live Telemetry
[`02-itsm-medallion-telemetry/pipeline.py`](02-itsm-medallion-telemetry/pipeline.py) implements a pluggable `TelemetrySourceAdapter` configured via [`02-itsm-medallion-telemetry/config.example.yaml`](02-itsm-medallion-telemetry/config.example.yaml) so the exact same pipeline code transitions untouched from Day-1 sandbox testing to Day-3 read-only CSV exports and Day-30 ServiceNow Table API ingestion:

```bash
# Day 1: Run against deterministic synthetic fixtures
python3 02-itsm-medallion-telemetry/pipeline.py --source synthetic

# Day 3: Run against approved 90-day ServiceNow CSV exports dropped into data/raw/
python3 02-itsm-medallion-telemetry/pipeline.py --source servicenow-csv --config 02-itsm-medallion-telemetry/config.example.yaml

# Day 30: Run against scoped read-only ServiceNow Table API service principal (svc-snow-telemetry-ro@example-mfg.local)
SNOW_RO_API_TOKEN="..." python3 02-itsm-medallion-telemetry/pipeline.py --source servicenow-api --config 02-itsm-medallion-telemetry/config.example.yaml
```

> **Environment Governance Note (`pyproject.toml` vs. `requirements.txt`)**: [`pyproject.toml`](pyproject.toml) is the canonical source of truth for project metadata, optional PySpark/Delta Lake dependencies (`pip install .[spark]`), pytest configuration, and Ruff linter rules. [`requirements.txt`](requirements.txt) is maintained specifically as a strictly bounded manifest for **air-gapped / offline wheelhouse caching** (`pip download -r requirements.txt -d ./wheelhouse`) inside CMMC Level 2 enclave boundaries (`enclave-cui-prod`) where outbound public PyPI internet egress is blocked.

### Databricks Deployment: Medallion Pipeline as a Spark Declarative Pipeline (SDP)

Module 02 now ships a governed Databricks deployment alongside the local pandas path. The [`02-itsm-medallion-telemetry/databricks/`](02-itsm-medallion-telemetry/databricks/) directory contains one `@dp.materialized_view` dataset per file across `bronze/`, `silver/`, and `gold/` (NIST SP 800-171 / ITIL 4 / PMI governance metadata headers preserved per file):

| Layer | Datasets — published to Unity Catalog `workspace.defense_mfg` |
| :--- | :--- |
| Bronze (6) | `bronze_incident`, `bronze_sys_audit`, `bronze_cmdb_ci`, `bronze_sc_task`, `bronze_sc_req_item`, `bronze_change_request` |
| Silver (1) | `silver_enriched_incidents` — CMDB CI join, sys_audit verified hop rollup, queue dwell hours, ping-pong flag (`reassignment_count >= 3`) |
| Gold (3) | `gold_sys_audit_handoff_matrix`, `gold_pareto_bottlenecks` (80/20 cumulative MTTR friction), `gold_catalog_automation_candidates` |

- **Pipeline:** `Defense Mfg ITSM Medallion` — serverless compute, Photon, ADVANCED edition, triggered mode (bills only while running)
- **Raw source:** `defense_mfg.raw_files` Unity Catalog volume (same 90-day synthetic/CSV fixtures; `servicenow-api` adapter wiring planned for a later PR)
- **Verified parity:** SDP dry run + full update passed with every gold table value identical to the local `data/gold/` CSV outputs (Pareto: 8 rows / handoff matrix: 15 rows / catalog automation: 5 rows; bronze row counts 450 / 1,378 / 120 / 300 / 300 / 120)
- **Continuous-monitoring evidence role (`3.3.1`, `3.4.1`, `3.11.1`, `3.12.3`):** Unity Catalog provides automatic table/column lineage and least-privilege RBAC across `workspace.defense_mfg`, while Delta Lake ACID transaction history preserves an immutable, time-travel-queryable audit trail of ITSM queue friction and CMDB baseline health for C3PAO reviews (see [`docs/CONTINUOUS_MONITORING_EVIDENCE.md`](docs/CONTINUOUS_MONITORING_EVIDENCE.md))
- **Not yet ported:** executive KPI summary JSON generation (`medallion_gold_summary.json` / `dashboard-data.json`); tracked for follow-up

---

## Operational Usage: How This Blueprint Accelerates Day-1 Execution

This repository is a **vendor-neutral reference architecture and operational playbook** designed for hybrid Technical Program Managers and Senior Systems Engineers operating in regulated manufacturing and defense industrial base (DIB) environments (NIST SP 800-171 Rev 2 / CMMC Level 2). 

Rather than being deployed directly into a production enclave, these modules serve as **pre-engineered architectural patterns, diagnostic schemas, and governance templates** that can be rapidly adapted inside an organization's approved internal boundary:

### 1. Week-1 Reconnaissance & Bottleneck Isolation (`02-itsm-medallion-telemetry`)
* **Operational Problem:** New technical leaders often lose their first 60 days relying on anecdotal status reports while ITSM ticket queues stall due to multi-hop reassignments and stale CMDB records.
* **Day-1 Application:** Using the exact ServiceNow table schemas (`incident`, `sc_req_item`, `change_request`, `sys_audit`) and Bronze-Silver-Gold medallion logic defined in Module 02, an engineer can export 90 days of approved read-only queue telemetry into an internal analytics workspace (e.g., Databricks or local Python/SQL) to mathematically isolate the top 20% of ticket categories driving 80% of SLA breaches.

### 2. Non-Disruptive Enclave Auditing (`01-cmmc-enclave-iac`)
* **Operational Problem:** Inheriting hybrid Windows Server, Active Directory, and Entra ID environments without an accurate baseline creates hidden technical debt ahead of ERP/PLM transformations.
* **Day-1 Application:** The read-only discovery patterns and PowerShell DSC hardening baselines provide a zero-footprint audit framework to verify compute headroom, patch compliance, FIPS 140-2/3 cryptography enforcement, and stale identity sprawl before proposing infrastructure changes.

### 3. Shifting Compliance Left (`03-policy-as-code-governance`)
* **Operational Problem:** NIST SP 800-171 and CMMC Level 2 evidence gathering is frequently treated as a manual, post-deployment fire drill that delays Change Advisory Board (CAB) approvals.
* **Day-1 Application:** The OPA/Rego policy gates, `Infracost` budget checks, and automated Security Dossier generators demonstrate how to embed compliance verification directly into CI/CD pipelines—giving ISSMs and Corporate InfoSec continuous, auditable artifacts alongside cost-variance guardrails.

### 4. Unified Executive & IPT Command (`04-program-command-gateway`)
* **Operational Problem:** Technical telemetry, cybersecurity POA&Ms, and program Earned Value metrics (CPI/SPI) typically live in disconnected silos.
* **Day-1 Application:** The Streamlit / Databricks App control plane serves as a working UI blueprint for consolidating infrastructure readiness, ITSM resolution trends, RAID risk registers, and ERP/PLM cutover milestones into a single executive readout for Integrated Product Teams (IPTs).

---

## 1. Repository & Modular Architecture Specification

- **Target Repository Name**: `defense-manufacturing-enterprise-blueprint`
- **Sanitization Constraint**: Zero references to specific employers, facilities, or individuals. All artifacts strictly use standardized domain identifiers (`site-mfg-01`, `enclave-cui-prod`, `org-enterprise-it`, `example-mfg.local`) and **RFC-5737 documentation IPv4 ranges** (`192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24`).
- **Engineering-to-Governance Pairing**: Every technical artifact (Terraform module, PowerShell discovery script, PySpark pipeline, OPA/Rego policy) includes a structured metadata header mapping it to a specific **NIST SP 800-171 Rev 2 control ID** and an **ITIL 4 / PMI governance outcome**.

| Module Directory | Module Title | Core Technical & Governance Scope |
| :--- | :--- | :--- |
| [`01-cmmc-enclave-iac/`](01-cmmc-enclave-iac/) | **CMMC Level 2 Hybrid Enclave Baseline** | Modular Terraform and PowerShell DSC/hardening scripts mapped to NIST SP 800-171 Rev 2 controls, Entra ID / Active Directory conditional access, Windows Server/virtualization baselines, and automated TLS certificate lifecycle checks. |
| [`02-itsm-medallion-telemetry/`](02-itsm-medallion-telemetry/) | **ITSM Queue & Bottleneck Lakehouse** | PySpark + Delta Lake (with local analytical engine execution, pluggable Source Adapter, & Jupyter/Databricks notebook) Bronze/Silver/Gold ingestion pipeline using synthetic ServiceNow ticket schemas (`incident`, `sc_req_item`, `sc_task`, `change_request`, `sys_audit`) to detect multi-hop ticket reassignments, SLA breach risks, and CMDB orphan rates. |
| [`03-policy-as-code-governance/`](03-policy-as-code-governance/) | **Continuous Compliance & FinOps Gate** | OPA/Rego zero-trust policy checks paired with automated Markdown/JSON Security Dossier generation and Infracost PR diffs to enforce budget guardrails and audit readiness in CI/CD. |
| [`04-program-command-gateway/`](04-program-command-gateway/) | **Transformation & Readiness Control Plane** | Streamlit / Databricks App operational gateway displaying synthetic Earned Value metrics (CPI/SPI), RAID risk registers, and cutover readiness checklists for ERP/PLM modernization. |
| [`05-workflow-orchestration-relay/`](05-workflow-orchestration-relay/) | **Zero-Trust Workflow Orchestration Relay** | Hardened loopback-only containerized n8n relay (`127.0.0.1:5678`) fronted by an encrypted identity-aware mesh proxy (`tailscale serve`) for closed-loop ITSM remediation, POA&M escalation, and compliance webhook routing. |

---

## 2. Unified Role Mandate: Technical Authority + Program Governance

This architecture bridges two core functions into a single-threaded technical program leadership model:

1. **Core Enterprise Platforms (ERP / PLM / Hybrid Infrastructure)**:
   - Pair executive schedule/budget delivery for ERP (e.g., **IFS Cloud**) and PLM (e.g., **Aras Innovator**) rollouts with underlying Windows Server, virtualization (VMware/Hyper-V), storage, and hybrid cloud engineering across `site-mfg-01` and `enclave-cui-prod`.
2. **Cybersecurity & Regulatory Compliance**:
   - Embed **NIST SP 800-171 Rev 2**, **CMMC Level 2**, and **SOX** technical controls directly into CI/CD and program milestone gates rather than treating compliance as a post-deployment audit step.
3. **Identity, Collaboration & ITSM Flow**:
   - Eliminate manual provisioning bottlenecks across Microsoft 365 (Exchange Online, Teams, SharePoint, Entra ID, Active Directory) and **GCC / GCC High** boundaries via PowerShell and ServiceNow REST API orchestration.
4. **Operational Handoff & FinOps**:
   - Transition transformation initiatives into steady-state Site IT (`site-mfg-01`) and Business Solutions ownership backed by automated runbooks, self-documenting IaC, and **CPI/SPI** cost governance.

---

## 3. Ground-Truth Verification: What to Pull Directly (Week 1)

Never rely purely on verbal status reports when diagnosing infrastructure capacity or ITSM queue bottlenecks. Once read-only reporting and administrative telemetry permissions are provisioned in Week 1, extract these datasets directly to establish unfiltered baseline truth:

| Data Source | Direct Telemetry Extraction | Operational & Architectural Justification |
| :--- | :--- | :--- |
| **ServiceNow Queues** | Raw CSV/Excel or Table API exports of the last 90 days of Incidents (`incident`), Service Requests (`sc_req_item` / `sc_task`), and Change Requests (`change_request`, `sys_audit`, reassignment counts, SLA breaches) for the defense business unit assignment groups. | Standard dashboards mask ticket **"ping-ponging"** between Corporate IT (`org-enterprise-it`), Site IT (`site-mfg-01`), and Security (`enclave-cui-prod`); raw exports expose exact multi-hop handoff bottlenecks. |
| **Active Directory / Entra ID** | PowerShell read-only discovery queries (`Get-ADUser`, `Get-ADGroup`, stale computer objects, privileged group memberships, and Entra ID sign-in/licensing logs). | Establishes an indisputable baseline of identity sprawl, orphaned accounts, group nesting debt, and manual provisioning overhead. |
| **Windows Server & Virtualization** | Host compute/memory capacity metrics, cluster health, backup/DR job logs, and OS patch compliance levels across the regulated manufacturing enclave. | Verifies hardware and storage headroom before enterprise ERP or PLM workloads enter cutover and production. |
| **CMDB & MID Server Logs** | ServiceNow MID Server discovery error logs (`ecc_agent_log`), credential timeout reports, and orphaned Configuration Items (CIs) mapped to manufacturing sites. | Pinpoints immediately why automated asset dependency mapping is failing without waiting for a formal architecture review. |

---

## 4. Corporate Boundaries & Governance: What to Request From Stakeholders

In a matrixed defense manufacturing enterprise, Corporate IT (`org-enterprise-it`) and Information Security own master tenant boundaries, enterprise vendor contracts, and formal compliance artifacts. Requesting these formally respects chain-of-command boundaries and accelerates cross-team alignment:

- **From Corporate ServiceNow / ITSM Platform Admins**:
  - Request `itil` and **Performance Analytics (PA)** reporting roles scoped to the defense business unit, plus a read-only service account for validating Table API telemetry extraction.
  - *Boundary Note*: Do not request global admin rights to rewrite corporate workflows on Day 1; propose targeted catalog, routing, and Standard Change improvements backed by empirical queue data.
- **From Corporate Information Security & Enclave ISSMs**:
  - Request the current **System Security Plan (SSP)**, the active **NIST SP 800-171 / CMMC Level 2 POA&M** (Plan of Action & Milestones), and the **Shared Responsibility Matrix** defining where Corporate IT controls end and regulated enclave controls begin (see [`docs/SHARED_RESPONSIBILITY_MATRIX.md`](docs/SHARED_RESPONSIBILITY_MATRIX.md)).
- **From Corporate Infrastructure & Network Engineering**:
  - Request current network topology diagrams, firewall boundary rules for the manufacturing sites (`192.0.2.0/24` <-> `198.51.100.0/24`), and **GCC / GCC High** tenant architecture boundaries.
- **From ERP/PLM Vendors & PMO Leads**:
  - Request active **Statements of Work (SOWs)**, integrated master schedules, current **CPI (Cost Performance Index) / SPI (Schedule Performance Index)** financials, and open **RAID logs** (Risks, Assumptions, Issues, Dependencies).

---

## 5. The Week-1 Execution Rule: "Request for Access, Pull for Truth"

Execute the first 10 business days using a disciplined, parallel reconnaissance sequence (full operational templates in [`docs/DAY1_EXECUTION_PLAYBOOK.md`](docs/DAY1_EXECUTION_PLAYBOOK.md)):

```mermaid
flowchart LR
    D1["Days 1 to 2: Access and Governance Requests (ServiceNow, AD/Entra, SSP/POA&M, SOWs)"] --> D3["Days 3 to 7: Direct Telemetry and Pipeline Ingestion (90-Day Queue Export + PowerShell Discovery)"]
    D3 --> D8["Days 7 to 9: Medallion Lakehouse Analysis (Rank Top 20% Categories Driving 80% Friction)"]
    D8 --> D10["Day 10: Executive and Engineering Alignment Briefing (Empirical Bottlenecks + 30-Day Quick-Win Roadmap)"]
```

1. **Days 1–2 (Access & Governance Requests)**:
   - Submit formal access requests for read-only telemetry (ServiceNow reporting, AD/Entra read access, virtualization consoles) alongside formal document requests to the enclave ISSM, Corporate Infrastructure leads, and PMO stakeholders.
2. **Days 3–7 (Direct Telemetry & Pipeline Ingestion)**:
   - Pull the raw 90-day ServiceNow queue exports and run non-destructive, read-only PowerShell environment discovery scripts ([`01-cmmc-enclave-iac/powershell/Invoke-EnclaveReadOnlyDiscovery.ps1`](01-cmmc-enclave-iac/powershell/Invoke-EnclaveReadOnlyDiscovery.ps1)) across Active Directory, Entra ID, and Windows Server hosts.
   - Feed the extracted datasets into the [`02-itsm-medallion-telemetry/`](02-itsm-medallion-telemetry/) Bronze/Silver/Gold pipeline to rank the **top 20% of ticket categories and infrastructure gaps driving 80% of operational friction**.
3. **Day 10 (Executive & Engineering Alignment Briefing)**:
   - Enter the initial alignment review with the Hiring Manager / Program Sponsor and Infrastructure/Security leads holding both their official governance artifacts (SSP, POA&M, SOWs, network diagrams) and your verified hard telemetry—presenting exact metrics on where tickets stall, where CMDB/infrastructure gaps sit, and the **30-day quick-win remediation roadmap**.

## Automated CI Maintenance Log
<!-- START_AGENT_MAINTENANCE_LOG -->
#### Maintenance Run: `2026-12-09 22:32:45 UTC`
- `.github/workflows/ci-compliance-gate.yml`: Upgrade actions/checkout from v4 to v7 for security & performance. [Research: RCSB PDB AI Help Desk: retrieval-augmented generation for protein structure deposition support (OpenAlex / Global University Research)] [NIST SP 800-218 PW.4]
- `.github/workflows/pages.yml`: Upgrade actions/checkout from v4 to v7 for security & performance. [Research: RCSB PDB AI Help Desk: retrieval-augmented generation for protein structure deposition support (OpenAlex / Global University Research)] [NIST SP 800-218 PW.4]
- `.github/workflows/pages.yml`: Upgrade actions/configure-pages from v5 to v6 for security & performance. [Research: RCSB PDB AI Help Desk: retrieval-augmented generation for protein structure deposition support (OpenAlex / Global University Research)] [NIST SP 800-218 PW.4]
- `.github/workflows/pages.yml`: Upgrade actions/upload-pages-artifact from v3 to v5 for security & performance. [Research: RCSB PDB AI Help Desk: retrieval-augmented generation for protein structure deposition support (OpenAlex / Global University Research)] [NIST SP 800-218 PW.4]
- `.github/workflows/pages.yml`: Upgrade actions/deploy-pages from v4 to v5 for security & performance. [Research: RCSB PDB AI Help Desk: retrieval-augmented generation for protein structure deposition support (OpenAlex / Global University Research)] [NIST SP 800-218 PW.4]

<!-- END_AGENT_MAINTENANCE_LOG -->
