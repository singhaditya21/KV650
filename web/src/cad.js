// CAD Workstation Overlay & Stencil Section-Cap Suite:
//  1. WebGL2 Stencil-Capped 3D X/Y/Z Cross-Section Slicer with ISO 128 45° Metallic Cross-Hatching
//  2. Feature-Snapping 3D Vernier Caliper (Axis/Bore Snap, ⌀ Diameter, 3-Pt Angle ∠, Multi-Pin)
//  3. 3D Floating Fiche Callout Badges (#MM · fastener spec · tightening torque N·m)
import * as THREE from 'three';
import { Pass } from 'three/examples/jsm/postprocessing/Pass.js';

const SECTION_BOUNDS = {
  x: { min: -0.46, max: 0.46, def: 0.0, normal: [1, 0, 0], size: [1.55, 2.35], label: 'X' },
  y: { min: 0.02, max: 1.42, def: 0.58, normal: [0, -1, 0], size: [0.95, 2.35], label: 'Y' },
  z: { min: -1.12, max: 1.12, def: 0.14, normal: [0, 0, -1], size: [0.95, 1.55], label: 'Z' },
};

const SPEC_RE = /\b(M\d+(?:\s*[x×]\s*[\d.]+){0,2}|\d{4}\s*bearing|\d+\s*mm)\b/i;
const SNAP_AXIS_RE = /\b(bolt|screw|nut|stud|washer|bearing|seal|o_ring|bush|collar|axle|spark_plug|dowel|piston|rotor|disc|wheel|tyre)\b/i;

function shortSpec(title) {
  const m = SPEC_RE.exec(title || '');
  return m ? m[1].replace(/\s+/g, '') : '';
}

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

function detectFeatureDiameterMm(part, viewer) {
  if (!part) return null;
  const x = part.extras || {};
  if (x.bore_mm) return { mm: Number(x.bore_mm), label: 'Cylinder bore ⌀' };
  if (x.outer_diameter_mm) return { mm: Number(x.outer_diameter_mm), label: 'Outer ⌀' };
  const hay = `${x.bom_code || ''} ${x.title || ''} ${x.spec || ''}`;
  const mMetric = /\bM(\d+(?:\.\d+)?)\b/.exec(hay);
  if (mMetric) return { mm: Number(mMetric[1]), label: `Metric thread ⌀ M${mMetric[1]}` };
  const mDim = /\b(\d+(?:\.\d+)?)\s*[x×]\s*(\d+(?:\.\d+)?)\s*[x×]\s*(\d+(?:\.\d+)?)\s*mm\b/i.exec(hay);
  if (mDim) return { mm: Number(mDim[1]), label: `Bore ⌀ (${mDim[1]}×${mDim[2]}×${mDim[3]} mm)` };
  const mMm = /\b(\d{2,3})\s*mm\b/i.exec(hay);
  if (mMm && /disc|rotor|axle|fork|throttle/i.test(hay)) return { mm: Number(mMm[1]), label: 'Nominal ⌀' };
  return null;
}

// Custom EffectComposer pass that renders true solid ISO 45° cross-hatched stencil caps
// across all watertight solids sliced by the active clipping plane.
export class SectionStencilPass extends Pass {
  constructor(cad) {
    super();
    this.cad = cad;
    this.needsSwap = false;

    this.backMat = new THREE.MeshBasicMaterial({
      colorWrite: false,
      depthWrite: false,
      depthTest: false,
      side: THREE.BackSide,
      stencilWrite: true,
      stencilFunc: THREE.AlwaysStencilFunc,
      stencilFail: THREE.KeepStencilOp,
      stencilZFail: THREE.KeepStencilOp,
      stencilZPass: THREE.IncrementWrapStencilOp,
    });

    this.frontMat = new THREE.MeshBasicMaterial({
      colorWrite: false,
      depthWrite: false,
      depthTest: false,
      side: THREE.FrontSide,
      stencilWrite: true,
      stencilFunc: THREE.AlwaysStencilFunc,
      stencilFail: THREE.KeepStencilOp,
      stencilZFail: THREE.KeepStencilOp,
      stencilZPass: THREE.DecrementWrapStencilOp,
    });
  }

  render(renderer, _writeBuffer, readBuffer) {
    const cad = this.cad;
    if (cad.sectionAxis === 'off' || !cad.viewer.root) return;

    const viewer = cad.viewer;
    const plane = cad.clipPlane;
    this.backMat.clippingPlanes = [plane];
    this.frontMat.clippingPlanes = [plane];

    const prevAutoClear = renderer.autoClear;
    const prevTarget = renderer.getRenderTarget();
    renderer.autoClear = false;
    renderer.setRenderTarget(readBuffer);
    renderer.clear(false, false, true);

    // Hide non-solid helpers & transparent/ghost/wire/2D-display meshes during stencil counting.
    const hidden = [];
    const hideIfVisible = (obj) => {
      if (obj && obj.visible) {
        obj.visible = false;
        hidden.push(obj);
      }
    };
    hideIfVisible(viewer.ground);
    hideIfVisible(viewer.leaders);
    hideIfVisible(cad.sectionHelper);
    hideIfVisible(cad.measureLine);
    hideIfVisible(cad.pinnedGroup);

    for (const [code, p] of viewer.parts) {
      if (!p.object.visible) continue;
      if (code === 'SYS-F_15_tft_display') {
        hideIfVisible(p.object);
        continue;
      }
      for (const entry of p.meshes) {
        const mat = Array.isArray(entry.mesh.material) ? entry.mesh.material[0] : entry.mesh.material;
        if (mat && (mat.transparent || mat.wireframe || (mat.transmission && mat.transmission > 0.1))) {
          hideIfVisible(entry.mesh);
        }
      }
    }

    const prevOverride = viewer.scene.overrideMaterial;
    const prevBg = viewer.scene.background;
    const prevShadowAuto = renderer.shadowMap.autoUpdate;
    // Prevent WebGLBackground (forceClear=true when scene.background.isColor) from wiping
    // RenderPass color/depth or backMat's stencil counts, and skip redundant shadow-map rebuilds.
    viewer.scene.background = null;
    renderer.shadowMap.autoUpdate = false;

    viewer.scene.overrideMaterial = this.backMat;
    renderer.render(viewer.scene, viewer.camera);

    viewer.scene.overrideMaterial = this.frontMat;
    renderer.render(viewer.scene, viewer.camera);

    viewer.scene.overrideMaterial = prevOverride;
    viewer.scene.background = prevBg;
    renderer.shadowMap.autoUpdate = prevShadowAuto;

    for (const obj of hidden) obj.visible = true;

    // Render unclipped ISO 45° hatched cap plane wherever stencil != 0 and depth passes.
    const prevClips = renderer.clippingPlanes;
    renderer.clippingPlanes = [];
    cad.capMaterial.uniforms.uResolution.value.set(readBuffer.width, readBuffer.height);
    renderer.render(cad.capScene, viewer.camera);
    renderer.clippingPlanes = prevClips;

    renderer.clear(false, false, true);
    renderer.setRenderTarget(prevTarget);
    renderer.autoClear = prevAutoClear;
  }
}

export class CadOverlay {
  constructor(viewer, serviceData) {
    this.viewer = viewer;
    this.service = serviceData;

    // 1. Cross-section clipping plane, 3D frame & ISO 45° hatched stencil cap plane
    this.sectionAxis = 'off';
    this.sectionOffset = 0;
    this.sectionFlip = false;
    this.clipPlane = new THREE.Plane(new THREE.Vector3(-1, 0, 0), 0);
    this._origSides = new WeakMap();

    this.sectionHelper = this._buildSectionHelper();
    this.sectionHelper.visible = false;
    viewer.scene.add(this.sectionHelper);

    this.capMaterial = new THREE.ShaderMaterial({
      side: THREE.DoubleSide,
      depthTest: true,
      depthWrite: true,
      stencilWrite: true,
      stencilFunc: THREE.NotEqualStencilFunc,
      stencilRef: 0,
      stencilFail: THREE.KeepStencilOp,
      stencilZFail: THREE.KeepStencilOp,
      stencilZPass: THREE.ZeroStencilOp,
      uniforms: {
        uResolution: { value: new THREE.Vector2(1920, 1080) },
      },
      vertexShader: /* glsl */ `
        varying vec3 vNormalView;
        void main() {
          vNormalView = normalize(normalMatrix * normal);
          gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
        }
      `,
      fragmentShader: /* glsl */ `
        varying vec3 vNormalView;
        uniform vec2 uResolution;
        void main() {
          // Anti-aliased ISO 128 45-degree technical cross-hatch in screen pixels
          float diag = (gl_FragCoord.x + gl_FragCoord.y) / 9.0;
          float d = abs(fract(diag) - 0.5);
          float fw = max(0.02, fwidth(diag));
          float hatch = 1.0 - smoothstep(0.095 - fw, 0.095 + fw, d);

          float grain = 0.022 * sin((gl_FragCoord.x - gl_FragCoord.y) * 0.85);
          float facing = 0.80 + 0.20 * abs(vNormalView.z);

          vec3 alloy = vec3(0.24, 0.28, 0.31) * facing + grain;
          vec3 ink = vec3(0.04, 0.14, 0.09);
          vec3 col = mix(alloy, ink, hatch * 0.85);
          gl_FragColor = vec4(col, 1.0);
        }
      `,
    });
    this.capMesh = new THREE.Mesh(new THREE.PlaneGeometry(4.2, 4.2), this.capMaterial);
    this.capMesh.frustumCulled = false;
    this.capScene = new THREE.Scene();
    this.capScene.add(this.capMesh);

    // 2. Feature-Snapping 3D Vernier Caliper, 3-Pt Angle & Multi-Pin state
    this.measureActive = false;
    this.measureMode = 'dist';   // 'dist' (2-pt + bore ⌀) | 'angle' (3-pt ∠)
    this.snapEnabled = true;
    this.measurePts = [];        // [{ point: Vector3, code: string, title: string, snapped: boolean, diam: object|null }]
    this.measureLine = this._buildMeasureLine('#f59e0b');
    this.measureLine.visible = false;
    viewer.scene.add(this.measureLine);

    this.pinnedMeasures = [];    // [{ pts: Vector3[], label: string, line: THREE.Line, el: HTMLElement }]
    this.pinnedGroup = new THREE.Group();
    viewer.scene.add(this.pinnedGroup);
    this.onMeasureChange = null;

    // DOM overlay layer
    this.layer = document.createElement('div');
    this.layer.id = 'cad-overlay';
    viewer.container.parentElement.appendChild(this.layer);

    this.pinEls = ['A', 'B', 'C'].map((lbl) => {
      const el = document.createElement('div');
      el.className = 'caliper-pin';
      el.textContent = lbl;
      el.hidden = true;
      this.layer.appendChild(el);
      return el;
    });

    this.pinnedLayer = document.createElement('div');
    this.pinnedLayer.className = 'pinned-dim-layer';
    this.layer.appendChild(this.pinnedLayer);

    this.calloutsEnabled = false;
    this.calloutLayer = document.createElement('div');
    this.calloutLayer.className = 'callout-layer';
    this.layer.appendChild(this.calloutLayer);
    this._calloutPool = [];
  }

  _buildSectionHelper() {
    const grp = new THREE.Group();
    const borderGeo = new THREE.BufferGeometry().setFromPoints([
      new THREE.Vector3(-0.5, -0.5, 0),
      new THREE.Vector3(0.5, -0.5, 0),
      new THREE.Vector3(0.5, 0.5, 0),
      new THREE.Vector3(-0.5, 0.5, 0),
      new THREE.Vector3(-0.5, -0.5, 0),
    ]);
    const border = new THREE.Line(
      borderGeo,
      new THREE.LineBasicMaterial({ color: '#2f7d4f', transparent: true, opacity: 0.75 }),
    );
    const fill = new THREE.Mesh(
      new THREE.PlaneGeometry(1, 1),
      new THREE.MeshBasicMaterial({
        color: '#2f7d4f', transparent: true, opacity: 0.035, side: THREE.DoubleSide, depthWrite: false,
      }),
    );
    fill.renderOrder = 4;
    border.renderOrder = 5;
    grp.add(fill, border);
    return grp;
  }

  _buildMeasureLine(color = '#f59e0b', maxPts = 3) {
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(maxPts * 3), 3));
    geo.setDrawRange(0, 0);
    const mat = new THREE.LineBasicMaterial({ color, depthTest: false, transparent: true, opacity: 0.95 });
    const line = new THREE.Line(geo, mat);
    line.frustumCulled = false;
    line.renderOrder = 999;
    return line;
  }

  sectionBounds(axis) {
    return SECTION_BOUNDS[axis] || SECTION_BOUNDS.x;
  }

  activeClipPlane() {
    return this.sectionAxis === 'off' ? null : this.clipPlane;
  }

  setSection(axis, offset = null, flip = this.sectionFlip) {
    this.sectionAxis = axis;
    this.sectionFlip = !!flip;
    if (axis === 'off') {
      this.viewer.renderer.clippingPlanes = [];
      this.sectionHelper.visible = false;
      this._setDoubleSided(false);
      this.viewer.markDirty();
      return;
    }
    const cfg = SECTION_BOUNDS[axis];
    if (offset !== null && Number.isFinite(offset)) this.sectionOffset = offset;
    const n = new THREE.Vector3(...cfg.normal);
    if (this.sectionFlip) n.negate();
    const p0 = new THREE.Vector3(
      axis === 'x' ? this.sectionOffset : 0,
      axis === 'y' ? this.sectionOffset : 0.68,
      axis === 'z' ? this.sectionOffset : 0,
    );
    this.clipPlane.setFromNormalAndCoplanarPoint(n, p0);
    this.viewer.renderer.clippingPlanes = [this.clipPlane];
    this._setDoubleSided(true);

    // Orient both the 3D section border frame and the stencil-hatched cap plane on p0.
    this.sectionHelper.position.copy(p0);
    this.sectionHelper.rotation.set(0, 0, 0);
    if (axis === 'x') {
      this.sectionHelper.rotation.y = Math.PI / 2;
      this.sectionHelper.scale.set(cfg.size[1], cfg.size[0], 1);
    } else if (axis === 'y') {
      this.sectionHelper.rotation.x = Math.PI / 2;
      this.sectionHelper.scale.set(cfg.size[0], cfg.size[1], 1);
    } else {
      this.sectionHelper.scale.set(cfg.size[0], cfg.size[1], 1);
    }
    this.sectionHelper.visible = true;

    this.capMesh.position.copy(p0);
    this.capMesh.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), n.clone().negate());
    this.viewer.markDirty();
  }

  _setDoubleSided(enable) {
    for (const p of this.viewer.parts.values()) {
      for (const entry of p.meshes) {
        for (const mat of [entry.material].flat()) {
          if (!mat) continue;
          if (!this._origSides.has(mat)) this._origSides.set(mat, mat.side);
          const want = enable ? THREE.DoubleSide : this._origSides.get(mat);
          if (mat.side !== want) {
            mat.side = want;
            mat.needsUpdate = true;
          }
        }
      }
    }
  }

  // ---------------- Feature-Snapping 3D Vernier Caliper & 3-Pt Angle ----------------

  setMeasureActive(on) {
    this.measureActive = !!on;
    this.viewer.renderer.domElement.style.cursor = this.measureActive ? 'crosshair' : '';
    this._notifyMeasure();
    this.viewer.markDirty();
  }

  setMeasureMode(mode) {
    this.measureMode = mode === 'angle' ? 'angle' : 'dist';
    this.measurePts = [];
    this.measureLine.visible = false;
    this.pinEls.forEach((el) => { el.hidden = true; });
    this._notifyMeasure();
    this.viewer.markDirty();
  }

  setSnapEnabled(on) {
    this.snapEnabled = !!on;
    this._notifyMeasure();
  }

  clearMeasurement(clearPinned = false) {
    this.measurePts = [];
    this.measureLine.visible = false;
    this.pinEls.forEach((el) => { el.hidden = true; });
    if (clearPinned) {
      for (const pm of this.pinnedMeasures) {
        this.pinnedGroup.remove(pm.line);
        pm.line.geometry.dispose();
        pm.line.material.dispose();
        pm.el.remove();
      }
      this.pinnedMeasures = [];
    }
    this._notifyMeasure();
    this.viewer.markDirty();
  }

  pinCurrentMeasurement() {
    const sum = this.measurementSummary();
    if ((this.measureMode === 'dist' && sum.count < 2) || (this.measureMode === 'angle' && sum.count < 3)) return false;
    const pts = this.measurePts.map((p) => p.point.clone());
    const line = this._buildMeasureLine('#10b981', pts.length);
    const pos = line.geometry.attributes.position;
    pts.forEach((pt, idx) => pos.setXYZ(idx, pt.x, pt.y, pt.z));
    line.geometry.setDrawRange(0, pts.length);
    pos.needsUpdate = true;
    this.pinnedGroup.add(line);

    const el = document.createElement('div');
    el.className = 'pinned-dim-tag';
    el.textContent = this.measureMode === 'angle'
      ? `∠ ${sum.angleDeg.toFixed(1)}°`
      : `${sum.distMm < 100 ? sum.distMm.toFixed(2) : sum.distMm.toFixed(1)} mm`;
    this.pinnedLayer.appendChild(el);

    const mid = pts.length === 3
      ? pts[1].clone()
      : pts[0].clone().add(pts[1]).multiplyScalar(0.5);
    this.pinnedMeasures.push({ pts, mid, line, el });

    this.measurePts = [];
    this.measureLine.visible = false;
    this.pinEls.forEach((p) => { p.hidden = true; });
    this._notifyMeasure();
    this.viewer.markDirty();
    return true;
  }

  _snapPoint(rawPoint, part) {
    if (!this.snapEnabled || !part) return { point: rawPoint.clone(), snapped: false };
    const hay = `${part.extras?.bom_code || ''} ${part.extras?.title || ''}`;
    if (!SNAP_AXIS_RE.test(hay)) return { point: rawPoint.clone(), snapped: false };

    const box = new THREE.Box3().setFromObject(part.object);
    if (box.isEmpty()) return { point: rawPoint.clone(), snapped: false };
    const center = box.getCenter(new THREE.Vector3());
    const size = box.getSize(new THREE.Vector3());
    const radius = Math.max(size.x, size.y, size.z) * 0.5;

    // Snap small fasteners/bearings (< 45 mm radius) to their exact axis projection along explode_dir
    if (radius < 0.045 && part.dir.lengthSq() > 0.25) {
      const ax = part.dir.clone().normalize();
      const proj = center.clone().addScaledVector(ax, rawPoint.clone().sub(center).dot(ax));
      if (proj.distanceTo(rawPoint) < Math.max(0.016, radius * 0.95)) {
        return { point: proj, snapped: true };
      }
    }
    if (center.distanceTo(rawPoint) < 0.014) {
      return { point: center, snapped: true };
    }
    return { point: rawPoint.clone(), snapped: false };
  }

  handleMeasureHit(hit, partCode) {
    if (!hit) return;
    const needed = this.measureMode === 'angle' ? 3 : 2;
    if (this.measurePts.length >= needed) this.measurePts = [];

    const part = partCode ? this.viewer.parts.get(partCode) : null;
    const { point, snapped } = this._snapPoint(hit.point, part);
    const diam = detectFeatureDiameterMm(part, this.viewer);
    const title = part?.extras?.title || partCode || 'Surface';
    this.measurePts.push({ point, code: partCode || '', title, snapped, diam });

    const n = this.measurePts.length;
    if (n >= 2) {
      const pos = this.measureLine.geometry.attributes.position;
      for (let i = 0; i < n; i++) {
        pos.setXYZ(i, this.measurePts[i].point.x, this.measurePts[i].point.y, this.measurePts[i].point.z);
      }
      this.measureLine.geometry.setDrawRange(0, n);
      pos.needsUpdate = true;
      this.measureLine.visible = true;
    } else {
      this.measureLine.visible = false;
    }
    this._notifyMeasure();
    this.viewer.markDirty();
  }

  measurementSummary() {
    const mode = this.measureMode;
    const count = this.measurePts.length;
    const pinnedCount = this.pinnedMeasures.length;
    if (count === 0) {
      return { active: this.measureActive, mode, snap: this.snapEnabled, count: 0, pinnedCount };
    }
    if (count === 1) {
      return { active: this.measureActive, mode, snap: this.snapEnabled, count: 1, a: this.measurePts[0], pinnedCount };
    }
    const [a, b, c] = this.measurePts;
    if (mode === 'angle') {
      if (count === 2) {
        return { active: this.measureActive, mode, snap: this.snapEnabled, count: 2, a, b, pinnedCount };
      }
      const u = a.point.clone().sub(b.point).normalize();
      const v = c.point.clone().sub(b.point).normalize();
      const angleDeg = THREE.MathUtils.radToDeg(Math.acos(THREE.MathUtils.clamp(u.dot(v), -1, 1)));
      return { active: this.measureActive, mode, snap: this.snapEnabled, count: 3, a, b, c, angleDeg, pinnedCount };
    }
    const dx = (b.point.x - a.point.x) * 1000;
    const dy = (b.point.y - a.point.y) * 1000;
    const dz = (b.point.z - a.point.z) * 1000;
    const dist = Math.hypot(dx, dy, dz);
    return {
      active: this.measureActive, mode, snap: this.snapEnabled, count: 2,
      a, b, distMm: dist, dxMm: dx, dyMm: dy, dzMm: dz, pinnedCount,
    };
  }

  _notifyMeasure() {
    this.onMeasureChange?.(this.measurementSummary());
  }

  // ---------------- 3D Floating Fiche Callout Badges ----------------

  setCallouts(on) {
    this.calloutsEnabled = !!on;
    this.calloutLayer.hidden = !this.calloutsEnabled;
    if (!this.calloutsEnabled) this._hideAllCallouts(0);
    this.viewer.markDirty();
  }

  _torqueFor(code, extras) {
    if (extras?.torque_nm) return `${extras.torque_nm} N·m`;
    const svc = this.service?.parts?.[code];
    if (svc?.torques?.length === 1) return `${svc.torques[0].nm} N·m`;
    return '';
  }

  _calloutCandidates() {
    const parts = this.viewer.parts;
    const asm = this.viewer.selectedAssembly();
    if (asm && parts.has(asm)) {
      return parts.get(asm).children.map((c) => parts.get(c)).filter(Boolean);
    }
    const selSys = this.viewer.selected && parts.get(this.viewer.selected)?.system;
    const top = [];
    for (const p of parts.values()) {
      if (p.parentCode) continue;
      if (selSys && p.system !== selSys) continue;
      top.push(p);
    }
    return top;
  }

  _ensureBadge(idx) {
    while (this._calloutPool.length <= idx) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'callout-pin';
      btn.addEventListener('click', (e) => {
        e.stopPropagation();
        const code = btn.dataset.code;
        if (code) this.viewer.select(code, { frame: true });
      });
      btn.addEventListener('dblclick', (e) => {
        e.stopPropagation();
        const code = btn.dataset.code;
        if (code) {
          this.viewer.select(code, { frame: false });
          this.viewer.zoomTo(100);
        }
      });
      this.calloutLayer.appendChild(btn);
      this._calloutPool.push(btn);
    }
    return this._calloutPool[idx];
  }

  _hideAllCallouts(fromIdx) {
    for (let i = fromIdx; i < this._calloutPool.length; i++) {
      this._calloutPool[i].hidden = true;
    }
  }

  updateFrame() {
    const w = this.viewer.container.clientWidth;
    const h = this.viewer.container.clientHeight;
    if (!w || !h) return;
    const cam = this.viewer.camera;
    const proj = new THREE.Vector3();

    // Update Vernier caliper screen pins A, B, C
    for (let i = 0; i < 3; i++) {
      const pt = this.measurePts[i]?.point;
      const el = this.pinEls[i];
      if (!pt) {
        el.hidden = true;
        continue;
      }
      proj.copy(pt).project(cam);
      if (proj.z < -1 || proj.z > 1) {
        el.hidden = true;
        continue;
      }
      const sx = (proj.x * 0.5 + 0.5) * w;
      const sy = (-proj.y * 0.5 + 0.5) * h;
      el.style.transform = `translate(${sx.toFixed(1)}px, ${sy.toFixed(1)}px)`;
      el.hidden = false;
    }

    // Update pinned persistent dimension labels
    for (const pm of this.pinnedMeasures) {
      proj.copy(pm.mid).project(cam);
      if (proj.z < -1 || proj.z > 1) {
        pm.el.hidden = true;
        continue;
      }
      const sx = (proj.x * 0.5 + 0.5) * w;
      const sy = (-proj.y * 0.5 + 0.5) * h;
      pm.el.style.transform = `translate(${sx.toFixed(1)}px, ${sy.toFixed(1)}px)`;
      pm.el.hidden = false;
    }

    // Update 3D Floating Fiche Callout badges
    if (!this.calloutsEnabled || !this.viewer.root) return;
    const candidates = this._calloutCandidates();
    const worldPos = new THREE.Vector3();
    const box = new THREE.Box3();
    const plane = this.activeClipPlane();
    const projected = [];

    for (const p of candidates) {
      if (!p.object.visible) continue;
      if (p.parentCode && !this.viewer.parts.get(p.parentCode)?.object.visible) continue;
      if (p.parentCode) {
        box.setFromObject(p.object);
        if (box.isEmpty()) continue;
        box.getCenter(worldPos);
      } else {
        worldPos.copy(p.pivot).applyMatrix4(p.object.matrixWorld);
      }
      if (plane && plane.distanceToPoint(worldPos) < -0.01) continue;
      proj.copy(worldPos).project(cam);
      if (proj.z < -0.98 || proj.z > 0.995) continue;
      const sx = (proj.x * 0.5 + 0.5) * w;
      const sy = (-proj.y * 0.5 + 0.5) * h;
      if (sx < 40 || sx > w - 40 || sy < 36 || sy > h - 72) continue;
      const isSelected = p.extras.bom_code === this.viewer.selected;
      projected.push({ p, sx, sy, z: proj.z, isSelected });
    }

    projected.sort((a, b) => (b.isSelected - a.isSelected) || (a.z - b.z));
    const placed = [];
    let used = 0;
    const maxBadges = 22;

    for (const item of projected) {
      if (used >= maxBadges) break;
      if (!item.isSelected && placed.some((q) => Math.abs(q.sx - item.sx) < 92 && Math.abs(q.sy - item.sy) < 28)) {
        continue;
      }
      placed.push(item);
      const btn = this._ensureBadge(used++);
      const code = item.p.extras.bom_code;
      const m = /^(SYS-[A-F])_(\d{2})(?:-(\d{2}))?/.exec(code);
      const refNum = m ? (m[3] ? `#${m[3]}` : `${m[1].slice(4)}${m[2]}`) : code;
      const spec = shortSpec(item.p.extras.title);
      const torque = this._torqueFor(code, item.p.extras);
      const shortTitle = (item.p.extras.title || '').split('(')[0].trim().slice(0, 22);
      const meta = [spec || (!m?.[3] ? shortTitle : ''), torque].filter(Boolean).join(' · ');

      if (btn.dataset.code !== code || btn.dataset.meta !== meta) {
        btn.dataset.code = code;
        btn.dataset.meta = meta;
        btn.title = `${code} — ${item.p.extras.title} (click to select, double-click for 100×)`;
        btn.innerHTML = `<span class="c-num">${escapeHtml(refNum)}</span>${meta ? `<span class="c-meta">${escapeHtml(meta)}</span>` : ''}`;
      }
      btn.classList.toggle('active', item.isSelected);
      btn.style.transform = `translate(${item.sx.toFixed(1)}px, ${item.sy.toFixed(1)}px)`;
      btn.hidden = false;
    }
    this._hideAllCallouts(used);
  }
}
