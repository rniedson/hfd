// shells.js - the drawn shells of a lower level of detail checked against each other. The solver's exact test
// (rig.penetrations) runs on level 0's convex pieces; levels 1 to 3 draw other shapes from the same skeleton (wedges,
// tubes, one finger mass), which can go into each other where level 0's pieces do not. So these are checked on what is
// drawn: the vertices, the edges and the faces of a shell against every other shell, inside by the winding number,
// the depth the distance to that shell's surface.
//
// The depth is the deepest point's, wherever it lies (at a vertex, along an edge or inside a face), to within a
// tolerance (by default 1e-4 of the shells' extent: about 0.02 mm on the reference hand), and never more than it is.
// Edges are cut exactly where they cross the other shell; faces are split where they cross it, and a piece is split
// again until the deepest point it can hold is within the tolerance of the deepest found. What bounds a piece: the
// distance to one triangle of the other shell is convex, so over a piece it is largest at a corner, and the depth is
// at most that distance for every triangle; a piece that crosses the other shell's surface is no deeper than its own
// size. (Sampling 8 points an edge and no face read 0.18 mm for an overlap of 0.85 mm: issue #75.)
//
// A digit starts inside the palm (its first ring, `base` vertices, is hidden there): against the palm, a digit's own
// base ring is not counted, a face with a base vertex is left to its edges, and along an edge that leaves the base only
// what comes back in after the edge has left the palm counts (a digit that re-enters the palm). The palm's surface
// crosses every digit at its root, so the palm in a digit is read at the palm's vertices only. Every other pair counts
// wherever one is inside the other. Inside is where the winding number is above 0.5 in size: a shell whose triangles
// face inward winds -1 around its inside, and is still seen to hold what is in it.
// Plain JavaScript, no dependencies.

const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const len = (a) => Math.hypot(a[0], a[1], a[2]);
const lerp = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
const mid = (a, b) => lerp(a, b, 0.5);

// the winding number of a closed shell around p (1 inside, 0 outside; van Oosterom and Strackee's solid angle)
function winding(p, S) {
  let w = 0;
  for (const [i, j, k] of S.T) {
    const a = sub(S.V[i], p), b = sub(S.V[j], p), c = sub(S.V[k], p), la = len(a), lb = len(b), lc = len(c);
    w += 2 * Math.atan2(dot(a, cross(b, c)), la * lb * lc + dot(a, b) * lc + dot(a, c) * lb + dot(b, c) * la);
  }
  return w / (4 * Math.PI);
}
// by the winding number's size: a shell whose triangles face inward winds -1 around its inside. Exported for levels 1
// and 3, which keep the thenar vertex out of the thumb's tube (mesh1.js) and the thumb's base inside the mitten
// (mesh3.js) by the same test; S is { V: points, T: triangles }.
export const inside = (p, S) => Math.abs(winding(p, S)) > 0.5;
function pointTriangle(p, a, b, c) {   // the distance from p to a triangle (Ericson's closest point)
  const ab = sub(b, a), ac = sub(c, a), ap = sub(p, a), d1 = dot(ab, ap), d2 = dot(ac, ap);
  if (d1 <= 0 && d2 <= 0) return len(ap);
  const bp = sub(p, b), d3 = dot(ab, bp), d4 = dot(ac, bp);
  if (d3 >= 0 && d4 <= d3) return len(bp);
  const vc = d1 * d4 - d3 * d2;
  if (vc <= 0 && d1 >= 0 && d3 <= 0) return len(sub(p, lerp(a, b, d1 / (d1 - d3))));
  const cp = sub(p, c), d5 = dot(ab, cp), d6 = dot(ac, cp);
  if (d6 >= 0 && d5 <= d6) return len(cp);
  const vb = d5 * d2 - d1 * d6;
  if (vb <= 0 && d2 >= 0 && d6 <= 0) return len(sub(p, lerp(a, c, d2 / (d2 - d6))));
  const va = d3 * d6 - d5 * d4;
  if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) return len(sub(p, lerp(b, c, (d4 - d3) / ((d4 - d3) + (d5 - d6)))));
  const den = 1 / (va + vb + vc), v = vb * den, w = vc * den;
  return len(sub(p, [a[0] + ab[0] * v + ac[0] * w, a[1] + ab[1] * v + ac[1] * w, a[2] + ab[2] * v + ac[2] * w]));
}
// the distance from p to each triangle of S
const distances = (p, S) => S.T.map(([i, j, k]) => pointTriangle(p, S.V[i], S.V[j], S.V[k]));
const least = (d) => d.reduce((m, x) => Math.min(m, x), Infinity);
// over a piece whose corners have the distances D (one array a corner), the most the depth can be (see the top)
const bound = (D) => { let m = Infinity; for (let j = 0; j < D[0].length; j++) m = Math.min(m, Math.max(...D.map((d) => d[j]))); return m; };
const depthIn = (p, S) => (inside(p, S) ? least(distances(p, S)) : 0);

// where the segment p + t (q - p), 0 < t < 1, crosses triangle (a, b, c) (Moeller and Trumbore), or null. A segment
// in the triangle's plane, or one that grazes its border, counts as crossing it: a crossing is never missed.
const GRAZE = 1e-9;
function crossing(p, q, a, b, c) {
  const d = sub(q, p), e1 = sub(b, a), e2 = sub(c, a), h = cross(d, e2), det = dot(e1, h);
  const scale = len(d) * len(e1) * len(e2);
  if (Math.abs(det) <= GRAZE * scale) {   // parallel: crosses only if it lies in the plane, then somewhere along it
    const n = cross(e1, e2), off = dot(n, sub(p, a));
    return Math.abs(off) <= GRAZE * len(n) * (len(d) + len(e1)) ? 0.5 : null;
  }
  const s = sub(p, a), u = dot(s, h) / det;
  if (u < -GRAZE || u > 1 + GRAZE) return null;
  const qv = cross(s, e1), v = dot(d, qv) / det;
  if (v < -GRAZE || u + v > 1 + GRAZE) return null;
  const t = dot(e2, qv) / det;
  return t > -GRAZE && t < 1 + GRAZE ? Math.min(1, Math.max(0, t)) : null;
}
function triangleCrosses(a, b, c, S, j) {   // does triangle (a, b, c) meet triangle j of S (an edge of one through the other)
  const [x, y, z] = S.T[j].map((i) => S.V[i]);
  return [[a, b], [b, c], [c, a]].some(([p, q]) => crossing(p, q, x, y, z) !== null)
    || [[x, y], [y, z], [z, x]].some(([p, q]) => crossing(p, q, a, b, c) !== null);
}

// The deepest point of the segment p..q inside S, or best if none is deeper: the segment cut where it crosses S, each
// piece inside searched. reentry: the piece that starts at p and is inside is not counted (it is where a digit
// starts, inside the palm), nor anything before the segment first leaves S.
function segmentDepth(p, q, S, tol, best, reentry = false) {
  const cuts = [0, 1];
  for (const [i, j, k] of S.T) { const t = crossing(p, q, S.V[i], S.V[j], S.V[k]); if (t !== null) cuts.push(t); }
  cuts.sort((x, y) => x - y);
  const length = len(sub(q, p));
  let left = !reentry;
  for (let n = 0; n + 1 < cuts.length; n++) {
    const t0 = cuts[n], t1 = cuts[n + 1];
    if (t1 - t0 <= 0) continue;
    if (!inside(lerp(p, q, (t0 + t1) / 2), S)) { left = true; continue; }
    if (!left) continue;   // still in the palm where the digit starts
    // a piece inside S: the depth is the distance to S's surface, searched between bounds
    const stack = [[t0, distances(lerp(p, q, t0), S), t1, distances(lerp(p, q, t1), S)]];
    while (stack.length) {
      const [a, da, b, db] = stack.pop();
      best = Math.max(best, least(da), least(db));
      if ((b - a) * length <= tol || bound([da, db]) <= best + tol) continue;
      const m = (a + b) / 2, dm = distances(lerp(p, q, m), S);
      stack.push([a, da, m, dm], [m, dm, b, db]);
    }
  }
  return best;
}

// The deepest point of triangle (a, b, c) inside S, or best if none is deeper: split where it crosses S's surface and
// where its deepest point is not yet within tol of the deepest found. A piece that crosses none of S's triangles is
// all inside or all outside.
function faceDepth(a, b, c, S, tol, best) {
  // side: 1 all inside, -1 all outside, 0 not known (it may cross S's triangles in near, and no others)
  const stack = [{ P: [a, b, c], D: [a, b, c].map((p) => distances(p, S)), near: S.T.map((_, j) => j), side: 0 }];
  while (stack.length) {
    const piece = stack.pop(), { P, D } = piece;
    let { near, side } = piece;
    const size = Math.max(len(sub(P[0], P[1])), len(sub(P[1], P[2])), len(sub(P[2], P[0])));
    if (side === 0) {
      near = near.filter((j) => triangleCrosses(P[0], P[1], P[2], S, j));
      if (!near.length) side = inside([0, 1, 2].map((k) => (P[0][k] + P[1][k] + P[2][k]) / 3), S) ? 1 : -1;
    }
    if (side < 0) continue;
    if (side > 0) best = Math.max(best, ...D.map(least));
    // inside: the convex bound; crossing the surface: no deeper than its own size either
    const most = side > 0 ? bound(D) : Math.min(bound(D), size);
    if (most <= best + tol || size <= tol) continue;
    const m = [mid(P[0], P[1]), mid(P[1], P[2]), mid(P[2], P[0])], dm = m.map((p) => distances(p, S));
    for (const [Q, E] of [[[P[0], m[0], m[2]], [D[0], dm[0], dm[2]]], [[m[0], P[1], m[1]], [dm[0], D[1], dm[1]]],
      [[m[2], m[1], P[2]], [dm[2], dm[1], D[2]]], [[m[0], m[1], m[2]], dm]]) stack.push({ P: Q, D: E, near, side });
  }
  return best;
}

function shellsOf(positions, index, pieces) {
  return pieces.map((pc) => {
    const V = [], T = [], E = new Set();
    for (let i = 0; i < pc.vertices; i++) { const v = pc.firstVertex + i; V.push([positions[3 * v], positions[3 * v + 1], positions[3 * v + 2]]); }
    for (let t = pc.firstTriangle; t < pc.firstTriangle + pc.triangles; t++) {
      const tri = [0, 1, 2].map((k) => index[3 * t + k] - pc.firstVertex);
      T.push(tri);
      for (const [a, b] of [[tri[0], tri[1]], [tri[1], tri[2]], [tri[2], tri[0]]]) E.add(a < b ? `${a},${b}` : `${b},${a}`);
    }
    const lo = [0, 1, 2].map((k) => Math.min(...V.map((v) => v[k]))), hi = [0, 1, 2].map((k) => Math.max(...V.map((v) => v[k])));
    return { name: pc.name, V, T, E: [...E].map((e) => e.split(',').map(Number)), lo, hi };
  });
}
// does the box of the points P meet S's box
const meets = (P, S) => [0, 1, 2].every((k) => Math.max(...P.map((p) => p[k])) >= S.lo[k] && Math.min(...P.map((p) => p[k])) <= S.hi[k]);

// overlaps(positions, index, pieces, { palm, base, tolerance }) -> [{ a, b, depth }] for every ordered pair of shells
// where a goes into b, the deepest point's depth (metres), largest first. palm: the name of the shell the digits start
// in; base: how many first vertices of a digit shell are its base ring; tolerance: how far below the deepest point's
// depth the depth given may be (metres; by default 1e-4 of the diagonal of the box around all the shells).
export function overlaps(positions, index, pieces, { palm, base = 3, tolerance } = {}) {
  const S = shellsOf(positions, index, pieces), out = [];
  const lo = [0, 1, 2].map((k) => Math.min(...S.map((x) => x.lo[k]))), hi = [0, 1, 2].map((k) => Math.max(...S.map((x) => x.hi[k])));
  const tol = tolerance ?? 1e-4 * len(sub(hi, lo));
  for (const A of S) for (const B of S) {
    if (A === B) continue;
    if ([0, 1, 2].some((k) => A.hi[k] < B.lo[k] || A.lo[k] > B.hi[k])) continue;
    if (A.name === palm) {   // the palm in a digit: its vertices only (its surface crosses every digit at the root)
      const depth = A.V.reduce((m, p) => (meets([p], B) ? Math.max(m, depthIn(p, B)) : m), 0);
      if (depth > 0) out.push({ a: A.name, b: B.name, depth });
      continue;
    }
    const inPalm = B.name === palm, isBase = (v) => inPalm && v < base;
    let depth = 0;
    A.V.forEach((p, v) => { if (!isBase(v) && meets([p], B)) depth = Math.max(depth, depthIn(p, B)); });
    for (const [a, b] of A.E) {
      if ((isBase(a) && isBase(b)) || !meets([A.V[a], A.V[b]], B)) continue;
      if (isBase(a) || isBase(b)) {   // from the base: only a re-entry after the edge has left the palm
        const [p, q] = isBase(a) ? [A.V[a], A.V[b]] : [A.V[b], A.V[a]];
        depth = segmentDepth(p, q, B, tol, depth, true);
      } else depth = segmentDepth(A.V[a], A.V[b], B, tol, depth);
    }
    for (const t of A.T) if (!t.some(isBase) && meets(t.map((v) => A.V[v]), B)) depth = faceDepth(...t.map((v) => A.V[v]), B, tol, depth);
    if (depth > 0) out.push({ a: A.name, b: B.name, depth });
  }
  return out.sort((x, y) => y.depth - x.depth);
}
