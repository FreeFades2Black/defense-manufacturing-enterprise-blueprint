/**
 * Command Gateway Tab 4 Controller — 3D Predictive Risk & Compliance Topology.
 * Loads ./data/predictive_topology.json automatically in GitHub Pages static mode,
 * supports live FastAPI / n8n webhook polling (?endpoint=http://127.0.0.1:8000/api/telemetry)
 * with graceful fallback, and renders human-readable NIST 800-171 node inspection.
 */

import { PredictiveNetwork, ACTIVATIONS } from './predictive_network.js';
import { PredictiveScene } from './predictive_scene.js';

const DEFAULT_FALLBACK_TOPOLOGY = {
  source: 'enclave-cui-prod-reconciliation',
  activation: 'sigmoid',
  layers: [4, 6, 4, 3],
  layer_labels: [
    'Telemetry Inputs',
    'NIST 800-171 & Subsystems',
    'Risk Propagation',
    'Predictive Outcomes',
  ],
  node_labels: [
    [
      { id: 'SIG-IAC', label: 'IaC / OPA Gate Health', nist: '3.4.2', artifact: 'cmmc_enclave_guardrails.rego', detail: 'Layer 1 declarative policy gate pass rate.' },
      { id: 'SIG-POAM', label: 'POA&M Aging Pressure', nist: '3.12.2', artifact: 'security_compliance_dossier.json', detail: 'Active 180-day POA&M remediation pressure.' },
      { id: 'SIG-CMDB', label: 'CMDB & Enclave Drift', nist: '3.4.1', artifact: 'medallion_gold_summary.json', detail: 'ServiceNow MID Server orphan CI ratio.' },
      { id: 'SIG-ITSM', label: 'ITSM / ERP Queue Drag', nist: '3.12.3', artifact: 'gold_pareto_bottlenecks.csv', detail: '90-day multi-hop ticket drag.' },
    ],
    [
      { id: 'AC.L2-3.1.1', label: 'AC Access Control (5-pt)', nist: '3.1.1', artifact: 'identity_conditional_access.tf', detail: 'DFARS 5-point access control family.' },
      { id: 'IA.L2-3.5.3', label: 'IA Phishing-Resistant MFA (5-pt)', nist: '3.5.3', artifact: 'identity_conditional_access.tf', detail: 'DFARS 5-point FIDO2/PIV MFA enforcement.' },
      { id: 'CM.L2-3.4.2', label: 'CM Baseline Config (3-pt)', nist: '3.4.2', artifact: 'EnclaveServerBaselineDSC.ps1', detail: 'DFARS 3-point DSC server baseline.' },
      { id: 'AU.L2-3.3.1', label: 'AU Immutable Audit (3-pt)', nist: '3.3.1', artifact: 'main.tf', detail: 'DFARS 3-point 365-day SIEM retention.' },
      { id: 'SC.L2-3.13.1', label: 'SC Boundary & FIPS Crypto (5-pt)', nist: '3.13.1', artifact: 'network_enclave.tf', detail: 'DFARS 5-point NSG & FIPS 140-2/3 boundary.' },
      { id: 'OPS-CUTOVER', label: 'ERP / PLM Cutover Readiness', nist: '3.8.9', artifact: 'metrics_engine.py', detail: 'site-mfg-01 ERP/PLM cutover stability.' },
    ],
    [
      { id: 'PROP-SPRS', label: 'SPRS Deduction Vector', nist: '3.12.1', artifact: 'SECURITY_COMPLIANCE_DOSSIER.md', detail: 'Weighted DFARS 1-, 3-, and 5-point deductions.' },
      { id: 'PROP-CUI', label: 'CUI Boundary Risk', nist: '3.13.8', artifact: 'keyvault_tls.tf', detail: 'Identity, crypto, and boundary correlation.' },
      { id: 'PROP-SCHED', label: 'Cutover Bottleneck Propagation', nist: '3.4.3', artifact: 'dashboard-data.json', detail: 'Schedule slippage propagation across site-mfg-01.' },
      { id: 'PROP-FINOPS', label: 'FinOps & Rework Exposure', nist: '3.12.3', artifact: 'finops_infracost_gate.json', detail: 'Budget delta and remediation rework exposure.' },
    ],
    [
      { id: 'OUT-SPRS', label: 'SPRS Threshold Breach Risk', nist: '3.12.1', artifact: 'security_compliance_dossier.json', detail: 'Probability of 110->88 threshold breach.' },
      { id: 'OUT-POAM', label: '180-Day POA&M Expiry Risk', nist: '3.12.2', artifact: 'docs/index.html#tab-raid', detail: 'Conditional certification window expiry risk.' },
      { id: 'OUT-SCHED', label: 'ERP Cutover Schedule Slip', nist: '3.4.3', artifact: 'dashboard-data.json', detail: 'site-mfg-01 cutover schedule slip probability.' },
    ],
  ],
  inputs: [1.0, 0.2667, 0.2333, 0.5547],
  metrics: { iac_gate_pct: 100.0, enclave_readiness_pct: 96.4, active_poams: 4, spi: 0.98 },
  default_scenario: 'baseline',
  scenarios: {},
};

const POLL_MS = 1800;

let topologyArtifact = null;
let network = null;
let scene = null;
let activeScenarioKey = 'baseline';
let continuousOn = true;
let liveMode = false;
let autoRotate = true;
let labelsVisible = true;
let focusTopK = 3;
let lastLiveTimestamp = null;
let selectedNode = null;
let hoveredNode = null;
let pulseTimer = null;
let livePollTimer = null;
let initialized = false;

function $(id) {
  return document.getElementById(id);
}

function riskTier(pct) {
  if (pct >= 65) return { label: 'HIGH RISK', cls: 'high' };
  if (pct >= 35) return { label: 'ELEVATED', cls: 'warn' };
  return { label: 'NOMINAL', cls: 'pass' };
}

function updateOutcomeCards() {
  if (!network) return;
  const out = network.activations[network.activations.length - 1] || [0, 0, 0];
  const mappings = [
    { valId: 'pred-out-sprs', pillId: 'pred-pill-sprs', value: out[0] ?? 0 },
    { valId: 'pred-out-poam', pillId: 'pred-pill-poam', value: out[1] ?? 0 },
    { valId: 'pred-out-sched', pillId: 'pred-pill-sched', value: out[2] ?? 0 },
  ];

  for (const item of mappings) {
    const pct = Math.max(0, Math.min(100, item.value * 100));
    const tier = riskTier(pct);
    const valEl = $(item.valId);
    const pillEl = $(item.pillId);
    if (valEl) valEl.textContent = `${pct.toFixed(1)}%`;
    if (pillEl) {
      pillEl.textContent = tier.label;
      pillEl.className = `pill ${tier.cls}`;
    }
  }
}

function updateTelemetryStrip(statusText, statusCls, metrics) {
  const srcEl = $('pred-telemetry-source');
  if (srcEl) {
    srcEl.textContent = statusText;
    srcEl.className = `pill ${statusCls}`;
  }
  const metricsEl = $('pred-telemetry-metrics');
  if (metricsEl) {
    const entries = Object.entries(metrics || {});
    metricsEl.textContent = entries.length
      ? entries.map(([k, v]) => `${k}: ${v}`).join('  |  ')
      : 'enclave-cui-prod | site-mfg-01';
  }
  const stats = network?.getStats();
  if (stats) {
    const archEl = $('pred-arch-readout');
    if (archEl) {
      archEl.textContent = `${stats.layers.join(' → ')} (${stats.totalNodes} nodes · ${stats.totalSynapses} synapses · Pulse #${stats.pulseCount})`;
    }
  }
}

function renderNodeInspector() {
  const emptyEl = $('pred-inspector-empty');
  const detailEl = $('pred-inspector-detail');
  const badgeEl = $('pred-inspector-badge');
  if (!emptyEl || !detailEl || !network) return;

  const ref = selectedNode || hoveredNode;
  if (!ref) {
    emptyEl.style.display = 'block';
    detailEl.style.display = 'none';
    if (badgeEl) badgeEl.textContent = 'Click or hover a 3D sphere';
    return;
  }

  const d = network.getNodeDetails(ref.layerIndex, ref.nodeIndex);
  if (!d) return;

  emptyEl.style.display = 'none';
  detailEl.style.display = 'block';
  if (badgeEl) {
    const kLabel = focusTopK > 0 ? `Top ${focusTopK} Paths` : 'All Paths';
    badgeEl.textContent = selectedNode ? `Pinned · ${kLabel}` : `Preview · ${kLabel}`;
  }

  $('pred-node-id').textContent = d.id;
  $('pred-node-label').textContent = d.label;
  $('pred-node-layer').textContent = `${d.layerLabel} · NIST ${d.nist}`;
  const roleEl = $('pred-node-role');
  if (roleEl) roleEl.textContent = `${d.role || 'Node'} · Live Activation: ${d.activation.toFixed(3)}`;
  const whyEl = $('pred-node-why');
  if (whyEl) whyEl.textContent = d.why || d.detail || '';
  const driverEl = $('pred-driver-summary');
  if (driverEl) {
    const topIn = d.incoming[0];
    const topOut = d.outgoing[0];
    const parts = [];
    if (topIn) {
      const sign = topIn.weight >= 0 ? `+${topIn.weight.toFixed(2)}` : topIn.weight.toFixed(2);
      parts.push(`Top driver: ${topIn.fromId} (${sign})`);
    }
    if (topOut) {
      const sign = topOut.weight >= 0 ? `+${topOut.weight.toFixed(2)}` : topOut.weight.toFixed(2);
      parts.push(`Strongest downstream link: ${topOut.toId} (${sign})`);
    }
    driverEl.textContent = parts.join('  •  ') || 'Terminal layer node';
  }
  $('pred-node-artifact').textContent = d.artifact;
  $('pred-node-act').textContent = `${(d.activation * 100).toFixed(1)}% (${d.activation.toFixed(3)})`;
  $('pred-node-z').textContent = d.layerIndex === 0 ? 'Input Feature' : d.preActivation.toFixed(3);
  $('pred-node-bias').textContent = d.layerIndex === 0 ? '—' : (d.bias >= 0 ? `+${d.bias.toFixed(2)}` : d.bias.toFixed(2));

  const renderSynRows = (containerId, rows, dir) => {
    const el = $(containerId);
    if (!el) return;
    if (!rows.length) {
      el.innerHTML = `<div class="pred-syn-empty">${dir === 'in' ? 'Telemetry input layer (no upstream synapses)' : 'Outcome risk layer (terminal prediction)'}</div>`;
      return;
    }
    el.innerHTML = rows
      .map((r, idx) => {
        const isPos = r.weight >= 0;
        const isTop = focusTopK <= 0 || idx < focusTopK;
        const targetLayer = dir === 'in' ? r.fromLayer : r.toLayer;
        const targetIndex = dir === 'in' ? r.fromIndex : r.toIndex;
        const peerId = dir === 'in' ? r.fromId : r.toId;
        const peerLabel = dir === 'in' ? r.fromLabel : r.toLabel;
        const signStr = r.weight >= 0 ? `+${r.weight.toFixed(2)}` : r.weight.toFixed(2);
        const arrow = dir === 'in' ? '←' : '→';
        return `
          <button type="button" class="pred-syn-row ${isTop ? 'is-top' : 'is-dim'}" data-layer="${targetLayer}" data-node="${targetIndex}">
            <span class="pred-syn-name">${arrow} <code>${peerId}</code> ${peerLabel}</span>
            <span class="pred-syn-weight ${isPos ? 'pos' : 'neg'}">${signStr}</span>
          </button>
        `;
      })
      .join('');

    el.querySelectorAll('.pred-syn-row').forEach((btn) => {
      btn.addEventListener('click', () => {
        const refNext = {
          layerIndex: Number(btn.dataset.layer),
          nodeIndex: Number(btn.dataset.node),
        };
        selectedNode = refNext;
        scene?.setSelectedNode(refNext);
        renderNodeInspector();
      });
    });
  };

  renderSynRows('pred-incoming-list', d.incoming, 'in');
  renderSynRows('pred-outgoing-list', d.outgoing, 'out');
}

function applyScenario(scenarioKey, { jitter = false } = {}) {
  if (!topologyArtifact || !network || !scene) return;
  activeScenarioKey = scenarioKey;
  const scenario = topologyArtifact.scenarios?.[scenarioKey];

  const baseInputs = scenario?.inputs || topologyArtifact.inputs || [0.95, 0.25, 0.25, 0.5];
  const inputs = jitter
    ? baseInputs.map((v) => Math.max(0.02, Math.min(0.99, v + (Math.random() - 0.5) * 0.04)))
    : [...baseInputs];

  const payload = {
    source: scenario ? `CI Artifact · ${scenario.badge}` : topologyArtifact.source,
    timestamp: topologyArtifact.timestamp,
    layers: topologyArtifact.layers,
    layer_titles: topologyArtifact.layer_titles || topologyArtifact.layer_labels,
    layer_labels: topologyArtifact.layer_labels,
    node_metadata: topologyArtifact.node_metadata || topologyArtifact.node_labels,
    node_labels: topologyArtifact.node_labels,
    weights: topologyArtifact.weights,
    biases: topologyArtifact.biases,
    inputs,
    activations: jitter ? null : scenario?.activations || null,
    pre_activations: jitter ? null : scenario?.pre_activations || null,
    metrics: scenario?.metrics || topologyArtifact.metrics || {},
  };

  const { ok, topologyChanged, result } = network.ingestTelemetry(payload);
  if (!ok) return;
  if (topologyChanged) {
    scene.buildNetwork(network);
  }
  scene.triggerPulse(result);

  const descEl = $('pred-scenario-desc');
  if (descEl && scenario?.description) {
    descEl.textContent = scenario.description;
  }

  document.querySelectorAll('#pred-scenario-group .filter-btn').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.scenario === scenarioKey);
  });

  updateOutcomeCards();
  updateTelemetryStrip(
    liveMode ? 'FALLBACK: CI Artifact (Endpoint Offline)' : `STATIC CI ARTIFACT · ${scenario?.badge || 'BASELINE'}`,
    liveMode ? 'warn' : 'pass',
    payload.metrics
  );
  renderNodeInspector();
}

async function pollLiveEndpoint() {
  if (!liveMode || !network || !scene) return;
  const endpointInput = $('pred-endpoint-url');
  const url = (endpointInput?.value || 'http://127.0.0.1:8000/api/telemetry').trim();
  if (!url) return;

  try {
    const res = await fetch(url, { cache: 'no-store' });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const payload = await res.json();

    if (!payload.timestamp || payload.timestamp !== lastLiveTimestamp) {
      lastLiveTimestamp = payload.timestamp || new Date().toISOString();
      const { ok, topologyChanged, result } = network.ingestTelemetry(payload);
      if (ok) {
        if (topologyChanged) {
          selectedNode = null;
          hoveredNode = null;
          scene.buildNetwork(network);
        }
        scene.triggerPulse(result);
        updateOutcomeCards();
        updateTelemetryStrip(`LIVE: ${network.telemetryMeta.source}`, 'pass', network.telemetryMeta.metrics);
        renderNodeInspector();
      }
    }
  } catch (_) {
    // Automatic graceful fallback to static/synthetic scenario pulse when endpoint is offline
    applyScenario(activeScenarioKey, { jitter: true });
  }
}

function syncTimers() {
  if (pulseTimer) {
    clearInterval(pulseTimer);
    pulseTimer = null;
  }
  if (livePollTimer) {
    clearInterval(livePollTimer);
    livePollTimer = null;
  }

  const tabPanel = $('tab-predictive');
  if (liveMode) {
    livePollTimer = setInterval(() => {
      if (tabPanel?.classList.contains('active') && !document.hidden) {
        pollLiveEndpoint();
      }
    }, POLL_MS);
    pollLiveEndpoint();
  } else if (continuousOn) {
    pulseTimer = setInterval(() => {
      if (tabPanel?.classList.contains('active') && !document.hidden) {
        applyScenario(activeScenarioKey, { jitter: true });
      }
    }, 2200);
  }
}

async function initPredictiveGateway() {
  if (initialized) {
    scene?.resize();
    return;
  }
  const viewport = $('predictive-viewport');
  const labelOverlay = $('predictive-layer-labels');
  if (!viewport) return;
  initialized = true;

  let loaded = DEFAULT_FALLBACK_TOPOLOGY;
  try {
    const res = await fetch(`./data/predictive_topology.json?t=${Date.now()}`, { cache: 'no-store' });
    if (res.ok) {
      loaded = await res.json();
    }
  } catch (_) {
    /* Fallback to embedded sanitized topology when opened via file:// */
  }
  topologyArtifact = loaded;

  network = new PredictiveNetwork(loaded.layers || [4, 6, 4, 3], {
    activation: loaded.activation || 'sigmoid',
  });
  scene = new PredictiveScene(viewport, labelOverlay, {
    onNodeHover: (ref) => {
      hoveredNode = ref;
      if (!selectedNode) renderNodeInspector();
    },
    onNodeSelect: (ref) => {
      selectedNode = ref;
      renderNodeInspector();
    },
  });

  // Ingest baseline first so labels/weights exist before building the 3D scene
  network.ingestTelemetry(loaded);
  scene.buildNetwork(network);

  // Check URL query parameter ?endpoint=... for direct live FastAPI/n8n mode
  const urlEndpoint = new URLSearchParams(window.location.search).get('endpoint');
  const endpointInput = $('pred-endpoint-url');
  if (urlEndpoint && endpointInput) {
    endpointInput.value = urlEndpoint;
    liveMode = true;
    const liveBtn = $('pred-btn-live');
    if (liveBtn) {
      liveBtn.textContent = 'Live Telemetry: ON';
      liveBtn.classList.add('on');
    }
  }

  // Bind Scenario Preset buttons
  $('pred-scenario-group')?.addEventListener('click', (e) => {
    const btn = e.target.closest('.filter-btn');
    if (!btn?.dataset.scenario) return;
    liveMode = false;
    const liveBtn = $('pred-btn-live');
    if (liveBtn) {
      liveBtn.textContent = 'Live Telemetry: OFF';
      liveBtn.classList.remove('on');
    }
    applyScenario(btn.dataset.scenario, { jitter: false });
    syncTimers();
  });

  // Bind Activation buttons
  $('pred-activation-group')?.addEventListener('click', (e) => {
    const btn = e.target.closest('.filter-btn');
    if (!btn?.dataset.act || !ACTIVATIONS[btn.dataset.act]) return;
    $('pred-activation-group').querySelectorAll('.filter-btn').forEach((b) => {
      b.classList.toggle('active', b === btn);
    });
    network.setActivation(btn.dataset.act);
    const result = network.forward(network.lastInput || topologyArtifact.inputs, { countPulse: true });
    scene.triggerPulse(result);
    updateOutcomeCards();
    renderNodeInspector();
  });

  // Step Pulse, Continuous, Auto-Rotate, Reset, Live Mode, Unpin
  $('pred-btn-step')?.addEventListener('click', () => {
    applyScenario(activeScenarioKey, { jitter: true });
  });

  $('pred-btn-continuous')?.addEventListener('click', (e) => {
    continuousOn = !continuousOn;
    e.currentTarget.textContent = `Auto-Pulse: ${continuousOn ? 'ON' : 'OFF'}`;
    e.currentTarget.classList.toggle('on', continuousOn);
    syncTimers();
  });

  $('pred-btn-rotate')?.addEventListener('click', (e) => {
    autoRotate = !autoRotate;
    e.currentTarget.textContent = `Auto-Rotate: ${autoRotate ? 'ON' : 'OFF'}`;
    e.currentTarget.classList.toggle('on', autoRotate);
    scene.setAutoRotate(autoRotate);
  });

  $('pred-btn-labels')?.addEventListener('click', (e) => {
    labelsVisible = !labelsVisible;
    e.currentTarget.textContent = `3D Labels: ${labelsVisible ? 'ON' : 'OFF'}`;
    e.currentTarget.classList.toggle('on', labelsVisible);
    scene.setLabelsVisible(labelsVisible);
  });

  $('pred-btn-topk')?.addEventListener('click', (e) => {
    const cycle = [3, 2, 0];
    const nextIdx = (cycle.indexOf(focusTopK) + 1) % cycle.length;
    focusTopK = cycle[nextIdx];
    e.currentTarget.textContent = focusTopK > 0 ? `Focus: Top ${focusTopK}` : 'Focus: All';
    scene.setTopK(focusTopK);
    renderNodeInspector();
  });

  $('pred-btn-reset')?.addEventListener('click', () => {
    scene.resetCamera();
  });

  $('pred-btn-live')?.addEventListener('click', (e) => {
    liveMode = !liveMode;
    lastLiveTimestamp = null;
    e.currentTarget.textContent = `Live Telemetry: ${liveMode ? 'ON' : 'OFF'}`;
    e.currentTarget.classList.toggle('on', liveMode);
    syncTimers();
  });

  $('pred-btn-unpin')?.addEventListener('click', () => {
    selectedNode = null;
    scene.clearSynapseHighlight();
    renderNodeInspector();
  });

  // Keyboard shortcuts when Tab 4 is active: Space (pulse), Esc (clear focus), R (reset camera)
  window.addEventListener('keydown', (e) => {
    const tabPanel = $('tab-predictive');
    if (!tabPanel?.classList.contains('active')) return;
    const tag = e.target?.tagName?.toUpperCase();
    if (tag === 'INPUT' || tag === 'TEXTAREA') return;
    if (e.key === 'Escape' && selectedNode) {
      e.preventDefault();
      selectedNode = null;
      scene.clearSynapseHighlight();
      renderNodeInspector();
      return;
    }
    if (tag === 'BUTTON') return;
    if (e.code === 'Space') {
      e.preventDefault();
      applyScenario(activeScenarioKey, { jitter: true });
    } else if (e.key.toLowerCase() === 'r' && !e.metaKey && !e.ctrlKey && !e.altKey) {
      e.preventDefault();
      scene.resetCamera();
    }
  });

  // Default to inspecting a high-impact 5-point control node (IA.L2-3.5.3) so executives immediately see explainability
  selectedNode = { layerIndex: 1, nodeIndex: 1 };
  scene.setSelectedNode(selectedNode);
  applyScenario(loaded.default_scenario || 'baseline', { jitter: false });
  syncTimers();
  requestAnimationFrame(() => scene?.resize());
  window.setTimeout(() => scene?.resize(), 150);

  window.__predictiveGateway = { network, scene, applyScenario, pollLiveEndpoint };
}

// Initialize lazily when Tab 4 is clicked (or immediately if ?tab=predictive or ?endpoint= is passed).
// Check document.readyState because ES modules importing Three.js from CDN often run after DOMContentLoaded.
function bootstrapPredictiveTab() {
  const tabBtn = document.querySelector('.tab-btn[data-tab="predictive"]');
  if (tabBtn) {
    tabBtn.addEventListener('click', () => {
      requestAnimationFrame(() => initPredictiveGateway());
    });
  }

  const params = new URLSearchParams(window.location.search);
  if (params.get('tab') === 'predictive' || params.get('endpoint')) {
    if (tabBtn) {
      tabBtn.click();
    } else {
      initPredictiveGateway();
    }
  } else if (document.getElementById('tab-predictive')?.classList.contains('active')) {
    initPredictiveGateway();
  }
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', bootstrapPredictiveTab);
} else {
  bootstrapPredictiveTab();
}
