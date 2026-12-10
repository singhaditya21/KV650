// Three.js viewer: studio lighting, post-processing, part picking, explode and cutaway.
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

// Parts hidden in cutaway mode: engine cases and everything that hides the internals.
const CUTAWAY_HIDE = [
  'SYS-D_01_crankcase', 'SYS-D_02_cylinder_block', 'SYS-D_03_cylinder_head', 'SYS-D_04_head_cover',
  'SYS-D_05_clutch_cover', 'SYS-D_06_generator_cover', 'SYS-D_07_sprocket_cover', 'SYS-D_13_radiator',
  'SYS-D_14_radiator_fan', 'SYS-D_16_airbox', 'SYS-E_01_fuel_tank', 'SYS-E_02_side_panel_right',
  'SYS-E_03_side_panel_left', 'SYS-E_09_side_covers', 'SYS-E_13_lower_cowl', 'SYS-F_09_rider_footrest_right',
];

const AO_SCALE = 0.5;

// X-ray also turns the rest of the bodywork and the seat see-through.
const XRAY_EXTRA = [
  'SYS-E_04_front_cowling', 'SYS-E_05_windscreen', 'SYS-E_06_headlights', 'SYS-E_07_front_fender',
  'SYS-E_08_seat', 'SYS-E_10_tail_cowl', 'SYS-E_11_tail_light', 'SYS-E_12_rear_fender', 'SYS-E_14_indicators',
  'SYS-D_09_muffler', 'SYS-D_08_exhaust_headers',
];

// Camera presets in glTF space: nose towards +Z, rider's right towards -X, Y up.
export const CAMERAS = {
  'Three-quarter': { pos: [-2.6, 1.35, 2.4], target: [0, 0.62, 0] },
  'Right side': { pos: [-4.8, 0.75, 0], target: [0, 0.62, 0] },
  'Left side': { pos: [4.8, 0.75, 0], target: [0, 0.62, 0] },
  Front: { pos: [0, 1.0, 3.9], target: [0, 0.7, 0] },
  Rear: { pos: [0, 1.1, -3.9], target: [0, 0.7, 0] },
  Top: { pos: [0, 4.4, 0.01], target: [0, 0.5, 0] },
  // The rider's view of the TFT, close enough to read it (the screen is tilted 50 degrees back).
  Cockpit: { pos: [0, 1.31, 0.31], target: [0, 1.118, 0.47] },
};

export class Viewer {
  constructor(container) {
    this.container = container;
    this.parts = new Map();          // bom_code -> { object, base, dir, dist, extras }
    this.selected = null;
    this.listeners = { select: [], isolate: [], fitted: [] };
    this.fitted = new Set();

    const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.0;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFShadowMap;          // PCFSoftShadowMap was removed in three r18x; PCF is its replacement
    container.appendChild(renderer.domElement);
    this.renderer = renderer;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color('#d8dade');
    const pmrem = new THREE.PMREMGenerator(renderer);
    scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
    scene.environmentIntensity = 0.9;
    this.scene = scene;

    const key = new THREE.DirectionalLight('#ffffff', 2.2);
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

    const ground = new THREE.Mesh(new THREE.PlaneGeometry(30, 30), new THREE.ShadowMaterial({ opacity: 0.28 }));
    ground.rotation.x = -Math.PI / 2;
    ground.receiveShadow = true;
    scene.add(ground);

    const camera = new THREE.PerspectiveCamera(32, 1, 0.05, 100);
    camera.position.set(...CAMERAS['Three-quarter'].pos);
    this.camera = camera;

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.target.set(...CAMERAS['Three-quarter'].target);
    controls.enableDamping = true;
    controls.minDistance = 0.4;
    controls.maxDistance = 9;
    controls.maxPolarAngle = Math.PI * 0.495;
    this.controls = controls;

    const composer = new EffectComposer(renderer);
    composer.addPass(new RenderPass(scene, camera));
    this.gtao = new GTAOPass(scene, camera, 1, 1);
    this.gtao.blendIntensity = 0.85;
    // AO is soft, so render it at half resolution: at full size it halved the frame rate on a
    // 1620 x 900 canvas (31 fps against 68 without AO). The blend step upsamples it.
    const setAoSize = this.gtao.setSize.bind(this.gtao);
    this.gtao.setSize = (w, h) => setAoSize(Math.max(1, Math.round(w * AO_SCALE)), Math.max(1, Math.round(h * AO_SCALE)));
    composer.addPass(this.gtao);
    this.outline = new OutlinePass(new THREE.Vector2(1, 1), scene, camera);
    this.outline.edgeStrength = 4;
    this.outline.edgeThickness = 1.5;
    this.outline.visibleEdgeColor.set('#3fbf6f');
    this.outline.hiddenEdgeColor.set('#2a6e45');
    composer.addPass(this.outline);
    // Only emissive surfaces (the LEDs) clear the threshold; chrome highlights stay below it.
    this.bloom = new UnrealBloomPass(new THREE.Vector2(1, 1), 0.35, 0.25, 4.5);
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
    // Keep the bike's length in view on tall, narrow screens by widening the vertical FOV.
    this.camera.fov = Math.min(65, 32 * Math.max(1, 1.3 / this.camera.aspect));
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
        // LEDs are authored bright for Cycles; tame them so bloom stays a glow, not a flare.
        for (const m of [o.material].flat()) {
          if (m.emissiveIntensity > 6) m.emissiveIntensity = 6;
        }
      }
      const x = o.userData;
      if (x && x.bom_code && !this.parts.has(x.bom_code)) {
        o.updateMatrix();
        o.matrixAutoUpdate = false;           // transforms are composed each frame (explode x animation)
        // A part's own meshes: those whose nearest BOM ancestor is this part (an assembly's
        // components keep theirs). The parent is the nearest BOM ancestor above it.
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
    // Children per part, and each part's top-level ancestor (lists like CUTAWAY_HIDE name those).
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
    return this.parts;
  }

  // Each system moves out from the bike's centre towards its own centroid (the frame stays put).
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
      d.y += 0.15;                                   // lift a little so systems separate upwards too
      this.systemDir.set(sys, sys === 'SYS-A' ? new THREE.Vector3() : d.normalize().multiplyScalar(0.45));
    }
  }

  _buildLeaders() {
    const n = this.parts.size;
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(n * 6), 3));
    const mat = new THREE.LineDashedMaterial({ color: '#3fbf6f', dashSize: 0.018, gapSize: 0.012, transparent: true, opacity: 0.9 });
    this.leaders = new THREE.LineSegments(geo, mat);
    this.leaders.frustumCulled = false;
    this.leaders.visible = false;
    this.scene.add(this.leaders);
  }

  setExplode(t) { this.explodeT = t; }
  // 'all': systems and assemblies apart; 'deep': that plus every assembly's components;
  // 'system': only the selected part's system; 'assembly': only the selected assembly's
  // components, laid out along their axes like a parts diagram.
  setExplodeMode(mode) { this.explodeMode = mode; }

  // The assembly a selection belongs to (itself if it has components).
  selectedAssembly() {
    let code = this.selected;
    while (code && !this.parts.get(code).children.length) code = this.parts.get(code).parentCode;
    return code || null;
  }

  // Offset of a component from its place in the assembly, in model space.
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
      const sys = this.selected && this.parts.get(this.selected).system;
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
    // Parents come before their components in this map (load order), so a component can use
    // its assembly's matrix from this frame.
    for (const [code, p] of this.parts) {
      if (p.parentCode) {
        // Components: the offset is in model space; express it in the assembly's frame.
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

  // 360 degree isolation: only the selected part is shown, turning slowly.
  setIsolate(on) {
    this.isolated = on && !!this.selected;
    this.controls.autoRotate = this.isolated;
    this.controls.autoRotateSpeed = 1.5;
    this._applyVisibility();
    if (this.isolated) this.frame(this.parts.get(this.selected).object);
    this._emit('isolate', this.isolated);
  }

  // True if a is b, or a is above or below b in the part tree.
  _related(a, b) {
    for (let c = a; c; c = this.parts.get(c).parentCode) if (c === b) return true;
    for (let c = b; c; c = this.parts.get(c).parentCode) if (c === a) return true;
    return false;
  }

  _applyVisibility() {
    for (const [code, p] of this.parts) {
      const cut = this.cutaway && CUTAWAY_HIDE.includes(p.top);
      const unfitted = this.parts.get(p.top).extras.accessory && !this.fitted.has(p.top);
      p.object.visible = !unfitted && (this.isolated ? this._related(code, this.selected) : !cut);
    }
  }

  // Accessories are hidden unless fitted by the configurator.
  setFitted(codes) {
    this.fitted = new Set(codes);
    if (this.selected && this.parts.get(this.selected).extras.accessory && !this.fitted.has(this.selected)) {
      this.select(null);
    }
    this._applyVisibility();
    this._emit('fitted', this.fitted);
  }

  // Recolour every mesh using the named glTF material (paint, fork finish).
  setMaterial(name, props) {
    for (const p of this.parts.values()) {
      for (const m of p.meshes) {
        const mat = m.material;
        if (mat.name !== name) continue;
        for (const [k, v] of Object.entries(props)) {
          if (k === 'color') mat.color.set(v);
          else if (k in mat) mat[k] = v;
        }
        mat.needsUpdate = true;
      }
    }
  }

  // View modes: 'solid', 'xray' (cases and bodywork see-through), 'ghost' (all but the
  // selection see-through), 'wireframe' (all but the selection as wires).
  setMode(mode) {
    this.mode = mode;
    this._applyMaterials();
    this.gtao.enabled = this.aoWanted !== false && mode === 'solid';
  }

  _applyMaterials() {
    this.ghostMat ||= new THREE.MeshStandardMaterial({
      color: '#a9b4be', transparent: true, opacity: 0.12, depthWrite: false, roughness: 0.4, metalness: 0.1,
    });
    this.wireMat ||= new THREE.MeshBasicMaterial({ color: '#56616b', wireframe: true, transparent: true, opacity: 0.35 });
    const mode = this.mode || 'solid';
    const inside = (code) => {
      for (let c = code; c; c = this.parts.get(c).parentCode) if (c === this.selected) return true;
      return false;
    };
    for (const [code, p] of this.parts) {
      const keep = !!this.selected && inside(code);
      let look = 'original';
      if (mode === 'xray' && (CUTAWAY_HIDE.includes(p.top) || XRAY_EXTRA.includes(p.top) || p.system === 'SYS-G') && !keep) look = 'ghost';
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

  frame(object) {
    object.updateWorldMatrix(true, true);
    const box = new THREE.Box3().setFromObject(object);
    const sphere = box.getBoundingSphere(new THREE.Sphere());
    const dir = this.camera.position.clone().sub(this.controls.target).normalize();
    const dist = Math.max(sphere.radius / Math.sin((this.camera.fov * Math.PI) / 360) * 1.25, 0.45);
    this.flyTo(sphere.center.clone().addScaledVector(dir, dist), sphere.center);
  }

  view(name) {
    const v = CAMERAS[name];
    this.flyTo(new THREE.Vector3(...v.pos), new THREE.Vector3(...v.target));
  }

  flyTo(pos, target, ms = 800) {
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
      if (!down || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 4) return;   // a drag, not a click
      const r = el.getBoundingClientRect();
      ndc.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
      ray.setFromCamera(ndc, this.camera);
      const hit = ray.intersectObjects(this.root ? [this.root] : [], true).find((h) => h.object.visible && h.object.parent?.visible !== false);
      let o = hit?.object;
      while (o && !o.userData?.bom_code) o = o.parent;
      this.select(o ? o.userData.bom_code : null, { frame: e.detail > 1 });
    });
  }

  _frame() {
    const now = performance.now();
    const dt = Math.min(0.1, (now - (this._last || now)) / 1000);
    this._last = now;
    if (this.rig) {
      const anim = this.rig.update(dt);
      this.chain.update(anim, this.rig.wheelAngle.rear);
      this.dash.update(dt, this.rig.readouts(), this.rig.engine, this.rig.cooling, this.rig.state.running);
      this._applyTransforms(anim);
      this.onTick?.(this.rig.readouts());
    }
    if (this.tween) {
      const tw = this.tween;
      const t = Math.min(1, (performance.now() - tw.t0) / tw.ms);
      const k = t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
      this.camera.position.lerpVectors(tw.fromPos, tw.toPos, k);
      this.controls.target.lerpVectors(tw.fromTarget, tw.toTarget, k);
      if (t >= 1) this.tween = null;
    }
    this.controls.update();
    this.composer.render();
  }
}
