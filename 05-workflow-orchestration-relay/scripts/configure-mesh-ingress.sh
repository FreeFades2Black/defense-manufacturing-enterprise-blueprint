#!/usr/bin/env bash
# ==============================================================================
# METADATA HEADER: ENGINEERING & GOVERNANCE ALIGNMENT
# Artifact:        05-workflow-orchestration-relay/scripts/configure-mesh-ingress.sh
# Domain Scope:    site-mfg-01 | enclave-cui-prod | org-enterprise-it
# NIST SP 800-171: 3.1.12 (Remote Access Control), 3.13.1 (Boundary Protection),
#                  3.13.8 (Cryptographic Protection in Transit)
# ITIL 4 / PMI:    Encrypted Control-Plane Access Without Public Ingress
# ==============================================================================
set -euo pipefail

RELAY_PORT="${1:-5678}"

if ! command -v tailscale >/dev/null 2>&1; then
  echo "[ERROR] tailscale CLI not found on host. Install tailscale and authenticate node first." >&2
  exit 1
fi

if ! systemctl is-active --quiet tailscaled; then
  echo "[ERROR] tailscaled.service is not active. Run: sudo systemctl enable --now tailscaled" >&2
  exit 1
fi

echo "[INFO] Binding encrypted mesh ingress proxy to 127.0.0.1:${RELAY_PORT}..."
tailscale serve --bg "${RELAY_PORT}"

echo "[OK] Active mesh serve status:"
tailscale serve status
