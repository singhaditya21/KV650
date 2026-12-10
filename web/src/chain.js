// Drive chain: the exported chain is one rigid mesh, so the viewer swaps it for instanced
// links (rollers, inner plates, outer plates) laid along a path rebuilt every frame: the
// front sprocket's pitch circle, the rear sprocket's pitch circle where the swingarm has
// put it, and the two tangent runs between them. The links advance with the rear wheel,
// so the rollers travel round the sprockets with the teeth.
//
// The chain keeps its link count (114) while the axle-to-sprocket distance changes with
// suspension travel; the links are spread evenly over the current path length, so they
// stretch or squeeze by a fraction of a percent instead of the slack showing as sag.
import * as THREE from 'three';

const CODE = 'SYS-D_12_drive_chain';
const FRONT = 'SYS-D_10_front_sprocket';
const REAR = 'SYS-D_11_rear_sprocket';
const REAR_WHEEL = 'SYS-C_08_rear_wheel';
const Z_AXIS = new THREE.Vector3(0, 0, 1);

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

    // Replace the rigid chain with a group of instanced links that stands in for the part.
    const material = p.meshes[0].material;
    const roller = new THREE.CylinderGeometry(0.0051, 0.0051, 0.0098, 12).rotateZ(Math.PI / 2);
    const plate = new THREE.BoxGeometry(0.0013, 0.0118, this.pitch + 0.007);
    this.rollers = new THREE.InstancedMesh(roller, material, this.n);
    this.inner = new THREE.InstancedMesh(plate, material, this.n);      // two plates per inner link
    this.outer = new THREE.InstancedMesh(plate, material, this.n);      // two plates per outer link
    const group = new THREE.Group();
    group.name = CODE;
    group.userData = p.object.userData;
    for (const m of [this.rollers, this.inner, this.outer]) {
      m.castShadow = true;
      m.receiveShadow = true;
      m.frustumCulled = false;
      group.add(m);
    }
    p.object.parent.remove(p.object);
    root.add(group);
    group.matrixAutoUpdate = false;
    p.object = group;
    p.base = new THREE.Matrix4();          // links are placed in model space directly
    p.meshes = [this.rollers, this.inner, this.outer].map((mesh) => ({ mesh, material }));
    this.group = group;
    this.rearWheel = REAR_WHEEL;
    this._m = new THREE.Matrix4();
    this._q = new THREE.Quaternion();
    this._s = new THREE.Vector3(1, 1, 1);
  }

  // anim: the rig's per-part matrices this frame; wheelAngle: the rear wheel's angle (radians).
  update(anim, wheelAngle) {
    if (!this.ok) return;
    const rearM = anim.get(REAR);
    const rearC = rearM ? this.rearC0.clone().applyMatrix4(rearM) : this.rearC0;
    const path = this._path(this.frontC, rearC);
    // The top run moves forwards as the wheel turns forwards, which is backwards along the path.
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
      dir.subVectors(b, a).normalize();
      this._q.setFromUnitVectors(Z_AXIS, dir);
      mid.addVectors(a, b).multiplyScalar(0.5);
      // Inner and outer links alternate; each instance slot k holds one plate of each side.
      const half = k >> 1;
      const target = k % 2 === 0 ? this.inner : this.outer;
      const off = k % 2 === 0 ? 0.0062 : 0.0078;
      for (const [slot, s] of [[2 * half, -1], [2 * half + 1, 1]]) {
        if (slot >= this.n) continue;
        mid.x = this.x + s * off;
        this._m.compose(mid, this._q, this._s);
        target.setMatrixAt(slot, this._m);
      }
    }
    for (const m of [this.rollers, this.inner, this.outer]) {
      m.instanceMatrix.needsUpdate = true;
      m.computeBoundingSphere();
    }
  }

  // Closed path in the chain's plane, as 2D (z, y) points: the top run from front to rear,
  // round the rear sprocket, the bottom run back, and round the front sprocket.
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
    // Sweep from a0 to a1 the way round that passes the direction `through`.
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
