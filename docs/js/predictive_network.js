/**
 * Predictive Risk & Compliance Neural Engine for the Defense Blueprint Command Gateway.
 * Zero-dependency ES module supporting both static CI artifacts (predictive_topology.json)
 * and live FastAPI / n8n telemetry injection via ingestTelemetry(payload).
 */

export const ACTIVATIONS = {
  sigmoid: {
    name: 'sigmoid',
    label: 'Sigmoid',
    formula: 'f(x) = 1 / (1 + e^-x)',
    fn: (x) => {
      const clamped = Math.max(-60, Math.min(60, x));
      return 1 / (1 + Math.exp(-clamped));
    },
    range: [0, 1],
  },
  relu: {
    name: 'relu',
    label: 'ReLU',
    formula: 'f(x) = max(0, x)',
    fn: (x) => (x > 0 ? x : 0),
    range: [0, 2],
  },
  tanh: {
    name: 'tanh',
    label: 'Tanh',
    formula: 'f(x) = tanh(x)',
    fn: (x) => Math.tanh(x),
    range: [-1, 1],
  },
};

function createSeededRandom(seed = 42) {
  let a = (seed >>> 0) || 1;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export class PredictiveNetwork {
  constructor(layerSizes = [4, 6, 4, 3], { activation = 'sigmoid', seed = 42 } = {}) {
    this.activationName = ACTIVATIONS[activation] ? activation : 'sigmoid';
    this.seed = seed;
    this.pulseCount = 0;
    this.lastInput = null;
    this.layerLabels = [];
    this.nodeLabels = [];
    this.nodeMetadata = [];
    this.telemetryMeta = {
      source: 'enclave-cui-prod-reconciliation',
      timestamp: null,
      metrics: {},
    };
    this.reconfigure(layerSizes);
  }

  reconfigure(layerSizes) {
    if (!Array.isArray(layerSizes) || layerSizes.length < 2) {
      throw new Error('layerSizes must be an array with at least 2 layers.');
    }
    this.layerSizes = layerSizes.map((n) => Math.max(1, Math.floor(Number(n) || 1)));
    const rng = createSeededRandom(this.seed);

    this.weights = [];
    for (let l = 0; l < this.layerSizes.length - 1; l += 1) {
      const fromCount = this.layerSizes[l];
      const toCount = this.layerSizes[l + 1];
      const scale = Math.sqrt(2 / (fromCount + toCount));
      const matrix = [];
      for (let to = 0; to < toCount; to += 1) {
        const row = [];
        for (let from = 0; from < fromCount; from += 1) {
          row.push((rng() * 2 - 1) * scale);
        }
        matrix.push(row);
      }
      this.weights.push(matrix);
    }

    this.biases = this.layerSizes.map((size, l) =>
      Array.from({ length: size }, () => (l === 0 ? 0 : (rng() * 2 - 1) * 0.35))
    );
    this.activations = this.layerSizes.map((size) => Array(size).fill(0));
    this.preActivations = this.layerSizes.map((size) => Array(size).fill(0));
    this.lastInput = null;
  }

  setActivation(name) {
    if (!ACTIVATIONS[name]) return;
    this.activationName = name;
    if (this.lastInput) {
      this.forward(this.lastInput, { countPulse: false });
    }
  }

  _buildEdgeSignals() {
    const edgeSignals = [];
    for (let l = 0; l < this.layerSizes.length - 1; l += 1) {
      const fromActs = this.activations[l];
      const layerWeights = this.weights[l];
      for (let to = 0; to < this.layerSizes[l + 1]; to += 1) {
        for (let from = 0; from < this.layerSizes[l]; from += 1) {
          const weight = layerWeights[to][from];
          const sourceActivation = fromActs[from] ?? 0;
          const signal = sourceActivation * weight;
          edgeSignals.push({
            layerIndex: l,
            from,
            to,
            weight,
            sourceActivation,
            signal,
            strength: Math.min(1, Math.abs(signal) * 0.75),
          });
        }
      }
    }
    return edgeSignals;
  }

  forward(inputVector, { countPulse = true } = {}) {
    const expected = this.layerSizes[0];
    const clamped = Array.from({ length: expected }, (_, i) => {
      const v = Number(inputVector?.[i] ?? 0);
      return Number.isFinite(v) ? v : 0;
    });

    this.activations[0] = [...clamped];
    this.preActivations[0] = [...clamped];
    const actFn = ACTIVATIONS[this.activationName].fn;

    for (let l = 1; l < this.layerSizes.length; l += 1) {
      const prev = this.activations[l - 1];
      const wMat = this.weights[l - 1];
      const bVec = this.biases[l];
      for (let to = 0; to < this.layerSizes[l]; to += 1) {
        let z = bVec[to] ?? 0;
        for (let from = 0; from < prev.length; from += 1) {
          z += (wMat[to]?.[from] ?? 0) * prev[from];
        }
        this.preActivations[l][to] = z;
        this.activations[l][to] = actFn(z);
      }
    }

    this.lastInput = [...clamped];
    if (countPulse) this.pulseCount += 1;

    return {
      input: [...clamped],
      activations: this.activations.map((layer) => [...layer]),
      preActivations: this.preActivations.map((layer) => [...layer]),
      output: [...this.activations[this.activations.length - 1]],
      edgeSignals: this._buildEdgeSignals(),
      pulseId: this.pulseCount,
    };
  }

  /**
   * Injects static CI artifact or live FastAPI / n8n telemetry JSON into network state.
   * Returns { ok, topologyChanged, result } so the 3D scene can rebuild & cascade pulses.
   */
  ingestTelemetry(payload) {
    if (!payload || typeof payload !== 'object') {
      return { ok: false, topologyChanged: false, result: null };
    }

    let topologyChanged = false;
    if (Array.isArray(payload.layers) && payload.layers.length >= 2) {
      const nextShape = payload.layers.map((n) => Math.max(1, Math.floor(Number(n) || 1)));
      const shapeDiff =
        nextShape.length !== this.layerSizes.length ||
        nextShape.some((size, i) => size !== this.layerSizes[i]);
      if (shapeDiff) {
        this.reconfigure(nextShape);
        topologyChanged = true;
      }
    }

    if (typeof payload.activation === 'string' && ACTIVATIONS[payload.activation]) {
      this.activationName = payload.activation;
    }

    const incomingLayerTitles = Array.isArray(payload.layer_titles)
      ? payload.layer_titles
      : Array.isArray(payload.layer_labels)
        ? payload.layer_labels
        : null;
    if (incomingLayerTitles) {
      this.layerLabels = [...incomingLayerTitles];
    }

    const incomingNodeMeta = Array.isArray(payload.node_metadata)
      ? payload.node_metadata
      : Array.isArray(payload.node_labels)
        ? payload.node_labels
        : null;
    if (incomingNodeMeta) {
      this.nodeMetadata = incomingNodeMeta.map((layer) =>
        Array.isArray(layer) ? layer.map((item) => ({ ...item })) : []
      );
      this.nodeLabels = this.nodeMetadata;
    }

    if (Array.isArray(payload.weights) && payload.weights.length === this.weights.length) {
      const validWeights = payload.weights.every(
        (mat, l) =>
          Array.isArray(mat) &&
          mat.length === this.layerSizes[l + 1] &&
          mat.every((row) => Array.isArray(row) && row.length === this.layerSizes[l])
      );
      if (validWeights) {
        this.weights = payload.weights.map((mat) => mat.map((row) => row.map((v) => Number(v) || 0)));
      }
    }

    if (Array.isArray(payload.biases) && payload.biases.length === this.biases.length) {
      const validBiases = payload.biases.every(
        (vec, l) => Array.isArray(vec) && vec.length === this.layerSizes[l]
      );
      if (validBiases) {
        this.biases = payload.biases.map((vec) => vec.map((v) => Number(v) || 0));
      }
    }

    let result;
    if (
      Array.isArray(payload.activations) &&
      payload.activations.length === this.layerSizes.length
    ) {
      this.activations = payload.activations.map((vals, l) =>
        Array.from({ length: this.layerSizes[l] }, (_, i) => {
          const v = Number(vals?.[i] ?? 0);
          return Number.isFinite(v) ? v : 0;
        })
      );
      if (
        Array.isArray(payload.pre_activations) &&
        payload.pre_activations.length === this.layerSizes.length
      ) {
        this.preActivations = payload.pre_activations.map((vals, l) =>
          Array.from({ length: this.layerSizes[l] }, (_, i) => Number(vals?.[i] ?? 0))
        );
      } else {
        this.preActivations = this.activations.map((vals) => [...vals]);
      }
      this.lastInput = [...this.activations[0]];
      this.pulseCount += 1;
      result = {
        input: [...this.activations[0]],
        activations: this.activations.map((layer) => [...layer]),
        preActivations: this.preActivations.map((layer) => [...layer]),
        output: [...this.activations[this.activations.length - 1]],
        edgeSignals: this._buildEdgeSignals(),
        pulseId: this.pulseCount,
      };
    } else if (Array.isArray(payload.inputs)) {
      result = this.forward(payload.inputs, { countPulse: true });
    } else {
      const fallback = this.lastInput || Array.from({ length: this.layerSizes[0] }, () => 0.5);
      result = this.forward(fallback, { countPulse: true });
    }

    this.telemetryMeta = {
      source: payload.source || 'live-endpoint',
      timestamp: payload.timestamp || new Date().toISOString(),
      metrics: payload.metrics && typeof payload.metrics === 'object' ? { ...payload.metrics } : {},
    };

    return { ok: true, topologyChanged, result };
  }

  getNodeMeta(layerIndex, nodeIndex) {
    const meta = this.nodeMetadata?.[layerIndex]?.[nodeIndex] || this.nodeLabels?.[layerIndex]?.[nodeIndex];
    const defaultRole =
      layerIndex === 0
        ? 'Input Signal'
        : layerIndex === this.layerSizes.length - 1
          ? 'Predictive Output'
          : 'Hidden Feature';
    if (meta) {
      return {
        role: defaultRole,
        why: meta.detail || 'Aggregates weighted upstream telemetry signals.',
        nist: '3.12.3',
        artifact: 'docs/data/predictive_topology.json',
        ...meta,
      };
    }
    const prefix =
      layerIndex === 0
        ? 'IN'
        : layerIndex === this.layerSizes.length - 1
          ? 'OUT'
          : `H${layerIndex}`;
    return {
      id: `${prefix}-${nodeIndex + 1}`,
      label: `Layer ${layerIndex} Node ${nodeIndex + 1}`,
      role: defaultRole,
      nist: '3.12.3',
      artifact: 'docs/data/predictive_topology.json',
      detail: 'Dynamically ingested telemetry feature node.',
      why: 'Aggregates weighted upstream telemetry signals into downstream risk predictions.',
    };
  }

  getLayerLabel(layerIndex) {
    if (this.layerLabels[layerIndex]) return this.layerLabels[layerIndex];
    if (layerIndex === 0) return 'Telemetry Inputs';
    if (layerIndex === this.layerSizes.length - 1) return 'Predictive Outcomes';
    return `Hidden Layer ${layerIndex}`;
  }

  getNodeDetails(layerIndex, nodeIndex) {
    if (
      layerIndex < 0 ||
      layerIndex >= this.layerSizes.length ||
      nodeIndex < 0 ||
      nodeIndex >= this.layerSizes[layerIndex]
    ) {
      return null;
    }

    const meta = this.getNodeMeta(layerIndex, nodeIndex);
    const activation = this.activations[layerIndex][nodeIndex] ?? 0;
    const preActivation = this.preActivations[layerIndex][nodeIndex] ?? 0;
    const bias = this.biases[layerIndex][nodeIndex] ?? 0;

    const incoming = [];
    if (layerIndex > 0) {
      for (let from = 0; from < this.layerSizes[layerIndex - 1]; from += 1) {
        const weight = this.weights[layerIndex - 1][nodeIndex][from];
        const sourceActivation = this.activations[layerIndex - 1][from] ?? 0;
        const fromMeta = this.getNodeMeta(layerIndex - 1, from);
        incoming.push({
          fromLayer: layerIndex - 1,
          fromIndex: from,
          fromId: fromMeta.id,
          fromLabel: fromMeta.label,
          weight,
          sourceActivation,
          contribution: sourceActivation * weight,
        });
      }
      incoming.sort((a, b) => Math.abs(b.weight) - Math.abs(a.weight));
    }

    const outgoing = [];
    if (layerIndex < this.layerSizes.length - 1) {
      for (let to = 0; to < this.layerSizes[layerIndex + 1]; to += 1) {
        const weight = this.weights[layerIndex][to][nodeIndex];
        const toMeta = this.getNodeMeta(layerIndex + 1, to);
        outgoing.push({
          toLayer: layerIndex + 1,
          toIndex: to,
          toId: toMeta.id,
          toLabel: toMeta.label,
          weight,
          contribution: activation * weight,
        });
      }
      outgoing.sort((a, b) => Math.abs(b.weight) - Math.abs(a.weight));
    }

    return {
      layerIndex,
      nodeIndex,
      layerLabel: this.getLayerLabel(layerIndex),
      ...meta,
      activation,
      preActivation,
      bias,
      activationFn: this.activationName,
      incoming,
      outgoing,
    };
  }

  getStats() {
    const totalNodes = this.layerSizes.reduce((acc, n) => acc + n, 0);
    let totalSynapses = 0;
    for (let l = 0; l < this.layerSizes.length - 1; l += 1) {
      totalSynapses += this.layerSizes[l] * this.layerSizes[l + 1];
    }
    return {
      layers: [...this.layerSizes],
      totalNodes,
      totalSynapses,
      activationFn: this.activationName,
      pulseCount: this.pulseCount,
    };
  }
}
