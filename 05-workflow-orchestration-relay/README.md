# Module 05: Zero-Trust Workflow Orchestration Relay (`05-workflow-orchestration-relay`)

**NIST SP 800-171 Rev 2 Alignment:** `3.1.12` (Remote Access Control), `3.4.2` (Security Configuration Settings), `3.13.1` (Boundary Protection), `3.13.8` (Cryptographic Protection in Transit)  
**ITIL 4 / PMI Governance Outcome:** Event-Driven Incident Remediation, Automated POA&M Escalation, & Closed-Loop Telemetry Routing  
**Enclave Boundary:** `enclave-cui-prod` (`198.51.100.0/24` / `example-mfg.local`)

---

## 1. Operational Problem & Architectural Role

Analytical pipelines (`02-itsm-medallion-telemetry`) and CI/CD compliance gates (`03-policy-as-code-governance`) generate actionable signals, but manual handoffs between compliance telemetry, ServiceNow queues, and program dashboards (`04-program-command-gateway`) reintroduce operational latency.

Module 05 provides a self-hosted, containerized **n8n Workflow Orchestration Relay** hardened for regulated manufacturing enclaves:

1. **Zero Public Attack Surface (`127.0.0.1:5678`):** The container binds exclusively to host loopback inside an isolated Docker bridge network (`enclave_relay_net`). No unencrypted HTTP port is exposed to the facility LAN (`192.0.2.0/24`) or public internet.
2. **Zero-Trust Mesh TLS Termination:** Inbound HTTPS traffic terminates at an encrypted identity-aware mesh proxy (`tailscale serve --bg 5678`), eliminating third-party DNS dependencies, public firewall rules, and rotating tunnel hostnames.
3. **Proxy-Aware Webhook & Session Hardening:** Enforces `N8N_SECURE_COOKIE=true`, `N8N_PROXY_HOPS=1`, `N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS=true`, and filesystem sandboxing (`N8N_RESTRICT_FILE_ACCESS_TO=/files`).

---

## 2. Architecture & Cross-Module Event Flow

```mermaid
flowchart LR
    M2["Module 02<br/>Gold Pareto Telemetry"] -->|Webhook POST| MESH["Zero-Trust Mesh Proxy<br/>TLS 443 (*.ts.net)"]
    M3["Module 03<br/>CMMC Security Dossier"] -->|CI Gate Event| MESH
    MESH -->|127.0.0.1:5678| N8N["Module 05: enclave-n8n-relay<br/>(Docker / enclave_relay_net)"]
    N8N --> VOL["./n8n_data (0600 config)<br/>./local_files (/files sandbox)"]
    N8N -->|REST API| SNOW["ServiceNow ITSM<br/>(sc_task / incident)"]
    N8N -->|Status Push| M4["Module 04<br/>Command Gateway"]
```

---

## 3. Ingress Decision Matrix

| Ingress Pattern | Static Webhook URL | Public Firewall Exposure | DNS Zone Required | Enclave Suitability |
| :--- | :---: | :---: | :---: | :--- |
| **Zero-Trust Mesh Proxy (`tailscale serve`)** | Yes | None (Identity-gated) | No | **Recommended** — Enforces device/identity auth and automatic TLS without external DNS management. |
| **Ephemeral Quick Tunnel (`trycloudflare.com`)** | No (Rotates on restart) | Public internet | No | **Rejected** — Breaking URL rotation invalidates registered ServiceNow and CI/CD webhooks. |
| **Direct Reverse Proxy on LAN IP** | Yes | Internal LAN (`192.0.2.0/24`) | Internal PKI/DNS | **Conditional** — Requires manual certificate lifecycle management and subnet ACLs. |

---

## 4. Deployment & Verification

```bash
# 1. Copy environment template and configure enclave hostname
cp 05-workflow-orchestration-relay/.env.example 05-workflow-orchestration-relay/.env

# 2. Create persistent state and sandboxed file directories
mkdir -p 05-workflow-orchestration-relay/n8n_data 05-workflow-orchestration-relay/local_files

# 3. Validate Compose manifest and launch container on loopback
docker compose -f 05-workflow-orchestration-relay/docker-compose.yml config --quiet
docker compose -f 05-workflow-orchestration-relay/docker-compose.yml up -d

# 4. Verify container health on loopback
curl -sf http://127.0.0.1:5678/healthz

# 5. Bind encrypted mesh ingress proxy
bash 05-workflow-orchestration-relay/scripts/configure-mesh-ingress.sh 5678
```

---

## 5. Outbound Integration Contracts & Reference Workflows

Two sanitized n8n `3.4.1` workflow blueprints are included under `05-workflow-orchestration-relay/workflows/`:

1. **`workflows/ci-gate-webhook-relay.json` (`/webhook/enclave-ci-gate`):**
   Receives post-audit CI compliance payloads, evaluates `status !== 'success'` to set `alertRequired`, constructs a deduplicated ServiceNow `sc_task` escalation payload (`correlation_id: "CMMC-GATE-<RUN_ID>-<COMMIT>"`), and archives the JSON record to `/files/ci-events/`.
2. **`workflows/enclave-inbox-processor.json` (`/files/inbox` folder watcher):**
   Monitors `/files/inbox` via `localFileTrigger` (permitted while `n8n-nodes-base.executeCommand` remains blocked in `NODES_EXCLUDE`), normalizes dropped Gold Pareto or Security Dossier JSON files with `enclave-cui-prod` (`198.51.100.14`) metadata, and writes processed artifacts to `/files/processed/`.

### ServiceNow `sc_task` Escalation Payload (`POST /api/now/table/sc_task`)

```json
{
  "table": "sc_task",
  "assignment_group": "Enclave-SecOps-CUI",
  "cmdb_ci": "enclave-cui-prod",
  "ip_address": "198.51.100.14",
  "correlation_id": "CMMC-GATE-46707239501-b48f0f4",
  "short_description": "[CMMC Level 2 Gate FAILURE] defense-manufacturing-enterprise-blueprint (b48f0f4)",
  "urgency": 1
}
```

### Headless CLI Workflow Import & Activation

```bash
docker exec -u node enclave-n8n-relay n8n import:workflow \
  --input=/files/workflows/ci-gate-webhook-relay.json
docker exec -u node enclave-n8n-relay n8n publish:workflow --id=<WORKFLOW_ID>
```
