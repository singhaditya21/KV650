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

// Parts hidden in cutaway mode: engine cases and everything that hides the internals.
const CUTAWAY_HIDE = [
  'SYS-D_01_crankcase', 'SYS-D_02_cylinder_block', 'SYS-D_03_cylinder_head', 'SYS-D_04_head_cover',
  'SYS-D_05_clutch_cover', 'SYS-D_06_generator_cover', 'SYS-D_07_sprocket_cover', 'SYS-D_13_radiator',
  'SYS-D_14_radiator_fan', 'SYS-D_16_airbox', 'SYS-E_01_fuel_tank', 'SYS-E_02_side_panel_right',
  'SYS-E_03_side_panel_left', 'SYS-E_09_side_covers', 'SYS-E_13_lower_cowl', 'SYS-F_09_rider_footrest_right',
];

// Camera presets in glTF space: nose towards +Z, rider's right towards -X, Y up.
export const CAMERAS = {
  'Three-quarter': { pos: [-2.6, 1.35, 2.4], target: [0, 0.62, 0] },
  'Right side': { pos: [-4.8, 0.75, 0], target: [0, 0.62, 0] },
  'Left side': { pos: [4.8, 0.75, 0], target: [0, 0.62, 0] },
  Front: { pos: [0, 1.0, 3.9], target: [0, 0.7, 0] },
  Rear: { pos: [0, 1.1, -3.9], target: [0, 0.7, 0] },
  Top: { pos: [0, 4.4, 0.01], target: [0, 0.5, 0] },
};

export class Viewer {
  constructor(container) {
    this.container = container;
    this.parts = new Map();          // bom_code -> { object, base, dir, dist, extras }
    this.selected = null;
    this.listeners = { select: [] };

    const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.0;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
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
        this.parts.set(x.bom_code, {
          object: o,
          base: o.matrix.clone(),
          dir: new THREE.Vector3(...(x.explode_dir || [0, 0, 0])),
          dist: x.explode_dist || 0,
          extras: x,
        });
      }
    });
    this.scene.add(root);
    this.root = root;
    this.rig = new Rig(this.parts);
    return this.parts;
  }

  setExplode(t) { this.explodeT = t; }

  _applyTransforms(anim) {
    const t = this.explodeT || 0;
    const tmp = new THREE.Matrix4();
    for (const [code, p] of this.parts) {
      const m = p.object.matrix;
      if (t) m.makeTranslation(p.dir.x * p.dist * t, p.dir.y * p.dist * t, p.dir.z * p.dist * t);
      else m.identity();
      const a = anim.get(code);
      if (a) m.multiply(a);
      m.multiply(tmp.copy(p.base));
      p.object.matrixWorldNeedsUpdate = true;
    }
  }

  setCutaway(on) {
    for (const code of CUTAWAY_HIDE) {
      const p = this.parts.get(code);
      if (p) p.object.visible = !on;
    }
  }

  setAO(on) { this.gtao.enabled = on; }

  select(code, { frame = false } = {}) {
    const p = code ? this.parts.get(code) : null;
    this.selected = p ? code : null;
    this.outline.selectedObjects = p ? [p.object] : [];
    if (p && frame) this.frame(p.object);
    this._emit('select', p ? p.extras : null);
  }

  frame(object) {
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
      this._applyTransforms(this.rig.update(dt));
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
