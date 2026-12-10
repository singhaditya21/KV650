// Drive chain (100x grade): swaps the static exported chain mesh for instanced 520 O-ring
// chain links (ground rollers, figure-8 contoured inner & outer side plates, staked rivet pins,
// and nitrile O-ring seals between inner & outer plates) laid along the live sprocket path.
import * as THREE from 'three';

const CODE = 'SYS-D_12_drive_chain';
const FRONT = 'SYS-D_10_front_sprocket';
const REAR = 'SYS-D_11_rear_sprocket';
const REAR_WHEEL = 'SYS-C_08_rear_wheel';
const Z_AXIS = new THREE.Vector3(0, 0, 1);

function makeFigure8PlateGeometry(pitch, thickness = 0.00135) {
  const half = pitch * 0.5;
  const rEnd = 0.0059;
  const waist = 0.0043;
  const shape = new THREE.Shape();
  const nArc = 14;
  // Trace upper waist -> front lobe (+Z) -> lower waist -> rear lobe (-Z) in 2D (x=z_chain, y=y_chain).
  for (let i = 0; i <= nArc; i++) {
    const a = Math.PI * 0.62 - (Math.PI * 1.24 * i) / nArc;
    const px = half + rEnd * Math.cos(a);
    const py = rEnd * Math.sin(a);
    if (i === 0) shape.moveTo(px, py);
    else shape.lineTo(px, py);
  }
  shape.quadraticCurveTo(0, -waist, -half + rEnd * Math.cos(-Math.PI * 0.62), rEnd * Math.sin(-Math.PI * 0.62));
  for (let i = 1; i <= nArc; i++) {
    const a = -Math.PI * 0.62 - (Math.PI * 1.12 * i) / nArc;
    shape.lineTo(-half + rEnd * Math.cos(a), rEnd * Math.sin(a));
  }
  shape.quadraticCurveTo(0, waist, half + rEnd * Math.cos(Math.PI * 0.62), rEnd * Math.sin(Math.PI * 0.62));

  const geom = new THREE.ExtrudeGeometry(shape, {
    depth: thickness,
    bevelEnabled: true,
    bevelThickness: 0.00018,
    bevelSize: 0.00018,
    bevelSegments: 1,
  });
  // ExtrudeGeometry extrudes along +Z with shape in XY. Rotate so thickness is along X and pitch span is along Z.
  geom.translate(0, 0, -thickness * 0.5);
  geom.rotateY(Math.PI / 2);
  geom.computeVertexNormals();
  return geom;
}

export class Chain {
  constructor(parts, root) {
    const p = parts.get(CODE);
    this.ok = !!(p && parts.has(FRONT) && parts.has(REAR) && p.extras.links);
    if (!this.ok) return;
    const ex = p.extras;
    this.n = ex.links;
    this.pitch = (ex.pitch_mm || 15.875) / 1000;
    this.x = ex.pivot_gltf[0];
    this.frontC = new THREE.Vector3(...parts.get(FRONT).extras.pivot_gltf);
    this.rearC0 = new THREE.Vector3(...parts.get(REAR).extras.pivot_gltf);
    this.r1 = parts.get(FRONT).extras.pitch_radius_mm / 1000;
    this.r2 = parts.get(REAR).extras.pitch_radius_mm / 1000;

    const material = p.meshes[0].material;
    const pinMat = material.clone();
    pinMat.color = material.color.clone().multiplyScalar(0.75);
    pinMat.roughness = 0.30;
    const sealMat = new THREE.MeshStandardMaterial({ color: 0x161618, roughness: 0.78, metalness: 0.0 });

    const roller = new THREE.CylinderGeometry(0.0051, 0.0051, 0.0096, 16).rotateZ(Math.PI / 2);
    const pin = new THREE.CylinderGeometry(0.00262, 0.00262, 0.0192, 12).rotateZ(Math.PI / 2);
    const seal = new THREE.TorusGeometry(0.0033, 0.00055, 8, 16).rotateY(Math.PI / 2);
    const plate = makeFigure8PlateGeometry(this.pitch, 0.00135);

    this.rollers = new THREE.InstancedMesh(roller, material, this.n);
    this.pins = new THREE.InstancedMesh(pin, pinMat, this.n);
    this.seals = new THREE.InstancedMesh(seal, sealMat, this.n * 2);
    this.inner = new THREE.InstancedMesh(plate, material, this.n);
    this.outer = new THREE.InstancedMesh(plate, material, this.n);

    const group = new THREE.Group();
    group.name = CODE;
    group.userData = p.object.userData;
    const allMeshes = [
      { mesh: this.rollers, material },
      { mesh: this.pins, material: pinMat },
      { mesh: this.seals, material: sealMat },
      { mesh: this.inner, material },
      { mesh: this.outer, material },
    ];
    for (const entry of allMeshes) {
      entry.mesh.castShadow = true;
      entry.mesh.receiveShadow = true;
      entry.mesh.frustumCulled = false;
      group.add(entry.mesh);
    }
    p.object.parent.remove(p.object);
    root.add(group);
    group.matrixAutoUpdate = false;
    p.object = group;
    p.base = new THREE.Matrix4();
    p.meshes = allMeshes;
    this.group = group;
    this.rearWheel = REAR_WHEEL;
    this._m = new THREE.Matrix4();
    this._q = new THREE.Quaternion();
    this._s = new THREE.Vector3(1, 1, 1);
  }

  update(anim, wheelAngle) {
    if (!this.ok) return;
    const rearM = anim.get(REAR);
    const rearC = rearM ? this.rearC0.clone().applyMatrix4(rearM) : this.rearC0;
    const path = this._path(this.frontC, rearC);
    const offset = -wheelAngle * this.r2;
    const step = path.total / this.n;
    const pts = [];
    for (let k = 0; k <= this.n; k++) pts.push(path.at(offset + k * step));
    const a = new THREE.Vector3();
    const b = new THREE.Vector3();
    const dir = new THREE.Vector3();
    const mid = new THREE.Vector3();
    for (let k = 0; k < this.n; k++) {
      a.set(this.x, pts[k][1], pts[k][0]);
      b.set(this.x, pts[k + 1][1], pts[k + 1][0]);
      this._m.makeTranslation(a.x, a.y, a.z);
      this.rollers.setMatrixAt(k, this._m);
      this.pins.setMatrixAt(k, this._m);
      // Two O-ring seals on every pin between inner (0.0061) and outer (0.0079) side plates.
      this._m.makeTranslation(this.x - 0.0070, a.y, a.z);
      this.seals.setMatrixAt(2 * k, this._m);
      this._m.makeTranslation(this.x + 0.0070, a.y, a.z);
      this.seals.setMatrixAt(2 * k + 1, this._m);

      dir.subVectors(b, a).normalize();
      this._q.setFromUnitVectors(Z_AXIS, dir);
      mid.addVectors(a, b).multiplyScalar(0.5);
      const half = k >> 1;
      const target = k % 2 === 0 ? this.inner : this.outer;
      const off = k % 2 === 0 ? 0.0060 : 0.0079;
      for (const [slot, s] of [[2 * half, -1], [2 * half + 1, 1]]) {
        if (slot >= this.n) continue;
        mid.x = this.x + s * off;
        this._m.compose(mid, this._q, this._s);
        target.setMatrixAt(slot, this._m);
      }
    }
    for (const m of [this.rollers, this.pins, this.seals, this.inner, this.outer]) {
      m.instanceMatrix.needsUpdate = true;
      m.computeBoundingSphere();
    }
  }

  _path(c1v, c2v) {
    const c1 = [c1v.z, c1v.y];
    const c2 = [c2v.z, c2v.y];
    const { r1, r2 } = this;
    const ex = c2[0] - c1[0];
    const ey = c2[1] - c1[1];
    const d = Math.hypot(ex, ey);
    const beta = Math.acos((r1 - r2) / d);
    const phi = Math.atan2(ey, ex);
    let aUp = phi + beta;
    let aDn = phi - beta;
    if (Math.sin(aUp) < Math.sin(aDn)) [aUp, aDn] = [aDn, aUp];
    const on = (c, r, ang) => [c[0] + r * Math.cos(ang), c[1] + r * Math.sin(ang)];
    const arc = (a0, a1, through) => {
      const ccw = (((a1 - a0) % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI);
      return Math.cos(a0 + ccw / 2 - through) > 0 ? ccw : ccw - 2 * Math.PI;
    };
    const segs = [
      { kind: 'line', p: on(c1, r1, aUp), q: on(c2, r2, aUp) },
      { kind: 'arc', c: c2, r: r2, a0: aUp, sweep: arc(aUp, aDn, phi) },
      { kind: 'line', p: on(c2, r2, aDn), q: on(c1, r1, aDn) },
      { kind: 'arc', c: c1, r: r1, a0: aDn, sweep: arc(aDn, aUp, phi + Math.PI) },
    ];
    for (const s of segs) s.len = s.kind === 'line' ? Math.hypot(s.q[0] - s.p[0], s.q[1] - s.p[1]) : Math.abs(s.sweep) * s.r;
    const total = segs.reduce((t, s) => t + s.len, 0);
    const at = (dist) => {
      let s = ((dist % total) + total) % total;
      for (const g of segs) {
        if (s <= g.len) {
          const f = s / g.len;
          if (g.kind === 'line') return [g.p[0] + (g.q[0] - g.p[0]) * f, g.p[1] + (g.q[1] - g.p[1]) * f];
          return on(g.c, g.r, g.a0 + g.sweep * f);
        }
        s -= g.len;
      }
      return segs[0].p;
    };
    return { total, at };
  }
}
