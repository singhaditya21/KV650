// Live elastic deformation for hydraulic brake hoses and Bowden control cables that bridge
// between the stationary chassis/ABS unit/engine and steered or suspension-moving endpoints.
import * as THREE from 'three';

// Blender-space (X left, Y rear, Z up) -> glTF-space (X left, Y up, Z forward = -Y_blender).
const b2g = (x, y, z) => new THREE.Vector3(x, z, -y);

const FLEX_SPECS = [
  {
    code: 'SYS-C_14-01_master_to_abs_line',
    pose: 'steer',
    movingEnd: b2g(-0.184, -0.335, 1.110),
    fixedEnd: b2g(-0.065, 0.203, 0.719),
  },
  {
    code: 'SYS-C_14-02_abs_to_right_caliper_hose',
    pose: 'frontSplit',
    movingEnd: b2g(-0.082, -0.575, 0.455),
    midAnchor: b2g(-0.084, -0.455, 0.765),
    fixedEnd: b2g(-0.065, 0.227, 0.719),
  },
  {
    code: 'SYS-C_15-02_abs_to_rear_caliper_hose',
    pose: 'swing',
    movingEnd: b2g(-0.088, 0.655, 0.455),
    fixedEnd: b2g(-0.025, 0.227, 0.719),
  },
  {
    code: 'SYS-F_19-01_clutch_bowden_cable',
    pose: 'steer',
    movingEnd: b2g(0.205, -0.335, 1.110),
    fixedEnd: b2g(-0.105, 0.010, 0.520),
  },
  {
    code: 'SYS-F_19-03_throttle_opening_cable',
    pose: 'steer',
    movingEnd: b2g(-0.275, -0.270, 1.125),
    fixedEnd: b2g(-0.006, -0.020, 0.660),
  },
  {
    code: 'SYS-F_19-04_throttle_closing_cable',
    pose: 'steer',
    movingEnd: b2g(-0.275, -0.260, 1.125),
    fixedEnd: b2g(0.006, -0.020, 0.660),
  },
];

const smooth01 = (x) => {
  const t = Math.max(0, Math.min(1, x));
  return t * t * (3 - 2 * t);
};

export class FlexCables {
  constructor(parts) {
    this.items = [];
    this._sig = '';
    const v = new THREE.Vector3();
    for (const spec of FLEX_SPECS) {
      const p = parts.get(spec.code);
      const entry = p?.meshes?.[0];
      if (!p || !entry?.mesh?.geometry?.attributes?.position) continue;
      const mesh = entry.mesh;
      // Clone geometry once with Float32 positions/normals so KHR_mesh_quantization Int16 buffers never truncate.
      const srcGeo = mesh.geometry;
      const geo = srcGeo.clone();
      const srcPos = srcGeo.attributes.position;
      const count = srcPos.count;
      const restRoot = new Float32Array(count * 3);
      const outLocal = new Float32Array(count * 3);
      const weights = new Float32Array(count);
      const weightsMid = spec.midAnchor ? new Float32Array(count) : null;

      const base = p.base.clone();
      const baseInv = base.clone().invert();
      for (let i = 0; i < count; i++) {
        v.set(srcPos.getX(i), srcPos.getY(i), srcPos.getZ(i));
        outLocal[i * 3] = v.x;
        outLocal[i * 3 + 1] = v.y;
        outLocal[i * 3 + 2] = v.z;
        v.applyMatrix4(base);
        restRoot[i * 3] = v.x;
        restRoot[i * 3 + 1] = v.y;
        restRoot[i * 3 + 2] = v.z;

        const dMove = v.distanceTo(spec.movingEnd);
        const dFix = v.distanceTo(spec.fixedEnd);
        const raw = dFix / Math.max(1e-5, dMove + dFix);
        if (spec.midAnchor) {
          // Two-segment front caliper hose: ABS (fixed) -> lower yoke (R_steer) -> right caliper (R_steer * T_fork).
          const dMid = v.distanceTo(spec.midAnchor);
          if (dMove < dFix) {
            const uCal = dMid / Math.max(1e-5, dMove + dMid);
            weights[i] = smooth01(uCal);
            weightsMid[i] = 1 - weights[i];
          } else {
            const uYoke = dFix / Math.max(1e-5, dMid + dFix);
            weights[i] = 0;
            weightsMid[i] = smooth01(uYoke);
          }
        } else {
          weights[i] = smooth01(raw);
        }
      }
      geo.setAttribute('position', new THREE.BufferAttribute(outLocal, 3));
      mesh.geometry = geo;
      this.items.push({ mesh, geo, baseInv, restRoot, weights, weightsMid, pose: spec.pose, count });
    }
  }

  update(poses) {
    if (!poses || !this.items.length) return;
    const sig = `${poses.steer.toFixed(3)}|${poses.front.toFixed(4)}|${poses.rear.toFixed(4)}`;
    if (sig === this._sig) return;
    this._sig = sig;

    const p0 = new THREE.Vector3();
    const p1 = new THREE.Vector3();
    const p2 = new THREE.Vector3();
    for (const it of this.items) {
      const posAttr = it.geo.attributes.position;
      const arr = posAttr.array;
      const M = it.pose === 'steer' ? poses.R_steer
        : it.pose === 'swing' ? poses.R_swing
        : poses.R_frontUnsprung;
      const Mmid = poses.R_steer;

      for (let i = 0; i < it.count; i++) {
        const k = i * 3;
        p0.set(it.restRoot[k], it.restRoot[k + 1], it.restRoot[k + 2]);
        const w = it.weights[i];
        if (it.weightsMid) {
          const wm = it.weightsMid[i];
          const wf = Math.max(0, 1 - w - wm);
          p1.copy(p0).applyMatrix4(M);
          p2.copy(p0).applyMatrix4(Mmid);
          p0.multiplyScalar(wf).addScaledVector(p2, wm).addScaledVector(p1, w);
        } else if (w > 1e-4) {
          p1.copy(p0).applyMatrix4(M);
          p0.lerp(p1, w);
        }
        p0.applyMatrix4(it.baseInv);
        arr[k] = p0.x;
        arr[k + 1] = p0.y;
        arr[k + 2] = p0.z;
      }
      posAttr.needsUpdate = true;
      it.geo.computeBoundingSphere();
    }
  }
}
