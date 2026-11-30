// mesh3.js - hand level 3, mode C ('simplified'): a mitten with the thumb apart, 16 triangles and 12 vertices, one
// topology. Posed from the SAME solved skeleton as level 0 (rig.worldSkeleton): no pose table of its own.
//
//   'Main'   12 / 8: the wrist ring W (the six points exactly, closed flat underneath) to one end edge T (a radial and
//            an ulnar corner): T follows the finger mass's end (mesh2's fingerEnds), but never comes lower than the
//            back knuckles, and its depth is SHAPE.depth (0.15) of the way from the finger mass's end to the back
//            knuckles (a fist reads as a block, an open hand as a paddle).
//   'Thumb'   4 / 4: level 2's thumb tetrahedron (mesh2's thumbPoints), from a base inside the mitten to the thumb's
//            far end. The maintainer's decision on #52 (item 3): level 3 has a thumb. The mitten runs from the wrist
//            ring straight to T, thinner than level 2's main volume (which the back knuckles hold up), and in a tight
//            grip level 2's base can stand out of it: then the base is narrowed about its centre, only as far as it
//            must, until its three corners are inside the mitten (baseInMitten, below; #222).
// Faces (Main, 0-5 W, 6 T radial, 7 T ulnar): the cap under the ring, the palm side W1 W2 -> T, the back W5 W4 -> T,
// the radial side W0 W5 T6 W1, the ulnar side W3 W2 T7 W4.

import { wristRingPoints } from './rig.js';
import { _lod } from './mesh1.js';
import { fingerEnds, thumbPoints, THUMB_SHELL } from './mesh2.js';
import { inside } from './shells.js';

const { level0Palm, topology, RING_CAP } = _lod;

export const LEVEL = 3;
export const MODE = 'simplified';

const MAIN = { verts: 8, tris: [...RING_CAP, [1, 6, 7], [1, 7, 2], [5, 4, 7], [5, 7, 6], [0, 5, 6], [0, 6, 1], [3, 2, 7], [3, 7, 4]] };
const TOPO = topology([{ name: 'Main', ...MAIN }, { name: 'Thumb', ...THUMB_SHELL }]);
export const TRIANGLES = TOPO.triangles;
export const VERTICES = TOPO.vertices;
export const SHAPE = { depth: 0.15, lift: 1 };   // T: its depth between the finger mass's end (0) and the back knuckles (1); lift 1 = never below the knuckles
// The thumb's base in the mitten (#222). A corner counts as inside when the point BASE.margin farther from the base's
// centre is inside (by the winding number, as hands/shells.js reads it), so that no corner sits on the mitten's face;
// the base is narrowed to no less than BASE.min of level 2's. Level 2's base stood out of the mitten on HP06 from 24
// to 54 months (both sexes, the pose's own grip): its pad corner went out through the palm side, and the drawn-shell
// check read the edge from that corner to the thumb's far end as a thumb that comes back into the hand, 3.2 to
// 4.0 mm. Measured on 2026-11-29 (the four test bodies, the control sets, and the presets 0 to 72 months in steps of
// 6, 24 poses, 756 hands): 15 hands narrowed, all HP06 from 18 to 60 months, the narrowest to 0.78 of level 2's; with
// the margin 0.1 it was 52 hands, and a whole-level narrower base (0.8) moved all 756.
export const BASE = { margin: 0.05, min: 0.5 };

// level 2's thumb, its base narrowed about its centre until it is inside the mitten (main: the mitten's 8 points)
function baseInMitten(skel, d, main) {
  const S = { V: main, T: MAIN.tris };
  const fits = (P) => {
    const c = [0, 1, 2].map((k) => (P[0][k] + P[1][k] + P[2][k]) / 3);
    return P.slice(0, 3).every((p) => inside(c.map((x, k) => x + (1 + BASE.margin) * (p[k] - x)), S));
  };
  const whole = thumbPoints(skel, d);
  if (fits(whole)) return { points: whole, size: 1 };
  let lo = BASE.min, hi = 1;   // the widest base that fits, to within 2^-20 of level 2's
  if (!fits(thumbPoints(skel, d, lo))) return { points: thumbPoints(skel, d, lo), size: lo };
  for (let i = 0; i < 20; i++) { const m = (lo + hi) / 2; if (fits(thumbPoints(skel, d, m))) lo = m; else hi = m; }
  return { points: thumbPoints(skel, d, lo), size: lo };
}

export function build(input) {
  const { dims: d, skeleton: skel } = input;
  const P0 = level0Palm(d), E = fingerEnds(skel, d);
  const corner = (t, k) => [t[0], t[1] + SHAPE.lift * Math.max(0, k[1] - t[1]), t[2] + SHAPE.depth * (k[2] - t[2])];
  const main = [...wristRingPoints(d.ring), corner(E.radial, P0.knuckles[3]), corner(E.ulnar, P0.knuckles[2])];
  const thumb = baseInMitten(skel, d, main);
  const verts = [...main, ...thumb.points];
  if (verts.length !== TOPO.vertices) throw new Error(`level 3: ${verts.length} vertices built, ${TOPO.vertices} in the topology`);
  const positions = new Array(3 * verts.length);
  verts.forEach((v, i) => { positions[3 * i] = v[0]; positions[3 * i + 1] = v[1]; positions[3 * i + 2] = v[2]; });
  const diagnostics = [`level 3: ${TOPO.triangles} triangles, ${TOPO.vertices} vertices (a mitten, the thumb apart)`];
  if (thumb.size < 1) diagnostics.push(`level 3: the thumb's base narrowed to ${thumb.size.toFixed(2)} of level 2's to stay inside the mitten`);
  return { positions, index: TOPO.index.slice(), pieces: TOPO.shells.map((s) => ({ ...s, name: `L3_${s.name}` })), diagnostics };
}
