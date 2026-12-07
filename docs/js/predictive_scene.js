/**
 * Three.js 3D Predictive Risk & Compliance Topology Scene for the Command Gateway.
 * Renders glowing neuron nodes arranged by layer, curved positive/negative weighted
 * synapses, cascading instanced signal pulses, bloom post-processing, OrbitControls,
 * and 3D-projected floating HTML layer column labels.
 */

import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { CSS2DRenderer, CSS2DObject } from 'three/addons/renderers/CSS2DRenderer.js';

const BG_COLOR = 0x070d18;
const SEGMENTS_PER_CURVE = 12;
const VERTS_PER_CURVE = SEGMENTS_PER_CURVE * 2;
const MAX_PULSES = 420;

const COLOR_POS = new THREE.Color('#38bdf8');
const COLOR_NEG = new THREE.Color('#ff3b82');
const COLOR_HEALTHY = new THREE.Color('#10b981');
const COLOR_WARN = new THREE.Color('#f59e0b');
const COLOR_DORMANT = new THREE.Color('#1e2d4d');
const COLOR_PULSE_POS = new THREE.Color(0.55, 1.85, 2.3);
const COLOR_PULSE_NEG = new THREE.Color(2.3, 0.52, 1.18);

export class PredictiveScene {
  constructor(container, labelOverlay, { onNodeHover, onNodeSelect } = {}) {
    this.container = container;
    this.labelOverlay = labelOverlay;
    this.onNodeHover = typeof onNodeHover === 'function' ? onNodeHover : null;
    this.onNodeSelect = typeof onNodeSelect === 'function' ? onNodeSelect : null;

    this.network = null;
    this.disposed = false;
    this.bloomEnabled = true;
    this.labelsVisible = true;
    this.pulseSpeed = 1.0;
    this.topK = 3;
    this.focusedSynapseSet = null;
    this.connectedNodeKeys = null;

    this.networkGroup = new THREE.Group();
    this.neuronMeshes = [];
    this.neuronGrid = [];
    this.nodeTagGrid = [];
    this.synapses = [];
    this.nodeSynapses = [];
    this.layerAnchors = [];
    this.layerLabelEls = [];
    this.activePulses = [];
    this.synapseLines = null;
    this.highlightLines = null;
    this.pulseMesh = null;
    this.resources = { geometries: [], materials: [] };

    this.hoveredNode = null;
    this.selectedNode = null;
    this.raycaster = new THREE.Raycaster();
    this.pointerNDC = new THREE.Vector2(-10, -10);
    this.pointerDownPos = null;

    this.tmpVec = new THREE.Vector3();
    this.tmpColor = new THREE.Color();
    this.tmpMatrix = new THREE.Matrix4();
    this.tmpQuat = new THREE.Quaternion();
    this.tmpScale = new THREE.Vector3();

    this.lastTime = performance.now();
    this.elapsed = 0;

    const { width, height } = this._getSize();

    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(BG_COLOR);
    this.scene.fog = new THREE.FogExp2(BG_COLOR, 0.014);
    this.scene.add(this.networkGroup);

    this.camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 250);
    this.camera.position.set(0, 3.2, 17.5);

    this.renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.setSize(width, height, false);
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.08;
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer.domElement.style.width = '100%';
    this.renderer.domElement.style.height = '100%';
    this.renderer.domElement.style.display = 'block';
    this.container.appendChild(this.renderer.domElement);

    // Crisp HTML CSS2DRenderer anchored directly to 3D node coordinates
    this.labelRenderer = new CSS2DRenderer();
    this.labelRenderer.setSize(width, height);
    this.labelRenderer.domElement.style.position = 'absolute';
    this.labelRenderer.domElement.style.top = '0px';
    this.labelRenderer.domElement.style.left = '0px';
    this.labelRenderer.domElement.style.pointerEvents = 'none';
    this.labelRenderer.domElement.style.zIndex = '3';
    this.container.appendChild(this.labelRenderer.domElement);

    this.composer = new EffectComposer(this.renderer);
    this.composer.addPass(new RenderPass(this.scene, this.camera));
    this.bloomPass = new UnrealBloomPass(new THREE.Vector2(width, height), 0.52, 0.38, 0.26);
    this.composer.addPass(this.bloomPass);
    this.composer.addPass(new OutputPass());

    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.07;
    this.controls.autoRotate = true;
    this.controls.autoRotateSpeed = 0.42;
    this.controls.minDistance = 8;
    this.controls.maxDistance = 36;

    this._setupLightsAndAtmosphere();
    this._setupReticles();
    this._bindEvents();
    this._animate();
  }

  _getSize() {
    const rect = this.container.getBoundingClientRect();
    const width = Math.max(320, Math.round(rect.width || this.container.clientWidth || 900));
    const height = Math.max(320, Math.round(rect.height || this.container.clientHeight || 560));
    return { width, height };
  }

  _setupLightsAndAtmosphere() {
    this.scene.add(new THREE.AmbientLight(0x88b4e8, 0.65));
    const key = new THREE.DirectionalLight(0xdbeafe, 1.15);
    key.position.set(10, 14, 12);
    this.scene.add(key);

    const cyanRim = new THREE.PointLight(0x38bdf8, 1.5, 45);
    cyanRim.position.set(-10, 4, -8);
    this.scene.add(cyanRim);

    const magRim = new THREE.PointLight(0xff3b82, 1.15, 45);
    magRim.position.set(10, -4, -8);
    this.scene.add(magRim);

    // Subtle cosmic starfield
    const count = 240;
    const positions = new Float32Array(count * 3);
    for (let i = 0; i < count; i += 1) {
      positions[i * 3] = (Math.random() - 0.5) * 65;
      positions[i * 3 + 1] = (Math.random() - 0.5) * 42;
      positions[i * 3 + 2] = (Math.random() - 0.5) * 55 - 8;
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
    const mat = new THREE.PointsMaterial({
      color: 0x64748b,
      size: 0.14,
      transparent: true,
      opacity: 0.55,
      depthWrite: false,
    });
    this.starfield = new THREE.Points(geo, mat);
    this.scene.add(this.starfield);
  }

  _setupReticles() {
    const selGeo = new THREE.TorusGeometry(0.54, 0.03, 12, 40);
    const selMat = new THREE.MeshBasicMaterial({
      color: 0x38bdf8,
      transparent: true,
      opacity: 0.95,
      toneMapped: false,
    });
    this.selectionRing = new THREE.Mesh(selGeo, selMat);
    this.selectionRing.visible = false;
    this.scene.add(this.selectionRing);

    const hovGeo = new THREE.TorusGeometry(0.46, 0.02, 10, 32);
    const hovMat = new THREE.MeshBasicMaterial({
      color: 0xe2e8f0,
      transparent: true,
      opacity: 0.72,
    });
    this.hoverRing = new THREE.Mesh(hovGeo, hovMat);
    this.hoverRing.visible = false;
    this.scene.add(this.hoverRing);
  }

  _bindEvents() {
    const dom = this.renderer.domElement;

    this._onPointerMove = (e) => {
      const rect = dom.getBoundingClientRect();
      if (!rect.width || !rect.height) return;
      this.pointerNDC.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      this.pointerNDC.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;

      this.raycaster.setFromCamera(this.pointerNDC, this.camera);
      const hits = this.raycaster.intersectObjects(this.neuronMeshes, false);
      const hitNode = hits.length > 0 ? hits[0].object.userData : null;
      const prev = this.hoveredNode;
      const changed =
        (hitNode?.layerIndex ?? -1) !== (prev?.layerIndex ?? -1) ||
        (hitNode?.nodeIndex ?? -1) !== (prev?.nodeIndex ?? -1);

      if (changed) {
        this.hoveredNode = hitNode ? { layerIndex: hitNode.layerIndex, nodeIndex: hitNode.nodeIndex } : null;
        dom.style.cursor = this.hoveredNode ? 'pointer' : 'grab';
        this._syncReticles();
        if (this.network) {
          this.updateWeightsAndActivations(this.network);
        }
        if (this.onNodeHover) {
          this.onNodeHover(this.hoveredNode, { x: e.clientX, y: e.clientY });
        }
      }
    };

    this._onPointerDown = (e) => {
      this.pointerDownPos = { x: e.clientX, y: e.clientY };
    };

    this._onPointerUp = (e) => {
      if (!this.pointerDownPos) return;
      const dx = e.clientX - this.pointerDownPos.x;
      const dy = e.clientY - this.pointerDownPos.y;
      this.pointerDownPos = null;
      if (Math.hypot(dx, dy) > 5) return;

      const rect = dom.getBoundingClientRect();
      this.pointerNDC.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
      this.pointerNDC.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
      this.raycaster.setFromCamera(this.pointerNDC, this.camera);
      const hits = this.raycaster.intersectObjects(this.neuronMeshes, false);
      const hitNode = hits.length > 0 ? hits[0].object.userData : null;

      if (hitNode) {
        const isSameNode =
          this.selectedNode &&
          this.selectedNode.layerIndex === hitNode.layerIndex &&
          this.selectedNode.nodeIndex === hitNode.nodeIndex;
        if (isSameNode) {
          this.clearSynapseHighlight();
          if (this.onNodeSelect) this.onNodeSelect(null);
        } else {
          const ranked = this.highlightStrongestPaths(hitNode.layerIndex, hitNode.nodeIndex, this.topK);
          if (this.onNodeSelect) {
            this.onNodeSelect({
              layerIndex: hitNode.layerIndex,
              nodeIndex: hitNode.nodeIndex,
              incoming: ranked.incoming,
              outgoing: ranked.outgoing,
            });
          }
        }
      } else if (this.selectedNode) {
        this.clearSynapseHighlight();
        if (this.onNodeSelect) this.onNodeSelect(null);
      }
    };

    this._onPointerLeave = () => {
      if (this.hoveredNode) {
        this.hoveredNode = null;
        this._syncReticles();
        if (this.network) {
          this.updateWeightsAndActivations(this.network);
        }
        if (this.onNodeHover) this.onNodeHover(null, null);
      }
    };

    dom.addEventListener('pointermove', this._onPointerMove);
    dom.addEventListener('pointerdown', this._onPointerDown);
    dom.addEventListener('pointerup', this._onPointerUp);
    dom.addEventListener('pointerleave', this._onPointerLeave);

    this.resizeObserver = new ResizeObserver(() => this.resize());
    this.resizeObserver.observe(this.container);
  }

  resize() {
    if (this.disposed) return;
    const rect = this.container.getBoundingClientRect();
    if (rect.width < 10 || rect.height < 10) return;
    const width = Math.round(rect.width);
    const height = Math.round(rect.height);
    this.camera.aspect = width / height;
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(width, height, false);
    this.labelRenderer.setSize(width, height);
    this.composer.setSize(width, height);
    this.bloomPass.setSize(width, height);
  }

  _clearNetwork() {
    while (this.networkGroup.children.length > 0) {
      this.networkGroup.remove(this.networkGroup.children[0]);
    }
    for (const g of this.resources.geometries) g.dispose();
    for (const m of this.resources.materials) m.dispose();
    this.resources = { geometries: [], materials: [] };
    this.neuronMeshes = [];
    this.neuronGrid = [];
    this.nodeTagGrid = [];
    this.synapses = [];
    this.nodeSynapses = [];
    this.layerAnchors = [];
    this.activePulses = [];
    this.synapseLines = null;
    this.highlightLines = null;
    this.pulseMesh = null;
    if (this.labelOverlay) this.labelOverlay.innerHTML = '';
    if (this.labelRenderer?.domElement) this.labelRenderer.domElement.innerHTML = '';
    this.layerLabelEls = [];
  }

  createNodeLabel(meta, position, isEndpointLayer) {
    const div = document.createElement('div');
    div.className = isEndpointLayer ? 'node-tag node-tag--pinned' : 'node-tag node-tag--hover';

    const idSpan = document.createElement('span');
    idSpan.className = 'tag-id';
    idSpan.textContent = meta.id;

    const textSpan = document.createElement('span');
    textSpan.className = 'tag-label';
    textSpan.textContent = meta.label;

    const valSpan = document.createElement('span');
    valSpan.className = 'tag-val';
    valSpan.textContent = '';

    div.append(idSpan, textSpan, valSpan);

    const labelObj = new CSS2DObject(div);
    labelObj.position.copy(position).add(new THREE.Vector3(0, 0.56, 0));
    this.networkGroup.add(labelObj);
    return { obj: labelObj, el: div, valEl: valSpan, isEndpointLayer };
  }

  _layoutLayerNodes(count, xPos) {
    const positions = [];
    if (count <= 4) {
      const spacing = 1.85;
      const startY = ((count - 1) * spacing) / 2;
      for (let i = 0; i < count; i += 1) {
        const y = startY - i * spacing;
        const z = count >= 3 ? Math.sin((i / (count - 1)) * Math.PI) * 0.9 - 0.35 : 0;
        positions.push(new THREE.Vector3(xPos, y, z));
      }
      return positions;
    }

    const radius = Math.min(3.3, 1.55 + count * 0.24);
    for (let i = 0; i < count; i += 1) {
      const angle = (i / count) * Math.PI * 2 - Math.PI / 2;
      const y = Math.cos(angle) * radius;
      const z = Math.sin(angle) * (radius * 0.65);
      positions.push(new THREE.Vector3(xPos, y, z));
    }
    return positions;
  }

  buildNetwork(network) {
    this.network = network;
    this._clearNetwork();

    const layers = network.layerSizes;
    const layerSpacing = Math.min(4.8, 16.5 / Math.max(1, layers.length - 1));
    const startX = -((layers.length - 1) * layerSpacing) / 2;

    const sphereGeo = new THREE.SphereGeometry(0.35, 24, 24);
    const shellGeo = new THREE.SphereGeometry(0.42, 14, 14);
    const shellMat = new THREE.MeshBasicMaterial({
      color: 0x38bdf8,
      wireframe: true,
      transparent: true,
      opacity: 0.14,
    });
    this.resources.geometries.push(sphereGeo, shellGeo);
    this.resources.materials.push(shellMat);

    const nodePositions = [];

    for (let l = 0; l < layers.length; l += 1) {
      const x = startX + l * layerSpacing;
      const pts = this._layoutLayerNodes(layers[l], x);
      nodePositions.push(pts);

      // Subtle layer halo ring
      let maxR = 1.8;
      let maxY = 2.6;
      for (const p of pts) {
        maxR = Math.max(maxR, Math.hypot(p.y, p.z) + 0.85);
        maxY = Math.max(maxY, p.y + 1.05);
      }
      const ringGeo = new THREE.RingGeometry(maxR - 0.03, maxR, 48);
      const ringMat = new THREE.MeshBasicMaterial({
        color: l === layers.length - 1 ? 0xf59e0b : 0x38bdf8,
        side: THREE.DoubleSide,
        transparent: true,
        opacity: 0.14,
      });
      this.resources.geometries.push(ringGeo);
      this.resources.materials.push(ringMat);
      const ring = new THREE.Mesh(ringGeo, ringMat);
      ring.position.set(x, 0, 0);
      ring.rotation.y = Math.PI / 2;
      this.networkGroup.add(ring);

      // 3D anchor for floating HTML layer header
      this.layerAnchors.push(new THREE.Vector3(x, maxY + 0.35, 0));
      if (this.labelOverlay) {
        const badge = document.createElement('div');
        badge.className = 'layer-col-label';
        badge.textContent = network.getLayerLabel(l);
        this.labelOverlay.appendChild(badge);
        this.layerLabelEls.push(badge);
      }

      const layerMeshes = [];
      const layerSynList = [];
      const layerTags = [];
      const isEndpointLayer = l === 0 || l === layers.length - 1;
      for (let i = 0; i < layers[l]; i += 1) {
        const mat = new THREE.MeshStandardMaterial({
          color: COLOR_DORMANT.clone(),
          emissive: COLOR_POS.clone(),
          emissiveIntensity: 0.45,
          metalness: 0.25,
          roughness: 0.22,
        });
        this.resources.materials.push(mat);

        const mesh = new THREE.Mesh(sphereGeo, mat);
        mesh.position.copy(pts[i]);
        mesh.userData = { layerIndex: l, nodeIndex: i, flare: 0, targetScale: 1 };
        const shell = new THREE.Mesh(shellGeo, shellMat);
        mesh.add(shell);
        this.networkGroup.add(mesh);

        const meta = network.getNodeMeta(l, i);
        layerTags.push(this.createNodeLabel(meta, pts[i], isEndpointLayer));

        this.neuronMeshes.push(mesh);
        layerMeshes.push(mesh);
        layerSynList.push([]);
      }
      this.neuronGrid.push(layerMeshes);
      this.nodeSynapses.push(layerSynList);
      this.nodeTagGrid.push(layerTags);
    }

    // Build curved synapses
    let totalEdges = 0;
    for (let l = 0; l < layers.length - 1; l += 1) {
      totalEdges += layers[l] * layers[l + 1];
    }
    const linePositions = new Float32Array(totalEdges * VERTS_PER_CURVE * 3);
    const lineColors = new Float32Array(totalEdges * VERTS_PER_CURVE * 3);

    let edgeIdx = 0;
    for (let l = 0; l < layers.length - 1; l += 1) {
      for (let from = 0; from < layers[l]; from += 1) {
        for (let to = 0; to < layers[l + 1]; to += 1) {
          const p0 = nodePositions[l][from];
          const p2 = nodePositions[l + 1][to];
          const mid = new THREE.Vector3().addVectors(p0, p2).multiplyScalar(0.5);
          const arcSign = (from + to) % 2 === 0 ? 1 : -1;
          mid.y += arcSign * 0.22;
          mid.z += ((from - to) * 0.08);
          const curve = new THREE.QuadraticBezierCurve3(p0.clone(), mid, p2.clone());
          const pts = curve.getPoints(SEGMENTS_PER_CURVE);

          const baseVertex = edgeIdx * VERTS_PER_CURVE;
          for (let s = 0; s < SEGMENTS_PER_CURVE; s += 1) {
            const vA = (baseVertex + s * 2) * 3;
            const vB = (baseVertex + s * 2 + 1) * 3;
            linePositions[vA] = pts[s].x;
            linePositions[vA + 1] = pts[s].y;
            linePositions[vA + 2] = pts[s].z;
            linePositions[vB] = pts[s + 1].x;
            linePositions[vB + 1] = pts[s + 1].y;
            linePositions[vB + 2] = pts[s + 1].z;
          }

          const syn = { layerIndex: l, from, to, curve, baseVertex, points: pts };
          this.synapses.push(syn);
          this.nodeSynapses[l][from].push(syn);
          this.nodeSynapses[l + 1][to].push(syn);
          edgeIdx += 1;
        }
      }
    }

    const synGeo = new THREE.BufferGeometry();
    synGeo.setAttribute('position', new THREE.BufferAttribute(linePositions, 3));
    synGeo.setAttribute('color', new THREE.BufferAttribute(lineColors, 3));
    const synMat = new THREE.LineBasicMaterial({
      vertexColors: true,
      transparent: true,
      opacity: 0.72,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    });
    this.resources.geometries.push(synGeo);
    this.resources.materials.push(synMat);
    this.synapseLines = new THREE.LineSegments(synGeo, synMat);
    this.networkGroup.add(this.synapseLines);

    // Highlight overlay for focused node connections
    const maxHighlightVerts = Math.max(24, totalEdges) * VERTS_PER_CURVE;
    const hlGeo = new THREE.BufferGeometry();
    hlGeo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(maxHighlightVerts * 3), 3));
    hlGeo.setAttribute('color', new THREE.BufferAttribute(new Float32Array(maxHighlightVerts * 3), 3));
    hlGeo.setDrawRange(0, 0);
    const hlMat = new THREE.LineBasicMaterial({
      vertexColors: true,
      transparent: true,
      opacity: 1.0,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    });
    this.resources.geometries.push(hlGeo);
    this.resources.materials.push(hlMat);
    this.highlightLines = new THREE.LineSegments(hlGeo, hlMat);
    this.highlightLines.renderOrder = 10;
    this.networkGroup.add(this.highlightLines);

    // Pooled InstancedMesh for signal pulses
    const pulseGeo = new THREE.SphereGeometry(0.11, 10, 10);
    const pulseMat = new THREE.MeshBasicMaterial({ color: 0xffffff, toneMapped: false });
    this.resources.geometries.push(pulseGeo);
    this.resources.materials.push(pulseMat);
    this.pulseMesh = new THREE.InstancedMesh(pulseGeo, pulseMat, MAX_PULSES);
    this.pulseMesh.count = 0;
    this.pulseMesh.frustumCulled = false;
    this.networkGroup.add(this.pulseMesh);

    this.updateWeightsAndActivations(network);
    this._syncReticles();
    this._updateHighlightLines();
  }

  _computeTopKFocus(layerIndex, nodeIndex, topK = this.topK) {
    const incoming = [];
    const outgoing = [];
    const connected = this.nodeSynapses[layerIndex]?.[nodeIndex] || [];

    for (const syn of connected) {
      const weight = this.network?.weights[syn.layerIndex]?.[syn.to]?.[syn.from] ?? 0;
      const entry = { syn, weight, absWeight: Math.abs(weight) };
      if (syn.layerIndex === layerIndex - 1 && syn.to === nodeIndex) {
        incoming.push(entry);
      } else if (syn.layerIndex === layerIndex && syn.from === nodeIndex) {
        outgoing.push(entry);
      }
    }

    incoming.sort((a, b) => b.absWeight - a.absWeight);
    outgoing.sort((a, b) => b.absWeight - a.absWeight);

    const rankedIncoming = topK > 0 ? incoming.slice(0, topK) : incoming;
    const rankedOutgoing = topK > 0 ? outgoing.slice(0, topK) : outgoing;

    const activeSet = new Set();
    const connectedKeys = new Set([`${layerIndex}:${nodeIndex}`]);

    for (const item of [...rankedIncoming, ...rankedOutgoing]) {
      activeSet.add(item.syn);
      connectedKeys.add(`${item.syn.layerIndex}:${item.syn.from}`);
      connectedKeys.add(`${item.syn.layerIndex + 1}:${item.syn.to}`);
    }

    return {
      incoming: rankedIncoming.map((i) => i.syn),
      outgoing: rankedOutgoing.map((o) => o.syn),
      activeSet,
      connectedKeys,
    };
  }

  updateWeightsAndActivations(network) {
    if (!network || !this.synapseLines) return;
    const lastLayer = network.layerSizes.length - 1;
    const focus = this.selectedNode || this.hoveredNode;

    if (focus) {
      const computed = this._computeTopKFocus(focus.layerIndex, focus.nodeIndex, this.topK);
      this.focusedSynapseSet = computed.activeSet;
      this.connectedNodeKeys = computed.connectedKeys;
    } else {
      this.focusedSynapseSet = null;
      this.connectedNodeKeys = null;
    }

    for (let l = 0; l < network.layerSizes.length; l += 1) {
      for (let i = 0; i < network.layerSizes[l]; i += 1) {
        const mesh = this.neuronGrid[l]?.[i];
        if (!mesh) continue;
        const val = network.activations[l]?.[i] ?? 0;
        const norm = Math.min(1, Math.max(0, Math.abs(val)));
        const mat = mesh.material;

        // Output layer uses risk semantics: low = green/cyan, medium = amber, high = magenta-red
        if (l === lastLayer) {
          if (val >= 0.65) {
            this.tmpColor.copy(COLOR_NEG);
          } else if (val >= 0.35) {
            this.tmpColor.copy(COLOR_WARN);
          } else {
            this.tmpColor.copy(COLOR_HEALTHY);
          }
        } else if (l === 1) {
          // Control families: high activation = compliant cyan/green, low = alert magenta
          this.tmpColor.copy(COLOR_NEG).lerp(COLOR_POS, Math.min(1, Math.max(0, val)));
        } else if (l === 2) {
          // Risk propagation layer: high activation = elevated risk magenta/amber
          this.tmpColor.copy(COLOR_POS).lerp(COLOR_NEG, Math.min(1, Math.max(0, val)));
        } else {
          // Input signals
          this.tmpColor.copy(COLOR_DORMANT).lerp(i === 0 ? COLOR_HEALTHY : COLOR_POS, 0.35 + norm * 0.65);
          if (i > 0 && val > 0.65) {
            this.tmpColor.lerp(COLOR_WARN, (val - 0.65) * 2.2);
          }
        }

        const nodeKey = `${l}:${i}`;
        const isConnected = !this.connectedNodeKeys || this.connectedNodeKeys.has(nodeKey);
        mat.color.copy(this.tmpColor).multiplyScalar(isConnected ? 0.58 : 0.2);
        mat.emissive.copy(this.tmpColor);
        mat.emissiveIntensity = this.connectedNodeKeys
          ? (isConnected ? 1.55 : 0.15)
          : (0.45 + norm * 1.15);
        mesh.userData.targetScale = (0.88 + norm * 0.38) * (isConnected ? 1.0 : 0.85);

        const tag = this.nodeTagGrid[l]?.[i];
        if (tag?.valEl) {
          tag.valEl.textContent = `${Math.round(Math.max(0, Math.min(1, val)) * 100)}%`;
        }
      }
    }

    const colorAttr = this.synapseLines.geometry.getAttribute('color');
    const arr = colorAttr.array;

    // Ghost unrelated synapses down to 0.04 when a node is focused
    for (const syn of this.synapses) {
      const w = network.weights[syn.layerIndex]?.[syn.to]?.[syn.from] ?? 0;
      const baseCol = w >= 0 ? COLOR_POS : COLOR_NEG;
      let intensity;
      if (this.focusedSynapseSet) {
        intensity = this.focusedSynapseSet.has(syn) ? 0.0 : 0.04;
      } else {
        intensity = Math.min(1, 0.16 + Math.abs(w) * 0.38);
      }
      const r = baseCol.r * intensity;
      const g = baseCol.g * intensity;
      const b = baseCol.b * intensity;
      const start = syn.baseVertex * 3;
      for (let v = 0; v < VERTS_PER_CURVE; v += 1) {
        arr[start + v * 3] = r;
        arr[start + v * 3 + 1] = g;
        arr[start + v * 3 + 2] = b;
      }
    }
    colorAttr.needsUpdate = true;
    this._updateHighlightLines();
  }

  _updateHighlightLines() {
    if (!this.highlightLines || !this.network) return;
    if (!this.focusedSynapseSet || this.focusedSynapseSet.size === 0) {
      this.highlightLines.geometry.setDrawRange(0, 0);
      return;
    }

    const posArr = this.highlightLines.geometry.getAttribute('position').array;
    const colArr = this.highlightLines.geometry.getAttribute('color').array;

    const brightPos = new THREE.Color(0x00f5ff);
    const brightNeg = new THREE.Color(0xff2a85);

    let writeVert = 0;
    for (const syn of this.focusedSynapseSet) {
      const w = this.network.weights[syn.layerIndex]?.[syn.to]?.[syn.from] ?? 0;
      const col = w >= 0 ? brightPos : brightNeg;
      const boost = Math.min(1.85, 0.95 + Math.abs(w) * 0.45);
      for (let s = 0; s < SEGMENTS_PER_CURVE; s += 1) {
        const pA = syn.points[s];
        const pB = syn.points[s + 1];
        const idxA = writeVert * 3;
        const idxB = (writeVert + 1) * 3;
        posArr[idxA] = pA.x;
        posArr[idxA + 1] = pA.y;
        posArr[idxA + 2] = pA.z;
        posArr[idxB] = pB.x;
        posArr[idxB + 1] = pB.y;
        posArr[idxB + 2] = pB.z;

        colArr[idxA] = col.r * boost;
        colArr[idxA + 1] = col.g * boost;
        colArr[idxA + 2] = col.b * boost;
        colArr[idxB] = col.r * boost;
        colArr[idxB + 1] = col.g * boost;
        colArr[idxB + 2] = col.b * boost;
        writeVert += 2;
      }
    }

    this.highlightLines.geometry.getAttribute('position').needsUpdate = true;
    this.highlightLines.geometry.getAttribute('color').needsUpdate = true;
    this.highlightLines.geometry.setDrawRange(0, writeVert);
  }

  triggerPulse(forwardResult) {
    if (!this.network || !this.synapses.length) return;
    this.updateWeightsAndActivations(this.network);

    const signals = forwardResult?.edgeSignals || [];
    const staggerSec = 0.34 / Math.max(0.3, this.pulseSpeed);
    const travelSec = 0.46 / Math.max(0.3, this.pulseSpeed);

    // Map (layer, from, to) -> synapse
    const synMap = new Map();
    for (const syn of this.synapses) {
      synMap.set(`${syn.layerIndex}:${syn.from}:${syn.to}`, syn);
    }

    const filterToFocused = Boolean(this.selectedNode && this.focusedSynapseSet);
    const baseDelayOffset = filterToFocused && this.selectedNode.layerIndex > 0
      ? (this.selectedNode.layerIndex - 1) * staggerSec
      : 0;

    for (const sig of signals) {
      if (this.activePulses.length >= MAX_PULSES) break;
      if (!filterToFocused && sig.strength < 0.08) continue;
      const syn = synMap.get(`${sig.layerIndex}:${sig.from}:${sig.to}`);
      if (!syn) continue;
      if (filterToFocused && !this.focusedSynapseSet.has(syn)) continue;
      this.activePulses.push({
        syn,
        signal: sig.signal,
        strength: Math.max(0.35, sig.strength),
        delay: Math.max(0, sig.layerIndex * staggerSec - baseDelayOffset),
        duration: travelSec,
        age: 0,
        flared: false,
      });
    }
  }

  highlightStrongestPaths(layerIndex, nodeIndex, topK = this.topK) {
    this.topK = topK;
    this.selectedNode = { layerIndex, nodeIndex };
    const ranked = this._computeTopKFocus(layerIndex, nodeIndex, topK);
    this.focusedSynapseSet = ranked.activeSet;
    this.connectedNodeKeys = ranked.connectedKeys;
    this._syncReticles();
    if (this.network) this.updateWeightsAndActivations(this.network);
    return ranked;
  }

  clearSynapseHighlight() {
    this.selectedNode = null;
    this.focusedSynapseSet = null;
    this.connectedNodeKeys = null;
    this._syncReticles();
    if (this.network) this.updateWeightsAndActivations(this.network);
  }

  setTopK(topK) {
    this.topK = Number(topK) || 0;
    if (this.network) this.updateWeightsAndActivations(this.network);
  }

  setSelectedNode(nodeRef) {
    if (nodeRef && typeof nodeRef.layerIndex === 'number' && typeof nodeRef.nodeIndex === 'number') {
      this.highlightStrongestPaths(nodeRef.layerIndex, nodeRef.nodeIndex, this.topK);
    } else {
      this.clearSynapseHighlight();
    }
  }

  _syncReticles() {
    if (this.selectedNode) {
      const m = this.neuronGrid[this.selectedNode.layerIndex]?.[this.selectedNode.nodeIndex];
      if (m) {
        this.selectionRing.position.copy(m.position);
        this.selectionRing.visible = true;
      } else {
        this.selectionRing.visible = false;
      }
    } else {
      this.selectionRing.visible = false;
    }

    if (this.hoveredNode) {
      const m = this.neuronGrid[this.hoveredNode.layerIndex]?.[this.hoveredNode.nodeIndex];
      if (m) {
        this.hoverRing.position.copy(m.position);
        this.hoverRing.visible = true;
      } else {
        this.hoverRing.visible = false;
      }
    } else {
      this.hoverRing.visible = false;
    }

    this._syncNodeTags();
  }

  _syncNodeTags() {
    for (let l = 0; l < this.nodeTagGrid.length; l += 1) {
      for (let i = 0; i < this.nodeTagGrid[l].length; i += 1) {
        const tag = this.nodeTagGrid[l][i];
        const isSelected = this.selectedNode?.layerIndex === l && this.selectedNode?.nodeIndex === i;
        const isHovered = this.hoveredNode?.layerIndex === l && this.hoveredNode?.nodeIndex === i;
        const show = this.labelsVisible && (tag.isEndpointLayer || isSelected || isHovered);
        tag.el.classList.toggle('is-visible', show);
        tag.el.classList.toggle('is-focused', isSelected || isHovered);
      }
    }
  }

  setLabelsVisible(enabled) {
    this.labelsVisible = Boolean(enabled);
    this._syncNodeTags();
    if (this.labelOverlay) {
      this.labelOverlay.style.display = this.labelsVisible ? 'block' : 'none';
    }
  }

  setAutoRotate(enabled) {
    this.controls.autoRotate = Boolean(enabled);
  }

  resetCamera() {
    this.camera.position.set(0, 3.2, 17.5);
    this.controls.target.set(0, 0, 0);
    this.controls.update();
  }

  _updateFloatingLabels() {
    if (!this.labelOverlay || !this.layerLabelEls.length) return;
    const width = this.container.clientWidth;
    const height = this.container.clientHeight;
    if (!width || !height) return;

    for (let i = 0; i < this.layerAnchors.length; i += 1) {
      const el = this.layerLabelEls[i];
      if (!el) continue;
      this.tmpVec.copy(this.layerAnchors[i]).project(this.camera);
      if (this.tmpVec.z > 1) {
        el.style.opacity = '0';
        continue;
      }
      const x = (this.tmpVec.x * 0.5 + 0.5) * width;
      const y = (-this.tmpVec.y * 0.5 + 0.5) * height;
      el.style.opacity = '1';
      el.style.transform = `translate3d(${Math.round(x)}px, ${Math.round(y)}px, 0) translate(-50%, -100%)`;
    }
  }

  _animate() {
    if (this.disposed) return;
    this._rafId = requestAnimationFrame(() => this._animate());

    const now = performance.now();
    const dt = Math.min(0.05, (now - this.lastTime) / 1000);
    this.lastTime = now;
    this.elapsed += dt;

    // Skip heavy rendering if tab container is hidden
    if (this.container.clientWidth < 10 || this.container.clientHeight < 10) {
      return;
    }

    this.controls.update();
    if (this.starfield) this.starfield.rotation.y += dt * 0.012;

    if (this.selectionRing.visible) {
      this.selectionRing.rotation.x = this.elapsed * 1.1;
      this.selectionRing.rotation.y = this.elapsed * 1.5;
    }
    if (this.hoverRing.visible) {
      this.hoverRing.lookAt(this.camera.position);
    }

    // Update neuron smooth scaling & arrival flares
    for (const mesh of this.neuronMeshes) {
      if (mesh.userData.flare > 0) {
        mesh.userData.flare = Math.max(0, mesh.userData.flare - dt * 2.4);
      }
      const target = (mesh.userData.targetScale || 1) + mesh.userData.flare * 0.28;
      mesh.scale.setScalar(THREE.MathUtils.lerp(mesh.scale.x, target, 0.16));
    }

    // Update cascading pulses
    if (this.pulseMesh) {
      let visibleCount = 0;
      const remaining = [];
      for (const p of this.activePulses) {
        p.age += dt;
        if (p.age < p.delay) {
          remaining.push(p);
          continue;
        }
        const t = (p.age - p.delay) / p.duration;
        if (t >= 1) {
          continue;
        }
        if (t >= 0.88 && !p.flared) {
          p.flared = true;
          const destMesh = this.neuronGrid[p.syn.layerIndex + 1]?.[p.syn.to];
          if (destMesh) destMesh.userData.flare = Math.min(1, p.strength + 0.35);
        }

        p.syn.curve.getPoint(t, this.tmpVec);
        const s = (0.65 + p.strength * 0.6) * Math.sin(t * Math.PI);
        this.tmpScale.setScalar(Math.max(0.01, s));
        this.tmpMatrix.compose(this.tmpVec, this.tmpQuat, this.tmpScale);
        this.pulseMesh.setMatrixAt(visibleCount, this.tmpMatrix);
        this.pulseMesh.setColorAt(visibleCount, p.signal >= 0 ? COLOR_PULSE_POS : COLOR_PULSE_NEG);
        visibleCount += 1;
        remaining.push(p);
      }
      this.activePulses = remaining;
      this.pulseMesh.count = visibleCount;
      this.pulseMesh.instanceMatrix.needsUpdate = true;
      if (this.pulseMesh.instanceColor) this.pulseMesh.instanceColor.needsUpdate = true;
    }

    if (this.bloomEnabled) {
      this.composer.render();
    } else {
      this.renderer.render(this.scene, this.camera);
    }

    if (this.labelRenderer) {
      this.labelRenderer.render(this.scene, this.camera);
    }

    this._updateFloatingLabels();
  }

  dispose() {
    this.disposed = true;
    if (this._rafId) cancelAnimationFrame(this._rafId);
    this.resizeObserver?.disconnect();
    this._clearNetwork();
    this.labelRenderer?.domElement?.remove();
    this.controls.dispose();
    this.renderer.dispose();
  }
}
