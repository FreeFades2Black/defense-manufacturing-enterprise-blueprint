#!/usr/bin/env python3
"""
================================================================================
METADATA HEADER: ENGINEERING & GOVERNANCE ALIGNMENT
Artifact:        scripts/export_predictive_topology.py
Domain Scope:    site-mfg-01 | enclave-cui-prod | org-enterprise-it
NIST SP 800-171: 3.12.1 (Security Control Assessment), 3.12.2 (Plan of Action
                 and Milestones), 3.12.3 (Continuous Monitoring)
ITIL 4 / PMI:    ITIL 4 Risk Management & Continual Improvement |
                 PMI Quantitative Predictive Risk & Readiness Modeling
================================================================================

Predictive Risk & Compliance Topology Exporter (`docs/data/predictive_topology.json`)
for the Module 04 / GitHub Pages Command Gateway 3D WebGL visualization tab.

Reads reconciled gold compliance, medallion ITSM, and FinOps artifacts from
`data/gold/` and produces a deterministic, RFC-5737 sanitized neural topology
payload with DFARS 1-/3-/5-point control weighting, named NIST SP 800-171 / ERP
nodes, and three calibrated executive simulation scenarios.
"""

from __future__ import annotations

import argparse
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
GOLD_DIR = REPO_ROOT / "data" / "gold"
DEFAULT_OUTPUT_PATH = REPO_ROOT / "docs" / "data" / "predictive_topology.json"

LAYER_SIZES = [4, 6, 4, 3]

LAYER_LABELS = [
    "Enclave & ERP Telemetry",
    "NIST 800-171 Control Families",
    "Risk Propagation Vectors",
    "Predictive Mission & Audit Risk",
]

NODE_LABELS: List[List[Dict[str, str]]] = [
    [
        {
            "id": "SIG-IAC",
            "label": "IaC / OPA Pass Rate",
            "role": "Input Signal",
            "nist": "3.4.2",
            "artifact": "03-policy-as-code-governance/policies/cmmc_enclave_guardrails.rego",
            "detail": "Layer 1 declarative Terraform, DSC, and OPA/Rego policy pass rate.",
            "why": "Measures baseline Terraform, Windows DSC, and OPA hardening before enclave deployment. Drops here immediately predict configuration drift across enclave-cui-prod.",
        },
        {
            "id": "SIG-POAM",
            "label": "ServiceNow Open POA&Ms",
            "role": "Input Signal",
            "nist": "3.12.2",
            "artifact": "data/gold/security_compliance_dossier.json",
            "detail": "Normalized pressure from active 180-day CMMC Level 2 POA&M remediation items.",
            "why": "Tracks active NIST SP 800-171 remediation tickets aging toward the mandatory 180-day CMMC conditional certification window.",
        },
        {
            "id": "SIG-CMDB",
            "label": "CMDB & Asset Drift",
            "role": "Input Signal",
            "nist": "3.4.1",
            "artifact": "data/gold/medallion_gold_summary.json",
            "detail": "ServiceNow MID Server orphan CI ratio and configuration baseline drift.",
            "why": "Flags unmapped manufacturing endpoints and asset traceability gaps across site-mfg-01 that create blind spots during C3PAO audits and ERP cutover.",
        },
        {
            "id": "SIG-ITSM",
            "label": "ITSM / ERP Queue Drag",
            "role": "Input Signal",
            "nist": "3.12.3",
            "artifact": "data/gold/gold_pareto_bottlenecks.csv",
            "detail": "90-day multi-hop ticket handoff drag and ERP/PLM cutover queue load.",
            "why": "Detects multi-hop ServiceNow handoff bottlenecks and Medallion telemetry friction that slow ERP/PLM role provisioning and shop-floor release readiness.",
        },
    ],
    [
        {
            "id": "AC.L2-3.1.1",
            "label": "Access Control (5-pt)",
            "role": "Control Family",
            "nist": "3.1.1",
            "artifact": "01-cmmc-enclave-iac/identity_conditional_access.tf",
            "detail": "DFARS 5-point control family governing CUI access authorization and least privilege.",
            "why": "Carries maximum 5-point DFARS SPRS deduction weight; unmitigated access control gaps directly jeopardize CMMC Level 2 authorization.",
        },
        {
            "id": "IA.L2-3.5.3",
            "label": "Phishing-Resistant MFA (5-pt)",
            "role": "Control Family",
            "nist": "3.5.3",
            "artifact": "01-cmmc-enclave-iac/identity_conditional_access.tf",
            "detail": "DFARS 5-point control family enforcing FIDO2/PIV MFA for enclave-cui-prod.",
            "why": "Carries maximum 5-point DFARS weight; enforces FIDO2/PIV authentication for privileged enclave admins so identity compromise cannot expose CUI.",
        },
        {
            "id": "CM.L2-3.4.2",
            "label": "Config Mgmt Baseline (3-pt)",
            "role": "Control Family",
            "nist": "3.4.2",
            "artifact": "01-cmmc-enclave-iac/powershell/EnclaveServerBaselineDSC.ps1",
            "detail": "DFARS 3-point control family enforcing DSC server baselines and CMDB tagging.",
            "why": "Links IaC/DSC drift and CMDB orphan CIs directly to unauthorized server baseline changes across site-mfg-01 production workloads.",
        },
        {
            "id": "AU.L2-3.3.1",
            "label": "Immutable Audit Logs (3-pt)",
            "role": "Control Family",
            "nist": "3.3.1",
            "artifact": "01-cmmc-enclave-iac/main.tf",
            "detail": "DFARS 3-point control family ensuring 365-day SIEM retention and log review.",
            "why": "Protects immutable 365-day C3PAO audit evidence; ingestion delays or policy drift weaken forensic traceability across enclave boundaries.",
        },
        {
            "id": "SC.L2-3.13.1",
            "label": "Enclave Boundary & FIPS (5-pt)",
            "role": "Control Family",
            "nist": "3.13.1",
            "artifact": "01-cmmc-enclave-iac/network_enclave.tf",
            "detail": "DFARS 5-point boundary micro-segmentation (198.51.100.0/24) and FIPS 140-2/3 HSM.",
            "why": "Carries 5-point DFARS weight; enforces default-deny NSG micro-segmentation and FIPS 140-2/3 cryptography to isolate CUI traffic.",
        },
        {
            "id": "OPS-CUTOVER",
            "label": "ERP / PLM Cutover Track",
            "role": "Operational Subsystem",
            "nist": "3.8.9",
            "artifact": "04-program-command-gateway/metrics_engine.py",
            "detail": "site-mfg-01 ERP and PLM cutover gate stability, rollback readiness, and SPI health.",
            "why": "Connects shop-floor ITSM velocity and CMDB readiness directly to Earned Value SPI and production ERP/PLM cutover go/no-go gates.",
        },
    ],
    [
        {
            "id": "PROP-SPRS",
            "label": "SPRS Deduction Vector",
            "role": "Risk Propagator",
            "nist": "3.12.1",
            "artifact": "data/gold/SECURITY_COMPLIANCE_DOSSIER.md",
            "detail": "Aggregates 1-, 3-, and 5-point DFARS deductions across NIST 800-171 control families.",
            "why": "Shows mathematically why a single 5-point Access Control or MFA regression outweighs multiple 1-point administrative findings in SPRS scoring.",
        },
        {
            "id": "PROP-CUI",
            "label": "CUI Boundary Exposure",
            "role": "Risk Propagator",
            "nist": "3.13.8",
            "artifact": "01-cmmc-enclave-iac/keyvault_tls.tf",
            "detail": "Multi-factor identity, cryptographic, and enclave network anomaly correlation.",
            "why": "Correlates identity, TLS/FIPS, and micro-segmentation posture; spikes here signal when automated Module 05 relay containment should fire.",
        },
        {
            "id": "PROP-SCHED",
            "label": "Cutover Bottleneck Risk",
            "role": "Risk Propagator",
            "nist": "3.4.3",
            "artifact": "data/gold/dashboard-data.json",
            "detail": "Translates multi-hop ITSM routing and CMDB gaps into site-mfg-01 schedule variance.",
            "why": "Quantifies how unresolved multi-hop ticket friction and unmapped assets compound into manufacturing cutover schedule slippage.",
        },
        {
            "id": "PROP-FINOPS",
            "label": "FinOps & Rework Exposure",
            "role": "Risk Propagator",
            "nist": "3.12.3",
            "artifact": "data/gold/finops_infracost_gate.json",
            "detail": "Combines Infracost budget headroom with compliance remediation and rework cost pressure.",
            "why": "Translates technical compliance and schedule drift into executive budget impact and rework cost avoidance ($185k-$5M+ program exposure tier).",
        },
    ],
    [
        {
            "id": "OUT-SPRS",
            "label": "SPRS Breach Risk (<88)",
            "role": "Predictive Output",
            "nist": "3.12.1",
            "artifact": "data/gold/security_compliance_dossier.json",
            "detail": "Predicted probability of falling below the 88/110 CMMC Level 2 conditional threshold.",
            "why": "Quantifies 30-day probability of falling below the 88/110 DoD contract eligibility floor so leadership can remediate high-weight gaps proactively.",
        },
        {
            "id": "OUT-POAM",
            "label": "180-Day POA&M Expiry",
            "role": "Predictive Output",
            "nist": "3.12.2",
            "artifact": "docs/index.html#tab-raid",
            "detail": "Predicted likelihood of open POA&M items exceeding the 180-day conditional closure window.",
            "why": "Forecasts risk of open remediation items missing the strict 180-day CMMC Level 2 conditional closure deadline, triggering audit reassessment.",
        },
        {
            "id": "OUT-SCHED",
            "label": "ERP Cutover Schedule Slip",
            "role": "Predictive Output",
            "nist": "3.4.3",
            "artifact": "data/gold/dashboard-data.json",
            "detail": "Predicted probability of site-mfg-01 ERP/PLM production cutover schedule slippage.",
            "why": "Predicts downstream manufacturing delivery delay and rework exposure ($185k-$5M+ tier) driven by upstream ERP/ITSM queue friction and CMDB drift.",
        },
    ],
]

# Calibrated domain weight matrices: weights[l][to][from]
# Positive weights represent stabilizing/compliant reinforcement; negative weights represent
# inhibitory drift or risk pressure amplification into downstream compliance/schedule risk.
WEIGHTS: List[List[List[float]]] = [
    # Layer 0 (4 inputs) -> Layer 1 (6 NIST families & cutover track)
    [
        [2.20, -1.95, -0.75, -0.25],   # AC.L2-3.1.1 (5-pt)
        [2.10, -1.85, -0.50, -0.20],   # IA.L2-3.5.3 (5-pt)
        [1.55, -1.05, -1.95, -0.55],   # CM.L2-3.4.2 (3-pt)
        [1.70, -1.25, -0.85, -0.40],   # AU.L2-3.3.1 (3-pt)
        [2.30, -1.45, -1.05, -0.25],   # SC.L2-3.13.1 (5-pt)
        [0.75, -0.45, -1.45, -2.25],   # OPS-CUTOVER
    ],
    # Layer 1 (6 families) -> Layer 2 (4 risk propagation nodes)
    # Higher healthy control activations suppress risk (negative weights into risk vectors),
    # while weakened controls elevate downstream risk pressure.
    [
        [-1.85, -1.75, -1.05, -0.90, -1.65, -0.25],  # PROP-SPRS (5-pt controls dominate)
        [-1.60, -1.80, -0.65, -0.80, -1.95, -0.20],  # PROP-CUI
        [-0.35, -0.25, -1.10, -0.30, -0.45, -2.20],  # PROP-SCHED
        [-0.45, -0.35, -0.85, -0.40, -0.65, -1.75],  # PROP-FINOPS
    ],
    # Layer 2 (4 propagation nodes) -> Layer 3 (3 predictive risk outcomes)
    [
        [3.10, 1.85, 0.35, 0.45],   # OUT-SPRS (SPRS Threshold Breach Risk)
        [2.55, 1.35, 0.90, 1.10],   # OUT-POAM (180-Day POA&M Expiry Risk)
        [0.35, 0.40, 3.15, 2.05],   # OUT-SCHED (ERP Cutover Schedule Slip)
    ],
]

BIASES: List[List[float]] = [
    [0.0, 0.0, 0.0, 0.0],
    [0.20, 0.25, 0.35, 0.25, 0.20, 0.95],
    [3.85, 3.65, 2.55, 2.35],
    [-2.85, -2.65, -2.75],
]


def _sigmoid(x: float) -> float:
    clamped = max(-60.0, min(60.0, x))
    return 1.0 / (1.0 + math.exp(-clamped))


def run_forward(
    inputs: List[float],
    weights: List[List[List[float]]] = WEIGHTS,
    biases: List[List[float]] = BIASES,
) -> Tuple[List[List[float]], List[List[float]]]:
    """Runs deterministic Sigmoid forward propagation matching docs/js/predictive_network.js."""
    activations: List[List[float]] = [[round(float(v), 4) for v in inputs]]
    pre_activations: List[List[float]] = [[round(float(v), 4) for v in inputs]]

    for layer_idx in range(1, len(LAYER_SIZES)):
        prev_act = activations[layer_idx - 1]
        layer_w = weights[layer_idx - 1]
        layer_b = biases[layer_idx]
        cur_z: List[float] = []
        cur_a: List[float] = []
        for to_idx in range(LAYER_SIZES[layer_idx]):
            z = layer_b[to_idx] + sum(
                layer_w[to_idx][from_idx] * prev_act[from_idx]
                for from_idx in range(len(prev_act))
            )
            cur_z.append(round(z, 4))
            cur_a.append(round(_sigmoid(z), 4))
        pre_activations.append(cur_z)
        activations.append(cur_a)

    return activations, pre_activations


def _load_gold_metrics(gold_dir: Path) -> Dict[str, Any]:
    iac_score_pct = 100.0
    controls_verified = 106
    controls_total = 110
    active_poams = 4
    enclave_readiness_pct = 96.4

    dossier_path = gold_dir / "security_compliance_dossier.json"
    if dossier_path.exists():
        dossier = json.loads(dossier_path.read_text(encoding="utf-8"))
        iac_score_pct = float(dossier.get("compliance_score_pct", 100.0))
        layer2 = dossier.get("two_tier_reconciliation", {}).get("layer_2_enclave_posture", {})
        controls_verified = int(layer2.get("verified_controls", 106))
        controls_total = int(layer2.get("total_controls", 110))
        active_poams = int(layer2.get("active_poam_count", 4))
        enclave_readiness_pct = float(layer2.get("enclave_readiness_pct", 96.4))

    total_incidents = 450
    orphan_cis = 28
    total_cis = 120
    ping_pong_pct = 38.0
    medallion_path = gold_dir / "medallion_gold_summary.json"
    if medallion_path.exists():
        medallion = json.loads(medallion_path.read_text(encoding="utf-8"))
        inc = medallion.get("incident_kpis", {})
        cmdb = medallion.get("cmdb_and_mid_kpis", {})
        total_incidents = int(inc.get("total_incidents_90d", 450))
        ping_pong_pct = float(inc.get("ping_pong_rate_pct", 38.0))
        orphan_cis = int(cmdb.get("orphan_ci_count", 28))
        total_cis = max(1, int(cmdb.get("total_server_cis", 120)))

    cpi = 1.03
    spi = 0.98
    dashboard_path = gold_dir / "dashboard-data.json"
    if dashboard_path.exists():
        dash = json.loads(dashboard_path.read_text(encoding="utf-8"))
        kpis = dash.get("kpis", {})
        try:
            cpi = float(kpis.get("cpi", 1.03))
        except (TypeError, ValueError):
            cpi = 1.03
        try:
            spi = float(kpis.get("spi", 0.98))
        except (TypeError, ValueError):
            spi = 0.98

    finops_delta_pct = 4.7
    finops_path = gold_dir / "finops_infracost_gate.json"
    if finops_path.exists():
        finops = json.loads(finops_path.read_text(encoding="utf-8"))
        proposed = float(finops.get("proposed_monthly_cost_usd", 10470.0))
        baseline = max(1.0, float(finops.get("baseline_monthly_cost_usd", 10000.0)))
        finops_delta_pct = round(((proposed - baseline) / baseline) * 100.0, 2)

    return {
        "iac_score_pct": iac_score_pct,
        "controls_verified": controls_verified,
        "controls_total": controls_total,
        "active_poams": active_poams,
        "enclave_readiness_pct": enclave_readiness_pct,
        "total_incidents": total_incidents,
        "orphan_cis": orphan_cis,
        "total_cis": total_cis,
        "ping_pong_pct": ping_pong_pct,
        "cpi": cpi,
        "spi": spi,
        "finops_delta_pct": finops_delta_pct,
    }


def _build_scenario(
    key: str,
    name: str,
    badge: str,
    description: str,
    inputs: List[float],
    metrics: Dict[str, Any],
) -> Dict[str, Any]:
    activations, pre_activations = run_forward(inputs)
    out = activations[-1]
    return {
        "key": key,
        "name": name,
        "badge": badge,
        "description": description,
        "inputs": [round(float(x), 4) for x in inputs],
        "activations": activations,
        "pre_activations": pre_activations,
        "predicted_outcomes": {
            "sprs_breach_risk_pct": round(out[0] * 100.0, 1),
            "poam_expiry_risk_pct": round(out[1] * 100.0, 1),
            "schedule_slip_risk_pct": round(out[2] * 100.0, 1),
        },
        "metrics": metrics,
    }


def build_predictive_topology(
    run_id: str = "local-baseline",
    commit_sha: str = "0000000",
    gate_status: str = "PASSING",
    gold_dir: Path = GOLD_DIR,
) -> Dict[str, Any]:
    """Builds the sanitized predictive compliance topology payload from gold artifacts."""
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    m = _load_gold_metrics(gold_dir)

    # Derive baseline normalized telemetry signals [0, 1] directly from reconciled gold metrics
    sig_iac = round(max(0.0, min(1.0, m["iac_score_pct"] / 100.0)), 4)
    sig_poam = round(max(0.0, min(1.0, m["active_poams"] / 15.0)), 4)
    sig_cmdb = round(max(0.0, min(1.0, m["orphan_cis"] / m["total_cis"])), 4)
    sig_itsm = round(max(0.0, min(1.0, (m["ping_pong_pct"] / 100.0) * 0.75 + max(0.0, 1.0 - m["spi"]))), 4)

    baseline_inputs = [sig_iac, sig_poam, sig_cmdb, sig_itsm]
    drift_inputs = [0.62, 0.88, 0.74, 0.56]
    bottleneck_inputs = [0.94, 0.42, 0.84, 0.93]

    scenarios = {
        "baseline": _build_scenario(
            key="baseline",
            name="Baseline Enclave (100% IaC / 96.4% Live)",
            badge="RECONCILED BASELINE",
            description=(
                f"Live reconciled posture for enclave-cui-prod: IaC gate {m['iac_score_pct']:.1f}%, "
                f"{m['controls_verified']}/{m['controls_total']} NIST 800-171 controls verified "
                f"({m['active_poams']} active POA&Ms), CPI {m['cpi']:.2f}, SPI {m['spi']:.2f}."
            ),
            inputs=baseline_inputs,
            metrics={
                "iac_gate_pct": round(m["iac_score_pct"], 1),
                "enclave_readiness_pct": round(m["enclave_readiness_pct"], 1),
                "active_poams": m["active_poams"],
                "orphan_cis": m["orphan_cis"],
                "spi": round(m["spi"], 2),
                "finops_delta_pct": m["finops_delta_pct"],
            },
        ),
        "control_drift": _build_scenario(
            key="control_drift",
            name="5-Point Control Drift (POA&M Breach Simulation)",
            badge="DRIFT SIMULATION",
            description=(
                "Simulates unpatched enclave drift and a 5-point Access Control / MFA policy "
                "regression elevating SPRS 110->88 threshold breach and 180-day POA&M expiry risk."
            ),
            inputs=drift_inputs,
            metrics={
                "iac_gate_pct": 62.0,
                "enclave_readiness_pct": 81.8,
                "active_poams": 13,
                "orphan_cis": 64,
                "spi": 0.93,
                "finops_delta_pct": 7.9,
            },
        ),
        "supply_chain_bottleneck": _build_scenario(
            key="supply_chain_bottleneck",
            name="ERP / Manufacturing Cutover Bottleneck",
            badge="SCHEDULE STRESS",
            description=(
                "Simulates surging multi-hop ServiceNow ERP/PLM tickets and site-mfg-01 CMDB "
                "traceability drift propagating into production cutover slippage and rework exposure."
            ),
            inputs=bottleneck_inputs,
            metrics={
                "iac_gate_pct": 94.0,
                "enclave_readiness_pct": 92.7,
                "active_poams": 6,
                "orphan_cis": 78,
                "spi": 0.87,
                "finops_delta_pct": 9.4,
            },
        ),
    }

    active = scenarios["baseline"]

    return {
        "schema_version": "1.0",
        "timestamp": now_utc,
        "source": "enclave-cui-prod-reconciliation",
        "enclave_boundary": "enclave-cui-prod",
        "site_identifier": "site-mfg-01",
        "domain_fqdn": "example-mfg.local",
        "activation": "sigmoid",
        "ci_run_metadata": {
            "run_id": str(run_id),
            "commit_sha": commit_sha[:7],
            "gate_status": gate_status.upper(),
        },
        "layers": list(LAYER_SIZES),
        "layer_titles": list(LAYER_LABELS),
        "layer_labels": list(LAYER_LABELS),
        "node_metadata": NODE_LABELS,
        "node_labels": NODE_LABELS,
        "weights": WEIGHTS,
        "biases": BIASES,
        "inputs": active["inputs"],
        "activations": active["activations"],
        "metrics": active["metrics"],
        "default_scenario": "baseline",
        "scenarios": scenarios,
    }


def export_predictive_topology(
    gold_dir: Path = GOLD_DIR,
    output_path: Path = DEFAULT_OUTPUT_PATH,
    run_id: str = "local-baseline",
    commit_sha: str = "0000000",
    gate_status: str = "PASSING",
) -> Dict[str, Any]:
    """Writes docs/data/predictive_topology.json and returns the serialized payload."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    payload = build_predictive_topology(
        run_id=run_id,
        commit_sha=commit_sha,
        gate_status=gate_status,
        gold_dir=gold_dir,
    )
    output_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Export sanitized 3D predictive risk & compliance topology JSON for GitHub Pages."
    )
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT_PATH), help="Output JSON path")
    parser.add_argument("--run-id", default="local-baseline", help="CI workflow run identifier")
    parser.add_argument("--commit-sha", default="0000000", help="Git commit SHA")
    parser.add_argument("--gate-status", default="PASSING", help="CI compliance gate status")
    args = parser.parse_args()

    out_path = Path(args.output)
    export_predictive_topology(
        output_path=out_path,
        run_id=args.run_id,
        commit_sha=args.commit_sha,
        gate_status=args.gate_status,
    )
    print(f"[OK] Exported predictive topology JSON to {out_path} (commit={args.commit_sha[:7]}, run={args.run_id})")


if __name__ == "__main__":
    main()
