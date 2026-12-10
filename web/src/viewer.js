// Three.js engineering viewer: studio lighting, 100x+ macro optics, adaptive near clipping,
// multi-stage screw-level explosion, bodywork stripping and cutaway.
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/examples/jsm/postprocessing/GTAOPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { OutlinePass } from 'three/examples/jsm/postprocessing/OutlinePass.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';
import { Rig } from './rig.js';
import { Chain } from './chain.js';
import { Dashboard } from './dashboard.js';

// Reference 1.0x camera distance (metres) at 32 deg vertical FOV: whole-motorcycle side elevation.
// At 100x magnification, camera distance is 0.048 m (48 mm), framing ~27 mm horizontally.
export const REF_DIST = 4.8;
export const BASE_FOV = 32;

// Parts hidden in cutaway mode: engine cases and everything that hides the internals.
const CUTAWAY_HIDE = [
  'SYS-D_01_crankcase', 'SYS-D_02_cylinder_block', 'SYS-D_03_cylinder_head', 'SYS-D_04_head_cover',
  'SYS-D_05_clutch_cover', 'SYS-D_06_generator_cover', 'SYS-D_07_sprocket_cover', 'SYS-D_13_radiator',
  'SYS-D_14_radiator_fan', 'SYS-D_16_airbox', 'SYS-E_01_fuel_tank', 'SYS-E_02_side_panel_right',
  'SYS-E_03_side_panel_left', 'SYS-E_09_side_covers', 'SYS-E_13_lower_cowl', 'SYS-F_09_rider_footrest_right',
];

const AO_SCALE = 0.5;

// X-ray also turns the rest of the bodywork and the exhaust see-through.
const XRAY_EXTRA = [
  'SYS-E_04_front_cowling', 'SYS-E_05_windscreen', 'SYS-E_06_headlights', 'SYS-E_07_front_fender',
  'SYS-E_08_seat', 'SYS-E_10_tail_cowl', 'SYS-E_11_tail_light', 'SYS-E_12_rear_fender', 'SYS-E_14_indicators',
  'SYS-D_09_muffler', 'SYS-D_08_exhaust_headers',
];

// Clean 1-2-5 physical scale-bar increments in millimetres.
const SCALE_STEPS_MM = [0.2, 0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000];

// Camera presets in glTF space: nose towards +Z, rider's right towards -X, Y up.
export const CAMERAS = {
  'Three-quarter': { pos: [-2.6, 1.35, 2.4], target: [0, 0.62, 0] },
  'Right side': { pos: [-4.8, 0.75, 0], target: [0, 0.75, 0] },
  'Left side': { pos: [4.8, 0.75, 0], target: [0, 0.75, 0] },
  Front: { pos: [0, 1.0, 3.9], target: [0, 0.7, 0] },
  Rear: { pos: [0, 1.1, -3.9], target: [0, 0.7, 0] },
  Top: { pos: [0, 4.4, 0.01], target: [0, 0.5, 0] },
  Cockpit: { pos: [0, 1.31, 0.31], target: [0, 1.118, 0.47] },
};

export class Viewer {
  constructor(container) {
    this.container = container;
    this.parts = new Map();          // bom_code -> { object, base, dir, dist, extras }
    this.selected = null;
    this.bodyworkMode = 'shown';     // 'shown' | 'ghosted' | 'hidden'
    this.listeners = { select: [], isolate: [] };

    const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 0.98;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFShadowMap;
    container.appendChild(renderer.domElement);
    this.renderer = renderer;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color('#d6d9de');
    const pmrem = new THREE.PMREMGenerator(renderer);
    scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
    scene.environmentIntensity = 0.85;
    this.scene = scene;

    const key = new THREE.DirectionalLight('#ffffff', 2.0);
    key.position.set(-2.5, 4.5, 2.5);
    key.castShadow = true;
    key.shadow.mapSize.set(2048, 2048);
    key.shadow.camera.left = -1.6;
    key.shadow.camera.right = 1.6;
    key.shadow.camera.top = 1.6;
    key.shadow.camera.bottom = -1.6;
    key.shadow.camera.near = 0.5;
    key.shadow.camera.far = 10;
    key.shadow.bias = -0.0004;
    key.shadow.normalBias = 0.02;
    key.shadow.radius = 6;
    scene.add(key);

    // Subtle cool fill light from the opposite side so black castings and screw threads stay legible at 100x.
    const fill = new THREE.DirectionalLight('#eef3fa', 0.85);
    fill.position.set(2.8, 1.8, -2.0);
    scene.add(fill);

    const ground = new THREE.Mesh(new THREE.PlaneGeometry(30, 30), new THREE.ShadowMaterial({ opacity: 0.26 }));
    ground.rotation.x = -Math.PI / 2;
    ground.receiveShadow = true;
    scene.add(ground);

    const camera = new THREE.PerspectiveCamera(BASE_FOV, 1, 0.05, 80);
    camera.position.set(...CAMERAS['Three-quarter'].pos);
    this.camera = camera;

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.target.set(...CAMERAS['Three-quarter'].target);
    controls.enableDamping = true;
    controls.dampingFactor = 0.08;
    // Allow zooming down to 15 mm (320x macro magnification!) to inspect M5/M6 screw threads & sockets.
    controls.minDistance = 0.015;
    controls.maxDistance = 11;
    controls.zoomSpeed = 1.25;
    controls.maxPolarAngle = Math.PI * 0.96;      // allow looking upwards at underside oil-pan / caliper bolts when zoomed in
    this.controls = controls;

    const composer = new EffectComposer(renderer);
    composer.addPass(new RenderPass(scene, camera));
    this.gtao = new GTAOPass(scene, camera, 1, 1);
    this.gtao.blendIntensity = 0.78;
    const setAoSize = this.gtao.setSize.bind(this.gtao);
    this.gtao.setSize = (w, h) => setAoSize(Math.max(1, Math.round(w * AO_SCALE)), Math.max(1, Math.round(h * AO_SCALE)));
    composer.addPass(this.gtao);
    this.outline = new OutlinePass(new THREE.Vector2(1, 1), scene, camera);
    this.outline.edgeStrength = 3.8;
    this.outline.edgeThickness = 1.25;
    this.outline.visibleEdgeColor.set('#3fbf6f');
    this.outline.hiddenEdgeColor.set('#2a6e45');
    composer.addPass(this.outline);
    // Keep bloom subtle and high-threshold so LEDs glow without blowing out chrome forks or zinc screws.
    this.bloom = new UnrealBloomPass(new THREE.Vector2(1, 1), 0.14, 0.18, 5.2);
    composer.addPass(this.bloom);
    composer.addPass(new OutputPass());
    this.composer = composer;

    this.tween = null;
    this._bindPicking();
    new ResizeObserver(() => this.resize()).observe(container);
    this.resize();
    renderer.setAnimationLoop(() => this._frame());
  }

  on(event, fn) { this.listeners[event].push(fn); }
  _emit(event, value) { this.listeners[event].forEach((fn) => fn(value)); }

  resize() {
    const { clientWidth: w, clientHeight: h } = this.container;
    if (!w || !h) return;
    this.renderer.setSize(w, h);
    this.composer.setSize(w, h);
    this.camera.aspect = w / h;
    this.camera.fov = Math.min(62, BASE_FOV * Math.max(1, 1.3 / this.camera.aspect));
    this.camera.updateProjectionMatrix();
  }

  async load(url, onProgress) {
    const loader = new GLTFLoader();
    loader.setMeshoptDecoder(MeshoptDecoder);
    const gltf = await loader.loadAsync(url, (e) => onProgress?.(e.total ? e.loaded / e.total : 0));
    const root = gltf.scene;
    root.traverse((o) => {
      if (o.isMesh) {
        o.castShadow = true;
        o.receiveShadow = true;
        for (const m of [o.material].flat()) {
          if (m && m.emissiveIntensity > 4.2) m.emissiveIntensity = 4.2;
          if (m && m.anisotropy > 0 && !o.geometry?.attributes?.tangent) m.anisotropy = 0;
        }
      }
      const x = o.userData;
      if (x && x.bom_code && !this.parts.has(x.bom_code)) {
        o.updateMatrix();
        o.matrixAutoUpdate = false;
        const meshes = [];
        o.traverse((c) => {
          if (!c.isMesh) return;
          let q = c;
          while (q && !q.userData?.bom_code) q = q.parent;
          if (q === o) meshes.push({ mesh: c, material: c.material });
        });
        let up = o.parent;
        while (up && !up.userData?.bom_code) up = up.parent;
        this.parts.set(x.bom_code, {
          parentCode: up ? up.userData.bom_code : null,
          level: x.level || 1,
          object: o,
          base: o.matrix.clone(),
          dir: new THREE.Vector3(...(x.explode_dir || [0, 0, 0])),
          dist: x.explode_dist || 0,
          pivot: new THREE.Vector3(...(x.pivot_gltf || [0, 0, 0])),
          system: x.system,
          meshes,
          extras: x,
        });
      }
    });
    this.scene.add(root);
    this.root = root;
    for (const [code, p] of this.parts) {
      p.children = [];
      let top = code;
      while (this.parts.get(top).parentCode) top = this.parts.get(top).parentCode;
      p.top = top;
    }
    for (const [code, p] of this.parts) if (p.parentCode) this.parts.get(p.parentCode).children.push(code);
    this._systemDirections();
    this._buildLeaders();
    this.rig = new Rig(this.parts);
    this.chain = new Chain(this.parts, root);
    this.dash = new Dashboard(this.parts);
    this._applyVisibility();
    this._applyMaterials();
    return this.parts;
  }

  _systemDirections() {
    const centre = new THREE.Vector3(0, 0.6, 0);
    const sums = new Map();
    for (const p of this.parts.values()) {
      if (p.parentCode) continue;
      const e = sums.get(p.system) || { sum: new THREE.Vector3(), n: 0 };
      e.sum.add(p.pivot);
      e.n += 1;
      sums.set(p.system, e);
    }
    this.systemDir = new Map();
    for (const [sys, e] of sums) {
      const d = e.sum.divideScalar(e.n).sub(centre);
      d.y += 0.15;
      this.systemDir.set(sys, sys === 'SYS-A' ? new THREE.Vector3() : d.normalize().multiplyScalar(0.45));
    }
  }

  _buildLeaders() {
    const n = this.parts.size;
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 6), 3));
    const mat = new THREE.LineDashedMaterial({
      color: '#3fbf6f', dashSize: 0.018, gapSize: 0.012, transparent: true, opacity: 0.9,
    });
    this.leaders = new THREE.LineSegments(geo, mat);
    this.leaders.frustumCulled = false;
    this.leaders.visible = false;
    this.scene.add(this.leaders);
  }

  setExplode(t) { this.explodeT = t; }
  setExplodeMode(mode) { this.explodeMode = mode; }

  selectedAssembly() {
    let code = this.selected;
    while (code && !this.parts.get(code)?.children.length) code = this.parts.get(code)?.parentCode;
    return code || null;
  }

  _componentOffset(p, t, out) {
    out.set(0, 0, 0);
    if (!t) return out;
    const mode = this.explodeMode;
    if (mode === 'deep' || (mode === 'assembly' && p.parentCode === this.selectedAssembly())) {
      out.addScaledVector(p.dir, p.dist * t);
    }
    return out;
  }

  _explodeOffset(p, t, out) {
    out.set(0, 0, 0);
    if (!t || this.explodeMode === 'assembly') return out;
    if (this.explodeMode === 'system') {
      const sys = this.selected && this.parts.get(this.selected)?.system;
      if (sys && p.system === sys) out.addScaledVector(p.dir, p.dist * t);
      return out;
    }
    return out.addScaledVector(this.systemDir.get(p.system), t).addScaledVector(p.dir, p.dist * 0.6 * t);
  }

  _applyTransforms(anim) {
    const t = this.explodeT || 0;
    const tmp = new THREE.Matrix4();
    const off = new THREE.Vector3();
    const pos = this.leaders.geometry.attributes.position;
    let i = 0;
    const q = new THREE.Quaternion();
    const home = new THREE.Vector3();
    const local = new THREE.Vector3();
    for (const [code, p] of this.parts) {
      if (p.parentCode) {
        const parent = this.parts.get(p.parentCode).object.matrix;
        this._componentOffset(p, t, off);
        q.setFromRotationMatrix(parent).invert();
        local.copy(off).applyQuaternion(q);
        p.object.matrix.makeTranslation(local.x, local.y, local.z).multiply(tmp.copy(p.base));
        p.object.matrixWorldNeedsUpdate = true;
        if (off.lengthSq() > 1e-8 && p.object.visible && this.parts.get(p.parentCode).object.visible) {
          home.setFromMatrixPosition(tmp.multiplyMatrices(parent, p.base));
          pos.setXYZ(i++, home.x, home.y, home.z);
          pos.setXYZ(i++, home.x + off.x, home.y + off.y, home.z + off.z);
        }
        continue;
      }
      this._explodeOffset(p, t, off);
      const m = p.object.matrix.makeTranslation(off.x, off.y, off.z);
      const a = anim.get(code);
      if (a) m.multiply(a);
      m.multiply(tmp.copy(p.base));
      p.object.matrixWorldNeedsUpdate = true;
      if (off.lengthSq() > 1e-8 && p.object.visible) {
        pos.setXYZ(i++, p.pivot.x, p.pivot.y, p.pivot.z);
        pos.setXYZ(i++, p.pivot.x + off.x, p.pivot.y + off.y, p.pivot.z + off.z);
      }
    }
    this.leaders.geometry.setDrawRange(0, i);
    this.leaders.visible = i > 0;
    if (i > 0) {
      pos.needsUpdate = true;
      this.leaders.computeLineDistances();
    }
  }

  setCutaway(on) { this.cutaway = on; this._applyVisibility(); }

  setBodywork(mode) {
    this.bodyworkMode = mode;
    this._applyVisibility();
    this._applyMaterials();
  }

  setIsolate(on) {
    this.isolated = on && !!this.selected;
    this.controls.autoRotate = this.isolated;
    this.controls.autoRotateSpeed = 1.5;
    this._applyVisibility();
    if (this.isolated) this.frame(this.parts.get(this.selected).object);
    this._emit('isolate', this.isolated);
  }

  _related(a, b) {
    for (let c = a; c; c = this.parts.get(c)?.parentCode) if (c === b) return true;
    for (let c = b; c; c = this.parts.get(c)?.parentCode) if (c === a) return true;
    return false;
  }

  _applyVisibility() {
    for (const [code, p] of this.parts) {
      const cut = this.cutaway && CUTAWAY_HIDE.includes(p.top);
      const bodyHidden = this.bodyworkMode === 'hidden' && p.system === 'SYS-E';
      if (this.isolated) {
        p.object.visible = this._related(code, this.selected);
      } else {
        p.object.visible = !cut && !bodyHidden;
      }
    }
  }

  setMode(mode) {
    this.mode = mode;
    this._applyMaterials();
    this.gtao.enabled = this.aoWanted !== false && mode === 'solid';
  }

  _applyMaterials() {
    this.ghostMat ||= new THREE.MeshStandardMaterial({
      color: '#a9b4be', transparent: true, opacity: 0.12, depthWrite: false, roughness: 0.4, metalness: 0.1,
    });
    this.wireMat ||= new THREE.MeshBasicMaterial({
      color: '#56616b', wireframe: true, transparent: true, opacity: 0.35,
    });
    const mode = this.mode || 'solid';
    const inside = (code) => {
      for (let c = code; c; c = this.parts.get(c)?.parentCode) if (c === this.selected) return true;
      return false;
    };
    for (const [code, p] of this.parts) {
      const keep = !!this.selected && inside(code);
      let look = 'original';
      if (this.bodyworkMode === 'ghosted' && p.system === 'SYS-E' && !keep) look = 'ghost';
      if (mode === 'xray' && (CUTAWAY_HIDE.includes(p.top) || XRAY_EXTRA.includes(p.top)) && !keep) look = 'ghost';
      if (mode === 'ghost' && !keep && (this.selected || CUTAWAY_HIDE.includes(p.top))) look = 'ghost';
      if (mode === 'wireframe' && !keep) look = 'wire';
      for (const m of p.meshes) {
        m.mesh.material = look === 'ghost' ? this.ghostMat : look === 'wire' ? this.wireMat : m.material;
        m.mesh.castShadow = look === 'original';
        m.mesh.renderOrder = look === 'original' ? 0 : 1;
      }
    }
  }

  setAO(on) {
    this.aoWanted = on;
    this.gtao.enabled = on && (this.mode || 'solid') === 'solid';
  }

  select(code, { frame = false } = {}) {
    const p = code ? this.parts.get(code) : null;
    this.selected = p ? code : null;
    this.outline.selectedObjects = p ? [p.object] : [];
    if (!p && this.isolated) this.setIsolate(false);
    else if (this.isolated) this._applyVisibility();
    this._applyMaterials();
    if (p && frame) this.frame(p.object);
    this._emit('select', p ? p.extras : null);
  }

  frameSelected() {
    if (this.selected) this.frame(this.parts.get(this.selected).object);
  }

  // Macro-capable framing: down to 22 mm camera distance so individual M5/M6 screws fill the viewport.
  frame(object) {
    if (this.root) this.root.updateWorldMatrix(true, true);
    const box = new THREE.Box3().setFromObject(object);
    if (box.isEmpty()) return;
    const sphere = box.getBoundingSphere(new THREE.Sphere());
    const dir = this.camera.position.clone().sub(this.controls.target).normalize();
    if (dir.lengthSq() < 1e-6) dir.set(-0.6, 0.35, 0.7).normalize();
    const dist = Math.max((sphere.radius / Math.sin((this.camera.fov * Math.PI) / 360)) * 1.38, 0.022);
    this.flyTo(sphere.center.clone().addScaledVector(dir, dist), sphere.center);
  }

  // Fly to an exact optical magnification factor (e.g. 1x, 10x, 50x, 100x) around the selected part or current target.
  zoomTo(factor) {
    let center = this.controls.target.clone();
    if (this.selected && this.parts.has(this.selected)) {
      if (this.root) this.root.updateWorldMatrix(true, true);
      const box = new THREE.Box3().setFromObject(this.parts.get(this.selected).object);
      if (!box.isEmpty()) box.getCenter(center);
    } else if (factor <= 1.2) {
      center.set(0, 0.68, 0);
    }
    const dir = this.camera.position.clone().sub(this.controls.target).normalize();
    if (dir.lengthSq() < 1e-6) dir.set(-0.65, 0.32, 0.68).normalize();
    const fovScale = Math.tan((BASE_FOV * Math.PI) / 360) / Math.tan((this.camera.fov * Math.PI) / 360);
    const dist = THREE.MathUtils.clamp((REF_DIST / factor) * fovScale, this.controls.minDistance, this.controls.maxDistance);
    this.flyTo(center.clone().addScaledVector(dir, dist), center, 650);
  }

  // Live optical magnification and physical millimetre scale-bar calibration at the target plane.
  zoomMetrics() {
    const dist = Math.max(1e-4, this.camera.position.distanceTo(this.controls.target));
    const halfTan = Math.tan((this.camera.fov * Math.PI) / 360);
    const baseHalfTan = Math.tan((BASE_FOV * Math.PI) / 360);
    const zoom = (REF_DIST * baseHalfTan) / (dist * halfTan);
    const h = Math.max(1, this.container.clientHeight);
    const w = Math.max(1, this.container.clientWidth);
    const fovHeightMm = 2 * dist * halfTan * 1000;
    const fovWidthMm = fovHeightMm * (w / h);
    const mmPerPx = fovHeightMm / h;
    // Choose a clean 1-2-5 millimetre bar between 55 and 140 CSS pixels wide.
    const idealMm = mmPerPx * 92;
    let barMm = SCALE_STEPS_MM[0];
    for (const step of SCALE_STEPS_MM) {
      barMm = step;
      if (step >= idealMm * 0.72) break;
    }
    const barPx = Math.round(barMm / mmPerPx);
    return { zoom, distMm: dist * 1000, fovWidthMm, barMm, barPx };
  }

  view(name) {
    const v = CAMERAS[name];
    if (v) this.flyTo(new THREE.Vector3(...v.pos), new THREE.Vector3(...v.target));
  }

  flyTo(pos, target, ms = 750) {
    this.tween = {
      t0: performance.now(), ms,
      fromPos: this.camera.position.clone(), toPos: pos.clone(),
      fromTarget: this.controls.target.clone(), toTarget: target.clone(),
    };
  }

  _bindPicking() {
    const ray = new THREE.Raycaster();
    const ndc = new THREE.Vector2();
    let down = null;
    const el = this.renderer.domElement;
    el.addEventListener('pointerdown', (e) => { down = [e.clientX, e.clientY]; });
    el.addEventListener('pointerup', (e) => {
      if (!down || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 4) return;
      const r = el.getBoundingClientRect();
      ndc.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
      ray.setFromCamera(ndc, this.camera);
      const hit = ray.intersectObjects(this.root ? [this.root] : [], true)
        .find((h) => h.object.visible && h.object.parent?.visible !== false);
      let o = hit?.object;
      while (o && !o.userData?.bom_code) o = o.parent;
      this.select(o ? o.userData.bom_code : null, { frame: e.detail > 1 });
    });
  }

  _updateMacroOptics() {
    const dist = Math.max(0.01, this.camera.position.distanceTo(this.controls.target));
    // Adaptive near/far clip planes: 0.4 mm near plane at 100x+ macro zoom, 50 mm at 1x full-bike view.
    const near = THREE.MathUtils.clamp(dist * 0.015, 0.0004, 0.05);
    const far = Math.max(10, dist * 14);
    if (Math.abs(near - this.camera.near) / this.camera.near > 0.08 || Math.abs(far - this.camera.far) / this.camera.far > 0.15) {
      this.camera.near = near;
      this.camera.far = far;
      this.camera.updateProjectionMatrix();
    }
    // Scale dashed explosion leader lines with camera distance so 100x screw leaders stay crisp hairlines.
    if (this.leaders?.visible) {
      const dash = THREE.MathUtils.clamp(dist * 0.0042, 0.0007, 0.018);
      const mat = this.leaders.material;
      if (Math.abs(dash - mat.dashSize) / mat.dashSize > 0.12) {
        mat.dashSize = dash;
        mat.gapSize = dash * 0.65;
        mat.needsUpdate = true;
      }
    }
    //Allow dipping below ground plane only when inspecting close-up (< 0.8 m).
    this.controls.maxPolarAngle = dist < 0.8 ? Math.PI * 0.94 : Math.PI * 0.495;
  }

  _frame() {
    const now = performance.now();
    const dt = Math.min(0.1, (now - (this._last || now)) / 1000);
    this._last = now;
    if (this.tween) {
      const tw = this.tween;
      const t = Math.min(1, (now - tw.t0) / tw.ms);
      const k = t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
      this.camera.position.lerpVectors(tw.fromPos, tw.toPos, k);
      this.controls.target.lerpVectors(tw.fromTarget, tw.toTarget, k);
      if (t >= 1) this.tween = null;
    }
    this.controls.update();
    this._updateMacroOptics();
    if (this.rig) {
      const anim = this.rig.update(dt);
      this.chain.update(anim, this.rig.wheelAngle.rear);
      this.dash.update(dt, this.rig.readouts(), this.rig.engine, this.rig.cooling, this.rig.state.running);
      this._applyTransforms(anim);
      this.onTick?.(this.rig.readouts(), this.zoomMetrics());
    }
    this.composer.render();
  }
}
