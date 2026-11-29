// Cues on the body (#198): identity and orientation signals bound to the bones, so they survive any angle and follow
// every move. Built from each mannequin's own vertices at rest, so they fit any body the SMRS map can read.
//
//   band     identity bands: a head band and bands on upper arms, wrists, thighs and ankles (the actor's colour)
//   plate    the actor's number, large, on the chest and on the back
//   face     a face band across the front half of the head: says which way the head looks, also in profile
//   sternum  a mark on the front of the chest, under the plate
//   spine    dots down the back
//   marker   optional small white spheres on the pivots, as a mocap suit's markers, on the surface
// Shown in IDENTITY and HYBRID; hidden in NEUTRAL and ANATOMY. The front is +Z and the character's left +X at rest.
import * as THREE from 'three';

export const KINDS = ['band', 'plate', 'face', 'sternum', 'spine', 'marker'];
const DARK = '#1D2329', MARKER = '#FFFFFF';
const UP = new THREE.Vector3(0, 1, 0);

// The vertices each bone moves, in world space at rest (the stage builds an actor at the origin, so world is the
// actor's own space). Rigid skinning: a vertex belongs to the bone it follows most. Joint balls are left out.
function samplesByBone(meshes, isJoint) {
  const by = new Map(), tris = new Map(), v = new THREE.Vector3();
  for (const m of meshes) {
    if (!m.isSkinnedMesh || isJoint(m)) continue;
    m.updateMatrixWorld(true);
    const pos = m.geometry.attributes.position, idx = m.geometry.attributes.skinIndex, w = m.geometry.attributes.skinWeight;
    const names = m.skeleton.bones.map((b) => b.name), world = [], owner = [];
    for (let i = 0; i < pos.count; i++) {
      let best = 0;
      for (let k = 1; k < 4; k++) if (w.getComponent(i, k) > w.getComponent(i, best)) best = k;
      const name = names[idx.getComponent(i, best)];
      v.fromBufferAttribute(pos, i); m.applyBoneTransform(i, v); v.applyMatrix4(m.matrixWorld);
      if (!by.has(name)) by.set(name, []);
      by.get(name).push(v.clone()); world.push(v.clone()); owner.push(name);
    }
    // the triangles each bone moves whole: a cross-section cuts them, since a low-poly block has vertices only at its ends
    const index = m.geometry.index, n = index ? index.count : pos.count, at = (k) => (index ? index.getX(k) : k);
    for (let k = 0; k < n; k += 3) {
      const [a, b, c] = [at(k), at(k + 1), at(k + 2)];
      if (owner[a] !== owner[b] || owner[a] !== owner[c]) continue;
      if (!tris.has(owner[a])) tris.set(owner[a], []);
      tris.get(owner[a]).push([world[a], world[b], world[c]]);
    }
  }
  return { by, tris };
}

// How far the surface reaches along z at (x, y): the largest z where a line parallel to z meets the triangles (front),
// or the smallest (back); null when it meets none. A low-poly block has no vertex in the middle of a face: its triangles do.
function depthAt(tris, x, y, front) {
  let best = null;
  for (const [a, b, c] of tris) {
    const d = (b.y - c.y) * (a.x - c.x) + (c.x - b.x) * (a.y - c.y);
    if (Math.abs(d) < 1e-12) continue;
    const l1 = ((b.y - c.y) * (x - c.x) + (c.x - b.x) * (y - c.y)) / d, l2 = ((c.y - a.y) * (x - c.x) + (a.x - c.x) * (y - c.y)) / d, l3 = 1 - l1 - l2;
    if (l1 < 0 || l2 < 0 || l3 < 0) continue;
    const z = l1 * a.z + l2 * b.z + l3 * c.z;
    if (best === null || (front ? z > best : z < best)) best = z;
  }
  return best;
}

// Where a plane (a point and its normal) cuts a set of triangles: the points of the cross-section.
function section(tris, centre, axis) {
  const out = [];
  for (const t of tris) {
    const d = t.map((p) => p.clone().sub(centre).dot(axis));
    for (const [i, j] of [[0, 1], [1, 2], [2, 0]]) {
      if (d[i] === 0) out.push(t[i].clone());
      if ((d[i] < 0 && d[j] > 0) || (d[i] > 0 && d[j] < 0)) out.push(t[i].clone().lerp(t[j], d[i] / (d[i] - d[j])));
    }
  }
  return out;
}

// The plate's picture: a wide white tile with only the actor's number, in bold Verdana, filling almost all of it
// (the maintainer's call, 2026-11-29: the number must read from afar; the colour says the rest, so no symbol on it).
export const PLATE_ASPECT = 2;   // width / height
const PLATE_FONT = 'Verdana, "DejaVu Sans", Geneva, sans-serif';
function plateTexture(identity) {
  const W = 512, H = W / PLATE_ASPECT, c = document.createElement('canvas'); c.width = W; c.height = H;
  const g = c.getContext('2d'), pad = 10;
  g.fillStyle = '#FFFFFF'; g.beginPath(); g.roundRect(pad / 2, pad / 2, W - pad, H - pad, 22); g.fill();
  g.lineWidth = 8; g.strokeStyle = DARK; g.stroke();
  const text = String(identity.number || '');
  g.fillStyle = DARK; g.textAlign = 'center'; g.textBaseline = 'alphabetic';
  // the largest size whose glyphs fit 90 % of the width and 82 % of the height
  let size = H, m = null;
  for (; size > 8; size -= 2) {
    g.font = `bold ${size}px ${PLATE_FONT}`; m = g.measureText(text);
    if (m.actualBoundingBoxLeft + m.actualBoundingBoxRight <= W * 0.9 && m.actualBoundingBoxAscent + m.actualBoundingBoxDescent <= H * 0.82) break;
  }
  const inkH = m.actualBoundingBoxAscent + m.actualBoundingBoxDescent;
  g.fillText(text, W / 2 + (m.actualBoundingBoxLeft - m.actualBoundingBoxRight) / 2, H / 2 + inkH / 2 - m.actualBoundingBoxDescent);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
  return t;
}

// Builds the cues of one actor. bones: Map name → bone; meshes: the body's skinned meshes (with userData.glbMaterial);
// isJoint(mesh): whether a mesh is the joint balls. Returns { objects, setMode(mode, markers), dispose(), resources }.
export function buildCues({ bones, meshes, isJoint, identity }) {
  const { by: S, tris: T } = samplesByBone(meshes, isJoint), resources = [], objects = [], missing = [];
  const P = (name) => { const b = bones.get(name); return b ? b.getWorldPosition(new THREE.Vector3()) : null; };
  const keep = (x) => { resources.push(x); return x; };
  const mat = (color, extra = {}) => keep(new THREE.MeshStandardMaterial({ color, roughness: 0.7, side: THREE.DoubleSide, ...extra }));
  const shade = '#' + new THREE.Color(identity.color).multiplyScalar(0.45).getHexString(THREE.SRGBColorSpace).toUpperCase();
  const m = { own: mat(identity.color), shade: mat(shade), dark: mat(DARK), marker: mat(MARKER, { roughness: 0.4 }) };
  const add = (kind, boneName, geometry, material, at, quat) => {
    const bone = bones.get(boneName);
    if (!bone) { missing.push(`${kind} on ${boneName}`); return null; }
    const o = new THREE.Mesh(keep(geometry), material);
    o.name = `cue:${kind}`; o.userData.cue = kind; o.castShadow = false; o.receiveShadow = false;
    o.position.copy(at); if (quat) o.quaternion.copy(quat);
    o.updateMatrixWorld(true); bone.attach(o);    // keeps where it is now, at rest, and follows the bone from here
    objects.push(o); return o;
  };
  // A band that hugs the block: the outline (convex hull) of the segment's cross-section near a point, pushed out a
  // little, as a strip of height h along the axis. front: only the part of the outline that faces +Z (the face band).
  const strip = (tris, centre, axis, h, { front = false } = {}) => {
    const u = Math.abs(axis.y) > 0.9 ? new THREE.Vector3(1, 0, 0) : new THREE.Vector3().crossVectors(UP, axis).normalize();
    const v = new THREE.Vector3().crossVectors(u, axis).normalize();   // for a vertical axis: u = +X, v = +Z (the front)
    if (Math.abs(axis.y) > 0.9) v.set(0, 0, 1);
    const slab = [];
    for (const off of [-0.5, 0, 0.5]) for (const p of section(tris || [], centre.clone().addScaledVector(axis, off * h), axis)) {
      const d = p.sub(centre); slab.push([d.dot(u), d.dot(v)]);
    }
    if (slab.length < 3) return null;
    slab.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
    const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
    const lower = [], upper = [];
    for (const p of slab) { while (lower.length >= 2 && cross(lower.at(-2), lower.at(-1), p) <= 0) lower.pop(); lower.push(p); }
    for (const p of [...slab].reverse()) { while (upper.length >= 2 && cross(upper.at(-2), upper.at(-1), p) <= 0) upper.pop(); upper.push(p); }
    let hull = [...lower.slice(0, -1), ...upper.slice(0, -1)];
    const cu = hull.reduce((a, p) => a + p[0], 0) / hull.length, cv = hull.reduce((a, p) => a + p[1], 0) / hull.length;
    hull = hull.map(([a, b]) => { const du = a - cu, dv = b - cv, l = Math.hypot(du, dv) || 1; return [cu + du * 1.03 + (du / l) * 0.004, cv + dv * 1.03 + (dv / l) * 0.004]; });
    // edges cut into pieces of at most 1 cm, so a part of the outline can be chosen by direction
    hull = hull.flatMap((p, i) => { const q = hull[(i + 1) % hull.length], k = Math.max(1, Math.ceil(Math.hypot(q[0] - p[0], q[1] - p[1]) / 0.01)); return Array.from({ length: k }, (_, j) => [p[0] + ((q[0] - p[0]) * j) / k, p[1] + ((q[1] - p[1]) * j) / k]); });
    let closed = true;
    if (front) {   // the run of the outline within 60 degrees of the front, in order
      const inFront = hull.map(([a, b]) => Math.abs(Math.atan2(a - cu, b - cv)) <= Math.PI / 3);
      const start = inFront.findIndex((f, i) => f && !inFront[(i - 1 + hull.length) % hull.length]);
      if (start < 0) return null;
      const run = [];
      for (let k = 0; k < hull.length && inFront[(start + k) % hull.length]; k++) run.push(hull[(start + k) % hull.length]);
      if (run.length < 2) return null;
      hull = run; closed = false;
    }
    const pos = [], idx = [], n = hull.length;
    for (const [a, b] of hull) for (const sgn of [-0.5, 0.5]) {
      const q = centre.clone().addScaledVector(u, a).addScaledVector(v, b).addScaledVector(axis, sgn * h); pos.push(q.x, q.y, q.z);
    }
    for (let i = 0; i < (closed ? n : n - 1); i++) { const j = (i + 1) % n; idx.push(2 * i, 2 * j, 2 * i + 1, 2 * i + 1, 2 * j, 2 * j + 1); }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals();
    return g;
  };

  // identity bands on the limbs, as fractions along each segment
  for (const side of ['L', 'R']) {
    for (const [bone, next, f] of [[`UpperArm_${side}`, `LowerArm_${side}`, 0.45], [`LowerArm_${side}`, `Hand_${side}`, 0.8],
      [`Thigh_${side}`, `Calf_${side}`, 0.45], [`Calf_${side}`, `Foot_${side}`, 0.82]]) {
      const a = P(bone), b = P(next), pts = S.get(bone);
      if (!a || !b || !pts) { missing.push(`band on ${bone}`); continue; }
      const axis = b.clone().sub(a), len = axis.length(); axis.normalize();
      const c = a.clone().addScaledVector(axis, len * f), h = Math.max(0.025, 0.07 * len);
      const g = strip(T.get(bone), c, axis, h);
      if (!g) { missing.push(`band on ${bone}`); continue; }
      add('band', bone, g, m.own, new THREE.Vector3());
    }
  }

  // the head: a band near the top (identity) and a face band across its front half (orientation)
  const head = S.get('Head');
  if (head && bones.get('Head')) {
    const ys = head.map((p) => p.y), y0 = Math.min(...ys), y1 = Math.max(...ys);
    const xs = head.map((p) => p.x), zs = head.map((p) => p.z), mid = (l) => (Math.min(...l) + Math.max(...l)) / 2;
    const at = (frac) => new THREE.Vector3(mid(xs), y0 + frac * (y1 - y0), mid(zs)), hh = 0.09 * (y1 - y0);
    const top = strip(T.get('Head'), at(0.8), UP, hh), face = strip(T.get('Head'), at(0.55), UP, hh, { front: true });
    if (top) add('band', 'Head', top, m.own, new THREE.Vector3()); else missing.push('head band');
    if (face) add('face', 'Head', face, m.dark, new THREE.Vector3()); else missing.push('face band');
  } else missing.push('head band and face band');

  // the chest: a plate in front and one behind, then the sternum mark and the spine dots
  const chest = S.get('Spine_03'), belly = S.get('Spine_01') || [];
  if (chest && bones.get('Spine_03')) {
    const xs = chest.map((p) => p.x), ys = chest.map((p) => p.y);
    const w = Math.max(...xs) - Math.min(...xs), cy0 = Math.min(...ys), cy1 = Math.max(...ys), cx = (Math.max(...xs) + Math.min(...xs)) / 2;
    // a wide, low plate: about two thirds of the chest's width, half as tall as it is wide
    const pw = Math.min(0.26, Math.max(0.14, 0.62 * w)), ph = pw / PLATE_ASPECT, yc = cy0 + 0.6 * (cy1 - cy0);
    const torsoTris = [...(T.get('Spine_03') || []), ...(T.get('Spine_01') || [])];
    // the surface under the whole plate: its centre and corners, so the plate clears every part of it
    const reach = (y, halfX, halfY, front) => {
      const zs = [[0, 0], [-1, -1], [1, -1], [-1, 1], [1, 1], [-1, 0], [1, 0], [0, -1], [0, 1]].map(([i, j]) => depthAt(torsoTris, cx + i * halfX, y + j * halfY, front)).filter((z) => z !== null);
      return zs.length ? (front ? Math.max(...zs) : Math.min(...zs)) : null;
    };
    const front = reach(yc, pw * 0.48, ph * 0.48, true), back = reach(yc, pw * 0.48, ph * 0.48, false);
    const tex = keep(plateTexture(identity)), plateMat = mat('#FFFFFF', { map: tex, roughness: 0.6, side: THREE.FrontSide });
    if (front !== null) add('plate', 'Spine_03', new THREE.PlaneGeometry(pw, ph), plateMat, new THREE.Vector3(cx, yc, front + 0.004));
    else missing.push('front plate');
    if (back !== null) add('plate', 'Spine_03', new THREE.PlaneGeometry(pw, ph), plateMat, new THREE.Vector3(cx, yc, back - 0.004), new THREE.Quaternion().setFromAxisAngle(UP, Math.PI));
    else missing.push('back plate');
    const ys2 = yc - ph / 2 - 0.035, sz = reach(ys2, 0.008, 0.008, true);
    if (sz !== null) add('sternum', ys2 >= cy0 ? 'Spine_03' : 'Spine_01', new THREE.BoxGeometry(0.014, 0.05, 0.006), m.dark, new THREE.Vector3(cx, ys2, sz + 0.003));
    else missing.push('sternum');
    const low = belly.length ? Math.min(...belly.map((p) => p.y)) : cy0, high = yc - ph / 2 - 0.02;
    for (let i = 0; i < 4; i++) {
      const y = low + ((i + 0.5) / 4) * (high - low), z = reach(y, 0.006, 0.006, false);
      if (z === null) { missing.push('spine dot'); continue; }
      add('spine', y >= cy0 ? 'Spine_03' : 'Spine_01', new THREE.SphereGeometry(0.011, 12, 8), m.dark, new THREE.Vector3(cx, y, z - 0.004));
    }
  } else missing.push('plates, sternum and spine');

  // optional markers on the pivots, pushed out to the surface the way a mocap suit carries them
  const r = 0.016;
  const marker = (boneName, out, segs) => {
    const pivot = P(boneName);
    if (!pivot) return missing.push(`marker on ${boneName}`);
    const pts = segs.flatMap((s) => S.get(s) || []).filter((p) => p.distanceTo(pivot) < 0.09);
    const d = pts.length ? Math.max(0, ...pts.map((p) => p.clone().sub(pivot).dot(out))) : 0.03;
    add('marker', boneName, new THREE.SphereGeometry(r, 14, 10), m.marker, pivot.clone().addScaledVector(out, d + r * 0.6));
  };
  if (head) {   // the head's marker sits on its crown
    const y1 = Math.max(...head.map((p) => p.y)), crown = head.filter((p) => p.y > y1 - 0.015);
    const cx = crown.reduce((a, p) => a + p.x, 0) / crown.length, cz = crown.reduce((a, p) => a + p.z, 0) / crown.length;
    add('marker', 'Head', new THREE.SphereGeometry(r, 14, 10), m.marker, new THREE.Vector3(cx, y1 + r * 0.6, cz));
  }
  marker('Neck', new THREE.Vector3(0, 0, -1), ['Neck', 'Spine_03']);
  marker('Pelvis', new THREE.Vector3(0, 0, 1), ['Pelvis']);
  for (const [side, x] of [['L', 1], ['R', -1]]) {
    const out = new THREE.Vector3(x, 0, 0);
    marker(`UpperArm_${side}`, out, [`UpperArm_${side}`]);
    marker(`LowerArm_${side}`, out, [`LowerArm_${side}`, `UpperArm_${side}`]);
    marker(`Hand_${side}`, out, [`Hand_${side}`, `LowerArm_${side}`]);
    marker(`Thigh_${side}`, out, [`Thigh_${side}`, 'Pelvis']);
    marker(`Calf_${side}`, new THREE.Vector3(0, 0, 1), [`Calf_${side}`, `Thigh_${side}`]);
    marker(`Foot_${side}`, out, [`Foot_${side}`, `Calf_${side}`]);
  }

  let shown = 'NEUTRAL';
  return {
    objects, missing,
    resources: () => resources.length,
    setMode(mode, markers = false) {
      const on = mode === 'IDENTITY' || mode === 'HYBRID';
      for (const o of objects) {
        o.visible = on && (o.userData.cue !== 'marker' || markers);
        if (o.userData.cue === 'band') o.material = mode === 'IDENTITY' ? m.shade : m.own;   // a band must stand out from the body
      }
      shown = mode;
      return shown;
    },
    // for checks: hides one kind until the next setMode
    hideKind(kind) { for (const o of objects) if (o.userData.cue === kind) o.visible = false; },
    count(kind) { return objects.filter((o) => o.userData.cue === kind).length; },
    dispose() { for (const o of objects) o.parent && o.parent.remove(o); for (const x of resources) x.dispose(); resources.length = 0; },
  };
}
