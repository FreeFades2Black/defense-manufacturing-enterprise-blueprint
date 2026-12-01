#!/usr/bin/env python3
"""
================================================================================
METADATA HEADER: ENGINEERING & GOVERNANCE ALIGNMENT
Artifact:        tests/test_module05_orchestration.py
Domain Scope:    site-mfg-01 | enclave-cui-prod | org-enterprise-it
NIST SP 800-171: 3.1.12 (Remote Access Control), 3.4.2 (Security Configuration
                 Settings), 3.13.1 (Boundary Protection), 3.13.8 (Cryptographic
                 Protection in Transit)
ITIL 4 / PMI:    ITIL 4 Service Validation & Testing |
                 PMI Quality Assurance & Enclave Hardening Verification
================================================================================

Verification & Sanitization Suite for Module 05 (Workflow Orchestration Relay).
Validates loopback port binding, TLS/cookie security flags, NIST metadata headers,
and strict RFC-5737 / zero-PII hygiene before CI/CD merge.
"""

from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
MODULE_DIR = REPO_ROOT / "05-workflow-orchestration-relay"


def test_module05_required_files_exist() -> None:
    expected = [
        MODULE_DIR / "README.md",
        MODULE_DIR / "docker-compose.yml",
        MODULE_DIR / ".env.example",
        MODULE_DIR / "scripts" / "configure-mesh-ingress.sh",
    ]
    for path in expected:
        assert path.is_file(), f"Missing required Module 05 artifact: {path}"


def test_compose_loopback_and_security_hardening() -> None:
    compose_path = MODULE_DIR / "docker-compose.yml"
    data = yaml.safe_load(compose_path.read_text(encoding="utf-8"))

    assert "services" in data and "n8n-relay" in data["services"]
    svc = data["services"]["n8n-relay"]

    # Enforce strict 127.0.0.1 loopback binding (NIST 3.13.1)
    ports = svc.get("ports", [])
    assert ports == ["127.0.0.1:5678:5678"], (
        f"Expected strict loopback port binding ['127.0.0.1:5678:5678'], got {ports}"
    )

    # Enforce HTTPS cookie, proxy hops, and file sandbox flags (NIST 3.4.2 / 3.13.8)
    env_list = svc.get("environment", [])
    env_str = "\n".join(env_list) if isinstance(env_list, list) else str(env_list)

    required_flags = [
        "N8N_PROTOCOL=https",
        "N8N_PROXY_HOPS=1",
        "N8N_SECURE_COOKIE=true",
        "N8N_RESTRICT_FILE_ACCESS_TO=/files",
        "N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS=true",
    ]
    for flag in required_flags:
        assert flag in env_str, f"Missing required hardening environment flag: {flag}"


def test_module05_sanitization_hygiene() -> None:
    # Ensure zero real RFC-1918 LAN IPs, CGNAT/Tailscale IPs, active tailnet IDs,
    # or ephemeral quick-tunnel URLs leak into Module 05 artifacts.
    forbidden_patterns = [
        r"\b192\.168\.\d{1,3}\.\d{1,3}\b",
        r"\b10\.\d{1,3}\.\d{1,3}\.\d{1,3}\b",
        r"\b172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3}\b",
        r"\b100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d{1,3}\.\d{1,3}\b",
        r"tail[0-9a-f]{4,}\.ts\.net",
        r"https?://[a-z0-9-]+\.trycloudflare\.com",
    ]
    for file_path in MODULE_DIR.rglob("*"):
        if file_path.is_file() and file_path.suffix in {".md", ".yml", ".yaml", ".sh", ".example", ".json"}:
            content = file_path.read_text(encoding="utf-8")
            for pattern in forbidden_patterns:
                assert not re.search(pattern, content, re.IGNORECASE), (
                    f"Sanitization violation ({pattern}) detected in {file_path}"
                )


def test_live_telemetry_export_and_dual_view_pages() -> None:
    exporter_path = REPO_ROOT / "scripts" / "export_live_telemetry.py"
    spec = importlib.util.spec_from_file_location("export_live_telemetry", exporter_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["export_live_telemetry"] = mod
    spec.loader.exec_module(mod)

    payload = mod.export_live_telemetry()
    out_path = REPO_ROOT / "docs" / "data" / "live-telemetry.json"
    assert out_path.is_file()

    disk_payload = json.loads(out_path.read_text(encoding="utf-8"))
    assert disk_payload["enclave_boundary"] == "enclave-cui-prod"
    assert "generated_at_utc" in disk_payload
    process_ids = {p["process_id"] for p in payload["active_processes"]}
    assert {"PROC-M02-MEDALLION", "PROC-M03-OPA-GATE", "PROC-M05-N8N-RELAY"} <= process_ids
    assert len(disk_payload["recent_io_events"]) >= 3

    index_html = (REPO_ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    assert "Executive Business Briefing (Presentation Mode)" in index_html
    assert "Live Process &amp; Relay IO (Operations Mode)" in index_html
    assert "./data/live-telemetry.json" in index_html


def test_compose_nodes_exclude_hardening() -> None:
    compose_text = (MODULE_DIR / "docker-compose.yml").read_text(encoding="utf-8")
    assert 'NODES_EXCLUDE=["n8n-nodes-base.executeCommand"]' in compose_text


def test_module05_reference_workflows_valid() -> None:
    workflows_dir = MODULE_DIR / "workflows"
    expected_workflows = [
        workflows_dir / "ci-gate-webhook-relay.json",
        workflows_dir / "enclave-inbox-processor.json",
    ]
    for wf_path in expected_workflows:
        assert wf_path.is_file(), f"Missing workflow template: {wf_path}"
        wf = json.loads(wf_path.read_text(encoding="utf-8"))
        assert isinstance(wf.get("nodes"), list) and len(wf["nodes"]) >= 4
        assert isinstance(wf.get("connections"), dict) and len(wf["connections"]) >= 3

    ci_wf_text = (workflows_dir / "ci-gate-webhook-relay.json").read_text(encoding="utf-8")
    assert "sc_task" in ci_wf_text
    assert "enclave-cui-prod" in ci_wf_text
    assert "198.51.100.14" in ci_wf_text


def test_dynamic_live_telemetry_cli_flags(tmp_path: Path) -> None:
    out_file = tmp_path / "live-telemetry.json"
    script_path = REPO_ROOT / "scripts" / "export_live_telemetry.py"
    subprocess.run(
        [
            sys.executable,
            str(script_path),
            "--output",
            str(out_file),
            "--run-id",
            "999001",
            "--commit-sha",
            "abcdef1234567",
            "--gate-status",
            "PASSING",
        ],
        check=True,
    )
    data = json.loads(out_file.read_text(encoding="utf-8"))
    assert data["ci_run_metadata"]["run_id"] == "999001"
    assert data["ci_run_metadata"]["commit_sha"] == "abcdef1"
    assert data["enclave_boundary"] == "enclave-cui-prod"


def test_pages_every_view_has_summary_banner() -> None:
    index_html = (REPO_ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    required_banners = [
        'data-summary-view="executive-overview"',
        'data-summary-view="executive-itsm"',
        'data-summary-view="executive-readiness"',
        'data-summary-view="operations-live-io"',
    ]
    for marker in required_banners:
        assert marker in index_html, f"Missing 'What You Are Looking At' banner marker: {marker}"
    assert index_html.count("What You Are Looking At") >= 4
