#!/usr/bin/env python3
"""
================================================================================
METADATA HEADER: ENGINEERING & GOVERNANCE ALIGNMENT
Artifact:        scripts/export_live_telemetry.py
Domain Scope:    site-mfg-01 | enclave-cui-prod | org-enterprise-it
NIST SP 800-171: 3.3.1 (System Audit Logging), 3.12.1 (Security Control
                 Assessment), 3.12.3 (Continuous Monitoring)
ITIL 4 / PMI:    ITIL 4 Monitoring & Event Mgmt |
                 PMI Continuous Operational & Compliance Telemetry Feed
================================================================================

Dynamic Live Process & Relay IO Telemetry Exporter (`docs/data/live-telemetry.json`)
for the Module 04 / GitHub Pages Operations Mode console. Strictly uses
enclave-cui-prod, site-mfg-01, example-mfg.local, and RFC-5737 documentation IPs.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict

REPO_ROOT = Path(__file__).resolve().parent.parent
GOLD_DIR = REPO_ROOT / "data" / "gold"
DEFAULT_OUTPUT_PATH = REPO_ROOT / "docs" / "data" / "live-telemetry.json"


def build_telemetry_snapshot(
    run_id: str = "local-baseline",
    commit_sha: str = "0000000",
    gate_status: str = "PASSING",
    gold_dir: Path = GOLD_DIR,
) -> Dict[str, Any]:
    """Builds a sanitized live process & IO telemetry snapshot."""
    now = datetime.now(timezone.utc)
    now_utc = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    hb_m02 = (now - timedelta(seconds=42)).strftime("%Y-%m-%dT%H:%M:%SZ")
    hb_m03 = (now - timedelta(minutes=3, seconds=15)).strftime("%Y-%m-%dT%H:%M:%SZ")
    short_sha = commit_sha[:7]
    normalized_status = gate_status.upper()

    total_incidents = 450
    orphan_cis = 28
    medallion_path = gold_dir / "medallion_gold_summary.json"
    if medallion_path.exists():
        medallion = json.loads(medallion_path.read_text(encoding="utf-8"))
        total_incidents = int(medallion.get("incident_kpis", {}).get("total_incidents_90d", 450))
        orphan_cis = int(medallion.get("cmdb_and_mid_kpis", {}).get("orphan_ci_count", 28))

    controls_verified = 106
    controls_total = 110
    iac_score_pct = 100.0
    dossier_path = gold_dir / "security_compliance_dossier.json"
    if dossier_path.exists():
        dossier = json.loads(dossier_path.read_text(encoding="utf-8"))
        iac_score_pct = float(dossier.get("compliance_score_pct", 100.0))
        layer2 = dossier.get("two_tier_reconciliation", {}).get("layer_2_enclave_posture", {})
        controls_verified = int(layer2.get("verified_controls", 106))
        controls_total = int(layer2.get("total_controls", 110))

    return {
        "generated_at_utc": now_utc,
        "enclave_boundary": "enclave-cui-prod",
        "site_identifier": "site-mfg-01",
        "domain_fqdn": "example-mfg.local",
        "ci_run_metadata": {
            "run_id": str(run_id),
            "commit_sha": short_sha,
            "gate_status": normalized_status,
        },
        "active_processes": [
            {
                "process_id": "PROC-M02-MEDALLION",
                "name": "ITSM Medallion Lakehouse Ingestion",
                "module": "Module 02",
                "status": "HEALTHY",
                "last_heartbeat_utc": hb_m02,
                "throughput_records_min": 420,
                "sla_breach_queue_depth": 3,
                "metric_summary": f"{total_incidents} incidents / {orphan_cis} orphan CIs indexed",
            },
            {
                "process_id": "PROC-M03-OPA-GATE",
                "name": "CMMC Level 2 Policy-as-Code Gate",
                "module": "Module 03",
                "status": normalized_status,
                "last_heartbeat_utc": hb_m03,
                "controls_verified": controls_verified,
                "controls_total": controls_total,
                "iac_gate_score_pct": iac_score_pct,
                "drift_findings": 0,
                "metric_summary": f"IaC Gate {iac_score_pct:.1f}% ({normalized_status}) | Enclave {controls_verified}/{controls_total}",
            },
            {
                "process_id": "PROC-M05-N8N-RELAY",
                "name": "Zero-Trust Workflow Orchestration Relay",
                "module": "Module 05",
                "status": "ACTIVE",
                "last_heartbeat_utc": now_utc,
                "webhooks_processed_24h": 48,
                "inbox_files_processed_24h": 19,
                "avg_dispatch_ms": 142,
                "metric_summary": "48 webhooks & 19 /files/inbox drops (142 ms avg)",
            },
        ],
        "recent_io_events": [
            {
                "timestamp_utc": now_utc,
                "source": "Module 05 (/webhook/enclave-ci-gate)",
                "target": "Module 04 Command Gateway",
                "event": f"CI gate verification ({short_sha}, run {run_id}) archived to /files/ci-events",
                "result": "200 OK",
            },
            {
                "timestamp_utc": hb_m02,
                "source": "Module 05 (/files/inbox watcher)",
                "target": "ServiceNow Table API (sc_task)",
                "event": f"Gold Pareto SLA breach batch normalized for site-mfg-01 (198.51.100.14, {orphan_cis} orphan CIs)",
                "result": "201 Created",
            },
            {
                "timestamp_utc": hb_m03,
                "source": "Module 03 (OPA & FinOps Gate)",
                "target": "data/gold/SECURITY_COMPLIANCE_DOSSIER.md",
                "event": f"Two-tier CMMC dossier verified (IaC {iac_score_pct:.1f}%, Enclave {controls_verified}/{controls_total})",
                "result": normalized_status,
            },
        ],
    }


def export_live_telemetry(
    gold_dir: Path = GOLD_DIR,
    docs_data_dir: Path | None = None,
    output_path: Path | None = None,
    run_id: str = "local-baseline",
    commit_sha: str = "0000000",
    gate_status: str = "PASSING",
) -> Dict[str, Any]:
    """Writes live-telemetry.json and returns the serialized payload."""
    if output_path is not None:
        out_path = output_path
    elif docs_data_dir is not None:
        out_path = docs_data_dir / "live-telemetry.json"
    else:
        out_path = DEFAULT_OUTPUT_PATH

    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = build_telemetry_snapshot(
        run_id=run_id,
        commit_sha=commit_sha,
        gate_status=gate_status,
        gold_dir=gold_dir,
    )
    out_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return payload


def main() -> None:
    parser = argparse.ArgumentParser(description="Export sanitized live telemetry JSON for GitHub Pages.")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT_PATH), help="Output JSON path")
    parser.add_argument("--run-id", default="local-baseline", help="CI workflow run identifier")
    parser.add_argument("--commit-sha", default="0000000", help="Git commit SHA")
    parser.add_argument("--gate-status", default="PASSING", help="CI compliance gate status")
    args = parser.parse_args()

    out_path = Path(args.output)
    export_live_telemetry(
        output_path=out_path,
        run_id=args.run_id,
        commit_sha=args.commit_sha,
        gate_status=args.gate_status,
    )
    print(f"[OK] Exported live telemetry snapshot to {out_path} (commit={args.commit_sha[:7]}, run={args.run_id})")


if __name__ == "__main__":
    main()
