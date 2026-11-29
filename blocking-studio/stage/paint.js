// Applies a view mode (modes.js) to actors' meshes with Three.js: the stage and the viewer share it.
// It changes materials only: no transform, bone or camera. NEUTRAL puts back the very material objects that were there.
import * as THREE from 'three';
import { planFor, isMode } from './modes.js';
import { segmentOfVertex, colorOf, JOINTS } from '../config/smrs/smrs.js';

// A mesh as paint() needs it: the material it had when the actor was built, and the GLB material's name (read before
// the stage replaced it), which says whether it is a joint.
export function remember(mesh, glbMaterialName) {
  mesh.userData.base = mesh.material;
  mesh.userData.glbMaterial = glbMaterialName || '';
  return mesh;
}

// The colour of each vertex's segment, as a vertex colour attribute. A modelled mannequin's skinning is rigid, so a
// vertex's segment is its bone's (the weight it follows most). The geometry may be shared by every clone of a GLB: the
// bones are in the same order in each, so the colours are the same and are computed once per geometry.
function segmentColors(mesh, smrs) {
  const g = mesh.geometry;
  if (g.userData.smrsColors === smrs.map.id) return;
  const idx = g.attributes.skinIndex, w = g.attributes.skinWeight, n = g.attributes.position.count;
  const out = new Float32Array(n * 3), c = new THREE.Color(), names = mesh.skeleton.bones.map((b) => b.name);
  const missing = new Set();
  for (let v = 0; v < n; v++) {
    let best = 0;
    for (let k = 1; k < 4; k++) if (w.getComponent(v, k) > w.getComponent(v, best)) best = k;
    const bone = names[idx.getComponent(v, best)], seg = segmentOfVertex(smrs, mesh.userData.glbMaterial, bone);
    if (!seg) missing.add(bone);
    c.setStyle(colorOf(smrs, seg || JOINTS)).toArray(out, v * 3);
  }
  if (missing.size) console.warn(`SMRS: no segment for bone(s) ${[...missing].join(', ')}; painted as joints`);
  g.setAttribute('color', new THREE.BufferAttribute(out, 3));
  g.userData.smrsColors = smrs.map.id;
}

const solidMaterial = (color, vertexColors = false) =>
  new THREE.MeshStandardMaterial({ color: vertexColors ? 0xffffff : color, vertexColors, roughness: 0.85, flatShading: true });

// One painter per page. paint(actors, mode) with actors = [{ id, identityColor, meshes }]; the materials it made for
// the previous mode are disposed of first. release(id) disposes of one actor's, dispose() of all of them.
export class Painter {
  constructor(smrs) { this.smrs = smrs; this.mode = 'NEUTRAL'; this.own = new Map(); this.shared = new Map(); }
  paint(actors, mode) {
    if (!isMode(mode)) throw new Error(`unknown view mode "${mode}"`);
    this.dispose();
    for (const a of actors) for (const mesh of a.meshes) {
      const joint = this.smrs.jointMaterials.has(mesh.userData.glbMaterial);
      const plan = planFor(mode, { joint, identityColor: a.identityColor, jointsColor: this.smrs.map.joints.color });
      if (plan.kind === 'base') { mesh.material = mesh.userData.base; continue; }
      if (plan.kind === 'vertex') { segmentColors(mesh, this.smrs); mesh.material = this.sharedMaterial('vertex', () => solidMaterial(0, true)); continue; }
      if (plan.shared) { mesh.material = this.sharedMaterial(plan.color, () => solidMaterial(plan.color)); continue; }
      const m = solidMaterial(plan.color);
      if (!this.own.has(a.id)) this.own.set(a.id, []);
      this.own.get(a.id).push(m);
      mesh.material = m;
    }
    this.mode = mode;
    return mode;
  }
  sharedMaterial(key, make) { if (!this.shared.has(key)) this.shared.set(key, make()); return this.shared.get(key); }
  count() { return [...this.own.values()].reduce((n, l) => n + l.length, 0) + this.shared.size; }
  release(id) { const l = this.own.get(id) || []; l.forEach((m) => m.dispose()); this.own.delete(id); return l.length; }
  dispose() {
    for (const id of [...this.own.keys()]) this.release(id);
    for (const m of this.shared.values()) m.dispose();
    this.shared.clear();
  }
}
