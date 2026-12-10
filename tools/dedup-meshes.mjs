// Rigid-transform hardware mesh deduplicator for KV650.
// Identifies identical single-primitive fasteners, bearings, seals, washers and brackets that differ
// only by a 3D Euclidean rigid transform (R, t) baked into vertex coordinates by hardware.place(),
// re-points duplicate BOM nodes to a single canonical glTF Mesh, moves (R, t) onto the Node's
// TRS transform, and prunes orphaned Mesh/Accessor buffers.
//
// Preserves 100% of BOM nodes, userData/extras, raycast picking, OutlinePass selection, and helical unscrewing.
// Usage: node tools/dedup-meshes.mjs build/kv650_raw.glb build/kv650_dedup.glb

import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { prune } from '@gltf-transform/functions';

const [inPath, outPath] = process.argv.slice(2);
if (!inPath || !outPath) {
  console.error('Usage: node tools/dedup-meshes.mjs <input.glb> <output.glb>');
  process.exit(2);
}

// Keep procedural rig/flex meshes unique so runtime geometry swaps/deformations stay isolated.
const NEVER_DEDUP = new Set([
  'SYS-B_08_rear_shock_spring',
  'SYS-C_02_front_tyre',
  'SYS-C_09_rear_tyre',
  'SYS-D_12_drive_chain',
  'SYS-D_35_radiator_fan_rotor',
  'SYS-F_15_tft_display',
  'SYS-C_14-01_master_to_abs_line',
  'SYS-C_14-02_abs_to_right_caliper_hose',
  'SYS-C_15-02_abs_to_rear_caliper_hose',
  'SYS-F_19-01_clutch_bowden_cable',
  'SYS-F_19-03_throttle_opening_cable',
  'SYS-F_19-04_throttle_closing_cable',
]);

const POS_TOL = 2.0e-5;   // 0.02 mm max vertex deviation across 100% of vertices
const NORM_TOL = 1.2e-2;
const UV_TOL = 1.0e-4;

function centroid(pos, n) {
  let sx = 0, sy = 0, sz = 0;
  for (let i = 0; i < n; i++) {
    sx += pos[i * 3];
    sy += pos[i * 3 + 1];
    sz += pos[i * 3 + 2];
  }
  return [sx / n, sy / n, sz / n];
}

function cross(a, b) {
  return [
    a[1] * b[2] - a[2] * b[1],
    a[2] * b[0] - a[0] * b[2],
    a[0] * b[1] - a[1] * b[0],
  ];
}

function norm3(v) {
  const l = Math.hypot(v[0], v[1], v[2]);
  return l > 1e-12 ? [v[0] / l, v[1] / l, v[2] / l] : null;
}

function buildCanonicalFrame(pos, n, c) {
  let i1 = -1, bestD2 = 0;
  for (let i = 0; i < n; i++) {
    const dx = pos[i * 3] - c[0];
    const dy = pos[i * 3 + 1] - c[1];
    const dz = pos[i * 3 + 2] - c[2];
    const d2 = dx * dx + dy * dy + dz * dz;
    if (d2 > bestD2) { bestD2 = d2; i1 = i; }
  }
  if (i1 < 0 || bestD2 < 1e-12) return null;
  const e1 = norm3([pos[i1 * 3] - c[0], pos[i1 * 3 + 1] - c[1], pos[i1 * 3 + 2] - c[2]]);
  if (!e1) return null;

  let i2 = -1, bestC2 = 0;
  for (let i = 0; i < n; i++) {
    const v = [pos[i * 3] - c[0], pos[i * 3 + 1] - c[1], pos[i * 3 + 2] - c[2]];
    const cr = cross(e1, v);
    const c2 = cr[0] * cr[0] + cr[1] * cr[1] + cr[2] * cr[2];
    if (c2 > bestC2) { bestC2 = c2; i2 = i; }
  }
  if (i2 < 0 || bestC2 < 1e-14) return null;
  const v2 = [pos[i2 * 3] - c[0], pos[i2 * 3 + 1] - c[1], pos[i2 * 3 + 2] - c[2]];
  const e3 = norm3(cross(e1, v2));
  if (!e3) return null;
  const e2 = cross(e3, e1);
  return { i1, i2, e1, e2, e3 };
}

function frameAtIndices(pos, c, i1, i2) {
  const e1 = norm3([pos[i1 * 3] - c[0], pos[i1 * 3 + 1] - c[1], pos[i1 * 3 + 2] - c[2]]);
  if (!e1) return null;
  const v2 = [pos[i2 * 3] - c[0], pos[i2 * 3 + 1] - c[1], pos[i2 * 3 + 2] - c[2]];
  const e3 = norm3(cross(e1, v2));
  if (!e3) return null;
  const e2 = cross(e3, e1);
  return { e1, e2, e3 };
}

// R = F_B * F_A^T (row-major 9 elements)
function rotationBetweenFrames(fa, fb) {
  const R = new Float64Array(9);
  for (let r = 0; r < 3; r++) {
    for (let col = 0; col < 3; col++) {
      R[r * 3 + col] =
        fb.e1[r] * fa.e1[col] +
        fb.e2[r] * fa.e2[col] +
        fb.e3[r] * fa.e3[col];
    }
  }
  return R;
}

function mat3ToQuat(R) {
  const m00 = R[0], m01 = R[1], m02 = R[2];
  const m10 = R[3], m11 = R[4], m12 = R[5];
  const m20 = R[6], m21 = R[7], m22 = R[8];
  const tr = m00 + m11 + m22;
  let x, y, z, w;
  if (tr > 0) {
    const s = Math.sqrt(tr + 1.0) * 2;
    w = 0.25 * s;
    x = (m21 - m12) / s;
    y = (m02 - m20) / s;
    z = (m10 - m01) / s;
  } else if (m00 > m11 && m00 > m22) {
    const s = Math.sqrt(1.0 + m00 - m11 - m22) * 2;
    w = (m21 - m12) / s;
    x = 0.25 * s;
    y = (m01 + m10) / s;
    z = (m02 + m20) / s;
  } else if (m11 > m22) {
    const s = Math.sqrt(1.0 + m11 - m00 - m22) * 2;
    w = (m02 - m20) / s;
    x = (m01 + m10) / s;
    y = 0.25 * s;
    z = (m12 + m21) / s;
  } else {
    const s = Math.sqrt(1.0 + m22 - m00 - m11) * 2;
    w = (m10 - m01) / s;
    x = (m02 + m20) / s;
    y = (m12 + m21) / s;
    z = 0.25 * s;
  }
  const len = Math.hypot(x, y, z, w) || 1;
  return [x / len, y / len, z / len, w / len];
}

function quatMul(a, b) {
  const [ax, ay, az, aw] = a;
  const [bx, by, bz, bw] = b;
  const x = aw * bx + ax * bw + ay * bz - az * by;
  const y = aw * by - ax * bz + ay * bw + az * bx;
  const z = aw * bz + ax * by - ay * bx + az * bw;
  const w = aw * bw - ax * bx - ay * by - az * bz;
  const l = Math.hypot(x, y, z, w) || 1;
  return [x / l, y / l, z / l, w / l];
}

function quatRotateVec(q, v) {
  const [qx, qy, qz, qw] = q;
  const uv = cross([qx, qy, qz], v);
  const uuv = cross([qx, qy, qz], uv);
  return [
    v[0] + 2 * (qw * uv[0] + uuv[0]),
    v[1] + 2 * (qw * uv[1] + uuv[1]),
    v[2] + 2 * (qw * uv[2] + uuv[2]),
  ];
}

function hashIndices(idx) {
  if (!idx) return 'noidx';
  let h = 2166136261 >>> 0;
  const step = Math.max(1, Math.floor(idx.length / 64));
  for (let i = 0; i < idx.length; i += step) {
    h ^= idx[i];
    h = Math.imul(h, 16777619) >>> 0;
  }
  return `${idx.length}:${h.toString(16)}`;
}

const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const doc = await io.read(inPath);
const root = doc.getRoot();
const materials = root.listMaterials();
const matIndex = new Map(materials.map((m, idx) => [m, idx]));

const buckets = new Map();
let totalMeshNodes = 0;
let dedupedNodes = 0;

for (const node of root.listNodes()) {
  const mesh = node.getMesh();
  if (!mesh) continue;
  totalMeshNodes++;
  const name = node.getName();
  if (NEVER_DEDUP.has(name)) continue;
  // Only deduplicate single-parent mesh nodes with uniform unit scale and 1 primitive.
  if (mesh.listParents().filter((p) => p.propertyType === 'Node').length !== 1) continue;
  const sc = node.getScale();
  if (Math.hypot(sc[0] - 1, sc[1] - 1, sc[2] - 1) > 1e-4) continue;
  const prims = mesh.listPrimitives();
  if (prims.length !== 1) continue;
  const prim = prims[0];
  const posAcc = prim.getAttribute('POSITION');
  if (!posAcc) continue;
  const nVerts = posAcc.getCount();
  if (nVerts < 8 || nVerts > 6500) continue;

  const normAcc = prim.getAttribute('NORMAL');
  const uvAcc = prim.getAttribute('TEXCOORD_0');
  const idxAcc = prim.getIndices();
  const pos = posAcc.getArray();
  const norm = normAcc ? normAcc.getArray() : null;
  const uv = uvAcc ? uvAcc.getArray() : null;
  const idx = idxAcc ? idxAcc.getArray() : null;
  const mId = matIndex.get(prim.getMaterial()) ?? -1;
  const key = `${mId}|${nVerts}|${hashIndices(idx)}|${uv ? 1 : 0}`;

  const c = centroid(pos, nVerts);
  let bucket = buckets.get(key);
  if (!bucket) {
    bucket = [];
    buckets.set(key, bucket);
  }

  let matched = false;
  for (const canon of bucket) {
    // 1. Exact index buffer equality
    if (Boolean(idx) !== Boolean(canon.idx)) continue;
    if (idx) {
      if (idx.length !== canon.idx.length) continue;
      let idxOk = true;
      for (let k = 0; k < idx.length; k++) {
        if (idx[k] !== canon.idx[k]) { idxOk = false; break; }
      }
      if (!idxOk) continue;
    }
    // 2. If UVs exist, require exact UV match
    if (uv) {
      let uvOk = true;
      for (let k = 0; k < uv.length; k++) {
        if (Math.abs(uv[k] - canon.uv[k]) > UV_TOL) { uvOk = false; break; }
      }
      if (!uvOk) continue;
    }
    // 3. Compute rigid transform (R, t) from canonical indices (i1, i2)
    const fb = frameAtIndices(pos, c, canon.frame.i1, canon.frame.i2);
    if (!fb) continue;
    const R = rotationBetweenFrames(canon.frame, fb);
    const t = [
      c[0] - (R[0] * canon.c[0] + R[1] * canon.c[1] + R[2] * canon.c[2]),
      c[1] - (R[3] * canon.c[0] + R[4] * canon.c[1] + R[5] * canon.c[2]),
      c[2] - (R[6] * canon.c[0] + R[7] * canon.c[1] + R[8] * canon.c[2]),
    ];

    // 4. Verify 100% of vertex positions and normals within sub-0.02 mm tolerance
    let ok = true;
    const cPos = canon.pos;
    const cNorm = canon.norm;
    const tol2 = POS_TOL * POS_TOL;
    const nTol2 = NORM_TOL * NORM_TOL;
    for (let i = 0; i < nVerts; i++) {
      const j = i * 3;
      const ax = cPos[j], ay = cPos[j + 1], az = cPos[j + 2];
      const px = R[0] * ax + R[1] * ay + R[2] * az + t[0] - pos[j];
      const py = R[3] * ax + R[4] * ay + R[5] * az + t[1] - pos[j + 1];
      const pz = R[6] * ax + R[7] * ay + R[8] * az + t[2] - pos[j + 2];
      if (px * px + py * py + pz * pz > tol2) { ok = false; break; }
      if (norm && cNorm) {
        const nx = cNorm[j], ny = cNorm[j + 1], nz = cNorm[j + 2];
        const dnx = R[0] * nx + R[1] * ny + R[2] * nz - norm[j];
        const dny = R[3] * nx + R[4] * ny + R[5] * nz - norm[j + 1];
        const dnz = R[6] * nx + R[7] * ny + R[8] * nz - norm[j + 2];
        if (dnx * dnx + dny * dny + dnz * dnz > nTol2) { ok = false; break; }
      }
    }
    if (!ok) continue;

    // 5. Compose Node B's existing TRS with (R, t): P_parent = T_node + Q_node * (t + Q_R * P_A)
    const qNode = node.getRotation();
    const tNode = node.getTranslation();
    const qRigid = mat3ToQuat(R);
    const rt = quatRotateVec(qNode, t);
    const newT = [tNode[0] + rt[0], tNode[1] + rt[1], tNode[2] + rt[2]];
    const newQ = quatMul(qNode, qRigid);

    node.setMesh(canon.mesh);
    node.setTranslation(newT);
    node.setRotation(newQ);
    node.setScale([1, 1, 1]);
    dedupedNodes++;
    matched = true;
    break;
  }

  if (!matched) {
    const frame = buildCanonicalFrame(pos, nVerts, c);
    if (frame) {
      bucket.push({ mesh, pos, norm, uv, idx, c, frame });
    }
  }
}

const beforeMeshes = root.listMeshes().length;
await doc.transform(prune());
const afterMeshes = root.listMeshes().length;
await io.write(outPath, doc);

console.log(
  `[dedup-meshes] reused canonical meshes on ${dedupedNodes}/${totalMeshNodes} mesh nodes `
  + `(unique glTF meshes: ${beforeMeshes} -> ${afterMeshes})`,
);
