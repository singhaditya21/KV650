// Three.js engineering CAD viewer: studio lighting, 100x+ macro optics, perspective/orthographic
// blueprint projection, X/Y/Z cross-section clipping, 3D Vernier caliper, 3D fiche callouts,
// and sequenced 3-stage helical-unscrewing teardown.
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
import { FlexCables } from './cables.js';
import { Dashboard } from './dashboard.js';
import { CadOverlay, SectionStencilPass } from './cad.js';
import { CaeEngine } from './cae.js';

const EXPECTED_GLB_BYTES = 13_750_000;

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
  'SYS-F_16_ignition_coils',
];

const AO_SCALE = 0.5;

// X-ray also turns the rest of the bodywork and the exhaust see-through.
const XRAY_EXTRA = [
  'SYS-E_04_front_cowling', 'SYS-E_05_windscreen', 'SYS-E_06_headlights', 'SYS-E_07_front_fender',
  'SYS-E_08_seat', 'SYS-E_10_tail_cowl', 'SYS-E_11_tail_light', 'SYS-E_12_rear_fender', 'SYS-E_14_indicators',
  'SYS-D_09_muffler', 'SYS-D_08_exhaust_headers',
];

// Clean 1-2-5 physical scale-bar increments in millimetres.
const SCALE_STEPS_MM = [0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000];

// Sequenced 3-stage teardown classification regexes.
const STAGE_FASTENER_RE = /\b(bolt|screw|nut|stud|banjo_bolt|bleed|drain|plug|pin|circlip|clip|stopper_ring|cotter|rivet|flare_nut|spark_plug|oxygen_sensor)\b/i;
const STAGE_SEAL_INTERNAL_RE = /\b(gasket|o_ring|o-ring|seal|washer|well_nut|grommet|damper|puck|spring|bearing|bush|collar|shim|tappet|valve|piston|ring|plate|rotor_set|gear_\d)\b/i;
const SPIN_THREADED_RE = /\b(bolt|screw|nut|spark_plug|oxygen_sensor|bleed|drain|flare_nut|relief_valve)\b/i;
const SPIN_EXCLUDE_RE = /\b(nuts|bolts|screws|module_flange|banjo_fitting|washer|washers|dowel|circlip|cotter|rivet|well_nut|loom)\b/i;

const smoothWindow = (t, a, b) => {
  if (t <= a) return 0;
  if (t >= b) return 1;
  const u = (t - a) / (b - a);
  return u * u * (3 - 2 * u);
};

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
  constructor(container, serviceData = null) {
    this.container = container;
    this.serviceData = serviceData;
    this.parts = new Map();
    this.selected = null;
    this.bodyworkMode = 'shown';
    this.isOrtho = false;
    this.orthoHalfH = REF_DIST * Math.tan((BASE_FOV * Math.PI) / 360);
    this.teardownPlaying = false;
    this.teardownDir = 1;
    this.procOverrides = null;
    this._awakeFrames = 60;
    this._slowFrameStreak = 0;
    this._gpuSteppedDown = false;
    this.cae = new CaeEngine();
    this.listeners = { select: [], isolate: [], explode: [] };

    const isMobile = window.matchMedia?.('(max-width: 960px)').matches;
    const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, isMobile ? 1.5 : 2));
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 0.98;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFShadowMap;
    renderer.localClippingEnabled = true;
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

    // Cool fill light from the opposite side so black castings, sliced bores & screw threads stay legible at 100x.
    const fill = new THREE.DirectionalLight('#eef3fa', 0.88);
    fill.position.set(2.8, 1.8, -2.0);
    scene.add(fill);

    const ground = new THREE.Mesh(new THREE.PlaneGeometry(30, 30), new THREE.ShadowMaterial({ opacity: 0.26 }));
    ground.rotation.x = -Math.PI / 2;
    ground.receiveShadow = true;
    scene.add(ground);
    this.ground = ground;

    this.perspCamera = new THREE.PerspectiveCamera(BASE_FOV, 1, 0.05, 80);
    this.perspCamera.position.set(...CAMERAS['Three-quarter'].pos);
    this.orthoCamera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.002, 80);
    this.orthoCamera.position.copy(this.perspCamera.position);
    this.camera = this.perspCamera;

    const controls = new OrbitControls(this.camera, renderer.domElement);
    controls.target.set(...CAMERAS['Three-quarter'].target);
    controls.enableDamping = true;
    controls.dampingFactor = 0.08;
    controls.minDistance = 0.015;
    controls.maxDistance = 11;
    controls.minZoom = 0.35;
    controls.maxZoom = 320;
    controls.zoomSpeed = 1.25;
    controls.maxPolarAngle = Math.PI * 0.96;
    this.controls = controls;
    controls.addEventListener('change', () => this.markDirty(18));
    renderer.domElement.addEventListener('pointerdown', () => this.markDirty(24));
    renderer.domElement.addEventListener('wheel', () => this.markDirty(30), { passive: true });
    renderer.domElement.addEventListener('webglcontextlost', (e) => {
      e.preventDefault();
      this.onContextLost?.(true);
    });
    renderer.domElement.addEventListener('webglcontextrestored', () => {
      this.onContextLost?.(false);
      this.resize();
      this.markDirty(60);
    });

    this.cad = new CadOverlay(this, serviceData);

    const composerTarget = new THREE.WebGLRenderTarget(1, 1, {
      type: THREE.HalfFloatType,
      depthBuffer: true,
      stencilBuffer: true,
    });
    const composer = new EffectComposer(renderer, composerTarget);
    this.renderPass = new RenderPass(scene, this.camera);
    composer.addPass(this.renderPass);
    this.stencilCapPass = new SectionStencilPass(this.cad);
    composer.addPass(this.stencilCapPass);
    this.gtao = new GTAOPass(scene, this.camera, 1, 1);
    this.gtao.blendIntensity = 0.78;
    const setAoSize = this.gtao.setSize.bind(this.gtao);
    this.gtao.setSize = (w, h) => setAoSize(Math.max(1, Math.round(w * AO_SCALE)), Math.max(1, Math.round(h * AO_SCALE)));
    composer.addPass(this.gtao);
    this.outline = new OutlinePass(new THREE.Vector2(1, 1), scene, this.camera);
    this.outline.edgeStrength = 3.8;
    this.outline.edgeThickness = 1.25;
    this.outline.visibleEdgeColor.set('#3fbf6f');
    this.outline.hiddenEdgeColor.set('#2a6e45');
    composer.addPass(this.outline);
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

  markDirty(frames = 24) {
    this._awakeFrames = Math.max(this._awakeFrames, frames);
  }

  renderNow() {
    this.markDirty(4);
    this._stepAndRender(0.016);
  }

  setProcedureOverrides(ov) {
    this.procOverrides = ov;
    this._applyVisibility();
    this._applyMaterials();
    this.markDirty(45);
  }

  _syncOrthoFrustum() {
    const w = Math.max(1, this.container.clientWidth);
    const h = Math.max(1, this.container.clientHeight);
    const aspect = w / h;
    this.orthoCamera.left = -this.orthoHalfH * aspect;
    this.orthoCamera.right = this.orthoHalfH * aspect;
    this.orthoCamera.top = this.orthoHalfH;
    this.orthoCamera.bottom = -this.orthoHalfH;
    this.orthoCamera.updateProjectionMatrix();
  }

  setProjection(mode) {
    const wantOrtho = mode === 'ortho';
    if (wantOrtho === this.isOrtho) return;
    this.tween = null;
    const target = this.controls.target.clone();
    const offset = this.camera.position.clone().sub(target);
    const dist = Math.max(0.02, offset.length());
    const dir = offset.clone().divideScalar(dist);
    const halfTan = Math.tan((this.perspCamera.fov * Math.PI) / 360);

    if (wantOrtho) {
      // Match the current perspective target-plane field height via orthoCamera.zoom.
      const visHalfH = dist * halfTan;
      this.orthoCamera.position.copy(target).addScaledVector(dir, Math.max(dist, 3.8));
      this.orthoCamera.quaternion.copy(this.perspCamera.quaternion);
      this.orthoCamera.up.copy(this.perspCamera.up);
      this.orthoCamera.zoom = THREE.MathUtils.clamp(this.orthoHalfH / Math.max(1e-4, visHalfH), 0.35, 320);
      this._syncOrthoFrustum();
      this.camera = this.orthoCamera;
    } else {
      const visHalfH = this.orthoHalfH / Math.max(1e-3, this.orthoCamera.zoom);
      const newDist = THREE.MathUtils.clamp(visHalfH / halfTan, this.controls.minDistance, this.controls.maxDistance);
      this.perspCamera.position.copy(target).addScaledVector(dir, newDist);
      this.perspCamera.quaternion.copy(this.orthoCamera.quaternion);
      this.perspCamera.up.copy(this.orthoCamera.up);
      this.perspCamera.updateProjectionMatrix();
      this.camera = this.perspCamera;
    }
    this.isOrtho = wantOrtho;
    this.controls.object = this.camera;
    this.renderPass.camera = this.camera;
    this.gtao.camera = this.camera;
    this.outline.renderCamera = this.camera;
    // GTAO depth reconstruction assumes perspective frustum in several drivers; keep solid AO crisp in Persp.
    this.gtao.enabled = !wantOrtho && this.aoWanted !== false && (this.mode || 'solid') === 'solid';
    this.controls.update();
    this.markDirty(30);
  }

  resize() {
    const { clientWidth: w, clientHeight: h } = this.container;
    if (!w || !h) return;
    this.renderer.setSize(w, h);
    this.composer.setSize(w, h);
    this.perspCamera.aspect = w / h;
    this.perspCamera.fov = Math.min(62, BASE_FOV * Math.max(1, 1.3 / this.perspCamera.aspect));
    this.perspCamera.updateProjectionMatrix();
    this._syncOrthoFrustum();
    this.markDirty(20);
  }

  async load(url, onProgress) {
    const loader = new GLTFLoader();
    loader.setMeshoptDecoder(MeshoptDecoder);
    const gltf = await loader.loadAsync(url, (e) => {
      const loaded = e.loaded || 0;
      const total = e.total || EXPECTED_GLB_BYTES;
      const fraction = Math.min(0.99, loaded / Math.max(1, total));
      onProgress?.({ loaded, total: e.total || 0, expected: total, fraction });
    });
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
          localPivot: new THREE.Vector3(),
          stage: 'housing',
          canSpin: false,
          system: x.system,
          meshes,
          extras: x,
        });
      }
    });
    this.scene.add(root);
    this.root = root;
    root.updateWorldMatrix(true, true);
    this.cae.bindParts(this.parts);

    const box = new THREE.Box3();
    const size = new THREE.Vector3();
    for (const [code, p] of this.parts) {
      p.children = [];
      let top = code;
      while (this.parts.get(top).parentCode) top = this.parts.get(top).parentCode;
      p.top = top;

      if (p.parentCode) {
        const parent = this.parts.get(p.parentCode);
        p.localPivot.copy(p.pivot).sub(parent.pivot);
        const hay = `${code} ${p.extras.title || ''}`;
        if (STAGE_FASTENER_RE.test(hay) && !/\bwasher\b/i.test(code)) {
          p.stage = 'fastener';
        } else if (STAGE_SEAL_INTERNAL_RE.test(hay)) {
          p.stage = 'seal';
        } else {
          p.stage = 'housing';
        }
        if (p.dir.lengthSq() > 0.25 && SPIN_THREADED_RE.test(hay) && !SPIN_EXCLUDE_RE.test(hay)) {
          box.setFromObject(p.object);
          if (!box.isEmpty()) {
            box.getSize(size);
            // Cross-axis diameter check (< 52 mm) guarantees only single coaxial threaded fasteners spin.
            const maxDim = Math.max(size.x, size.y, size.z);
            const minTwo = size.x + size.y + size.z - maxDim;
            p.canSpin = minTwo < 0.095;
          }
        }
      }
    }
    for (const [code, p] of this.parts) if (p.parentCode) this.parts.get(p.parentCode).children.push(code);
    this._systemDirections();
    this._buildLeaders();
    this.rig = new Rig(this.parts);
    this.chain = new Chain(this.parts, root);
    this.cables = new FlexCables(this.parts);
    this.dash = new Dashboard(this.parts);
    this._applyVisibility();
    this._applyMaterials();
    this.markDirty(45);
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

  setExplode(t) {
    this.explodeT = Math.max(0, Math.min(1, t));
    this._emit('explode', this.explodeT);
    this.markDirty(24);
  }
  setExplodeMode(mode) { this.explodeMode = mode; this.markDirty(24); }

  toggleTeardownPlay() {
    if (this.teardownPlaying) {
      this.teardownPlaying = false;
      return false;
    }
    const cur = this.explodeT || 0;
    this.teardownDir = cur >= 0.98 ? -1 : 1;
    this.teardownPlaying = true;
    this.markDirty(30);
    return true;
  }

  teardownStageLabel() {
    const t = this.explodeT || 0;
    if (t < 0.01) return 'Assembled';
    if (t < 0.36) return 'Stage 1 · Unscrewing fasteners';
    if (t < 0.68) return 'Stage 2 · Separating covers & housings';
    return 'Stage 3 · Internal seals & stacks';
  }

  selectedAssembly() {
    let code = this.selected;
    while (code && !this.parts.get(code)?.children.length) code = this.parts.get(code)?.parentCode;
    return code || null;
  }

  _stagedComponentT(p, t) {
    if (!t) return 0;
    if (p.stage === 'fastener') return smoothWindow(t, 0.0, 0.50);
    if (p.stage === 'housing') return smoothWindow(t, 0.24, 0.78);
    return smoothWindow(t, 0.48, 1.0);
  }

  _componentOffset(p, t, out) {
    out.set(0, 0, 0);
    if (this.procOverrides?.explodeAssemblies?.has(p.parentCode)) {
      const te = this._stagedComponentT(p, this.procOverrides.stageT);
      out.addScaledVector(p.dir, p.dist * te);
      return p.dist * te;
    }
    if (!t) return 0;
    const mode = this.explodeMode;
    const active = mode === 'deep'
      || (mode === 'assembly' && p.parentCode === this.selectedAssembly())
      || (mode === 'system' && this.selected && p.system === this.parts.get(this.selected)?.system);
    if (!active) return 0;
    const te = this._stagedComponentT(p, t);
    out.addScaledVector(p.dir, p.dist * te);
    return p.dist * te;
  }

  _explodeOffset(p, t, out) {
    out.set(0, 0, 0);
    if (!t || this.explodeMode === 'assembly') return out;
    const ta = smoothWindow(t, 0.14, 0.92);
    if (this.explodeMode === 'system') {
      const sys = this.selected && this.parts.get(this.selected)?.system;
      if (sys && p.system === sys) out.addScaledVector(p.dir, p.dist * ta);
      return out;
    }
    return out.addScaledVector(this.systemDir.get(p.system), ta).addScaledVector(p.dir, p.dist * 0.6 * ta);
  }

  _applyTransforms(anim) {
    const t = this.explodeT || 0;
    const tmp = new THREE.Matrix4();
    const rotM = new THREE.Matrix4();
    const tNeg = new THREE.Matrix4();
    const off = new THREE.Vector3();
    const pos = this.leaders.geometry.attributes.position;
    let i = 0;
    const q = new THREE.Quaternion();
    const home = new THREE.Vector3();
    const local = new THREE.Vector3();
    const localAxis = new THREE.Vector3();

    // First pass: top-level assemblies and simple parts so parent matrices are current for sub-components.
    for (const [code, p] of this.parts) {
      if (p.parentCode) continue;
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

    // Second pass: sub-components (with kinematic sub-component anim & counter-clockwise helical unscrewing).
    for (const [code, p] of this.parts) {
      if (!p.parentCode) continue;
      const parentPart = this.parts.get(p.parentCode);
      const parent = parentPart.object.matrix;
      const pullM = this._componentOffset(p, t, off);
      q.setFromRotationMatrix(parent).invert();
      local.copy(off).applyQuaternion(q);

      const subAnim = anim.get(code);
      if (p.canSpin && pullM > 1e-5) {
        // Right-hand metric counter-clockwise unscrewing: 4.5 crisp turns over initial 36 mm thread engagement.
        const engaged = smoothWindow(pullM, 0, 0.036);
        const glide = Math.min(1, pullM / Math.max(0.05, p.dist));
        const spinRad = 2 * Math.PI * (4.2 * engaged + 1.1 * glide);
        localAxis.copy(p.dir).normalize().applyQuaternion(q);
        const c = p.localPivot;
        p.object.matrix.makeTranslation(c.x + local.x, c.y + local.y, c.z + local.z)
          .multiply(rotM.makeRotationAxis(localAxis, spinRad))
          .multiply(tNeg.makeTranslation(-c.x, -c.y, -c.z));
        if (subAnim) p.object.matrix.multiply(subAnim);
        p.object.matrix.multiply(tmp.copy(p.base));
      } else {
        p.object.matrix.makeTranslation(local.x, local.y, local.z);
        if (subAnim) p.object.matrix.multiply(subAnim);
        p.object.matrix.multiply(tmp.copy(p.base));
      }
      p.object.matrixWorldNeedsUpdate = true;

      if (off.lengthSq() > 1e-8 && p.object.visible && parentPart.object.visible) {
        home.copy(p.localPivot).applyMatrix4(parent);
        pos.setXYZ(i++, home.x, home.y, home.z);
        pos.setXYZ(i++, home.x + off.x, home.y + off.y, home.z + off.z);
      }
    }

    this.leaders.geometry.setDrawRange(0, i);
    this.leaders.visible = i > 0;
    if (i > 0) {
      pos.needsUpdate = true;
      this.leaders.computeLineDistances();
    }
  }

  setCutaway(on) { this.cutaway = on; this._applyVisibility(); this.markDirty(24); }

  setBodywork(mode) {
    this.bodyworkMode = mode;
    this._applyVisibility();
    this._applyMaterials();
    this.markDirty(24);
  }

  setIsolate(on) {
    this.isolated = on && !!this.selected;
    this.controls.autoRotate = this.isolated;
    this.controls.autoRotateSpeed = 1.5;
    this._applyVisibility();
    if (this.isolated) this.frame(this.parts.get(this.selected).object);
    this._emit('isolate', this.isolated);
    this.markDirty(30);
  }

  _related(a, b) {
    for (let c = a; c; c = this.parts.get(c)?.parentCode) if (c === b) return true;
    for (let c = b; c; c = this.parts.get(c)?.parentCode) if (c === a) return true;
    return false;
  }

  _applyVisibility() {
    const procHidden = this.procOverrides?.hiddenTop;
    for (const [code, p] of this.parts) {
      const cut = this.cutaway && CUTAWAY_HIDE.includes(p.top);
      const bodyHidden = this.bodyworkMode === 'hidden' && p.system === 'SYS-E';
      const stepHidden = procHidden ? procHidden.has(p.top) : false;
      if (this.isolated) {
        p.object.visible = this._related(code, this.selected);
      } else {
        p.object.visible = !cut && !bodyHidden && !stepHidden;
      }
    }
  }

  setMode(mode) {
    this.mode = mode;
    this._applyMaterials();
    this.gtao.enabled = !this.isOrtho && this.aoWanted !== false && mode === 'solid';
    this.markDirty(24);
  }

  _applyMaterials() {
    this.ghostMat ||= new THREE.MeshStandardMaterial({
      color: '#a9b4be', transparent: true, opacity: 0.12, depthWrite: false, roughness: 0.4, metalness: 0.1,
    });
    this.wireMat ||= new THREE.MeshBasicMaterial({
      color: '#56616b', wireframe: true, transparent: true, opacity: 0.35,
    });
    const mode = this.mode || 'solid';
    const caeMat = this.cae.materialForMode(mode);
    const inside = (code) => {
      for (let c = code; c; c = this.parts.get(c)?.parentCode) if (c === this.selected) return true;
      return false;
    };
    for (const [code, p] of this.parts) {
      const keep = !!this.selected && inside(code);
      let look = caeMat && code !== 'SYS-F_15_tft_display' ? 'cae' : 'original';
      if (this.bodyworkMode === 'ghosted' && p.system === 'SYS-E' && !keep) look = 'ghost';
      if (mode === 'xray' && (CUTAWAY_HIDE.includes(p.top) || XRAY_EXTRA.includes(p.top)) && !keep) look = 'ghost';
      if (mode === 'ghost' && !keep && (this.selected || CUTAWAY_HIDE.includes(p.top))) look = 'ghost';
      if (mode === 'wireframe' && !keep) look = 'wire';
      for (const m of p.meshes) {
        m.mesh.material = look === 'ghost'
          ? this.ghostMat
          : look === 'wire'
            ? this.wireMat
            : look === 'cae'
              ? caeMat
              : m.material;
        m.mesh.castShadow = look === 'original';
        m.mesh.renderOrder = (look === 'ghost' || look === 'wire') ? 1 : 0;
      }
    }
  }

  setAO(on) {
    this.aoWanted = on;
    this.gtao.enabled = !this.isOrtho && on && (this.mode || 'solid') === 'solid';
    this.markDirty(24);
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
    this.markDirty(24);
  }

  frameSelected() {
    if (this.selected) this.frame(this.parts.get(this.selected).object);
  }

  // Macro-capable framing: down to 22 mm camera distance (or 200x ortho zoom) so individual M5/M6 screws fill the viewport.
  frame(object) {
    if (this.root) this.root.updateWorldMatrix(true, true);
    const box = new THREE.Box3().setFromObject(object);
    if (box.isEmpty()) return;
    const sphere = box.getBoundingSphere(new THREE.Sphere());
    const dir = this.camera.position.clone().sub(this.controls.target).normalize();
    if (dir.lengthSq() < 1e-6) dir.set(-0.6, 0.35, 0.7).normalize();

    if (this.isOrtho) {
      const wantHalfH = Math.max(sphere.radius * 1.45, 0.006);
      const toZoom = THREE.MathUtils.clamp(this.orthoHalfH / wantHalfH, 0.35, 320);
      this.flyTo(sphere.center.clone().addScaledVector(dir, 4.8), sphere.center, 650, toZoom);
      return;
    }
    const dist = Math.max((sphere.radius / Math.sin((this.perspCamera.fov * Math.PI) / 360)) * 1.38, 0.022);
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

    if (this.isOrtho) {
      const toZoom = THREE.MathUtils.clamp(factor, 0.35, 320);
      this.flyTo(center.clone().addScaledVector(dir, 4.8), center, 650, toZoom);
      return;
    }
    const fovScale = Math.tan((BASE_FOV * Math.PI) / 360) / Math.tan((this.perspCamera.fov * Math.PI) / 360);
    const dist = THREE.MathUtils.clamp((REF_DIST / factor) * fovScale, this.controls.minDistance, this.controls.maxDistance);
    this.flyTo(center.clone().addScaledVector(dir, dist), center, 650);
  }

  // Live optical magnification and physical millimetre scale-bar calibration at the target plane.
  zoomMetrics() {
    const h = Math.max(1, this.container.clientHeight);
    const w = Math.max(1, this.container.clientWidth);
    const baseHalfTan = Math.tan((BASE_FOV * Math.PI) / 360);
    let zoom;
    let dist;
    let fovHeightMm;

    if (this.isOrtho) {
      const visHalfH = this.orthoHalfH / Math.max(1e-3, this.orthoCamera.zoom);
      fovHeightMm = 2 * visHalfH * 1000;
      zoom = (REF_DIST * baseHalfTan) / visHalfH;
      dist = REF_DIST / Math.max(0.01, zoom);
    } else {
      dist = Math.max(1e-4, this.camera.position.distanceTo(this.controls.target));
      const halfTan = Math.tan((this.perspCamera.fov * Math.PI) / 360);
      zoom = (REF_DIST * baseHalfTan) / (dist * halfTan);
      fovHeightMm = 2 * dist * halfTan * 1000;
    }

    const fovWidthMm = fovHeightMm * (w / h);
    const mmPerPx = fovHeightMm / h;
    const idealMm = mmPerPx * 92;
    let barMm = SCALE_STEPS_MM[0];
    for (const step of SCALE_STEPS_MM) {
      barMm = step;
      if (step >= idealMm * 0.72) break;
    }
    const barPx = Math.round(barMm / mmPerPx);
    return { zoom, distMm: dist * 1000, fovWidthMm, barMm, barPx, isOrtho: this.isOrtho };
  }

  view(name) {
    const v = CAMERAS[name];
    if (!v) return;
    const pos = new THREE.Vector3(...v.pos);
    const target = new THREE.Vector3(...v.target);
    if (this.isOrtho) {
      const dist = pos.distanceTo(target);
      const visHalfH = dist * Math.tan((BASE_FOV * Math.PI) / 360);
      const toZoom = THREE.MathUtils.clamp(this.orthoHalfH / visHalfH, 0.35, 320);
      this.flyTo(pos, target, 700, toZoom);
    } else {
      this.flyTo(pos, target);
    }
  }

  flyTo(pos, target, ms = 750, toZoom = null) {
    this.tween = {
      t0: performance.now(), ms,
      fromPos: this.camera.position.clone(), toPos: pos.clone(),
      fromTarget: this.controls.target.clone(), toTarget: target.clone(),
      fromZoom: this.isOrtho ? this.orthoCamera.zoom : null,
      toZoom: this.isOrtho ? (toZoom ?? this.orthoCamera.zoom) : null,
    };
    this.markDirty(60);
  }

  _bindPicking() {
    const ray = new THREE.Raycaster();
    const ndc = new THREE.Vector2();
    const activePointers = new Set();
    let multiTouchGesture = false;
    let down = null;
    const el = this.renderer.domElement;
    el.addEventListener('pointerdown', (e) => {
      activePointers.add(e.pointerId);
      if (activePointers.size > 1) {
        multiTouchGesture = true;
        down = null;
        return;
      }
      multiTouchGesture = false;
      down = [e.clientX, e.clientY, e.pointerId];
    });
    const clearPtr = (e) => { activePointers.delete(e.pointerId); };
    el.addEventListener('pointercancel', clearPtr);
    el.addEventListener('pointerup', (e) => {
      activePointers.delete(e.pointerId);
      if (multiTouchGesture || !down || down[2] !== e.pointerId) return;
      const tol = e.pointerType === 'touch' ? 12 : 5;
      if (Math.hypot(e.clientX - down[0], e.clientY - down[1]) > tol) return;
      const r = el.getBoundingClientRect();
      ndc.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
      ray.setFromCamera(ndc, this.camera);
      const plane = this.cad.activeClipPlane();
      const hit = ray.intersectObjects(this.root ? [this.root] : [], true).find((h) => {
        for (let cur = h.object; cur; cur = cur.parent) {
          if (!cur.visible) return false;
        }
        if (plane && plane.distanceToPoint(h.point) < -1e-4) return false;
        return true;
      });
      let o = hit?.object;
      while (o && !o.userData?.bom_code) o = o.parent;
      const code = o ? o.userData.bom_code : null;
      if (this.cad.measureActive) {
        if (hit) this.cad.handleMeasureHit(hit, code);
        return;
      }
      this.select(code, { frame: e.detail > 1 });
    });
  }

  _updateMacroOptics() {
    const dist = this.isOrtho
      ? REF_DIST / Math.max(0.1, this.orthoCamera.zoom)
      : Math.max(0.01, this.camera.position.distanceTo(this.controls.target));

    if (!this.isOrtho) {
      const near = THREE.MathUtils.clamp(dist * 0.015, 0.0004, 0.05);
      const far = Math.max(10, dist * 14);
      if (Math.abs(near - this.perspCamera.near) / this.perspCamera.near > 0.08
          || Math.abs(far - this.perspCamera.far) / this.perspCamera.far > 0.15) {
        this.perspCamera.near = near;
        this.perspCamera.far = far;
        this.perspCamera.updateProjectionMatrix();
      }
    }
    if (this.leaders?.visible) {
      const dash = THREE.MathUtils.clamp(dist * 0.0042, 0.0007, 0.018);
      const mat = this.leaders.material;
      if (Math.abs(dash - mat.dashSize) / mat.dashSize > 0.12) {
        mat.dashSize = dash;
        mat.gapSize = dash * 0.65;
        mat.needsUpdate = true;
      }
    }
    this.controls.maxPolarAngle = dist < 0.8 ? Math.PI * 0.94 : Math.PI * 0.495;
  }

  _stepAndRender(dt) {
    this.controls.update();
    this._updateMacroOptics();
    if (this.rig) {
      const anim = this.rig.update(dt);
      this.chain.update(anim, this.rig.wheelAngle.rear);
      this.cables?.update(this.rig.poses);
      this.dash.update(dt, this.rig.readouts(), this.rig.engine, this.rig.cooling, this.rig.state.running);
      this._applyTransforms(anim);
      if (this.root) this.root.updateWorldMatrix(true, true);
      this.cad.updateFrame();
      const caeSummary = this.cae.update(dt, this.rig, this.cad.activeClipPlane(), this.mode || 'solid');
      this.onTick?.(this.rig.readouts(), this.zoomMetrics(), caeSummary);
    }
    this.composer.render();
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
      if (this.isOrtho && tw.fromZoom !== null && tw.toZoom !== null) {
        this.orthoCamera.zoom = THREE.MathUtils.lerp(tw.fromZoom, tw.toZoom, k);
        this.orthoCamera.updateProjectionMatrix();
      }
      if (t >= 1) this.tween = null;
      this.markDirty(12);
    }

    if (this.teardownPlaying) {
      const next = (this.explodeT || 0) + this.teardownDir * dt * 0.18;
      if (next >= 1) {
        this.setExplode(1);
        this.teardownPlaying = false;
      } else if (next <= 0) {
        this.setExplode(0);
        this.teardownPlaying = false;
      } else {
        this.setExplode(next);
      }
      this.markDirty(12);
    }

    const activeSim = this.isolated
      || (this.rig && (this.rig.state.running || this.rig.engine.mode !== 'off' || this.rig.cooling.fanSpeed > 0.01))
      || (this.mode === 'cae_thermal' && this.cae.brakeHeat > 0.008 && (this.rig?.state.brake || 0) === 0);
    if (activeSim) this.markDirty(8);

    // Demand-driven idle-0% GPU sleep: when camera, kinematics, damping & tweens have settled, skip rendering!
    if (this._awakeFrames <= 0) {
      this._slowFrameStreak = 0;
      return;
    }
    if (!this._gpuSteppedDown && dt > 0.042 && dt < 0.099) {
      this._slowFrameStreak++;
      if (this._slowFrameStreak >= 28) {
        this._gpuSteppedDown = true;
        this.renderer.setPixelRatio(1);
        this.aoWanted = false;
        this.gtao.enabled = false;
        this.resize();
      }
    } else {
      this._slowFrameStreak = 0;
    }
    this._awakeFrames--;
    this._stepAndRender(dt);
  }
}
