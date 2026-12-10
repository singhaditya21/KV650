// CAD Workstation Overlay Suite:
//  1. 3D X/Y/Z Cross-Section Clipping Plane Slicer with double-sided interior walls & section frame
//  2. 3D Point-to-Point Vernier Caliper Measurement Tool (0.01 mm precision at 100x)
//  3. 3D Floating Fiche Callout Badges (#MM · fastener spec · tightening torque N·m)
import * as THREE from 'three';

const SECTION_BOUNDS = {
  x: { min: -0.46, max: 0.46, def: 0.0, normal: [1, 0, 0], size: [1.55, 2.35], label: 'X' },
  y: { min: 0.02, max: 1.42, def: 0.58, normal: [0, -1, 0], size: [0.95, 2.35], label: 'Y' },
  z: { min: -1.12, max: 1.12, def: 0.14, normal: [0, 0, -1], size: [0.95, 1.55], label: 'Z' },
};

const SPEC_RE = /\b(M\d+(?:\s*[x×]\s*[\d.]+){0,2}|\d{4}\s*bearing|\d+\s*mm)\b/i;

function shortSpec(title) {
  const m = SPEC_RE.exec(title || '');
  return m ? m[1].replace(/\s+/g, '') : '';
}

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

export class CadOverlay {
  constructor(viewer, serviceData) {
    this.viewer = viewer;
    this.service = serviceData;

    // 1. Cross-section clipping plane & 3D frame helper
    this.sectionAxis = 'off';
    this.sectionOffset = 0;
    this.sectionFlip = false;
    this.clipPlane = new THREE.Plane(new THREE.Vector3(-1, 0, 0), 0);
    this._origSides = new WeakMap();

    this.sectionHelper = this._buildSectionHelper();
    this.sectionHelper.visible = false;
    viewer.scene.add(this.sectionHelper);

    // 2. 3D Vernier Caliper state & line
    this.measureActive = false;
    this.measurePts = []; // [{ point: Vector3, code: string, title: string }]
    this.measureLine = this._buildMeasureLine();
    this.measureLine.visible = false;
    viewer.scene.add(this.measureLine);
    this.onMeasureChange = null;

    // DOM overlay layer for caliper pins & 3D fiche callouts
    this.layer = document.createElement('div');
    this.layer.id = 'cad-overlay';
    viewer.container.parentElement.appendChild(this.layer);

    this.pinEls = [0, 1].map((idx) => {
      const el = document.createElement('div');
      el.className = 'caliper-pin';
      el.textContent = idx === 0 ? 'A' : 'B';
      el.hidden = true;
      this.layer.appendChild(el);
      return el;
    });

    this.calloutsEnabled = false;
    this.calloutLayer = document.createElement('div');
    this.calloutLayer.className = 'callout-layer';
    this.layer.appendChild(this.calloutLayer);
    this._calloutPool = [];
    this._calloutKey = '';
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
      new THREE.LineBasicMaterial({ color: '#2f7d4f', transparent: true, opacity: 0.72 }),
    );
    const fill = new THREE.Mesh(
      new THREE.PlaneGeometry(1, 1),
      new THREE.MeshBasicMaterial({
        color: '#2f7d4f', transparent: true, opacity: 0.045, side: THREE.DoubleSide, depthWrite: false,
      }),
    );
    fill.renderOrder = 4;
    border.renderOrder = 5;
    grp.add(fill, border);
    return grp;
  }

  _buildMeasureLine() {
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(6), 3));
    const mat = new THREE.LineBasicMaterial({ color: '#f59e0b', depthTest: false, transparent: true, opacity: 0.95 });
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
      return;
    }
    const cfg = SECTION_BOUNDS[axis];
    if (offset !== null && Number.isFinite(offset)) this.sectionOffset = offset;
    const n = new THREE.Vector3(...cfg.normal);
    if (this.sectionFlip) n.negate();
    // Plane equation: n . p + constant >= 0 is KEPT.
    // Along positive axis coord c = offset: point p0 on plane has coord = this.sectionOffset -> constant = -n . p0.
    const p0 = new THREE.Vector3(
      axis === 'x' ? this.sectionOffset : 0,
      axis === 'y' ? this.sectionOffset : 0.68,
      axis === 'z' ? this.sectionOffset : 0,
    );
    this.clipPlane.setFromNormalAndCoplanarPoint(n, p0);
    this.viewer.renderer.clippingPlanes = [this.clipPlane];
    this._setDoubleSided(true);

    // Orient & scale the translucent 3D section frame on p0.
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

  // ---------------- 3D Point-to-Point Vernier Caliper ----------------

  setMeasureActive(on) {
    this.measureActive = !!on;
    this.viewer.renderer.domElement.style.cursor = this.measureActive ? 'crosshair' : '';
    this._notifyMeasure();
  }

  clearMeasurement() {
    this.measurePts = [];
    this.measureLine.visible = false;
    this.pinEls[0].hidden = true;
    this.pinEls[1].hidden = true;
    this._notifyMeasure();
  }

  handleMeasureHit(hit, partCode) {
    if (!hit) return;
    if (this.measurePts.length >= 2) this.measurePts = [];
    const title = (partCode && this.viewer.parts.get(partCode)?.extras?.title) || partCode || 'Surface';
    this.measurePts.push({ point: hit.point.clone(), code: partCode || '', title });
    if (this.measurePts.length === 2) {
      const pos = this.measureLine.geometry.attributes.position;
      const [a, b] = this.measurePts;
      pos.setXYZ(0, a.point.x, a.point.y, a.point.z);
      pos.setXYZ(1, b.point.x, b.point.y, b.point.z);
      pos.needsUpdate = true;
      this.measureLine.visible = true;
    } else {
      this.measureLine.visible = false;
    }
    this._notifyMeasure();
  }

  measurementSummary() {
    if (this.measurePts.length === 0) {
      return { active: this.measureActive, count: 0 };
    }
    if (this.measurePts.length === 1) {
      return { active: this.measureActive, count: 1, a: this.measurePts[0] };
    }
    const [a, b] = this.measurePts;
    const dx = (b.point.x - a.point.x) * 1000;
    const dy = (b.point.y - a.point.y) * 1000;   // vertical height in glTF
    const dz = (b.point.z - a.point.z) * 1000;   // fore-aft length in glTF
    const dist = Math.hypot(dx, dy, dz);
    return { active: this.measureActive, count: 2, a, b, distMm: dist, dxMm: dx, dyMm: dy, dzMm: dz };
  }

  _notifyMeasure() {
    this.onMeasureChange?.(this.measurementSummary());
  }

  // ---------------- 3D Floating Fiche Callout Badges ----------------

  setCallouts(on) {
    this.calloutsEnabled = !!on;
    this.calloutLayer.hidden = !this.calloutsEnabled;
    if (!this.calloutsEnabled) this._hideAllCallouts(0);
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

    // Update Vernier caliper screen pins A & B
    for (let i = 0; i < 2; i++) {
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

    // Prioritize selected item first, then closest to camera, with 2D non-overlap spacing.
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
