#!/usr/bin/env python3
"""
================================================================================
METADATA HEADER: ENGINEERING & GOVERNANCE ALIGNMENT
Artifact:        tests/test_enterprise_blueprint.py
Domain Scope:    site-mfg-01 | enclave-cui-prod | org-enterprise-it
NIST SP 800-171: 3.12.1 (Periodic Security Control Assessment),
                 3.12.3 (Continuous Monitoring), 3.4.1 (Baseline Verification)
ITIL 4 / PMI:    ITIL 4 Service Validation & Testing |
                 PMI Quality Assurance & Empirical Baseline Verification
================================================================================

End-to-end test suite verifying:
1. Strict RFC-5737 IPv4 sanitization, git log hygiene, and NIST/ITIL/PMI headers.
2. Deterministic 90-day ServiceNow (incident, sc_req_item, sc_task,
   change_request, sys_audit) & CMDB synthetic fixture generation.
3. Medallion Lakehouse Bronze -> Silver -> Gold transformations, Source Adapter
   (--source synthetic | servicenow-csv | servicenow-api), and PySpark notebook.
4. Automated CMMC Level 2 Security Dossier (Layer 1 IaC policy gate = 100.0%)
   and FinOps Infracost budget gates.
5. Transformation & Readiness Control Plane EVM (CPI/SPI) & Cutover calculations.
6. GitHub Pages Command Gateway payload reconciliation (Layer 2 live enclave
   readiness = 96.4% | 106/110 NIST SP 800-171 controls verified, 4 POA&Ms).
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent


def _load_module(name: str, rel_path: str) -> Any:
    full_path = REPO_ROOT / rel_path
    spec = importlib.util.spec_from_file_location(name, full_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_sanitization_and_governance_headers() -> None:
    verifier = _load_module("verify_sanitization", "scripts/verify_sanitization.py")
    ip_violations, metadata_violations = verifier.scan_repository(REPO_ROOT)
    assert ip_violations == [], f"Found non-RFC-5737 IPs: {ip_violations}"
    assert metadata_violations == [], f"Missing governance headers: {metadata_violations}"


def test_synthetic_telemetry_generation() -> None:
    gen = _load_module("generate_synthetic_telemetry", "scripts/generate_synthetic_telemetry.py")
    paths = gen.generate_all()
    expected_keys = {"cmdb", "incidents", "sc_req_item", "sc_tasks", "changes", "sys_audit", "program"}
    assert set(paths.keys()) == expected_keys
    for key, path in paths.items():
        assert path.exists(), f"Expected generated fixture for {key} at {path}"
        assert path.stat().st_size > 100


def test_medallion_lakehouse_pipeline_and_source_adapters() -> None:
    pipeline = _load_module("medallion_pipeline", "02-itsm-medallion-telemetry/pipeline.py")

    # Test 1: synthetic adapter
    summary = pipeline.run_medallion_pipeline(source_mode="synthetic")
    assert summary["adapter_source_mode"] == "synthetic"
    assert summary["scope"]["site_id"] == "site-mfg-01"
    assert summary["scope"]["enclave_id"] == "enclave-cui-prod"
    assert summary["incident_kpis"]["total_incidents_90d"] == 450
    assert summary["incident_kpis"]["ping_pong_rate_pct"] > 30.0
    assert summary["incident_kpis"]["sys_audit_transitions_logged"] > 800
    assert summary["catalog_task_kpis"]["total_sc_req_items_90d"] == 300
    assert summary["cmdb_and_mid_kpis"]["total_server_cis"] == 120
    assert summary["cmdb_and_mid_kpis"]["orphan_ci_count"] > 0
    assert len(summary["sys_audit_handoff_matrix"]) > 0

    # Test 2: servicenow-csv adapter against exported CSV bundle
    csv_summary = pipeline.run_medallion_pipeline(source_mode="servicenow-csv")
    assert csv_summary["adapter_source_mode"] == "servicenow-csv"
    assert csv_summary["incident_kpis"]["total_incidents_90d"] == 450

    # Test 3: servicenow-api adapter contract & config.example.yaml validation
    cfg_path = REPO_ROOT / "02-itsm-medallion-telemetry" / "config.example.yaml"
    assert cfg_path.exists()
    api_summary = pipeline.run_medallion_pipeline(source_mode="servicenow-api", config_path=cfg_path)
    assert api_summary["adapter_source_mode"] == "servicenow-api"

    # Test 4: invalid adapter raises ValueError
    with pytest.raises(ValueError):
        pipeline.TelemetrySourceAdapter(source_mode="invalid-source")

    nb_path = REPO_ROOT / "02-itsm-medallion-telemetry" / "notebooks" / "itsm_medallion_bottleneck_detector.ipynb"
    assert nb_path.exists()
    nb_data = json.loads(nb_path.read_text(encoding="utf-8"))
    assert len(nb_data["cells"]) >= 4


def test_cmmc_security_dossier_and_finops_gate() -> None:
    dossier_mod = _load_module(
        "generate_security_dossier",
        "03-policy-as-code-governance/generate_security_dossier.py",
    )
    dossier = dossier_mod.generate_security_dossier()

    # Layer 1 (CI / Policy-as-Code Gate): Declarative IaC controls must pass at 100.0%.
    # Distinct from Layer 2 live enclave readiness (96.4% / 4 operational POA&Ms) verified in Test 6.
    assert dossier["gate_status"] == "PASSED"
    assert dossier["compliance_score_pct"] == 100.0
    reconciliation = dossier["two_tier_reconciliation"]
    assert reconciliation["layer_1_iac_policy_gate"]["compliance_score_pct"] == 100.0
    assert reconciliation["layer_2_enclave_posture"]["enclave_readiness_pct"] == 96.4
    assert reconciliation["layer_2_enclave_posture"]["active_poam_count"] == 4

    dossier_md_path = REPO_ROOT / "data" / "gold" / "SECURITY_COMPLIANCE_DOSSIER.md"
    assert dossier_md_path.exists()
    dossier_md = dossier_md_path.read_text(encoding="utf-8")
    assert "Two-Tier CMMC Level 2 Compliance Reconciliation" in dossier_md
    assert "Continuous-Monitoring Evidence Trail" in dossier_md

    control_ids = {c["control_id"]: c["passed"] for c in dossier["control_verifications"]}
    assert control_ids.get("3.12.1 / 3.12.3") is True
    conmon = dossier["continuous_monitoring_evidence"]
    assert "3.12.3" in conmon["primary_control"]
    assert len(conmon["evidence_streams"]) >= 4
    conmon_doc = REPO_ROOT / conmon["reference_guide"]
    assert conmon_doc.is_file()
    conmon_text = conmon_doc.read_text(encoding="utf-8")
    assert "CA.L2-3.12.3" in conmon_text
    assert "32 CFR Part 170" in conmon_text

    finops_mod = _load_module(
        "evaluate_finops_gate",
        "03-policy-as-code-governance/evaluate_finops_gate.py",
    )
    finops = finops_mod.evaluate_infracost_diff()
    assert finops["finops_gate_status"] == "PASSED"
    assert finops["proposed_monthly_cost_usd"] <= finops["approved_monthly_budget_usd"]


def test_program_command_gateway_metrics_engine() -> None:
    engine = _load_module("metrics_engine", "04-program-command-gateway/metrics_engine.py")
    state = engine.ensure_all_gold_artifacts()

    assert state["portfolio_evm"]["portfolio_cpi"] >= 1.00
    assert 0.90 <= state["portfolio_evm"]["portfolio_spi"] <= 1.10
    assert state["cutover_summary"]["total_gates"] == 5
    # 4 baseline program RAID items in metrics_engine; dashboard reconciles to 5 entries in Test 6.
    assert len(state["program"]["raid_register"]) == 4


def test_github_pages_dashboard_data_reconciliation() -> None:
    dashboard_json_path = REPO_ROOT / "data" / "gold" / "dashboard-data.json"
    if not dashboard_json_path.exists():
        pipeline = _load_module("medallion_pipeline", "02-itsm-medallion-telemetry/pipeline.py")
        pipeline.run_medallion_pipeline(source_mode="synthetic")

    assert dashboard_json_path.exists()
    payload = json.loads(dashboard_json_path.read_text(encoding="utf-8"))

    assert "generatedAtUtc" in payload

    # Layer 2 (Live CUI Enclave Posture): 106/110 NIST SP 800-171 controls verified (96.4%),
    # with 4 non-IaC operational/procedural controls tracked under 180-day CMMC Level 2 POA&Ms.
    cmmc_pct_str = payload["kpis"]["cmmc"]
    cmmc_sub = payload["kpis"]["cmmcSub"]
    assert cmmc_pct_str == "96.4%"
    assert "106 / 110 Controls Verified (4 POA&Ms)" in cmmc_sub

    # Reconcile reported percentage mathematically against verified / total / POA&M counts
    match = re.search(r"(\d+)\s*/\s*(\d+)\s*Controls Verified\s*\((\d+)\s*POA&Ms\)", cmmc_sub)
    assert match is not None, f"Unexpected cmmcSub format: {cmmc_sub}"
    verified, total, active_poams = (int(match.group(1)), int(match.group(2)), int(match.group(3)))
    assert total == 110
    assert verified + active_poams == total
    assert f"{(verified / total) * 100:.1f}%" == cmmc_pct_str

    # Reconcile structured two-tier compliance payload (Layer 1 IaC Gate vs Layer 2 Enclave)
    recon = payload["complianceReconciliation"]
    assert recon["iacPolicyGateScorePct"] == 100.0
    assert recon["iacPolicyGateStatus"] == "PASSED"
    assert recon["nist800171TotalControls"] == total
    assert recon["enclaveVerifiedControls"] == verified
    assert recon["activePoamCount"] == active_poams
    assert recon["enclaveReadinessPct"] == 96.4
    assert recon["poamClosureWindowDays"] == 180

    assert "cpiSub" in payload["kpis"]
    assert "spiSub" in payload["kpis"]
    assert "hopsSub" in payload["kpis"]
    assert len(payload["complianceRows"]) == 4
    assert len(payload["enclaveReadiness"]["labels"]) == 6
    assert len(payload["raidRegister"]) == 5


def test_predictive_topology_export_and_3d_gateway_tab(tmp_path: Path) -> None:
    exporter = _load_module("export_predictive_topology", "scripts/export_predictive_topology.py")
    out_file = tmp_path / "predictive_topology.json"
    payload = exporter.export_predictive_topology(
        output_path=out_file,
        run_id="777001",
        commit_sha="1234567abcdef",
        gate_status="PASSING",
    )

    assert out_file.is_file()
    disk = json.loads(out_file.read_text(encoding="utf-8"))
    assert disk["enclave_boundary"] == "enclave-cui-prod"
    assert disk["site_identifier"] == "site-mfg-01"
    assert disk["layers"] == [4, 6, 4, 3]
    assert len(disk["layer_titles"]) == 4
    assert len(disk["layer_labels"]) == 4
    assert [len(layer) for layer in disk["node_metadata"]] == [4, 6, 4, 3]
    assert [len(layer) for layer in disk["node_labels"]] == [4, 6, 4, 3]
    for layer in disk["node_metadata"]:
        for node in layer:
            assert {"id", "label", "role", "why"} <= set(node.keys())
            assert len(node["why"]) >= 20
    assert len(disk["weights"]) == 3
    assert disk["ci_run_metadata"]["commit_sha"] == "1234567"

    # Verify scenarios are calibrated and monotonic with domain risk
    scenarios = payload["scenarios"]
    assert set(scenarios.keys()) == {"baseline", "control_drift", "supply_chain_bottleneck"}
    base_out = scenarios["baseline"]["predicted_outcomes"]
    drift_out = scenarios["control_drift"]["predicted_outcomes"]
    bottle_out = scenarios["supply_chain_bottleneck"]["predicted_outcomes"]
    assert drift_out["sprs_breach_risk_pct"] > base_out["sprs_breach_risk_pct"] + 40.0
    assert bottle_out["schedule_slip_risk_pct"] > base_out["schedule_slip_risk_pct"] + 30.0
    assert scenarios["baseline"]["metrics"]["iac_gate_pct"] == 100.0
    assert scenarios["baseline"]["metrics"]["enclave_readiness_pct"] == 96.4

    # Verify committed static artifact, JS modules, HTML tab, and Pages staging
    assert (REPO_ROOT / "docs" / "data" / "predictive_topology.json").is_file()
    for js_file in ("predictive_network.js", "predictive_scene.js", "predictive_gateway.js"):
        assert (REPO_ROOT / "docs" / "js" / js_file).is_file()

    index_html = (REPO_ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    assert 'data-tab="predictive"' in index_html
    assert 'data-summary-view="executive-predictive"' in index_html
    assert "Impact &amp; Operational Meaning" in index_html
    assert "./data/predictive_topology.json" in index_html
    assert "./js/predictive_gateway.js" in index_html

    scene_js = (REPO_ROOT / "docs" / "js" / "predictive_scene.js").read_text(encoding="utf-8")
    assert "CSS2DRenderer" in scene_js
    assert "CSS2DObject" in scene_js
    assert "highlightStrongestPaths" in scene_js
    assert "clearSynapseHighlight" in scene_js

    gateway_js = (REPO_ROOT / "docs" / "js" / "predictive_gateway.js").read_text(encoding="utf-8")
    assert "clearSynapseHighlight" in gateway_js
    assert "Escape" in gateway_js

    pages_yml = (REPO_ROOT / ".github" / "workflows" / "pages.yml").read_text(encoding="utf-8")
    assert "export_predictive_topology.py" in pages_yml
    assert "predictive_topology.json" in pages_yml
    assert "cp -r docs/js _site/js" in pages_yml
