// Validate an exported .glb: Khronos glTF Validator, plus KV650 part checks.
// Usage: node tools/validate-glb.mjs build/kv650.glb [--allow-test]

import { readFile } from 'node:fs/promises';
import validator from 'gltf-validator';

// Parts and assemblies SYS-B_01_slug; components of assembly SYS-B_01 are SYS-B_01-03_slug.
const CODE_RE = /^(SYS-[A-G]|TEST)_(\d{2})(?:-(\d{2}))?_([a-z0-9]+(?:_[a-z0-9]+)*)$/;

const path = process.argv[2];
const allowTest = process.argv.includes('--allow-test');
if (!path) {
  console.error('Usage: node tools/validate-glb.mjs <file.glb> [--allow-test]');
  process.exit(2);
}

const bytes = new Uint8Array(await readFile(path));
const report = await validator.validateBytes(bytes, { maxIssues: 200 });
const { numErrors, numWarnings, messages } = report.issues;
for (const m of messages.filter((m) => m.severity <= 1)) {
  const level = m.severity === 0 ? 'error' : 'warning';
  console.log(`  ${level} ${m.code} at ${m.pointer ?? '-'}: ${m.message}`);
}

// Read the JSON chunk of the GLB for the part checks.
const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
const jsonLength = view.getUint32(12, true);
const gltf = JSON.parse(new TextDecoder().decode(bytes.subarray(20, 20 + jsonLength)));

const problems = [];
// Every mesh node is a part or component; assemblies are mesh-less nodes carrying a BOM code.
const parts = (gltf.nodes ?? []).filter((n) => n.mesh !== undefined || n.extras?.bom_code);
const bySystem = {};
let assemblies = 0;
let components = 0;
for (const node of parts) {
  const match = CODE_RE.exec(node.name ?? '');
  if (!match) {
    problems.push(`${node.name}: mesh node name is not a BOM code`);
    continue;
  }
  if (match[1] === 'TEST' && !allowTest) problems.push(`${node.name}: test part in a real build`);
  if (node.extras?.bom_code !== node.name) problems.push(`${node.name}: extras.bom_code missing or different`);
  if (!Array.isArray(node.extras?.explode_dir)) problems.push(`${node.name}: extras.explode_dir missing`);
  if (match[3]) components++;
  else if (node.mesh === undefined) assemblies++;
  else bySystem[match[1]] = (bySystem[match[1]] ?? 0) + 1;
  if (node.mesh === undefined && !(node.children ?? []).length) problems.push(`${node.name}: assembly has no components`);
}

// The configurator recolours these materials by name, so each must survive optimisation
// (gltf-transform's dedup merges materials with identical values into one).
if (!allowTest) {
  const names = new Set((gltf.materials ?? []).map((m) => m.name));
  for (const name of ['paint_versys_grey', 'paint_accent', 'fork_anodised']) {
    if (!names.has(name)) problems.push(`material ${name} missing (merged by dedup?)`);
  }
}

const info = report.info ?? {};
console.log(`${path}`);
console.log(`  validator: ${numErrors} errors, ${numWarnings} warnings`);
console.log(`  parts: ${parts.length - assemblies - components} simple (${Object.entries(bySystem).map(([s, n]) => `${s} ${n}`).join(', ') || 'none'}), `
  + `${assemblies} assemblies, ${components} components`);
if (info.totalTriangleCount !== undefined) console.log(`  triangles: ${info.totalTriangleCount}`);
console.log(`  extensions: ${(gltf.extensionsUsed ?? []).join(', ') || 'none'}`);
console.log(`  size: ${(bytes.byteLength / 1024).toFixed(1)} KB`);
for (const p of problems) console.log(`  problem: ${p}`);

process.exit(numErrors > 0 || problems.length > 0 ? 1 : 0);
