#!/usr/bin/env node
// What a mannequin GLB holds, read without Three.js: its materials, the vertices each bone moves, whether every vertex
// follows one bone only (rigid pieces), the bones' rest positions, and the measured front axis and sides.
//
//   node blocking-studio/tools/inspect_glb.mjs blocking-studio/assets/characters/mannequin/mannequin.glb [--json]
//
// Front: the toes are ahead of the feet. Sides: with the front on +Z and Y up, the character's own left is +X, so a
// bone named _L must sit at +X. Node 18 or newer, no dependency. Also a module: import { inspectGlb }.
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';

const WIDTH = { 5121: 1, 5123: 2, 5125: 4, 5126: 4 }, COUNT = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16 };
const mul = (a, b) => { const r = new Array(16).fill(0); for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) for (let k = 0; k < 4; k++) r[j * 4 + i] += a[k * 4 + i] * b[j * 4 + k]; return r; };
function local(n) {
  if (n.matrix) return n.matrix;
  const [x, y, z, w] = n.rotation || [0, 0, 0, 1], [sx, sy, sz] = n.scale || [1, 1, 1], [tx, ty, tz] = n.translation || [0, 0, 0];
  return [(1 - 2 * (y * y + z * z)) * sx, 2 * (x * y + z * w) * sx, 2 * (x * z - y * w) * sx, 0,
    2 * (x * y - z * w) * sy, (1 - 2 * (x * x + z * z)) * sy, 2 * (y * z + x * w) * sy, 0,
    2 * (x * z + y * w) * sz, 2 * (y * z - x * w) * sz, (1 - 2 * (x * x + y * y)) * sz, 0, tx, ty, tz, 1];
}

export function inspectGlb(file) {
  const buf = readFileSync(file);
  if (buf.toString('latin1', 0, 4) !== 'glTF') throw new Error(`${file}: not a GLB`);
  let off = 12, g = null, bin = null;
  while (off < buf.length) {
    const len = buf.readUInt32LE(off), type = buf.readUInt32LE(off + 4), data = buf.subarray(off + 8, off + 8 + len);
    if (type === 0x4e4f534a) g = JSON.parse(data.toString('utf8')); else if (type === 0x004e4942) bin = data;
    off += 8 + len;
  }
  const read = (index) => {
    const a = g.accessors[index], view = g.bufferViews[a.bufferView], n = COUNT[a.type], w = WIDTH[a.componentType];
    const start = (view.byteOffset || 0) + (a.byteOffset || 0), stride = view.byteStride || n * w;
    const get = (o) => a.componentType === 5126 ? bin.readFloatLE(o) : w === 1 ? bin.readUInt8(o) : w === 2 ? bin.readUInt16LE(o) : bin.readUInt32LE(o);
    return Array.from({ length: a.count }, (_, i) => Array.from({ length: n }, (_, k) => get(start + i * stride + k * w)));
  };
  const parent = {};
  g.nodes.forEach((n, i) => (n.children || []).forEach((c) => (parent[c] = i)));
  const world = (i) => (parent[i] === undefined ? local(g.nodes[i]) : mul(world(parent[i]), local(g.nodes[i])));
  const at = (i) => world(i).slice(12, 15).map((v) => +v.toFixed(3));

  const skin = (g.skins || [])[0];
  const bones = skin ? skin.joints.map((j) => ({ name: g.nodes[j].name, parent: parent[j] !== undefined ? g.nodes[parent[j]].name : null, rest: at(j) })) : [];
  const primitives = [];
  for (const m of g.meshes) for (const p of m.primitives) {
    const row = { mesh: m.name, material: p.material !== undefined ? (g.materials[p.material].name || `#${p.material}`) : null,
      vertices: g.accessors[p.attributes.POSITION].count, rigid_share: null, vertices_per_bone: {} };
    if (skin && p.attributes.JOINTS_0 !== undefined) {
      const J = read(p.attributes.JOINTS_0), W = read(p.attributes.WEIGHTS_0);
      let rigid = 0;
      W.forEach((w, v) => {
        const top = Math.max(...w); if (top >= 0.99) rigid++;
        const name = bones[J[v][w.indexOf(top)]].name;
        row.vertices_per_bone[name] = (row.vertices_per_bone[name] || 0) + 1;
      });
      row.rigid_share = +(rigid / W.length).toFixed(4);
    }
    primitives.push(row);
  }
  const rest = Object.fromEntries(bones.map((b) => [b.name, b.rest]));
  const moved = new Set(primitives.flatMap((p) => Object.keys(p.vertices_per_bone)));
  const checks = {};
  if (rest.Toe_L && rest.Foot_L) checks.front_axis = rest.Toe_L[2] > rest.Foot_L[2] ? '+Z' : '-Z';
  if (rest.Hand_L && rest.Hand_R) checks.left_is = rest.Hand_L[0] > rest.Hand_R[0] ? '+X' : '-X';
  if (checks.front_axis && checks.left_is) checks.sides_are_the_characters_own = (checks.front_axis === '+Z') === (checks.left_is === '+X');
  return { file, materials: (g.materials || []).map((m) => m.name), meshes: g.meshes.length, animations: (g.animations || []).length,
    bones: bones.length, bone_names: bones.map((b) => b.name), bones_without_vertices: bones.map((b) => b.name).filter((n) => !moved.has(n)),
    primitives, checks, rest };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const file = process.argv[2];
  if (!file || file.startsWith('-')) { console.error('usage: inspect_glb.mjs FILE.glb [--json]'); process.exit(1); }
  let r;
  try { r = inspectGlb(file); } catch (e) { console.error(e.message); process.exit(1); }
  if (process.argv.includes('--json')) { console.log(JSON.stringify(r, null, 2)); process.exit(0); }
  console.log(`${file}\nmaterials: ${r.materials.join(', ')} · meshes: ${r.meshes} · bones: ${r.bones} · animations: ${r.animations}`);
  for (const p of r.primitives) {
    console.log(`- ${p.mesh} / ${p.material}: ${p.vertices} vertices, ${p.rigid_share === null ? 'not skinned' : (100 * p.rigid_share).toFixed(1) + '% on one bone'}`);
    console.log(`  ${Object.entries(p.vertices_per_bone).map(([k, v]) => `${k} ${v}`).join(' · ')}`);
  }
  console.log(`bones that move no vertex: ${r.bones_without_vertices.join(', ') || 'none'}`);
  console.log(`front ${r.checks.front_axis ?? '?'} · the character's left is ${r.checks.left_is ?? '?'} · _L/_R are the character's own sides: ${r.checks.sides_are_the_characters_own ?? '?'}`);
}
