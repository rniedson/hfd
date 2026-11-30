// QA of the hands (hands/, Procedural Hand Pose System) and of their integration with the human generator. Run from
// the repository's root with:
//   node --test blocking-studio/human-generator/tests/test_hands.mjs
//
// The items of the design's validation list, in its order: one topology a level; the wrist (ring, pivot, connector);
// collisions (exact separating-axis check); continuity (closed shells, no jump between levels); mirroring, blending,
// controls and grips; the Hand DNA; the integration with generate(); the budget. What is measured against a stated
// tolerance says where the tolerance comes from; shortfalls against the design are TODO tests (reported, not failed).
//
// Cost: every hand is built for its own body at every level (buildHand on the body the character gives): the solver
// runs on level 0's pieces and the lower levels are drawn from the solved skeleton. A pose new to a body costs the
// solver from a few milliseconds to over a second, by the pose; the sweeps below reuse the library's caches (the same
// bodies, the same grip block as the generator). The whole file took 71 s on an 8 GB MacBook Air on 2026-11-28, 12 s
// of it in the test of neighbouring bodies.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, writeFileSync, mkdtempSync, mkdirSync, rmSync, existsSync, cpSync, realpathSync, statSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import * as gen from '../generator.js';
import * as H from '../hands/index.js';
import * as rig from '../hands/rig.js';
import * as mesh0 from '../hands/mesh0.js';
import * as mesh1 from '../hands/mesh1.js';
import * as mesh2 from '../hands/mesh2.js';
import * as mesh3 from '../hands/mesh3.js';
import { HAND_POSE_LIBRARY, getPose } from '../hands/poses.js';
import * as SHELLS from '../hands/shells.js';
import { POSE_FIT } from '../hands/fit.js';
import { fitLibrary, fitDifference, fitText, checkFit, FIT_KNOTS } from '../tools/fit_hand_poses.mjs';
// the levels' measure of a jump, the one the levels sheet prints: what a hand draws above the wrist plane, no connector
import { levelJump } from '../tools/hand_sheets.mjs';

const { generate, presetDNA, dnaFromId, posedPositions, boneWorld, collisions, inspect } = gen;
const fixture = (name) => JSON.parse(readFileSync(fileURLToPath(new URL(`./fixtures/${name}`, import.meta.url)), 'utf8'));
const CASES = fixture('dna_cases_52.json');
const POSES = H.POSES;
const MM = 0.001;
const clone = (o) => JSON.parse(JSON.stringify(o));
const both = (pose) => ({ left: { pose }, right: { pose } });
const ok = (r, what) => { assert.ok(r.ok, `${what}: ${JSON.stringify(r.errors)}`); return r; };
// the grip block the generator hands the library: the same block shares the library's solve cache
const G0 = { grip_radius_m: null, object: null, grip_strength: null };
const build = (o) => ok(H.buildHand({ grip: G0, ...o }), JSON.stringify(o));
const make = (dna, options) => ok(generate(dna, options), `${dna.id} ${JSON.stringify(options)}`);

// The maintainer's three examples of the Hand DNA, as given.
const EXAMPLES = [
  { id: 'REST', hands: { mode: 'preset', left: { pose: 'HP01' }, right: { pose: 'HP01' } } },
  { id: 'TOOL', hands: { mode: 'articulated', left: { pose: 'HP03' }, right: { pose: 'HP06', grip_radius_m: 0.02 } } },
  { id: 'GESTURE', hands: { mode: 'preset', left: { pose: 'HP05' }, right: { pose: 'HP07' } } },
];
const NEGATIVE = [{ block: { pose: 'HP25' }, code: 'UNKNOWN_POSE', path: 'right.pose' },
  { block: { pose: 'HP06', grip_radius_m: -0.01 }, code: 'NEGATIVE_RADIUS', path: 'right.grip_radius_m' }];

// ---------------------------------------------------------------- geometry
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
const scl = (a, s) => [a[0] * s, a[1] * s, a[2] * s];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const len = (a) => Math.hypot(a[0], a[1], a[2]);
const lerp = (a, b, t) => add(a, scl(sub(b, a), t));
const V3 = (P, i) => [P[3 * i], P[3 * i + 1], P[3 * i + 2]];
const maxDiff = (a, b) => { assert.equal(a.length, b.length); let m = 0; for (let i = 0; i < a.length; i++) m = Math.max(m, Math.abs(a[i] - b[i])); return m; };
const qaxis = (axis, degrees) => { const a = degrees * Math.PI / 360, s = Math.sin(a), l = len(axis); return [axis[0] / l * s, axis[1] / l * s, axis[2] / l * s, Math.cos(a)]; };
const qmul = rig.quat.mul;
const hashIndex = (ix) => { let h = 2166136261; for (const v of ix) { h ^= v; h = Math.imul(h, 16777619) >>> 0; } return `${ix.length}:${h}`; };
const reversed = (ix) => { const o = Array.from(ix); for (let i = 0; i < o.length; i += 3) [o[i + 1], o[i + 2]] = [o[i + 2], o[i + 1]]; return o; };

// The shells (pieces) of a built hand, posed: [{ name, bone, V, T }].
function shells(h, P = H.posed(h)) {
  return h.pieces.map((pc) => {
    const V = []; for (let i = 0; i < pc.vertices; i++) V.push(V3(P, pc.firstVertex + i));
    const T = []; for (let t = pc.firstTriangle; t < pc.firstTriangle + pc.triangles; t++) T.push([0, 1, 2].map((k) => h.index[3 * t + k] - pc.firstVertex));
    return { name: pc.name, bone: pc.bone, V, T };
  });
}
// The shells of a character's hand on side s ('L', 'R'), at the positions P (bind or posed).
function characterShells(c, s, P = c.positions) {
  return c.pieces.filter((p) => p.name.startsWith('Hand_') && p.name.endsWith('_' + s)).map((p) => {
    const V = []; for (let v = p.v0; v < p.v1; v++) V.push(V3(P, v));
    const T = []; for (let t = p.t0; t < p.t1; t++) T.push([0, 1, 2].map((k) => c.index[3 * t + k] - p.v0));
    return { name: p.name, V, T, piece: p };
  });
}
const signedVolume = (V, T) => T.reduce((s, [a, b, c]) => s + dot(V[a], cross(V[b], V[c])) / 6, 0);
// closed (every directed edge once, its reverse once), finite, no degenerate triangle (area > minArea), outward
function shellIssues(sh, minArea) {
  const out = [];
  for (const { name, V, T } of sh) {
    if (!V.every((v) => v.every(Number.isFinite))) out.push(`${name}: a coordinate is not finite`);
    const E = new Map();
    T.forEach(([a, b, c], t) => {
      if (a === b || b === c || a === c) out.push(`${name}: triangle ${t} repeats a vertex`);
      const area = len(cross(sub(V[b], V[a]), sub(V[c], V[a]))) / 2;
      if (!(area > minArea)) out.push(`${name}: triangle ${t} is degenerate (${(area * 1e6).toExponential(2)} mm2)`);
      for (const [u, v] of [[a, b], [b, c], [c, a]]) E.set(`${u},${v}`, (E.get(`${u},${v}`) ?? 0) + 1);
    });
    for (const [k, n] of E) { const [u, v] = k.split(','); if (n !== 1 || E.get(`${v},${u}`) !== 1) { out.push(`${name}: edge ${k} used ${n} times, its reverse ${E.get(`${v},${u}`) ?? 0}`); break; } }
    if (!(signedVolume(V, T) > 0)) out.push(`${name}: its volume is not positive (inside out)`);
  }
  return out;
}
function solidAngle(a, b, c) {
  const la = len(a), lb = len(b), lc = len(c);
  return 2 * Math.atan2(dot(a, cross(b, c)), la * lb * lc + dot(a, b) * lc + dot(a, c) * lb + dot(b, c) * la);
}
const winding = (p, V, T) => T.reduce((s, [a, b, c]) => s + solidAngle(sub(V[a], p), sub(V[b], p), sub(V[c], p)), 0) / (4 * Math.PI);
function pointTriDist(p, a, b, c) {   // the closest point by its Voronoi regions (Ericson)
  const ab = sub(b, a), ac = sub(c, a), ap = sub(p, a), d1 = dot(ab, ap), d2 = dot(ac, ap); if (d1 <= 0 && d2 <= 0) return len(ap);
  const bp = sub(p, b), d3 = dot(ab, bp), d4 = dot(ac, bp); if (d3 >= 0 && d4 <= d3) return len(bp);
  const vc = d1 * d4 - d3 * d2; if (vc <= 0 && d1 >= 0 && d3 <= 0) return len(sub(p, add(a, scl(ab, d1 / (d1 - d3)))));
  const cp = sub(p, c), d5 = dot(ab, cp), d6 = dot(ac, cp); if (d6 >= 0 && d5 <= d6) return len(cp);
  const vb = d5 * d2 - d1 * d6; if (vb <= 0 && d2 >= 0 && d6 <= 0) return len(sub(p, add(a, scl(ac, d2 / (d2 - d6)))));
  const va = d3 * d6 - d5 * d4; if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) return len(sub(p, add(b, scl(sub(c, b), (d4 - d3) / ((d4 - d3) + (d5 - d6))))));
  const den = 1 / (va + vb + vc); return len(sub(p, add(a, add(scl(ab, vb * den), scl(ac, vc * den)))));
}
const meshDist = (p, V, T) => T.reduce((m, [a, b, c]) => Math.min(m, pointTriDist(p, V[a], V[b], V[c])), Infinity);
const meshSd = (p, V, T) => (winding(p, V, T) > 0.5 ? meshDist(p, V, T) : -meshDist(p, V, T));   // positive inside
// the distance by which p lies outside every shell (0 or less: inside one of them)
function unionGap(p, sh) {
  let out = Infinity;
  for (const { V, T } of sh) { const d = meshDist(p, V, T); if (winding(p, V, T) > 0.5) return -d; out = Math.min(out, d); }
  return out;
}

// The wrist joint in the hand frame: the forearm's end ring as the hand sees it at each flexion and deviation of the
// design's range (hands/mesh0.js forearmRingAt), sampled along its six edges; the gap is the largest distance by which
// a point of it lies outside every piece of the hand (0: the joint is closed).
const FLEX = [-70, 70], DEV = [-20, 30];
function wristGap(sh, ring, side, step = 5) {
  let gap = 0, at = null;
  for (let fl = FLEX[0]; fl <= FLEX[1] + 1e-9; fl += step) for (let dv = DEV[0]; dv <= DEV[1] + 1e-9; dv += step) {
    let R = mesh0.forearmRingAt({ ring }, fl, dv);
    if (side === 'left') R = R.map(rig.mirrorPoint);
    for (let k = 0; k < 6; k++) for (let j = 0; j < 3; j++) {
      const g = unionGap(lerp(R[k], R[(k + 1) % 6], j / 3), sh);
      if (g > gap) { gap = g; at = { flex: fl, dev: dv }; }
    }
  }
  return { gap, at };
}
// The same on a character: its hand bone turned by flexion (about the hand frame's X) and deviation (about the palm's
// normal, toward the little finger) through the wrist interface of character.hands, and the forearm's real end ring.
function characterWristGap(c, step = 10) {
  let gap = 0, at = null;
  for (let fl = FLEX[0]; fl <= FLEX[1] + 1e-9; fl += step) for (let dv = DEV[0]; dv <= DEV[1] + 1e-9; dv += step) {
    const pose = {};
    for (const [s, side] of [['L', 'left'], ['R', 'right']]) {
      const ax = c.hands[side].wrist.axes, x = s === 'L' ? scl(ax.thumb, -1) : ax.thumb;   // the hand frame's +X
      pose['Hand_' + s] = qmul(qaxis(x, fl), qaxis(ax.palm, s === 'L' ? -dv : dv));
    }
    const P = posedPositions(c, pose);
    for (const s of ['L', 'R']) {
      const fore = c.pieces.find((p) => p.name === 'Forearm_' + s), R = [0, 1, 2, 3, 4, 5].map((k) => V3(P, fore.v1 - 6 + k)), sh = characterShells(c, s, P);
      for (let k = 0; k < 6; k++) for (let j = 0; j < 3; j++) {
        const g = unionGap(lerp(R[k], R[(k + 1) % 6], j / 3), sh);
        if (g > gap) { gap = g; at = { side: s, flex: fl, dev: dv }; }
      }
    }
  }
  return { gap, at };
}

// ---------------------------------------------------------------- the bodies and the sweep
// A body as the generator hands it to the library (character.hands.left.body).
const bodyOf = (dna) => make(dna).hands.left.body;
const REF_HAND = { length: rig.REF_LENGTH, ring: { ...rig.REF_RING }, months: 168, fem: 0, fat: 0 };   // the reference hand's length and ring (rig.REF_LENGTH, rig.REF_RING) at 168 months
const LEAN_MAN = presetDNA({ sex: 'male', age_months: 360, build: 1 });   // arm fat 0
const TALL_LEAN_MAN = dnaFromId('M_H10_C01');   // the library's HP01 thumb overlaps his palm: the solver moves it clear
const WOMAN = dnaFromId('F_H05_C04');
let BODIES_ = null;
const BODIES = () => (BODIES_ ??= [
  { name: 'reference adult hand (168 months)', body: REF_HAND },
  { name: 'newborn', body: bodyOf(presetDNA({ sex: 'male', age_months: 0 })) },
  { name: 'child of 6', body: bodyOf(presetDNA({ sex: 'female', age_months: 72 })) },
  { name: 'adult woman', body: bodyOf(WOMAN) },
]);
const CONFIGS = [
  { key: '0 A', level: 0, mode: 'articulated', variant: null },
  { key: '0 B', level: 0, mode: 'preset', variant: null },
  // jump: regression bounds in hand lengths on this file's sweep, by tools/hand_sheets.mjs levelJump (above the wrist
  // plane, without the connector, #185); measured on 2026-11-29 (bounding box / centroid): 1 budget 0.113 / 0.054,
  // 1 readable 0.070 / 0.040, 2 0.151 / 0.079, 3 0.151 / 0.139; each rounded up to the next 0.01
  { key: '1 budget', level: 1, mode: 'preset', variant: 'budget', target: [24, 40], jump: { bbox: 0.12, centroid: 0.06 } },
  { key: '1 readable', level: 1, mode: 'preset', variant: 'readable', target: [41, 82], jump: { bbox: 0.08, centroid: 0.04 } },
  { key: '2', level: 2, mode: 'simplified', variant: null, target: [12, 20], jump: { bbox: 0.16, centroid: 0.08 } },
  // level 3's target was the brief's 6 to 12; the thumb the maintainer asked for on #52 (item 3) adds level 2's 4
  // with the thumb its bounding box jumps as level 2's does (0.151 L above; 0.386 L without the thumb on #52)
  { key: '3', level: 3, mode: 'simplified', variant: null, target: [6, 16], jump: { bbox: 0.16, centroid: 0.14 } },
];
// controls at their ends, on a few poses of the reference hand: the hand's own, then the fingers' and the thumb's
const CONTROL_SETS = [{ size: 0, palm_width: 1, finger_length: 0, finger_thickness: 1 },
  { fingers: { index: { curl: 1, spread: 1, twist: -1, length: 1, thickness: 0 }, pinky: { curl: -1, spread: -1, twist: 1 } }, thumb: { flexion: 1, abduction: -1, opposition: 1 } }];
const CONTROL_POSES = ['HP01', 'HP04', 'HP06', 'HP11', 'HP18', 'HP24'];
// every level and side of the 24 poses on each body, and of the control poses with each control set
let SWEEP_ = null;
function sweep() {
  if (SWEEP_) return SWEEP_;
  const items = [];
  const add1 = (bodyName, body, pose, controls, controlSet) => {
    const hands = {};
    for (const C of CONFIGS) for (const side of ['right', 'left']) hands[`${C.key}|${side}`] = build({ pose, side, level: C.level, mode: C.mode, variant: C.variant, body, controls });
    items.push({ bodyName, body, pose, controlSet, hands });
  };
  for (const B of BODIES()) for (const pose of POSES) add1(B.name, B.body, pose, {}, null);
  CONTROL_SETS.forEach((cs, i) => { for (const pose of CONTROL_POSES) add1(BODIES()[0].name, REF_HAND, pose, cs, i); });
  return (SWEEP_ = items);
}

// ---------------------------------------------------------------- the library's data

test('the 24 poses of hands/poses.js are the fixture tests/fixtures/hand_poses_24.json', () => {
  assert.deepEqual(clone(HAND_POSE_LIBRARY), fixture('hand_poses_24.json'));
  assert.deepEqual(POSES, Array.from({ length: 24 }, (_, i) => `HP${String(i + 1).padStart(2, '0')}`));
});

// ---------------------------------------------------------------- one topology a level

test('one topology a level: the same index for every pose, size, age, side and control; the counts within the targets', (t) => {
  const items = sweep();
  for (const C of CONFIGS) {
    const seen = { right: new Set(), left: new Set() };
    let tris = null, verts = null;
    for (const it of items) for (const side of ['right', 'left']) {
      const h = it.hands[`${C.key}|${side}`];
      seen[side].add(hashIndex(h.index));
      tris ??= h.triangles; verts ??= h.vertices;
      assert.equal(h.triangles, tris, `${C.key} ${it.bodyName} ${it.pose}`); assert.equal(h.vertices, verts);
      assert.equal(h.triangles, h.index.length / 3); assert.equal(h.vertices, h.positions.length / 3);
      assert.equal(h.level, C.level); assert.equal(h.mode, C.mode);
    }
    assert.equal(seen.right.size, 1, `${C.key}: ${seen.right.size} index layouts on the right`);
    assert.equal(seen.left.size, 1, `${C.key}: ${seen.left.size} index layouts on the left`);
    const r = items[0].hands[`${C.key}|right`], l = items[0].hands[`${C.key}|left`];
    assert.deepEqual(Array.from(l.index), reversed(r.index), `${C.key}: the left index is the right one with every triangle reversed`);
    const lv = H.HAND_LEVELS.find((x) => x.level === C.level);
    assert.equal(tris, C.variant ? lv.variants[C.variant].triangles : lv.triangles, `${C.key}: HAND_LEVELS says what is built`);
    if (C.target) assert.ok(tris >= C.target[0] && tris <= C.target[1], `${C.key}: ${tris} triangles, target ${C.target.join('..')}`);
    t.diagnostic(`level ${C.key}: ${tris} triangles, ${verts} vertices, one index (of ${items.length * 2} hands: 4 bodies x 24 poses + 2 control sets x 6 poses, both sides)`);
  }
  // mode A: the poses only turn bones, the bind mesh is the body's own
  for (const B of BODIES()) {
    const hs = items.filter((it) => it.bodyName === B.name && it.controlSet === null).map((it) => it.hands['0 A|right']);
    for (const h of hs) assert.deepEqual(h.positions, hs[0].positions, `${B.name} ${h.pose}: mode A's bind mesh does not depend on the pose`);
  }
});

test('level 0 is within the design\'s target of about 160 to 260 triangles a hand', { todo: 'measured: 332 (palm 40, connector 32, 10 segments of 20, 5 tips of 12); the design asked for about 160 to 260' }, () => {
  const n = H.HAND_LEVELS[0].triangles;
  assert.ok(n >= 160 && n <= 260, `${n} triangles`);
});

// ---------------------------------------------------------------- the wrist

test('the wrist: the first six vertices of every level are the wrist ring exactly, at the pivot, whatever the pose', () => {
  for (const it of sweep()) for (const C of CONFIGS) for (const side of ['right', 'left']) {
    const h = it.hands[`${C.key}|${side}`], ring = H.wristRing(h.dims.ring, side);
    assert.deepEqual(h.wrist.ring, ring); assert.deepEqual(h.wrist.pivot, [0, 0, 0]);
    const P = C.mode === 'articulated' ? H.posed(h) : h.positions;
    for (let k = 0; k < 6; k++) assert.ok(len(sub(V3(P, k), ring[k])) < 1e-12, `${C.key} ${side} ${it.bodyName} ${it.pose}: ring vertex ${k}`);
    assert.equal(len(h.bones[0].head), 0, 'the hand bone sits on the pivot');
    assert.deepEqual(h.dims.ring, it.body.ring, 'the ring is the body\'s, controls do not change it');
  }
});

test('the wrist: level 0\'s connector closes the joint at flexion -70..+70 and deviation -20..+30', (t) => {
  for (const B of BODIES()) for (const pose of ['HP01', 'HP04', 'HP18']) for (const side of ['right', 'left']) {
    const h = build({ pose, side, level: 0, mode: 'articulated', body: B.body }), g = wristGap(shells(h), B.body.ring, side);
    assert.ok(g.gap <= 1e-6 * h.dims.length, `${B.name} ${pose} ${side}: a gap of ${(g.gap / MM).toFixed(3)} mm at ${JSON.stringify(g.at)}`);
  }
  t.diagnostic('level 0: no point of the forearm\'s end ring outside the hand at any flexion and deviation of the range (5 degree steps), 4 bodies, 3 poses, both sides');
});

// Issue #93: on a ring deep for its narrower side the widest collar level 0 makes cannot hold the forearm's swept end,
// and buildHand says so ('hand-wrist-open', `used` how far the ring leaves it, by the collar's face planes). Measured
// on 2026-11-29: 1.21 mm on 30/30/30 and 2.52 mm on 21/30/15 (w/f/b, the reference hand's length), the tests' own
// wristGap the same; 26/30/30 misses the collar's margin with the ring still inside (-0.05 mm), and is not said.
const wristOpen = (h) => h.corrections.filter((k) => k.rule === 'hand-wrist-open');
test('the wrist: level 0 says when the forearm\'s end ring leaves its collar (hand-wrist-open), and only then', (t) => {
  const ring = (w, f, b) => ({ w: w * MM, f: f * MM, b: b * MM }), rows = [];
  for (const [r, mm] of [[ring(30, 30, 30), 1.21], [ring(21, 30, 15), 2.52]]) for (const side of ['right', 'left']) {
    const h = build({ pose: 'HP01', side, level: 0, mode: 'preset', body: { ring: r } }), said = wristOpen(h), g = wristGap(shells(h), r, side);
    assert.equal(said.length, 1, `${JSON.stringify(r)} ${side}: ${JSON.stringify(h.corrections)}`);
    assert.equal(said[0].path, 'wrist'); assert.equal(said[0].asked, 0);
    assert.ok(Math.abs(said[0].used / MM - mm) < 0.01, `${JSON.stringify(r)} ${side}: used ${said[0].used / MM} mm, measured ${mm} mm`);
    assert.ok(Math.abs(said[0].used - g.gap) < 0.05 * MM, `${JSON.stringify(r)} ${side}: used ${said[0].used / MM} mm, wristGap ${g.gap / MM} mm`);
    assert.ok(h.diagnostics.includes(said[0].detail), 'the detail is in the diagnostics too');
    if (side === 'right') rows.push(`${Object.values(r).map((x) => x / MM).join('/')}: ${(said[0].used / MM).toFixed(2)} mm (wristGap ${(g.gap / MM).toFixed(2)})`);
  }
  // a margin missed, the ring still inside: not said; nor at the reference ring, the tests' bodies or any other level
  assert.deepEqual(wristOpen(build({ pose: 'HP01', level: 0, mode: 'articulated', body: { ring: ring(26, 30, 30) } })), []);
  for (const B of BODIES()) for (const mode of ['articulated', 'preset']) assert.deepEqual(wristOpen(build({ pose: 'HP01', level: 0, mode, body: B.body })), [], `${B.name} ${mode}`);
  for (const level of [1, 2, 3]) assert.deepEqual(wristOpen(build({ pose: 'HP01', level, body: { ring: ring(30, 30, 30) } })), [], `level ${level}`);
  // through generate(): an adult woman with the arms full of fat (body_fat 1, the fat all on the arms; 0.22 mm on
  // 2026-11-29), each hand with its side's channel; `solved` is not changed by it (a gap, not an overlap)
  const fat = { ...presetDNA({ sex: 'female', level: 1 }), body_fat: 1, bone_structure: 0, muscle_mass: 1,
    fat_distribution: { abdomen: 0, chest: 0, arms: 1, hips: 0, glutes: 0, thighs: 0, calves: 0 } };
  const c = make(fat, { hands: { mode: 'preset', level: 0, ...both('HP01') } }), onC = c.corrections.filter((k) => k.rule === 'hand-wrist-open');
  assert.deepEqual(onC.map((k) => k.channel).sort(), ['hands.left.wrist', 'hands.right.wrist'], JSON.stringify(c.corrections.map((k) => k.rule)));
  for (const k of onC) assert.ok(k.used > 0 && k.used < 0.5 * MM, `${k.channel}: ${k.used} m`);
  assert.ok(c.solved, 'hand-wrist-open does not make the character unsolved');
  rows.push(`the fat-armed woman through generate(): ${(onC[0].used / MM).toFixed(2)} mm`);
  t.diagnostic(`hand-wrist-open: ${rows.join('; ')}`);
});

// Issue #165, accepted by the maintainer: the collar's upper end is fitted to the forearm's ring, not to the palm, and
// stands out of the palm wherever that ring does (hands/mesh0.js, the connector). Measured on 2026-11-29 by the
// palm's face planes: the upper ring inside the palm on the tests' four bodies (by 0.51 mm at least); on 12 of the 52
// cases its back edge (vertices 4 and 5) out, by 0.06 to 4.27 mm, and on 4 of them its palm-side ulnar corner
// (vertex 2) too, by up to 2.45 mm; the largest is EXT_M_H01_C10's vertex 4 (0.0289 of the hand's length). The
// bound, 0.030 L, is that largest rounded up: a regression bound, not a target.
const COLLAR_CORNER_OUT_L = 0.030, COLLAR_VERTICES_OUT = [2, 4, 5];
const collarUpperOut = (body) => {
  const d = rig.handDimensions(body, {}), P = mesh0.pieces(d, rig.skeleton(d)), palm = rig.planesOf(P.bones[0].verts, P.bones[0].tris);
  return { d, out: P.connector.verts.slice(12).map((v) => rig.sdPlanes(palm, v)) };
};
test('the wrist: level 0\'s collar stands out of the palm only at its upper back edge and palm-side ulnar corner, within the bound measured on the 52 cases', (t) => {
  for (const B of BODIES()) {
    const { out } = collarUpperOut(B.body);
    assert.ok(Math.max(...out) < 0, `${B.name}: the collar's upper ring ${(Math.max(...out) / MM).toFixed(2)} mm out of the palm`);
  }
  const perVertex = [0, 0, 0, 0, 0, 0];
  let worst = { L: -Infinity };
  for (const dna of CASES) {
    const c = make(dna, { hands: { level: 4, ...both('HP01') } });   // the forearm's ring is the same at every hand level
    for (const side of ['left', 'right']) {
      const { d, out } = collarUpperOut(c.hands[side].body);
      out.forEach((s, k) => {
        if (s <= 0) return;
        assert.ok(COLLAR_VERTICES_OUT.includes(k), `${dna.id} ${side}: vertex ${k} of the collar's upper ring ${(s / MM).toFixed(2)} mm out of the palm`);
        if (side === 'right') perVertex[k]++;
        if (s / d.L > worst.L) worst = { L: s / d.L, mm: s / MM, at: `${dna.id} ${side}, vertex ${k}` };
      });
    }
  }
  t.diagnostic(`level 0's collar, the cases with each upper vertex out of the palm: ${perVertex.join(', ')} (vertices 0 to 5); the largest ${worst.mm.toFixed(2)} mm (${worst.L.toFixed(4)} L), ${worst.at}`);
  assert.ok(worst.L <= COLLAR_CORNER_OUT_L, `${worst.at}: ${worst.L.toFixed(4)} L, bound ${COLLAR_CORNER_OUT_L} L`);
});

// Issue #230: the level-0 palm's thenar took its height from the forearm's wrist ring, which grows with the build, so
// a heavier forearm raised it: M_H05_C10's stood 1.1 mm above M_H05_C09's (their rings' w 26.7 and 28.3 mm, the same
// hand length), and HP21's thumb with the curl cap of x3 landed 33.7 degrees apart on the two. It now takes its height
// from a wrist no deeper than mesh0.thenarDepth (measured on 2026-11-30: 0.06 mm apart; a regression bound).
test('the wrist: level 0\'s thenar does not rise with a heavier forearm: M_H05_C09 and M_H05_C10 get one thenar (#230)', (t) => {
  const thenar = (id) => {
    const d = rig.handDimensions(bodyOf(dnaFromId(id)), {});
    return { d, z: mesh0.pieces(d, rig.skeleton(d)).bones[0].verts[7][2] };   // ring M's thenar vertex (mesh0.js)
  };
  const a = thenar('M_H05_C09'), b = thenar('M_H05_C10');
  assert.equal(a.d.L, b.d.L, 'one hand length: only the forearm differs');
  assert.ok(b.d.ring.w - a.d.ring.w > 1.5 * MM, `the rings' w: ${a.d.ring.w / MM} and ${b.d.ring.w / MM} mm`);
  t.diagnostic(`the thenar's height: ${(a.z / MM).toFixed(2)} and ${(b.z / MM).toFixed(2)} mm, the rings' w ${(a.d.ring.w / MM).toFixed(1)} and ${(b.d.ring.w / MM).toFixed(1)} mm`);
  assert.ok(Math.abs(b.z - a.z) < 0.25 * MM, `the thenar moves ${((b.z - a.z) / MM).toFixed(2)} mm with the forearm's ring`);
});

// the bounds on level 1's wrist gap, in hand lengths (measured for issue #54 on these bodies, 2026-11-28: 0.0465 L
// for 'budget', the reference hand, and 0.0049 L for 'readable', the newborn)
const L1_GAP = { budget: 0.047, readable: 0.006 };
const level1Gaps = (() => {
  let out = null;
  return () => out ??= Object.fromEntries(['budget', 'readable'].map((variant) => {
    let worst = 0, at = '';
    for (const B of BODIES()) for (const pose of ['HP01', 'HP04', 'HP10']) {
      const h = build({ pose, side: 'right', level: 1, variant, body: B.body }), g = wristGap(shells(h), B.body.ring, 'right');
      if (g.gap / h.dims.length > worst) { worst = g.gap / h.dims.length; at = `${B.name} ${pose} (${(g.gap / MM).toFixed(2)} mm at flexion ${g.at.flex}, deviation ${g.at.dev})`; }
    }
    return [variant, { worst, at }];
  }));
})();
test('the wrist: level 1 \'readable\' closes the joint to within 0.006 of the hand length; \'budget\' leaves a gap, measured and bounded', (t) => {
  const g = level1Gaps();
  for (const v of ['budget', 'readable']) {
    t.diagnostic(`level 1 '${v}': largest wrist gap ${g[v].worst.toFixed(4)} L at ${g[v].at}`);
    assert.ok(g[v].worst <= L1_GAP[v], `level 1 '${v}': ${g[v].worst.toFixed(4)} L, bound ${L1_GAP[v]} L`);
  }
});
test('the wrist: level 1 \'budget\' closes the joint over the whole range', { todo: 'the budget base (40 triangles) leaves a gap of up to about 0.047 of the hand length at the range\'s ends; \'readable\' and level 0 close it' }, () => {
  const g = level1Gaps().budget;
  assert.ok(g.worst <= 0.001, `${g.worst.toFixed(4)} L at ${g.at}`);
});

// Level 1 'budget', the gap against the forearm's ring (issue #54). One apex under the ring cannot hold the forearm's
// rim: a face from the ring to the apex slopes in, while the rim turns about the pivot. Measured on the four bodies
// (2026-11-28): nothing at the neutral wrist, where the rim is the hand's own first six vertices; the largest gap is
// the ring's radial corner at the full ulnar deviation (30 degrees, whatever the flexion), 0.279 to 0.285 of the
// ring's half-size toward the thumb, f (the issue's 0.29 of the ring's thickness; 8.56 mm on the reference hand). A
// deeper apex narrows it and does not close it (reference hand: 0.245 f at 1.2 x the depth, 0.129 f at 2 x). The
// bound is the largest measure rounded up to 0.29 (a proposal).
const L1_BUDGET_GAP_F = 0.29;
test('the wrist: level 1 \'budget\' leaves no gap at the neutral wrist, and at most 0.29 of the ring\'s half-size f at the full ulnar deviation', (t) => {
  const rows = [];
  for (const B of BODIES()) {
    const h = build({ pose: 'HP01', side: 'right', level: 1, variant: 'budget', body: B.body }), sh = shells(h), ring = B.body.ring;
    const R = mesh0.forearmRingAt({ ring }, 0, 0);
    let neutral = 0; for (let k = 0; k < 6; k++) for (let j = 0; j < 3; j++) neutral = Math.max(neutral, unionGap(lerp(R[k], R[(k + 1) % 6], j / 3), sh));
    assert.ok(neutral <= 1e-9 * h.dims.length, `${B.name}: a gap of ${(neutral / MM).toFixed(4)} mm at the neutral wrist`);
    const g = wristGap(sh, ring, 'right');
    rows.push(`${B.name} ${(g.gap / ring.f).toFixed(3)} f (${(g.gap / MM).toFixed(2)} mm at flexion ${g.at.flex}, deviation ${g.at.dev})`);
    assert.equal(g.at.dev, DEV[1], `${B.name}: the largest gap is at the full ulnar deviation`);
    assert.ok(g.gap <= L1_BUDGET_GAP_F * ring.f, `${B.name}: ${(g.gap / ring.f).toFixed(3)} of the ring's half-size f, bound ${L1_BUDGET_GAP_F}`);
  }
  t.diagnostic(`level 1 'budget', the largest wrist gap against the ring's half-size f: ${rows.join('; ')}`);
});

// Level 1 'readable', the thumb against the palm (issue #54). The thumb's tube starts inside the palm and leaves it
// once. Before the thenar vertex was kept in from the palm's radial edge (mesh1.js, THENAR_LEAN) the tube's back edge
// came back into the palm on the newborn and the child of 6: hands/shells.js read it on 10 of these 96 hands, 8 of them
// deeper than 0.3 mm on the reference hand (1.94 mm the deepest), 6 of them 'hand-collision' corrections. Measured
// after it (2026-11-28): nothing at any depth. The bound is a third of the 0.3 mm two free pieces may overlap (a
// proposal). With the thumb's controls at their ends and half way on the newborn and the child of 6, the lean of 0.15
// left the newborn's HP11 thumb 0.16 mm back in the palm with thumb.flexion -1 (issue #53): that hand is checked too.
const L1_REENTRY = 0.0001;   // of the scale: 0.1 mm on the reference hand
test('level 1 \'readable\': the drawn thumb leaves the palm once: no re-entry (hands/shells.js), no hand-collision from it; 24 poses, four sizes and ages', (t) => {
  let n = 0, worst = 0, at = '';
  for (const B of BODIES()) for (const pose of POSES) {
    const h = build({ pose, side: 'right', level: 1, variant: 'readable', body: B.body }), s = h.dims.length / rig.REF_LENGTH; n++;
    const back = SHELLS.overlaps(h.positions, h.index, h.pieces, { palm: 'L1_Palm' }).filter((o) => o.a === 'L1_Thumb' && o.b === 'L1_Palm');
    for (const o of back) if (o.depth / s > worst) { worst = o.depth / s; at = `${B.name} ${pose}`; }
    assert.ok(back.every((o) => o.depth <= L1_REENTRY * s), `${B.name} ${pose}: the thumb comes back ${(back[0]?.depth / s / MM).toFixed(2)} mm (on the reference hand) into the palm`);
    assert.deepEqual(h.corrections.filter((k) => k.rule === 'hand-collision' && k.path === 'L1_Thumb+L1_Palm').map((k) => k.detail), [], `${B.name} ${pose}`);
  }
  const flexed = build({ pose: 'HP11', side: 'right', level: 1, variant: 'readable', body: BODIES()[1].body, controls: { thumb: { flexion: -1 } } });
  const deep = SHELLS.overlaps(flexed.positions, flexed.index, flexed.pieces, { palm: 'L1_Palm' }).filter((o) => o.a === 'L1_Thumb' && o.b === 'L1_Palm'), fs = flexed.dims.length / rig.REF_LENGTH;
  assert.ok(deep.every((o) => o.depth <= L1_REENTRY * fs), `newborn HP11 with thumb.flexion -1: the thumb comes back ${(deep[0]?.depth / fs / MM).toFixed(2)} mm into the palm`);
  t.diagnostic(`level 1 'readable', ${n} hands: the thumb's deepest re-entry into the palm ${(worst / MM).toFixed(2)} mm on the reference hand${at ? ` (${at})` : ''}; bound ${(L1_REENTRY / MM).toFixed(1)} mm`);
});

// The thenar vertex inside the thumb's tube (issues #221 and #188's thumb row). THENAR_LEAN was tuned with the pose's
// own grip and no hand controls; with a 20 mm grip on a small hand, or the whole hand's and the thumb's controls at
// their ends on a baby, level 1 'readable' drew the palm's thenar vertex inside the thumb's tube (L1_Palm+L1_Thumb,
// 0.30 to 1.28 mm), where level 0 is clear. Level 1 moves the vertex in until it is out (hands/mesh1.js,
// thenarOutOfThumb). The cases are rows of #221's table: the deepest of each kind.
test('level 1 \'readable\': the thenar vertex stays out of the thumb\'s tube with a large grip or the controls at their ends on a small hand (#221, #188)', () => {
  const set0 = CONTROL_SETS[0], thumbEnds = { ...CONTROL_SETS[0], thumb: CONTROL_SETS[1].thumb }, G20 = { ...G0, grip_radius_m: 0.02 };
  const cases = [['male', 0, 'HP06', {}, G20], ['female', 12, 'HP06', set0, G20], ['female', 24, 'HP12', set0, G20], ['male', 0, 'HP20', set0, G20],
    ['male', 6, 'HP08', thumbEnds, G0]];
  for (const [sex, months, pose, controls, grip] of cases) {
    const what = `${sex} ${months} months ${pose}${controls === set0 ? ', control set 0' : controls === thumbEnds ? ', control set 0 and the thumb\'s controls at their ends' : ''}${grip === G20 ? ', grip 20 mm' : ''}`;
    const h = build({ pose, side: 'right', level: 1, variant: 'readable', body: bodyOf(presetDNA({ sex, age_months: months })), controls, grip });
    assert.deepEqual(h.corrections.filter((k) => k.rule === 'hand-collision').map((k) => k.detail), [], what);
    const S = shells(h, h.positions), palm = S.find((x) => x.name === 'L1_Palm'), thumb = S.find((x) => x.name === 'L1_Thumb');
    assert.ok(palm.V.every((p) => Math.abs(winding(p, thumb.V, thumb.T)) < 0.5), `${what}: a palm vertex inside the thumb's tube`);
  }
});

// The whole hand's controls at their ends on a baby (issue #188). The sweep runs the control sets on the reference hand
// only. On a 6-month body, control set 0 (size 0, palm_width 1, finger_length 0, finger_thickness 1: short, thick
// fingers on a wide palm) drew level 1 'readable''s index into its palm in a fist, where level 0 is clear: 0.92 mm on
// HP04, and on HP05, HP14 and HP15 too, from the newborn to 24 months. The pad corner of the index tube's mitred joint
// ring went through the palm's front (hands/mesh1.js, padOutOfPalm).
const SIX_MONTHS = presetDNA({ sex: 'male', age_months: 6 });
test('the whole hand\'s controls at their ends on a 6-month baby: no drawn overlap at any level, 24 poses (#188)', (t) => {
  const body = bodyOf(SIX_MONTHS);
  let n = 0;
  for (const pose of POSES) for (const C of CONFIGS) {
    const h = build({ pose, side: 'right', level: C.level, mode: C.mode, variant: C.variant, body, controls: CONTROL_SETS[0] }); n++;
    assert.deepEqual(h.corrections.filter((k) => k.rule === 'hand-collision').map((k) => k.detail), [], `level ${C.key} ${pose}`);
  }
  t.diagnostic(`${n} hands of the 6-month body with control set 0: no 'hand-collision'`);
});

// A body between 2 and 4 years (issue #222). The four bodies of the sweep skip from the newborn to the child of 6. On
// the presets of 24 to 54 months, level 3 drew HP06's thumb 3.2 to 4.0 mm into the mitten (L3_Thumb+L3_Main, both
// sexes, no controls, the pose's own grip): level 2's thumb base, which level 3 draws too, stood out of the thinner
// mitten. Level 3 narrows the base until it is inside (hands/mesh3.js, BASE); here the 24 poses at levels 1 to 3 on
// the 36-month presets, and each level-3 base corner inside the mitten.
test('a body of 3 years: no drawn overlap at levels 1 to 3, 24 poses, and level 3\'s thumb base inside the mitten (#222)', (t) => {
  let n = 0, narrowed = 0;
  for (const sex of ['male', 'female']) {
    const body = bodyOf(presetDNA({ sex, age_months: 36 }));
    for (const pose of POSES) for (const C of CONFIGS.filter((c) => c.level > 0)) {
      const h = build({ pose, side: 'right', level: C.level, mode: C.mode, variant: C.variant, body }); n++;
      assert.deepEqual(h.corrections.filter((k) => k.rule === 'hand-collision').map((k) => k.detail), [], `${sex} 36 months, level ${C.key} ${pose}`);
      if (C.level !== 3) continue;
      const S = shells(h, h.positions), main = S.find((x) => x.name === 'L3_Main'), thumb = S.find((x) => x.name === 'L3_Thumb');
      for (let i = 0; i < 3; i++) assert.ok(winding(thumb.V[i], main.V, main.T) > 0.5, `${sex} 36 months ${pose}: level 3's thumb base corner ${i} outside the mitten`);
      if (h.diagnostics.some((x) => /thumb's base narrowed/.test(x))) narrowed++;
    }
  }
  t.diagnostic(`${n} hands of the 36-month presets: no 'hand-collision'; level 3's thumb base narrowed on ${narrowed}`);
});

// ---------------------------------------------------------------- collisions

// The thumb's contacts: the poses whose contact puts the thumb against a finger or the palm. The library's solver
// lets such a pair touch by up to 2.2 mm on the reference hand (0.0022 of the scale, hands/rig.js); every other pair
// of pieces that are not joined (parent and child) may overlap by 0.3 mm on the reference hand at most.
const THUMB_CONTACTS = new Set(['thumb_over_fingers', 'thumb_ring', 'thumb_index_tips', 'tripod', 'thumb_middle_ring', 'thumb_pinky', 'thumb_palm', 'thin_plane']);
test('collisions: no finger through the palm or another finger (exact separating-axis check), 24 poses, four sizes and ages, the controls at their ends', (t) => {
  // the measure itself, on known answers: two 20 mm cubes that overlap by 2 mm read 2 mm, two 3 mm apart read -3 mm
  // (a lower bound of the gap, here exact); the sweep below measures with the same rig.convex and rig.satDepth
  const cube = (lo, e) => {
    const V = Array.from({ length: 8 }, (_, i) => [lo[0] + (i & 1 ? e : 0), lo[1] + (i & 2 ? e : 0), lo[2] + (i & 4 ? e : 0)]);
    const T = [[0, 2, 6, 4], [1, 5, 7, 3], [0, 4, 5, 1], [2, 3, 7, 6], [0, 1, 3, 2], [4, 6, 7, 5]].flatMap(([a, b, c, d]) => [[a, c, b], [a, d, c]]);
    assert.deepEqual(shellIssues([{ name: 'cube', V, T }], 0), [], 'the cube is a closed, outward shell');
    return rig.convex(V, T);
  };
  const e = 20 * MM, known = [[18 * MM, 2 * MM], [23 * MM, -3 * MM]];
  for (const [dx, want] of known) for (const dir of [[1, 0, 0], [0, 1, 0], [0, 0, 1]]) {
    const got = rig.satDepth(cube([0, 0, 0], e), cube(scl(dir, dx), e));
    assert.ok(Math.abs(got - want) < 1e-12, `two 20 mm cubes ${(dx / MM).toFixed(0)} mm apart along [${dir}]: satDepth ${(got / MM).toFixed(4)} mm, ${(want / MM).toFixed(0)} mm expected`);
  }
  let pairs = 0, worstFree = 0, worstFreeAt = '', worstContact = 0, worstContactAt = '';
  const reported = [];
  for (const it of sweep()) {
    const h = it.hands['0 A|right'], s = h.dims.length / rig.REF_LENGTH, P = H.posed(h);
    const boneOf = Object.fromEntries(h.bones.map((b, i) => [b.name, i]));
    const cv = shells(h, P).map((sh) => ({ name: sh.name, b: boneOf[sh.bone], hull: rig.convex(sh.V, sh.T) }));
    const joined = (i, j) => i === j || h.bones[i].parentIndex === j || h.bones[j].parentIndex === i;
    const contactPose = THUMB_CONTACTS.has(getPose(it.pose).contact.type);
    const left = new Set(h.corrections.filter((k) => k.rule === 'hand-collision').map((k) => k.path));
    if (left.size) reported.push(`${it.pose} (control set ${it.controlSet}): ${[...left].join(', ')}`);
    assert.ok(!left.size || it.controlSet === 1, `${it.bodyName} ${it.pose}: the solver left ${[...left].join(', ')}`);
    for (let i = 0; i < cv.length; i++) for (let j = i + 1; j < cv.length; j++) {
      if (joined(cv[i].b, cv[j].b)) continue;
      pairs++;
      const depth = rig.satDepth(cv[i].hull, cv[j].hull), where = `${it.bodyName} ${it.pose}${it.controlSet !== null ? ` (control set ${it.controlSet})` : ''} ${cv[i].name}+${cv[j].name}: ${(depth / MM).toFixed(2)} mm`;
      const thumb = /^Thumb_0[23]$/.test(cv[i].name) || /^Thumb_0[23]$/.test(cv[j].name);
      if (left.has(`${cv[i].name}+${cv[j].name}`) || left.has(`${cv[j].name}+${cv[i].name}`)) continue;   // reported, not hidden
      if (contactPose && thumb) {
        if (depth > worstContact) { worstContact = depth / s; worstContactAt = where; }
        assert.ok(depth <= 0.0022 * s, `a contact deeper than the solver allows: ${where}`);
      } else {
        if (depth > worstFree) { worstFree = depth / s; worstFreeAt = where; }
        assert.ok(depth <= 0.0003 * s, `pieces through each other: ${where}`);
      }
    }
  }
  t.diagnostic(`${pairs} pairs of pieces not joined to each other; deepest overlap of a free pair ${(worstFree / MM).toFixed(3)} mm on the reference hand (${worstFreeAt}); deepest thumb contact ${(worstContact / MM).toFixed(2)} mm on the reference hand (${worstContactAt})`);
  // the 24 poses on the four bodies are cleared; the second control set (the little finger straight and pressed
  // against the ring finger, spread -1) cannot be, and the solver says so: those pairs are left out above
  t.diagnostic(`overlaps the solver could not clear, reported as 'hand-collision': ${reported.join('; ') || 'none'}`);
  assert.ok(reported.length > 0 && reported.length <= CONTROL_POSES.length);
});

// ---------------------------------------------------------------- continuity

test('continuity: closed shells, finite coordinates, no degenerate triangle, outward, at every level', () => {
  for (const it of sweep()) for (const C of CONFIGS) for (const side of ['right', 'left']) {
    const h = it.hands[`${C.key}|${side}`], s = h.dims.length / rig.REF_LENGTH;
    assert.deepEqual(shellIssues(shells(h), 1e-10 * s * s), [], `${C.key} ${side} ${it.bodyName} ${it.pose}`);
  }
});

test('level 3: the end edge\'s depth is where the header of mesh3.js says, SHAPE.depth of the way to the back knuckles (#97)', () => {
  // the header said "the mean of the finger mass's and the knuckles'" (0.5) while the code used SHAPE.depth, 0.15
  const src = readFileSync(fileURLToPath(new URL('../hands/mesh3.js', import.meta.url)), 'utf8');
  const head = src.slice(0, src.indexOf('\nimport ')).replace(/\n\/\/\s+/g, ' ');
  assert.doesNotMatch(head, /the mean of/);
  const said = /its depth is SHAPE\.depth \(([\d.]+)\) of the way from the finger mass's end to the back knuckles/.exec(head);
  assert.ok(said, 'the header of mesh3.js says where the end edge\'s depth is');
  assert.equal(+said[1], mesh3.SHAPE.depth, 'the figure in the header is SHAPE.depth');
  // and the built corners are there: an open hand, a fist
  const d = rig.handDimensions(rig.REFERENCE_BODY, {}), bones = rig.skeleton(d), ctx = rig.makeRig(d, bones, mesh0.pieces(d, bones).bones);
  const K = mesh1._lod.level0Palm(d).knuckles;
  for (const pose of ['HP02', 'HP04']) {
    const s = rig.solveHand(ctx, getPose(pose), {}, {}), skel = rig.worldSkeleton(ctx, s.rest, s.contact);
    const E = mesh2.fingerEnds(skel, d), P = mesh3.build({ dims: d, skeleton: skel }).positions;
    for (const [i, end, knuckle] of [[6, E.radial, K[3]], [7, E.ulnar, K[2]]]) {
      const share = (P[3 * i + 2] - end[2]) / (knuckle[2] - end[2]);
      assert.ok(Math.abs(share - mesh3.SHAPE.depth) < 1e-9, `${pose} vertex ${i}: its depth ${share.toFixed(4)} of the way, not ${mesh3.SHAPE.depth}`);
    }
  }
});

test('no jump: levels 1 to 3 stay within their tolerance of level 0 for every pose (bounding box and centroid, in hand lengths)', (t) => {
  for (const C of CONFIGS.filter((x) => x.jump)) {
    let wb = 0, wbAt = '', wc = 0, wcAt = '';
    for (const it of sweep()) {
      const h0 = it.hands['0 B|right'], h = it.hands[`${C.key}|right`], L = h0.dims.length, j = levelJump(h, h0);
      const at = `${it.bodyName}${it.controlSet == null ? '' : ` controls ${it.controlSet}`} ${it.pose}`;
      // what only level 0 draws below the pivot (its connector) is not in the measure: it read 26.6 mm for levels 2 and
      // 3 in every pose of the reference hand (#185)
      assert.ok(j.e0.lo[1] >= -1e-9 && j.e.lo[1] >= -1e-9, `level ${C.key} ${at}: the measure reaches below the wrist plane`);
      if (j.bbox / L > wb) { wb = j.bbox / L; wbAt = `${at}, face ${j.face}`; }
      if (j.centroid / L > wc) { wc = j.centroid / L; wcAt = at; }
    }
    t.diagnostic(`level ${C.key}: bounding box within ${wb.toFixed(3)} L of level 0 (${wbAt}), centroid within ${wc.toFixed(3)} L (${wcAt}); tolerance ${C.jump.bbox} / ${C.jump.centroid} L (regression bounds, CONFIGS.jump; every hand of this sweep is built for its own body, at every level)`);
    assert.ok(wb <= C.jump.bbox, `level ${C.key}: bounding box ${wb.toFixed(3)} L at ${wbAt}`);
    assert.ok(wc <= C.jump.centroid, `level ${C.key}: centroid ${wc.toFixed(3)} L at ${wcAt}`);
  }
});

// ---------------------------------------------------------------- mirroring, blending, controls, grips

test('mirroring: the left hand is the right hand reflected in x, its winding flipped, its bones mirrored', () => {
  // Compared with the data itself, not with the library's mirror functions (rig.mirrorMesh, rig.mirrorPoint,
  // rig.quat.mirrorX, which buildHand itself applies): a point [x, y, z] of the right hand is [-x, y, z] on the left,
  // a rotation [q0, q1, q2, q3] is [q0, -q1, -q2, q3] (M R M with M = diag(-1, 1, 1)), and the winding is reversed().
  const reflect = (v) => [-v[0], v[1], v[2]], reflectQ = (q) => [q[0], -q[1], -q[2], q[3]];
  const qdiff = (a, b) => Math.max(...a.map((v, k) => Math.abs(v - b[k])));
  for (const it of sweep()) for (const C of CONFIGS) {
    const r = it.hands[`${C.key}|right`], l = it.hands[`${C.key}|left`], what = `${C.key} ${it.bodyName} ${it.pose}`;
    assert.equal(l.positions.length, r.positions.length, what);
    let worst = 0;
    for (let v = 0; v < r.positions.length / 3; v++) worst = Math.max(worst, len(sub(V3(l.positions, v), reflect(V3(r.positions, v)))));
    assert.equal(worst, 0, `${what}: a left vertex is ${worst} m from [-x, y, z] of the right one`);
    assert.deepEqual(Array.from(l.index), reversed(r.index), `${what}: the winding`);
    assert.equal(l.bones.length, r.bones.length, what);
    r.bones.forEach((b, i) => {
      const lb = l.bones[i];
      assert.equal(len(sub(lb.head, reflect(b.head))), 0, `${what} ${lb.name}: head`);
      assert.equal(qdiff(lb.rest, reflectQ(b.rest)), 0, `${what} ${lb.name}: rest`);
      assert.equal(qdiff(lb.bind, reflectQ(b.bind)), 0, `${what} ${lb.name}: bind`);
      assert.equal(lb.name, b.name.replace(/_R$/, '_L'));
    });
    assert.deepEqual(l.angles, r.angles, 'the same pose on both sides');
  }
});

test('blending refuses two hands whose angles, vertices or bones do not match, and never throws (#97)', () => {
  // the guard checked ok, positions, index and bones only: a hand with angles null threw in blendAngles ("Cannot
  // convert undefined or null to object"), positions of unequal lengths under one index blended into NaN with ok
  // true, and a shorter bones list threw
  const a = build({ pose: 'HP01', body: REF_HAND, level: 0 }), b = build({ pose: 'HP02', body: REF_HAND, level: 0 });
  for (const [what, x, y, code] of [['angles null', { ...a, angles: null }, b, 'TYPE'], ['angles null, second', a, { ...b, angles: null }, 'TYPE'],
    ['one vertex fewer', { ...a, positions: a.positions.slice(3) }, b, 'BLEND_INCOMPATIBLE'], ['one bone fewer', a, { ...b, bones: b.bones.slice(1) }, 'BLEND_INCOMPATIBLE'],
    ['a joint fewer', a, { ...b, angles: { ...b.angles, thumb: { ...b.angles.thumb, ip_flex_deg: undefined } } }, 'BLEND_INCOMPATIBLE'],
    ['a finger fewer', { ...a, angles: { ...a.angles, fingers: { index: a.angles.fingers.index } } }, b, 'BLEND_INCOMPATIBLE']]) {
    let r;
    assert.doesNotThrow(() => { r = H.blendHands(x, y, 0.5); }, what);
    assert.equal(r.ok, false, what); assert.equal(r.errors[0].code, code, `${what}: ${JSON.stringify(r.errors)}`);
  }
  const m = H.blendHands(a, b, 0.5);
  assert.ok(m.ok && m.positions.every(Number.isFinite), 'two built hands still blend');
});

test('blending: hands of one topology blend and meet their ends; other pairs are refused, never switched', () => {
  const body = REF_HAND;
  for (const C of CONFIGS) {
    const a = build({ pose: 'HP01', side: 'right', level: C.level, mode: C.mode, variant: C.variant, body }), b = build({ pose: 'HP04', side: 'right', level: C.level, mode: C.mode, variant: C.variant, body });
    const at = (t) => ok(H.blendHands(a, b, t), `${C.key} at ${t}`);
    const p0 = H.posed(at(0)), p1 = H.posed(at(1)), ph = H.posed(at(0.5));
    assert.ok(maxDiff(p0, H.posed(a)) < 1e-12 && maxDiff(p1, H.posed(b)) < 1e-12, `${C.key}: t = 0 and t = 1 are the two hands`);
    let between = 0; for (let i = 0; i < ph.length; i++) between = Math.max(between, Math.abs(ph[i] - (p0[i] + p1[i]) / 2));
    assert.ok(ph.every(Number.isFinite) && between < 0.5 * a.dims.length, `${C.key}: the half-way frame lies between them`);
    if (C.mode !== 'articulated') {
      // the vertices are blended: the half-way frame is the mean of the two hands, coordinate for coordinate
      assert.ok(between < 1e-12, `${C.key}: the half-way frame is ${between} m from the mean of the two hands`);
    } else {
      // mode A poses the bind mesh with its bones' rest rotations: each one half-way, in angle, along the arc between
      // the two hands' (angle(q, r): the rotation from q to r, read by atan2, exact near 0)
      const angle = (q, r) => { const d = qmul(rig.quat.conj(q), r); return 2 * Math.atan2(Math.hypot(d[0], d[1], d[2]), Math.abs(d[3])) * 180 / Math.PI; };
      at(0.5).bones.forEach((bn, i) => {
        const qa = a.bones[i].rest, qb = b.bones[i].rest, da = angle(qa, bn.rest), db = angle(bn.rest, qb), ab = angle(qa, qb);
        assert.ok(Math.abs(da - db) < 1e-9 && Math.abs(da + db - ab) < 1e-9, `${C.key} ${bn.name}: the half-way rest is ${da} degrees from the first hand's and ${db} from the second's, which are ${ab} apart`);
      });
    }
    assert.match(at(0.5).diagnostics.join(' '), /not collision-solved/);
    assert.equal(at(0.5).corrections.length, 0);
  }
  const A = build({ pose: 'HP01', side: 'right', level: 0, mode: 'articulated', body }), B1 = build({ pose: 'HP04', side: 'right', level: 1, body });
  const code = (r) => (r.ok ? 'ok' : `${r.errors[0].code} ${r.errors[0].path}`);
  assert.equal(code(H.blendHands(A, B1, 0.5)), 'BLEND_INCOMPATIBLE level');
  assert.equal(code(H.blendHands(A, build({ pose: 'HP04', side: 'left', level: 0, mode: 'articulated', body }), 0.5)), 'BLEND_INCOMPATIBLE side');
  assert.equal(code(H.blendHands(B1, build({ pose: 'HP04', side: 'right', level: 1, variant: 'budget', body }), 0.5)), 'BLEND_INCOMPATIBLE index');
  assert.equal(code(H.blendHands(A, build({ pose: 'HP04', side: 'right', level: 0, mode: 'preset', body }), 0.5)), 'BLEND_INCOMPATIBLE level');
  assert.equal(code(H.blendHands(A, A, 1.5)), 'RANGE t'); assert.equal(code(H.blendHands(A, A, NaN)), 'TYPE t');
});

test('controls: each one moves what it says, and says so; at its end it is reported at the joint limit', () => {
  const body = REF_HAND, pose = 'HP01';
  const base = build({ pose, body, level: 0, mode: 'articulated' }), A0 = base.angles;
  const sumFlex = (A, f) => A.fingers[f].mcp_flex_deg + A.fingers[f].pip_flex_deg + A.fingers[f].dip_flex_deg;
  // what a control did is said in the diagnostics, not as a correction: it is used as given (#97, option A)
  const control = (c) => { const h = build({ pose, body, level: 0, mode: 'articulated', controls: c }); return { h, A: h.angles, k: h }; };
  const said = (h, path, value, limit) => {
    const x = h.diagnostics.find((e) => e.startsWith(`control ${path} ${value}: `));
    assert.ok(x, `${path}: no diagnostic says what the control did`);
    assert.equal(/at the joint limit/.test(x), limit, `${path} ${value}: "${x}"`);
    assert.deepEqual(h.corrections.filter((e) => e.rule === 'hand-control' || e.path === path), [], `${path}: a control used as given is not a correction`);
  };
  // the finger controls: their finger only (the solver may still move a neighbour clear, and says so)
  for (const [f, v] of [['index', 1], ['index', 0.5], ['ring', -1]]) {
    const { A, k } = control({ fingers: { [f]: { curl: v } } });
    assert.ok(v > 0 ? sumFlex(A, f) > sumFlex(A0, f) + 20 : sumFlex(A, f) < sumFlex(A0, f) - 20, `curl ${v} moves the ${f} finger`);
    for (const g of ['index', 'middle', 'ring', 'pinky'].filter((x) => x !== f)) assert.equal(sumFlex(A, g), sumFlex(A0, g), `curl of the ${f} finger leaves the ${g} finger`);
    said(k, `fingers.${f}.curl`, v, v === 1);
  }
  { const { A, k } = control({ fingers: { middle: { spread: 1 } } }); assert.ok(A.fingers.middle.spread_deg > A0.fingers.middle.spread_deg + 5); said(k, 'fingers.middle.spread', 1, true); }
  { const { A, k } = control({ fingers: { index: { spread: -0.5 } } }); assert.ok(A.fingers.index.spread_deg < A0.fingers.index.spread_deg - 2); said(k, 'fingers.index.spread', -0.5, false); }
  { const { A, k } = control({ fingers: { ring: { twist: -1 } } }); assert.equal(A.fingers.ring.twist_deg, -rig.TWIST_DEG); said(k, 'fingers.ring.twist', -1, true); }
  { const { A, k } = control({ thumb: { flexion: 1 } }); for (const j of ['cmc_flex_deg', 'mcp_flex_deg', 'ip_flex_deg']) assert.ok(A.thumb[j] > A0.thumb[j] + 10, j); said(k, 'thumb.flexion', 1, true); }
  { const { A, k } = control({ thumb: { abduction: -1 } }); assert.ok(A.thumb.abduction_deg < A0.thumb.abduction_deg - 20); said(k, 'thumb.abduction', -1, true); }
  { const { A, k } = control({ thumb: { opposition: 1 } }); assert.equal(A.thumb.opposition_deg, rig.LIMITS.thumb.opposition[1]); said(k, 'thumb.opposition', 1, true); }
  { const { A, k } = control({ thumb: { opposition: 0.4 } }); assert.ok(A.thumb.opposition_deg > A0.thumb.opposition_deg + 10); said(k, 'thumb.opposition', 0.4, false); }
  // the dimension controls: 0.5 is neutral, 0 and 1 the ends (a span of 15 per cent each way, a proposal)
  const span = 1 + rig.CONTROL_SPAN, head = (h, a) => h.bones.find((x) => x.name === a + '_R').head, headDist = (h, a, b) => len(sub(head(h, a), head(h, b)));
  const across = (h) => head(h, 'Index_01')[0] - head(h, 'Pinky_01')[0];   // the knuckles' span across the palm
  const width = (h, piece) => { const pc = h.pieces.find((p) => p.name === piece), xs = []; for (let v = pc.firstVertex; v < pc.firstVertex + pc.vertices; v++) xs.push(h.positions[3 * v]); return Math.max(...xs) - Math.min(...xs); };
  { const h = build({ pose, body, level: 0, mode: 'articulated', controls: { size: 1 } }); assert.ok(Math.abs(h.dims.length - rig.REF_LENGTH * span) < 1e-12); assert.deepEqual(h.dims.ring, REF_HAND.ring); assert.match(h.diagnostics.join(' '), /size 1: hand length/); }
  { const h = build({ pose, body, level: 0, mode: 'articulated', controls: { size: 0 } }); assert.ok(Math.abs(h.dims.length - rig.REF_LENGTH * (1 - rig.CONTROL_SPAN)) < 1e-12); }
  { const h = build({ pose, body, level: 0, mode: 'articulated', controls: { palm_width: 1 } }); assert.ok(Math.abs(across(h) / across(base) - span) < 1e-9, `palm width: x${(across(h) / across(base)).toFixed(4)}`); }
  { const h = build({ pose, body, level: 0, mode: 'articulated', controls: { finger_length: 1 } }); assert.ok(Math.abs(headDist(h, 'Middle_02', 'Middle_03') / headDist(base, 'Middle_02', 'Middle_03') - span) < 1e-9, 'finger length'); }
  { const h = build({ pose, body, level: 0, mode: 'articulated', controls: { finger_thickness: 0 } }); assert.ok(width(h, 'Middle_02') < width(base, 'Middle_02') * 0.9, 'finger thickness'); }
  { const h = build({ pose, body, level: 0, mode: 'articulated', controls: { fingers: { index: { length: 1, thickness: 1 } } } });
    assert.ok(Math.abs(headDist(h, 'Index_02', 'Index_03') / headDist(base, 'Index_02', 'Index_03') - span) < 1e-9, 'the index alone is longer');
    assert.ok(Math.abs(headDist(h, 'Middle_02', 'Middle_03') - headDist(base, 'Middle_02', 'Middle_03')) < 1e-12, 'the middle finger is not');
    assert.ok(width(h, 'Index_02') > width(base, 'Index_02') * 1.05, 'the index alone is thicker'); }
  // outside the range: refused, never clamped
  for (const c of [{ size: 1.2 }, { fingers: { index: { curl: 1.01 } } }, { thumb: { opposition: -2 } }]) assert.equal(H.buildHand({ pose, body, controls: c }).errors[0].code, 'RANGE');
});

test('a finger width cut to the room the palm leaves is a correction, not only a diagnostic (hand-finger-width, #97)', () => {
  // the cut was said in the diagnostics only, against "nothing silent": at finger_thickness 1 on the reference hand
  // the index (19.0 mm) and the middle finger (19.6 mm) are cut to 18.9 mm
  const h = build({ pose: 'HP01', body: REF_HAND, level: 2, controls: { finger_thickness: 1 } });
  const cut = h.corrections.filter((k) => k.rule === 'hand-finger-width');
  assert.deepEqual(cut.map((k) => k.path), ['fingers.index.thickness', 'fingers.middle.thickness'], JSON.stringify(h.corrections));
  for (const k of cut) {
    assert.ok(typeof k.asked === 'number' && typeof k.used === 'number' && k.used < k.asked, JSON.stringify(k));   // metres
    const said = k.detail.match(/: ([\d.]+) mm would leave no gap at a palm [\d.]+ mm wide; limited to ([\d.]+) mm/);
    assert.ok(said, k.detail);
    assert.equal((k.asked * 1000).toFixed(1), said[1]); assert.equal((k.used * 1000).toFixed(1), said[2]);
    assert.ok(h.diagnostics.includes(k.detail), 'and still said in the diagnostics');
  }
  assert.deepEqual(build({ pose: 'HP01', body: REF_HAND, level: 2 }).corrections.filter((k) => k.rule === 'hand-finger-width'), [], 'nothing cut at neutral');
  // on a character: under its side's channel
  const c = make(dnaFromId('F_H05_C04'), { hands: { finger_thickness: 1, left: { pose: 'HP01' }, right: { pose: 'HP01' } } });
  const on = c.corrections.filter((k) => k.rule === 'hand-finger-width').map((k) => k.channel);
  assert.deepEqual(on, ['hands.left.fingers.middle.thickness', 'hands.right.fingers.middle.thickness']);   // her index fits
});

test('grips: the object\'s radius, shape and orientation change the grip, and an absolute radius stays absolute', () => {
  const body = REF_HAND, curl = (h) => ['middle', 'ring', 'pinky'].reduce((s, f) => s + h.angles.fingers[f].pip_flex_deg + h.angles.fingers[f].dip_flex_deg + h.angles.fingers[f].mcp_flex_deg, 0);
  const at = (grip) => ok(H.buildHand({ pose: 'HP06', body, level: 0, mode: 'articulated', grip }), JSON.stringify(grip));
  const r = [0.012, 0.02, 0.03].map((R) => at({ grip_radius_m: R }));
  r.forEach((h, i) => { assert.equal(h.contact.radius, [0.012, 0.02, 0.03][i]); assert.equal(h.contact.shape, 'cylinder'); });
  assert.ok(curl(r[0]) > curl(r[1]) && curl(r[1]) > curl(r[2]), `a larger object curls the fingers less: ${r.map(curl).map((x) => x.toFixed(0)).join(' > ')}`);
  const sphere = at({ object: { shape: 'sphere', orientation_deg: null } });
  assert.equal(sphere.contact.shape, 'sphere'); assert.match(sphere.diagnostics.join(' '), /object shape sphere/);
  const tilted = at({ object: { shape: null, orientation_deg: 30 } });
  assert.equal(tilted.contact.tilt_deg, 30); assert.notDeepEqual(tilted.angles, at({}).angles);
  // a radius on a pose that holds nothing is ignored and said
  const none = ok(H.buildHand({ pose: 'HP10', body, level: 0, grip: { grip_radius_m: 0.02 } }), 'HP10');
  assert.ok(none.corrections.some((k) => k.rule === 'hand-grip-ignored' && k.path === 'grip_radius_m'));
  // through the generator: the same 20 mm on another body, at level 0 and at level 1: both are built for that body
  // (buildHand on the body the character gives), so the radius given is the radius held
  for (const level of [0, 1]) {
    const c = make(WOMAN, { hands: { level, left: { pose: 'HP01' }, right: { pose: 'HP06', grip_radius_m: 0.02 } } });
    assert.ok(Math.abs(c.hands.right.contact.radius - 0.02) < 1e-12, `level ${level}: ${c.hands.right.contact.radius}`);
  }
});

// ---------------------------------------------------------------- the rules of a body: age, sex, limits, grips, contacts

test('a child\'s hand is not an adult\'s scaled down, and the female preset\'s is not the male\'s: the factors on the dimensions and on the mesh, and said', () => {
  const L = rig.REF_LENGTH, ring = { ...rig.REF_RING }, A = rig.AGE_FACTORS, S = rig.SEX_FACTORS, P = rig.PROPORTIONS;
  const dimsOf = (months, fem = 0) => rig.handDimensions({ length: L, ring, months, fem, fat: 0 });
  const adult = dimsOf(360), baby = dimsOf(0), woman = dimsOf(360, 1);
  const near = (a, b, what) => assert.ok(Math.abs(a - b) < 1e-12, `${what}: ${a} against ${b}`);
  const sum = (xs) => xs.reduce((a, b) => a + b, 0);
  // the newborn (child weight 1): every factor of rig.AGE_FACTORS, the hand's length kept (the palm takes the rest)
  assert.equal(baby.factors.childWeight, 1); assert.equal(dimsOf(168).factors.childWeight, 0);
  const share = 1 - P.knuckleY.middle, palmScale = (fl) => L / (P.knuckleY.middle + share * fl), k = palmScale(A.fingerLength) / palmScale(1);
  near(baby.W / adult.W, A.palmWidth, 'palm width');
  near(baby.Tk / adult.Tk, A.palmThickness, 'palm thickness');
  for (const f of rig.FINGERS) near(baby.fingers[f].ht / adult.fingers[f].ht, A.fingerThickness, `${f} thickness (its depth: a width may be limited by the gaps)`);
  near(sum(baby.fingers.middle.len) / sum(adult.fingers.middle.len), A.fingerLength * k, 'middle finger length');
  near(baby.thumb.len[0] / adult.thumb.len[0], A.thumbLength * k, 'thumb metacarpal');
  near(baby.tipLength, L, 'the newborn\'s middle fingertip at the hand length'); near(adult.tipLength, L, 'the adult\'s');
  // the female preset at full weight: rig.SEX_FACTORS
  near(woman.W / adult.W, S.palmWidth, 'female palm width');
  for (const f of rig.FINGERS) near(woman.fingers[f].ht / adult.fingers[f].ht, S.fingerThickness, `female ${f} thickness`);
  assert.match(baby.notes.join(' '), /age 0 months: child factors at weight 1\.00/);
  assert.match(woman.notes.join(' '), /female preset weight 1\.00/);
  assert.deepEqual(adult.notes, []);
  // on the mesh: the knuckles' span across the palm is the palm width's (index to little finger: three spacings)
  const span = (h) => { const x = (n) => h.bones.find((b) => b.name === n + '_R').head[0]; return x('Index_01') - x('Pinky_01'); };
  const at = (months, fem = 0) => build({ pose: 'HP01', level: 0, mode: 'articulated', body: { length: L, ring, months, fem, fat: 0 } });
  near(span(at(0)) / span(at(360)), A.palmWidth, 'the newborn\'s knuckles');
  near(span(at(360, 1)) / span(at(360)), S.palmWidth, 'the woman\'s knuckles');
  // the claim itself, apart from the tables it is built from: at one hand length the newborn's palm is wider and its
  // middle finger shorter than the adult's, the female preset's palm narrower than the male's, and neither hand is the
  // other vertex for vertex (measured 2026-11-28: x1.12, x0.919, x0.96; 9.6 mm and 1.9 mm in the farthest coordinate)
  const ratio = (x, y) => x / y, middle = (d) => sum(d.fingers.middle.len);
  assert.ok(ratio(baby.W, adult.W) > 1.05, `the newborn's palm is ${ratio(baby.W, adult.W).toFixed(3)} of the adult's width`);
  assert.ok(ratio(middle(baby), middle(adult)) < 0.97, `the newborn's middle finger is ${ratio(middle(baby), middle(adult)).toFixed(3)} of the adult's length`);
  assert.ok(ratio(woman.W, adult.W) < 0.99, `the female preset's palm is ${ratio(woman.W, adult.W).toFixed(3)} of the male's width`);
  assert.ok(maxDiff(at(0).positions, at(360).positions) > 1 * MM, 'the newborn\'s hand is not the adult\'s');
  assert.ok(maxDiff(at(360, 1).positions, at(360).positions) > 0.5 * MM, 'the female preset\'s hand is not the male\'s');
  // through the generator: a newborn's hand says so
  assert.match(make(presetDNA({ sex: 'female', age_months: 0 })).hands.right.diagnostics.join(' '), /child factors at weight 1\.00/);
});

test('the ages sheet of tools/hand_sheets.mjs is written, each hand on the body generate() gave it', (t) => {
  // the sheet once took a body of its own: two keys the library refuses (no hand built, the sheet not written) and the
  // arms' fat level, 8 to 14 times the share the generator gives the hand (#94)
  const out = mkdtempSync(join(tmpdir(), 'hand-sheets-'));
  t.after(() => rmSync(out, { recursive: true, force: true }));
  const tool = fileURLToPath(new URL('../tools/hand_sheets.mjs', import.meta.url));
  const run = spawnSync(process.execPath, [tool, out, '--only', 'ages'], { encoding: 'utf8' });
  assert.equal(run.status, 0, `hand_sheets.mjs --only ages exited ${run.status}: ${run.stderr.split('\n')[0]}`);
  const file = join(out, 'hand_ages.svg');
  assert.ok(existsSync(file), 'hand_ages.svg was not written');
  const svg = readFileSync(file, 'utf8');
  assert.doesNotMatch(svg, /UNKNOWN_KEY|THROWN/, 'a hand of the sheet was not built');
  // the six bodies of the sheet: what each card says is the body the generator gave the hand
  const SHEET_BODIES = [['male', 0], ['female', 72], ['male', 180], ['female', 360], ['male', 360], ['male', 960]];
  for (const [sex, months] of SHEET_BODIES) {
    const body = make(presetDNA({ sex, age_months: months })).hands.right.body, f = rig.handDimensions(body).factors;
    const card = `${sex}, ${months} months, fem ${body.fem.toFixed(2)}, arm fat ${body.fat.toFixed(3)}`;
    assert.ok(svg.includes(`>${card}<`), `the sheet does not say "${card}"`);
    const palmK = f.age.palmThickness * f.fat.palmThickness;   // the fat's share is in here
    const palm = `palm thickness x${palmK.toFixed(3)}, thumb length x${f.age.thumbLength.toFixed(3)}`;
    assert.ok(svg.includes(`>${palm}<`), `${sex} ${months}: the sheet does not say "${palm}"`);
  }
});

test('tools/hand_sheets.mjs refuses a folder inside the repository whatever its name, and the main checkout from a worktree (#97)', async (t) => {
  // the check was !relative(repo, target).startsWith('..'), which let a folder named '..sheets' in, and the repository
  // was the first folder up with a .git, which from a worktree kept in the main checkout is the worktree alone
  const sheets = await import('../tools/hand_sheets.mjs');
  assert.equal(typeof sheets.insideOf, 'function', 'tools/hand_sheets.mjs exports insideOf');
  for (const [path, inside] of [['/r/repo', true], ['/r/repo/sheets', true], ['/r/repo/..sheets', true], ['/r/repo/...x/y', true],
    ['/r/repo/a/../..sheets', true], ['/r', false], ['/r/other', false], ['/r/repo-2/sheets', false], ['/r/repo/../other', false]]) {
    assert.equal(sheets.insideOf('/r/repo', path), inside, `${path} inside /r/repo`);
  }
  // a worktree kept inside the main checkout, as .claude/worktrees/<name> is
  const tmp = realpathSync(mkdtempSync(join(tmpdir(), 'hand-sheets-roots-')));
  t.after(() => rmSync(tmp, { recursive: true, force: true }));
  const main = join(tmp, 'main'), wt = join(main, 'worktrees', 'w'), meta = join(main, '.git', 'worktrees', 'w');
  mkdirSync(meta, { recursive: true }); mkdirSync(join(wt, 'tools'), { recursive: true });
  writeFileSync(join(meta, 'commondir'), '../..\n');
  writeFileSync(join(wt, '.git'), `gitdir: ${meta}\n`);
  assert.deepEqual(sheets.repositoryRoots(join(wt, 'tools')), [wt, main], 'a worktree and its main checkout');
  assert.deepEqual(sheets.repositoryRoots(join(main, 'tools')), [main], 'the main checkout');
  assert.deepEqual(sheets.repositoryRoots(join(tmp, 'elsewhere')), [], 'no repository');
  // the tool itself: a folder of this repository named '..something' is refused and not created
  const tool = fileURLToPath(new URL('../tools/hand_sheets.mjs', import.meta.url));
  const [repo] = sheets.repositoryRoots(dirname(tool)), target = join(repo, `..hand-sheets-test-${process.pid}`);
  t.after(() => rmSync(target, { recursive: true, force: true }));
  const run = spawnSync(process.execPath, [tool, target, '--only', 'bones'], { encoding: 'utf8' });
  assert.equal(run.status, 1, `exit ${run.status}: ${run.stdout.split('\n')[0]}`);
  assert.match(run.stderr, /refused: .* is inside the repository/);
  assert.ok(!existsSync(target), `${target} was created`);
});

test('tools/hand_sheets.mjs says a hand it could not build and a sheet that throws, each by its sheet\'s name, in its exit status too (#97)', async (t) => {
  // a refused hand was drawn as red text in its cell only (one cell drew nothing) and the exit status was 0; a poses
  // sheet that threw was said as "FAILED :", its job an arrow function with no name
  const sheets = await import('../tools/hand_sheets.mjs');
  assert.equal(typeof sheets.runJobs, 'function', 'tools/hand_sheets.mjs exports runJobs');
  const out = mkdtempSync(join(tmpdir(), 'hand-sheets-jobs-'));
  t.after(() => rmSync(out, { recursive: true, force: true }));
  const said = { log: [], error: [] }, log = { log: (s) => said.log.push(s), error: (s) => said.error.push(s) };
  const sheet = (name) => ({ name, w: 1, h: 1, backPx: 0, svg: () => '<svg xmlns="http://www.w3.org/2000/svg"/>' });
  const fine = { name: 'a fine sheet', run: () => { assert.equal(sheets.hand({ pose: 'HP01', level: 2 }).ok, true); return sheet('fine'); } };
  assert.equal(sheets.runJobs([fine], out, log), 0, 'a sheet whose hands are built');
  assert.deepEqual(said.error, []);
  const refused = { name: 'a sheet with a refused hand', run: () => { assert.equal(sheets.hand({ pose: 'HP25', level: 2 }).ok, false); return sheet('refused'); } };
  const thrown = { name: 'poses level 9', run: () => { throw new Error('a sheet that throws'); } };
  assert.equal(sheets.runJobs([refused, fine, thrown], out, log), 1, 'a refused hand and a sheet that throws');
  assert.ok(existsSync(join(out, 'hand_refused.svg')), 'the sheet with a refused hand is still written');
  assert.equal(said.error.length, 2, said.error.join('\n'));
  assert.match(said.error[0], /^NOT BUILT in a sheet with a refused hand: HP25 level 2: \w+: /);
  assert.match(said.error[1], /^FAILED poses level 9: Error: a sheet that throws/);
  assert.match(said.log.at(-1), /1 failed, 1 hand\(s\) not built$/);
});

// the joints of a built hand against rig.LIMITS, [] when every one is within
function pastLimits(A) {
  const L = rig.LIMITS, out = [];
  const check = (name, v, [lo, hi]) => { if (!(v >= lo - 1e-9 && v <= hi + 1e-9)) out.push(`${name} ${v} outside ${lo}..${hi}`); };
  for (const f of rig.FINGERS) {
    const a = A.fingers[f];
    check(`${f}.mcp`, a.mcp_flex_deg, L.mcp); check(`${f}.pip`, a.pip_flex_deg, L.pip); check(`${f}.dip`, a.dip_flex_deg, L.dip);
    check(`${f}.spread`, a.spread_deg, L.spread[f]); check(`${f}.twist`, a.twist_deg, L.twist);
  }
  const t = A.thumb, T = L.thumb;
  check('thumb.cmc', t.cmc_flex_deg, T.cmc); check('thumb.mcp', t.mcp_flex_deg, T.mcp); check('thumb.ip', t.ip_flex_deg, T.ip);
  check('thumb.opposition', t.opposition_deg, T.opposition); check('thumb.abduction', t.abduction_deg, T.abduction); check('thumb.twist', t.twist_deg, T.twist);
  return out;
}
const GRIP_POSES = POSES.filter((id) => ['cradle', 'cylinder', 'handle', 'hook', 'plane', 'box', 'sphere', 'thin_plane'].includes(getPose(id).contact.type));

test('every solved joint is within its limit: the sweep, and strong grips on small, large, round and flat objects', (t) => {
  let n = 0;
  for (const it of sweep()) { assert.deepEqual(pastLimits(it.hands['0 A|right'].angles), [], `${it.bodyName} ${it.pose} (control set ${it.controlSet})`); n++; }
  // a grip curls the fingers by a factor of the pose's own curl: the factor stops at the joint limits
  const grips = [{ grip_radius_m: 0.006, grip_strength: 1 }, { grip_radius_m: 0.06, grip_strength: 0 }, { object: { shape: 'sphere', orientation_deg: 45 }, grip_strength: 1 }];
  for (const pose of GRIP_POSES) for (const g of grips) {
    const h = build({ pose, body: REF_HAND, level: 2, grip: { ...G0, ...g } }); n++;
    assert.deepEqual(pastLimits(h.angles), [], `${pose} ${JSON.stringify(g)}`);
  }
  t.diagnostic(`${n} hands: every finger and thumb joint within rig.LIMITS; grip poses ${GRIP_POSES.join(', ')}`);
});

// Every finger a pose authors as folded rests its tip on the palm, on every body, and is said folded (hand-folded).
// A newborn's little finger is in the palm at its fold: it opens to the last clear curl below the fold (issue #78),
// where it was opened to the first contact from the open hand (x0.414 at birth, x1.007 at 36 months).
test('folded fingers close until the fingertip rests on the palm, and say so (hand-folded)', (t) => {
  const folded = { HP04: ['index', 'middle', 'ring', 'pinky'], HP14: ['index', 'middle', 'ring', 'pinky'], HP07: ['ring', 'pinky'], HP22: ['middle', 'ring'], HP23: ['pinky'] };
  const rows = BODIES().map((B) => ({ name: B.name, listed: 0, lo: Infinity, hi: 0 }));
  let worst = 0, at = '';
  for (const [pose, fingers] of Object.entries(folded)) for (const [i, B] of BODIES().entries()) {
    const h = build({ pose, body: B.body, level: 0, mode: 'articulated' }), s = h.dims.length / rig.REF_LENGTH;
    const closed = h.corrections.filter((k) => k.rule === 'hand-folded');
    assert.deepEqual(closed.map((k) => k.path), fingers.map((f) => `fingers.${f}`), `${B.name} ${pose}`);
    const sh = shells(h), palm = sh.find((x) => x.name === 'Hand');
    for (const f of fingers) {
      const tip = sh.find((x) => x.name === `${f[0].toUpperCase()}${f.slice(1)}_03`);
      const gap = Math.min(...tip.V.map((v) => meshDist(v, palm.V, palm.T))) / s, used = closed.find((k) => k.path === `fingers.${f}`).used;
      rows[i].listed++; rows[i].lo = Math.min(rows[i].lo, used); rows[i].hi = Math.max(rows[i].hi, used);
      if (gap > worst) { worst = gap; at = `${B.name} ${pose} ${f}`; }
      assert.ok(gap <= 1.5 * MM, `${B.name} ${pose} ${f}: the fingertip ${(gap / MM).toFixed(2)} mm off the palm (reference hand)`);
    }
  }
  t.diagnostic(`hand-folded said for every finger listed: ${rows.map((r) => `${r.name} ${r.listed}, x${r.lo.toFixed(3)} to x${r.hi.toFixed(3)}`).join('; ')}`);
  t.diagnostic(`folded fingertips: the farthest ${(worst / MM).toFixed(2)} mm from the palm on the reference hand (${at}); bound 1.5 mm (a regression bound: measured on the sweep's four bodies)`);
});

// A fist on the generator's presets from birth to adult: the little finger rests on the palm at every age, with no
// jump (issue #78: x0.494 at 24 months, x1.007 at 36, before the fix), and with finger_length 0 on a child of 6 and
// on the adult.
test('a fist rests its little finger on the palm at every age, with no jump between ages', (t) => {
  const ages = [0, 6, 12, 24, 30, 36, 72, 360], rows = [];
  let prev = null, step = 0;
  for (const m of ages) {
    const h = build({ pose: 'HP04', body: bodyOf(presetDNA({ sex: 'male', age_months: m })), level: 2 });
    const k = h.corrections.filter((x) => x.path === 'fingers.pinky' && x.rule === 'hand-folded');
    assert.equal(k.length, 1, `HP04 at ${m} months: the little finger is not said folded: ${JSON.stringify(h.corrections.filter((x) => x.path === 'fingers.pinky'))}`);
    if (prev !== null) step = Math.max(step, Math.abs(k[0].used - prev));
    prev = k[0].used; rows.push(`${m} x${k[0].used}`);
  }
  assert.ok(step <= 0.05, `the little finger's fold changes by x${step.toFixed(3)} between two ages sampled; bound 0.05`);
  for (const m of [72, 360]) {
    const h = build({ pose: 'HP04', body: bodyOf(presetDNA({ sex: 'male', age_months: m })), level: 2, controls: { finger_length: 0 } });
    assert.deepEqual(h.corrections.filter((x) => x.rule === 'hand-folded').map((x) => x.path), rig.FINGERS.map((f) => `fingers.${f}`), `HP04 with finger_length 0 at ${m} months`);
  }
  t.diagnostic(`HP04, the little finger's fold by age in months: ${rows.join(', ')}; the largest change between two ages sampled x${step.toFixed(3)} (bound 0.05)`);
});

// A fist's little finger with finger_length 0 on a newborn and on a child of 12 months (issue #151, the operator's
// decision there: accept the overlap): its middle phalanx is in the palm at every curl, so no curl is clear. It rests
// its distal phalanx on the palm with the middle phalanx's overlap allowed up to rig.FOLDED_OVERLAP_MAX (on the
// reference hand, scaled with the hand) and said (hand-folded-overlap), where it was opened all the way (x0 at birth,
// x0.184 at 12 months). No overlap is left as a collision at any level, and no hand of the sweep (the 24 poses on the
// four bodies, the control sets) needs the allowance.
test('a folded finger that cannot rest on the palm without its middle phalanx in it closes anyway, the overlap allowed and said', (t) => {
  const rows = [];
  for (const m of [0, 12]) for (const pose of ['HP04', 'HP23']) for (const level of [0, 1]) {
    const h = build({ pose, body: bodyOf(presetDNA({ sex: 'male', age_months: m })), level, controls: { finger_length: 0 } }), s = h.dims.length / rig.REF_LENGTH, where = `${pose} at ${m} months, finger_length 0, level ${level}`;
    const of = (rule) => h.corrections.filter((k) => k.rule === rule && k.path === 'fingers.pinky');
    assert.equal(of('hand-folded').length, 1, `${where}: the little finger is not said folded: ${JSON.stringify(h.corrections.filter((k) => k.path === 'fingers.pinky'))}`);
    assert.ok(of('hand-folded')[0].used > 0.9, `${where}: the little finger folded only to x${of('hand-folded')[0].used}`);
    const o = of('hand-folded-overlap');
    assert.equal(o.length, 1, `${where}: the overlap allowed is not said`);
    assert.ok(o[0].used > 0 && o[0].used <= rig.FOLDED_OVERLAP_MAX * s + 1e-12, `${where}: overlap ${o[0].used} m, allowed ${rig.FOLDED_OVERLAP_MAX * s}`);
    assert.deepEqual(h.corrections.filter((k) => k.rule === 'hand-collision' || k.rule === 'hand-collision-margin').map((k) => k.path), [], `${where}: an overlap left or the margin raised`);
    if (level === 0) rows.push(`${pose} ${m} months x${of('hand-folded')[0].used}, the middle phalanx ${(o[0].used / s / MM).toFixed(2)} mm into the palm`);
  }
  const used = sweep().filter((it) => Object.values(it.hands).some((h) => h.corrections.some((k) => k.rule === 'hand-folded-overlap'))).map((it) => `${it.bodyName} ${it.pose}`);
  assert.deepEqual(used, [], 'a hand of the sweep needs the folded overlap');
  t.diagnostic(`${rows.join('; ')} (reference hand's scale; allowed ${(rig.FOLDED_OVERLAP_MAX / MM).toFixed(2)} mm)`);
});

// A folded finger whose joints all reach their limits before its tip meets the palm (issue #81): HP01 with the little
// finger, or the index, authored at MCP 70, PIP 85 and a straight distal phalanx, spread to its limit away from the
// hand. It is closed to its limits and said to have stopped there (hand-joint-limit, with the factor at which every
// joint it curls is at its limit), never said to rest on the palm (hand-folded, x3.00 before the fix). How far its
// distal piece is from the palm is printed, not bound: the solver's capsules stop short of the palm there.
test('a folded finger stopped by its joint limits before the palm is said to stop there, not to rest on the palm', (t) => {
  const rows = [];
  for (const [fn, spread] of [['pinky', -20], ['index', 20]]) {
    const pose = clone(getPose('HP01')); pose.id = `HP01 ${fn} folded straight`;
    Object.assign(pose.fingers[fn], { mcp_flex_deg: 70, pip_flex_deg: 85, dip_flex_deg: 0, spread_deg: spread });
    const h = build({ pose, body: REF_HAND, level: 0, mode: 'articulated' }), a = h.angles.fingers[fn], where = `${fn} at 70/85/0, spread ${spread}`;
    const of = (rule) => h.corrections.filter((k) => k.rule === rule && k.path === `fingers.${fn}`);
    assert.deepEqual(of('hand-folded'), [], `${where}: said to rest on the palm`);
    const lim = of('hand-joint-limit');
    assert.equal(lim.length, 1, `${where}: the stop on the joint limits is not said: ${JSON.stringify(h.corrections)}`);
    assert.deepEqual([a.mcp_flex_deg, a.pip_flex_deg, a.dip_flex_deg], [rig.LIMITS.mcp[1], rig.LIMITS.pip[1], 0], `${where}: not at its limits`);
    assert.ok(Math.abs(lim[0].used - Math.max(rig.LIMITS.mcp[1] / 70, rig.LIMITS.pip[1] / 85)) < 1e-3, `${where}: used ${lim[0].used} is not the factor at which every joint it curls is at its limit`);
    const sh = shells(h), palm = sh.find((x) => x.name === 'Hand'), tip = sh.find((x) => x.name === `${fn[0].toUpperCase()}${fn.slice(1)}_03`);
    const gap = Math.min(...tip.V.map((v) => meshDist(v, palm.V, palm.T)));
    rows.push(`${where}: x${lim[0].used}, MCP ${a.mcp_flex_deg} PIP ${a.pip_flex_deg}, the distal piece ${(gap / MM).toFixed(2)} mm from the palm`);
  }
  t.diagnostic(rows.join('; '));
});

test('a pose\'s own grip radius scales with the hand; a radius given is absolute', () => {
  for (const B of BODIES()) for (const pose of ['HP06', 'HP09', 'HP20']) {
    const own = getPose(pose).contact.radius_m, h = build({ pose, body: B.body, level: 2 });
    assert.ok(Math.abs(h.contact.radius - own * h.dims.length / rig.REF_LENGTH) < 1e-12, `${B.name} ${pose}: ${h.contact.radius} for ${own} on the reference hand`);
    assert.equal(build({ pose, body: B.body, level: 2, grip: { ...G0, grip_radius_m: 0.02 } }).contact.radius, 0.02);
  }
});

test('the finger controls move their finger only: curl, spread and twist on the bones, the other fingers left where they were', (t) => {
  const body = REF_HAND, pose = 'HP01', base = build({ pose, body, level: 0, mode: 'articulated' }), P0 = H.posed(base);
  const moved = (h) => { const P = H.posed(h), out = {}; for (const pc of h.pieces) { let m = 0; for (let v = pc.firstVertex; v < pc.firstVertex + pc.vertices; v++) m = Math.max(m, len(sub(V3(P, v), V3(P0, v)))); out[pc.name] = m; } return out; };
  const rows = [];
  // the middle finger is spread toward the ring finger twice: 1 reaches it (the solver parts the two), 0.25 does not
  for (const [f, c] of [['ring', { twist: -1 }], ['pinky', { twist: 1 }], ['middle', { spread: 1 }], ['middle', { spread: 0.25 }], ['index', { spread: -0.5 }], ['index', { curl: 1 }]]) {
    const h = build({ pose, body, level: 0, mode: 'articulated', controls: { fingers: { [f]: c } } }), m = moved(h);
    const own = Object.keys(m).filter((n) => n.toLowerCase().startsWith(f));
    // the solver may move a neighbour clear, and says so (hand-finger-spread, on a path that names both fingers:
    // fingers.middle+ring; hand-collision-margin): only those
    const said = new Set(h.corrections.filter((k) => k.rule !== 'hand-control').flatMap((k) => (k.path.startsWith('fingers.') ? k.path.split('.')[1].split('+') : [k.path.split('.')[0]])));
    for (const o of own) assert.ok(m[o] > 0.2 * MM, `${f} ${JSON.stringify(c)}: ${o} moved ${(m[o] / MM).toFixed(2)} mm`);
    assert.ok(Math.max(...own.map((o) => m[o])) > 1 * MM, `${f} ${JSON.stringify(c)} moves its finger`);
    for (const [n, d] of Object.entries(m)) {
      if (own.includes(n)) continue;
      const digit = n.split('_')[0].toLowerCase();
      if (said.has(digit)) continue;
      assert.ok(d < 1e-9, `${f} ${JSON.stringify(c)} moved ${n} by ${(d / MM).toFixed(3)} mm`);
    }
    // a neighbour the solver moved clear moved as the solver says, and no more: hand-finger-spread names the two
    // neighbouring fingers it parted and opens the spread of each by half of `used` (the degrees in all), the first
    // toward the index finger, the second toward the little finger; no other angle of theirs changes
    for (const k of h.corrections.filter((x) => x.rule === 'hand-finger-spread')) {
      const pair = k.path.split('.')[1].split('+'), i = rig.FINGERS.indexOf(pair[0]);
      assert.ok(pair.length === 2 && i >= 0 && pair[1] === rig.FINGERS[i + 1], `${f} ${JSON.stringify(c)}: hand-finger-spread on ${k.path} does not name two neighbouring fingers`);
      for (const [j, x] of pair.entries()) {
        if (x === f) continue;
        const a1 = h.angles.fingers[x], a0 = base.angles.fingers[x], turn = a1.spread_deg - a0.spread_deg;
        assert.deepEqual({ ...a1, spread_deg: a0.spread_deg }, a0, `${f} ${JSON.stringify(c)}: the solver says it opened the spread of ${x}, and another of its angles changed`);
        assert.ok(Math.abs(turn - (j ? 0.5 : -0.5) * k.used) < 1e-9, `${f} ${JSON.stringify(c)}: the spread of ${x} changed by ${turn} deg, the solver says it opened ${k.used} deg in all (${k.used / 2} a finger)`);
      }
    }
    const also = [...said].filter((x) => x !== f);
    rows.push(`${f} ${JSON.stringify(c)}: its tip ${(Math.max(...own.map((o) => m[o])) / MM).toFixed(1)} mm${also.length ? `, the solver also moved ${also.join(', ')} (said)` : ''}`);
  }
  t.diagnostic(rows.join('; '));
});

// The pass that parts neighbouring fingers (hands/rig.js limitFingers) takes the three pairs again until none moves,
// and says each pair once, from the spreads before and after (issue #88). A finger pushed from both sides (the index
// and the ring turned toward the middle) is cleared: the hand comes back with no overlap, and given back as the pose it
// comes back the same. On the fist, the index and the middle spread to the limits that would part them change no
// angle: no opening is said, and that the pair still overlaps is.
test('neighbouring fingers parted: every pair taken again until none moves, each said once with the angles it returns', (t) => {
  const spreads = (h) => rig.FINGERS.map((f) => h.angles.fingers[f].spread_deg);
  const said = (h) => h.corrections.filter((k) => k.rule === 'hand-finger-spread');
  const checkSaid = (h, what) => {
    for (const k of said(h)) {
      const [a, b] = k.path.split('.')[1].split('+'), m = k.detail.match(/\(([a-z]+) (-?[\d.]+)->(-?[\d.]+), ([a-z]+) (-?[\d.]+)->(-?[\d.]+)\)/);
      assert.ok(m && m[1] === a && m[4] === b, `${what}: ${k.detail}`);
      const r1 = (x) => Math.round(x * 10) / 10, sa = h.angles.fingers[a].spread_deg, sb = h.angles.fingers[b].spread_deg;
      assert.equal(Number(m[3]), r1(sa), `${what}: the detail gives ${a} ${m[3]}, the hand has ${sa}`);
      assert.equal(Number(m[6]), r1(sb), `${what}: the detail gives ${b} ${m[6]}, the hand has ${sb}`);
      assert.ok(Math.abs(k.used - ((sb - Number(m[5])) - (sa - Number(m[2])))) < 0.051, `${what}: used ${k.used} is not how far the pair opened`);
      assert.ok(k.used > 0, `${what}: ${k.path} said to open by ${k.used}`);
    }
  };
  const squeezed = build({ pose: 'HP01', body: REF_HAND, level: 0, mode: 'articulated', controls: { fingers: { index: { spread: 1 }, ring: { spread: -1 } } } });
  assert.deepEqual(squeezed.corrections.filter((k) => k.rule === 'hand-collision'), [], 'HP01, index spread 1 and ring spread -1: an overlap left');
  checkSaid(squeezed, 'HP01, index spread 1 and ring spread -1');
  const again = build({ pose: { id: 'again', fingers: squeezed.angles.fingers, thumb: squeezed.angles.thumb }, body: REF_HAND, level: 0, mode: 'articulated' });
  assert.deepEqual(spreads(again), spreads(squeezed), 'the solved hand given back as the pose moves its fingers again');
  assert.deepEqual(said(again), [], 'the solved hand given back as the pose is parted again');
  const fist = build({ pose: 'HP04', body: REF_HAND, level: 0, mode: 'articulated', controls: { fingers: { index: { spread: -1 }, middle: { spread: 1 } } } });
  assert.ok(!said(fist).some((k) => k.path === 'fingers.index+middle'), `HP04 at the spread limits: an opening is said where no angle changed: ${JSON.stringify(said(fist))}`);
  assert.ok(fist.diagnostics.some((x) => x.startsWith('index and middle still pass through each other')), 'HP04 at the spread limits: the overlap left is not said');
  t.diagnostic(`HP01 squeezed: spreads ${spreads(squeezed).join(' / ')}; ${said(squeezed).map((k) => k.detail).join('; ')}`);
});

test('a raised collision margin is said in metres, as numbers, like the overlap it answers (#97)', () => {
  // hand-collision-margin gave asked and used as strings in millimetres ("0.5", "4.1") next to hand-collision's
  // numbers in metres
  const h = build({ pose: 'HP01', body: REF_HAND, level: 2, controls: { fingers: { index: { spread: 1 }, ring: { spread: -1 } } } });
  const k = h.corrections.find((x) => x.rule === 'hand-collision-margin');
  assert.ok(k, JSON.stringify(h.corrections.map((x) => x.rule)));
  assert.equal(typeof k.asked, 'number'); assert.equal(typeof k.used, 'number');
  assert.ok(Math.abs(k.asked - 0.0005 * h.dims.length / rig.REF_LENGTH) < 1e-12, `asked ${k.asked}`);
  assert.ok(k.used > k.asked && k.used < 0.01, `used ${k.used}`);
  assert.match(k.detail, new RegExp(`\\(${(k.used * 1000).toFixed(1)} mm, from ${(k.asked * 1000).toFixed(1)} mm\\)`));
});

test('grip strength: 0 stands the fingers off the object, 1 presses them in, the pose\'s own curl between; each end said', (t) => {
  const curl = (h) => rig.FINGERS.reduce((s, f) => s + h.angles.fingers[f].mcp_flex_deg + h.angles.fingers[f].pip_flex_deg + h.angles.fingers[f].dip_flex_deg, 0);
  const rows = [];
  for (const pose of ['HP06', 'HP20', 'HP09']) {
    const hs = [0, 0.5, 1].map((g) => build({ pose, body: REF_HAND, level: 2, grip: { ...G0, grip_strength: g } })), c = hs.map(curl);
    assert.ok(c[0] < c[1] && c[1] < c[2], `${pose}: ${c.map((x) => x.toFixed(1)).join(', ')}`);
    assert.deepEqual(hs[1].angles, build({ pose, body: REF_HAND, level: 2 }).angles, `${pose}: 0.5 is the pose`);
    hs.forEach((h, i) => assert.equal(h.corrections.some((k) => k.rule === 'hand-grip' && k.path === 'grip_strength'), i !== 1, `${pose} at ${[0, 0.5, 1][i]}`));
    rows.push(`${pose} ${c.map((x) => x.toFixed(0)).join(' < ')} deg of curl`);
  }
  t.diagnostic(rows.join('; '));
});

// A stronger grip presses the fingers into the object, never into the hand's own palm (hands/rig.js solvePose, issue
// #87): above 0.5 a gripped finger goes no farther than its palm stop. On objects small enough that the palm stops
// some fingers (3 and 6 mm), full strength on every pose that wraps an object leaves no overlap, raises no margin and
// misses no contact that the neutral strength does not, and HP06 is more closed at full strength than at neutral.
test('grip strength above 0.5 presses the fingers into the object, not into the palm: small objects, every pose that wraps one', (t) => {
  const on = (pose, R, s) => build({ pose, body: REF_HAND, level: 2, grip: { ...G0, grip_radius_m: R, grip_strength: s } });
  const of = (h, rule) => h.corrections.filter((k) => k.rule === rule);
  const flexion = (h) => Object.values(h.angles.fingers).reduce((s, a) => s + a.mcp_flex_deg + a.pip_flex_deg + a.dip_flex_deg, 0);
  const wraps = POSES.filter((p) => { const h = build({ pose: p, body: REF_HAND, level: 2 }); return h.contact?.shape && h.contact.shape !== 'plane'; });
  assert.ok(wraps.length >= 7, `${wraps.length} poses wrap an object`);
  const rows = [];
  for (const pose of wraps) for (const R of [0.003, 0.006]) {
    const half = on(pose, R, 0.5), full = on(pose, R, 1), where = `${pose} on ${R * 1000} mm at full strength`;
    assert.deepEqual(of(full, 'hand-collision').map((k) => k.path), [], `${where}: an overlap`);
    for (const rule of ['hand-collision-margin', 'hand-contact-missed']) if (!of(half, rule).length) assert.deepEqual(of(full, rule), [], `${where}: ${rule}, which the neutral strength does not say`);
    // no finger the palm stopped is said to press into the object
    const said = full.diagnostics.find((x) => x.startsWith('grip solved')) ?? '', stopped = [...said.matchAll(/(\w+) x[\d.]+ \(stopped by palm/g)].map((m) => m[1]);
    const pressed = (said.match(/: ([a-z, ]+) pressed into the object/) ?? [])[1]?.split(', ') ?? [];
    for (const fn of stopped) assert.ok(!pressed.includes(fn), `${where}: ${fn} stopped by the palm and said to press into the object: ${said}`);
    if (pose === 'HP06') { assert.ok(flexion(full) > flexion(half), `${where}: less closed (${flexion(full).toFixed(1)} deg) than at 0.5 (${flexion(half).toFixed(1)})`); rows.push(`HP06 ${R * 1000} mm ${flexion(half).toFixed(1)} -> ${flexion(full).toFixed(1)} deg`); }
  }
  for (const s of [0.55, 0.75]) assert.deepEqual(of(on('HP06', 0.003, s), 'hand-collision-margin'), [], `HP06 on 3 mm at ${s}: the margin raised`);
  t.diagnostic(`${wraps.join(' ')} on 3 and 6 mm at full strength: no overlap, no margin raised, no contact missed beyond the neutral's; finger flexion from 0.5 to 1: ${rows.join(', ')}`);
});

// A gripping finger that meets neither the object nor the palm by x3 of its authored curl (issue #89; the
// operator's decision there: scan on to the joint limits): it curls on until the palm, the object or its joint limits
// stop it, and the correction says which. Before, the scan ended at x3 and said 'limits' for all of them: HP03 (every
// finger at MCP 20, PIP 35, DIP 15) at 20 and 3 mm, HP15 (the hook) at 3 mm. Measured on the reference hand: HP03's
// index and little finger stop on the palm (x3.63 and x3.28), at 3 mm its ring finger too and its middle finger on the
// ball (x3.02); HP15's middle and ring fingers are truly at their limits (PIP 110, DIP 85, x1.55).
test('a gripping finger curls on until the palm, the object or its joint limits stop it, and the correction says which', (t) => {
  const cases = [['HP03', 0.02, { index: 'palm', pinky: 'palm' }], ['HP03', 0.003, { index: 'palm', ring: 'palm', pinky: 'palm' }], ['HP15', 0.003, { middle: 'limits', ring: 'limits' }]];
  const rows = [];
  for (const [pose, R, want] of cases) {
    const h = build({ pose, body: REF_HAND, level: 2, grip: { ...G0, grip_radius_m: R } }), where = `${pose} on ${R * 1000} mm`;
    const said = Object.fromEntries(h.corrections.filter((k) => k.rule === 'hand-grip' && k.path.startsWith('fingers.')).map((k) => [k.path.slice(8), k.used]));
    assert.deepEqual(said, want, `${where}: what stopped each finger that did not touch the object`);
    const joints = rig.GRIP[getPose(pose).contact.type].joints ?? ['mcp', 'pip', 'dip'], authored = getPose(pose).fingers;
    for (const [fn, by] of Object.entries(said)) {
      const a = h.angles.fingers[fn], curled = joints.filter((j) => authored[fn][`${j}_flex_deg`] > 0), atLimit = curled.map((j) => a[`${j}_flex_deg`] === rig.LIMITS[j][1]);
      if (by === 'limits') assert.ok(atLimit.every(Boolean), `${where}: ${fn} said at its joint limits, at ${curled.map((j) => `${j} ${a[`${j}_flex_deg`]}`).join(', ')}`);
      else assert.ok(!atLimit.every(Boolean), `${where}: ${fn} said stopped by the ${by} with every joint it curls at its limit`);
    }
    const line = h.diagnostics.find((x) => x.startsWith('grip solved')) ?? '';
    assert.ok(!/x3\.00 \(stopped by limits/.test(line), `${where}: the search's bound said as a stop: ${line}`);
    rows.push(`${where}: ${line.slice(line.indexOf('curl ') + 5)}`);
  }
  t.diagnostic(rows.join('; '));
});

// A tilted cylinder or handle (issue #86): the thumb's target is over the point of the axis nearest the thumb's side
// (hands/rig.js objectSpec), so at every tilt it stays within the hand, where the axis's crossing of that plane ran off
// to 7e14 m at 90 degrees. On the reference hand the tilts that missed their contact by 3.9 to 30.8 mm meet it, and 90
// and -90 (one cylinder, its axis reversed) give one thumb.
test('a tilted cylinder or handle keeps the thumb\'s target within the hand at every tilt, and the thumb meets it', (t) => {
  const on = (pose, deg) => build({ pose, level: 2, grip: { ...G0, object: { shape: null, orientation_deg: deg } } });
  const target = (h) => Number((h.diagnostics.find((x) => x.startsWith('thumb solved')) ?? '').match(/([\d.e+]+) mm from the front target/)?.[1]) * MM;
  let far = 0, at = '';
  for (const pose of ['HP06', 'HP08', 'HP09']) for (let deg = -90; deg <= 90; deg += 15) {
    const h = on(pose, deg), d = target(h);
    assert.ok(Number.isFinite(d) && d < h.dims.length, `${pose} at ${deg} deg: the thumb's target ${(d / MM).toFixed(1)} mm away, the hand is ${(h.dims.length / MM).toFixed(1)} mm`);
    if (d > far) { far = d; at = `${pose} at ${deg} deg`; }
  }
  for (const [pose, degs] of [['HP06', [-90, -75, 75, 89, 90]], ['HP08', [-90, 90]]]) for (const deg of degs) {
    const missed = on(pose, deg).corrections.filter((k) => k.rule === 'hand-contact-missed');
    assert.deepEqual(missed, [], `${pose} at ${deg} deg: the contact is missed`);
  }
  for (const pose of ['HP06', 'HP08']) assert.deepEqual(on(pose, 90).angles.thumb, on(pose, -90).angles.thumb, `${pose}: 90 and -90 give two thumbs`);
  t.diagnostic(`the thumb's target farthest from the thumb's pad: ${(far / MM).toFixed(1)} mm (${at}), every 15 degrees from -90 to 90 on HP06, HP08 and HP09`);
});

test('a plane under every pose: each builds, finite and clear, and a grip strength on a plane is said to be ignored', () => {
  const kept = [], plane = { ...G0, object: { shape: 'plane', orientation_deg: null } };
  const on = (pose, grip) => build({ pose, body: REF_HAND, level: 0, mode: 'preset', grip });
  for (const pose of POSES) {
    const h = on(pose, { ...plane, grip_strength: 1 });
    assert.ok(h.positions.every(Number.isFinite), pose);
    assert.ok(!h.corrections.some((k) => k.rule === 'hand-collision'), `${pose}: ${JSON.stringify(h.corrections.filter((k) => k.rule === 'hand-collision'))}`);
    if (!GRIP_POSES.includes(pose)) continue;
    const says = (rule, path) => h.corrections.some((k) => k.rule === rule && k.path === path);
    // a grip that keeps its own object (the hook's bar): the plane is what is said to be ignored, and the grip
    // strength applies to the object kept
    if (h.contact && h.contact.shape !== 'plane') {
      kept.push(pose);
      assert.ok(says('hand-grip-ignored', 'object.shape'), `${pose}: holds a ${h.contact.shape}, and the plane is not said to be ignored`);
      assert.ok(says('hand-grip', 'grip_strength') && !says('hand-grip-ignored', 'grip_strength'), `${pose}: grip strength on its ${h.contact.shape}`);
    } else {
      // said to be ignored, and ignored: it is not said to be applied as well, and the hand is the one the plane gives
      // with no grip strength
      assert.ok(says('hand-grip-ignored', 'grip_strength'), `${pose}: grip strength on a plane`);
      assert.ok(!says('hand-grip', 'grip_strength'), `${pose}: grip strength on a plane said to be ignored, and said to be applied`);
      assert.deepEqual(h.angles, on(pose, plane).angles, `${pose}: the grip strength said to be ignored changes the hand`);
    }
  }
  assert.deepEqual(kept, ['HP15'], 'the hook, and no other grip, keeps its own object');
});

test('every start cap of a digit piece, at the fit\'s own scale, stays inside its parent: 24 poses, four bodies, the controls at their ends', (t) => {
  const a = mesh0.SHAPE.startScale;
  let n = 0, worst = Infinity, at = '';
  for (const it of sweep()) {
    const h = it.hands['0 A|right'], sh = shells(h).filter((x) => x.name !== 'Connector'), byBone = Object.fromEntries(sh.map((x) => [x.bone, x]));
    for (let i = 1; i < h.bones.length; i++) {
      const child = byBone[h.bones[i].name], parent = byBone[h.bones[h.bones[i].parentIndex].name];
      const cap = child.V.slice(0, 4), c = [0, 1, 2].map((k) => cap.reduce((s, v) => s + v[k], 0) / 4);
      for (const v of cap) {
        const w = winding(lerp(c, v, a), parent.V, parent.T); n++;
        if (w < worst) { worst = w; at = `${it.bodyName} ${it.pose} ${child.name} in ${parent.name}`; }
        assert.ok(w > 0.5, `${it.bodyName} ${it.pose}${it.controlSet !== null ? ` (control set ${it.controlSet})` : ''}: ${child.name}'s start cap outside ${parent.name}`);
      }
    }
  }
  t.diagnostic(`${n} corners of start caps (x${a}) inside their parents; the lowest winding number ${worst.toFixed(3)} (${at})`);
});

// the contacts whose miss is a distance from the thumb's distal piece to another piece (between a point on each, or,
// for the thumb on a folded finger, the pieces' separation itself): the separation of the two pieces (the
// separating-axis test's, a lower bound of their distance) is at most the miss
const TIP_CONTACTS = { thumb_index_tips: 'Index_03', thumb_ring: 'Ring_02', thumb_pinky: 'Pinky_02' };
// What a contact is missed by, as hands/rig.js solveThumb takes it, and where a hand's diagnostics give it. Five
// contacts of hands/rig.js contactSpec (the thumb on the index's tip, over the folded fingers, on the palm, the tripod,
// the card): their contact error. The thumb on a folded finger (thumb_ring, thumb_middle_ring, thumb_pinky): the
// separation of the thumb's distal piece from the middle phalanges it holds, "the thumb X mm from ..." (issue #53);
// there the contact error also counts the pad's distance to a marked point, and is not what is said to be missed. A grip
// with the thumb on an object (hands/rig.js objectSpec): the thumb pad's distance to the object's surface, "pad X mm
// from the surface"; there the contact error also counts the distance to a target on that surface. The other contacts
// (none, cradle, hook, plane) give the thumb nothing to touch
const MISSED_BY = {
  error: ['thumb_index_tips', 'thumb_over_fingers', 'thumb_palm', 'tripod', 'thin_plane'],
  touch: ['thumb_ring', 'thumb_middle_ring', 'thumb_pinky'],
  pad: ['cylinder', 'handle', 'sphere', 'box'],
};
const MISSED_TEXT = { error: /contact error ([\d.]+) mm/, touch: /the thumb ([\d.]+) mm from /, pad: /pad (-?[\d.]+) mm from the surface/ };
const MISSED_WHAT = { error: 'a contact error', touch: 'the thumb\'s distal piece', pad: 'the thumb pad' };
test('a contact the mesh cannot meet is said: within the tolerance, or a hand-contact-missed correction that names it', (t) => {
  const rows = [], seen = Object.fromEntries(Object.values(MISSED_BY).flat().map((c) => [c, 0])), beyond = { error: 0, touch: 0, pad: 0 };
  let checked = 0;
  for (const it of sweep()) {
    if (it.controlSet !== null) continue;
    const h = it.hands['0 A|right'], s = h.dims.length / rig.REF_LENGTH, tol = rig.CONTACT_TOLERANCE * s, type = getPose(it.pose).contact.type;
    const missed = h.corrections.filter((k) => k.rule === 'hand-contact-missed'), where = `${it.bodyName} ${it.pose}`;
    for (const k of missed) { assert.equal(k.path, 'thumb'); assert.ok(k.used > tol && Math.abs(k.tolerance_m - tol) < 1e-12, JSON.stringify(k)); }
    // the miss as the diagnostics give it (to a tenth of a millimetre): beyond the tolerance it is said, and a miss
    // that is said gives that distance
    const solved = h.diagnostics.find((x) => x.startsWith(`thumb solved for ${type}: `)), kind = Object.keys(MISSED_BY).find((k) => MISSED_BY[k].includes(type));
    if (kind) {
      const given = solved?.match(MISSED_TEXT[kind]);
      assert.ok(given, `${where}: the diagnostics give no distance for ${MISSED_WHAT[kind]}`); seen[type]++;
      const miss = Math.abs(Number(given[1])) * MM, what = `${MISSED_WHAT[kind]} at ${given[1]} mm`;
      if (miss > tol + 0.05 * MM) { beyond[kind]++; assert.ok(missed.length, `${where}: ${what}, not said`); }
      if (missed.length) assert.ok(Math.abs(missed[0].used - miss) <= 0.051 * MM, `${where}: ${what}, said as ${(missed[0].used / MM).toFixed(2)} mm`);
    } else {
      assert.ok(!solved, `${where}: the thumb is solved for the contact ${type}, and this test does not say what its miss is`);
      assert.equal(missed.length, 0, `${where}: a miss is said, and the contact ${type} gives the thumb nothing to touch`);
    }
    if (TIP_CONTACTS[type]) {
      const sh = shells(h), hull = (n) => { const x = sh.find((p) => p.name === n); return rig.convex(x.V, x.T); };
      const gap = -rig.satDepth(hull('Thumb_03'), hull(TIP_CONTACTS[type])); checked++;
      if (gap > tol) assert.ok(missed.length && missed[0].used >= gap - 1e-9, `${it.bodyName} ${it.pose}: the thumb ${(gap / MM).toFixed(1)} mm from ${TIP_CONTACTS[type]}, ${missed.length ? `said ${(missed[0].used / MM).toFixed(1)} mm` : 'not said'}`);
    }
    if (missed.length) rows.push(`${it.bodyName} ${it.pose} ${(missed[0].used / s / MM).toFixed(1)} mm`);
  }
  for (const [c, n] of Object.entries(seen)) assert.ok(n > 0, `no pose of the sweep has the contact ${c}`);
  const hands = (k) => MISSED_BY[k].reduce((a, c) => a + seen[c], 0), types = (k) => MISSED_BY[k].map((c) => `${c} ${seen[c]}`).join(', ');
  t.diagnostic(`the thumb's miss compared with the tolerance on ${hands('error') + hands('touch') + hands('pad')} hands: the contact error on ${hands('error')} (${types('error')}), ${beyond.error} beyond it; the thumb's separation from the folded finger it holds on ${hands('touch')} (${types('touch')}), ${beyond.touch} beyond it; the thumb pad's distance to the object held on ${hands('pad')} (${types('pad')}), ${beyond.pad} beyond it; each one beyond it is said, and every miss said gives that distance`);
  t.diagnostic(`${checked} tip contacts checked against their pieces' separation; missed (on the reference hand's scale): ${rows.join(', ') || 'none'}`);
});

// The thumb on a folded finger is met when its distal piece touches the middle phalanx of each finger it holds (issue
// #53, the maintainer's decision): before, the pad's marked point had to meet a marked point on the phalanx's back, and
// HP07, HP22 and HP23 were said to miss by 2.3 to 7.7 mm on hands whose thumb lay on the finger (0 to 2.0 mm into it)
const ON_FOLDED = { HP07: ['Ring_02'], HP22: ['Middle_02', 'Ring_02'], HP23: ['Pinky_02'] };
test('a thumb on a folded finger is met when it touches the finger: missed only by the separation of the pieces (#53)', (t) => {
  const rows = [];
  for (const it of sweep()) {
    if (it.controlSet !== null || !ON_FOLDED[it.pose]) continue;
    const h = it.hands['0 A|right'], s = h.dims.length / rig.REF_LENGTH, tol = rig.CONTACT_TOLERANCE * s, sh = shells(h);
    const hull = (n) => { const x = sh.find((p) => p.name === n); return rig.convex(x.V, x.T); };
    const gap = Math.max(0, ...ON_FOLDED[it.pose].map((n) => -rig.satDepth(hull('Thumb_03'), hull(n))));
    const missed = h.corrections.find((k) => k.rule === 'hand-contact-missed');
    const where = `${it.bodyName} ${it.pose}: the thumb ${(gap / s / MM).toFixed(2)} mm from ${ON_FOLDED[it.pose].join(' and ')}`;
    if (gap <= tol) assert.ok(!missed, `${where}, and said to miss by ${((missed?.used ?? 0) / s / MM).toFixed(2)} mm`);
    else assert.ok(missed && Math.abs(missed.used - gap) <= 0.01 * MM * s, `${where}, said ${missed ? (missed.used / s / MM).toFixed(2) : 'not at all'}`);
    rows.push(`${it.bodyName} ${it.pose} ${(gap / s / MM).toFixed(2)}`);
  }
  assert.equal(rows.length, 12, 'three poses on the four bodies');
  t.diagnostic(`the thumb's separation from the folded finger it holds (mm, the reference hand's scale): ${rows.join(', ')}`);
});

// The tripod (HP12): the middle fingertip within 2r + rig.TRIPOD_MIDDLE_SLACK of the pinch's midpoint (issue #53). With
// 2r alone the index and middle fingertips, side by side, kept it 2.3 to 4.3 mm out, and HP12 missed by 3.0 to 5.7 mm on
// the four bodies, its thumb jumping up to 17.5 degrees between neighbouring ages
test('the tripod is met on the four bodies: the middle fingertip next to the pinch, not under it (#53)', () => {
  let n = 0;
  for (const it of sweep()) {
    if (it.controlSet !== null || it.pose !== 'HP12') continue;
    const h = it.hands['0 A|right'], s = h.dims.length / rig.REF_LENGTH, k = h.corrections.find((x) => x.rule === 'hand-contact-missed');
    assert.ok(!k, `${it.bodyName}: the tripod missed by ${((k?.used ?? 0) / s / MM).toFixed(2)} mm`); n++;
  }
  assert.equal(n, 4);
});

// The thumb meets the palm (HP24) and a plate (the phone of HP19) near its tip, 24 to 30 degrees from lying flat: the
// contact is measured at rig.PAD_POINT.nearTip of its distal piece's pad (issue #53). At the pad's 0.62 point these
// hands were said to miss by 5.7 to 7.2 mm while the thumb touched the palm or the plate. The bounds are what the four
// bodies measured on 2026-11-29 (HP19 at most 2.20 mm, HP24 4.00), a regression bound: HP24's remainder is one of the
// README's limits
test('the thumb on the palm and on a plate is measured near its tip (#53)', (t) => {
  const BOUND = { HP19: 2.3, HP24: 4.1 }, rows = [];
  assert.equal(rig.PAD_POINT.nearTip, 0.85);
  for (const it of sweep()) {
    if (it.controlSet !== null || !BOUND[it.pose]) continue;
    const h = it.hands['0 A|right'], s = h.dims.length / rig.REF_LENGTH;
    const miss = (h.corrections.find((k) => k.rule === 'hand-contact-missed')?.used ?? 0) / s / MM;
    assert.ok(miss <= BOUND[it.pose], `${it.bodyName} ${it.pose}: missed by ${miss.toFixed(2)} mm (bound ${BOUND[it.pose]})`);
    rows.push(`${it.bodyName} ${it.pose} ${miss.toFixed(2)}`);
  }
  assert.equal(rows.length, 8, 'two poses on the four bodies');
  t.diagnostic(`missed (mm on the reference hand's scale, 0 within the tolerance): ${rows.join(', ')}`);
});

test('the thumb is a correction only where it moves from the library fit: the fit\'s own curl of a finger it meets is not (#97)', () => {
  // the curls of the fingers a tip contact moves were compared with 1, not with the fit's: HP11 (the fit curls the
  // index x1.70) and HP21 (x2.20 then) said hand-thumb with no control and no grip, where the fit holds unchanged.
  // Since its cap of x3 (#230) HP21's fit curls the index x2.52 and its thumb moves from the fit on this hand (up to 3
  // degrees; the fit is made on the adult knot's body): that move is a correction, the fit's curl kept in it is not
  for (const [pose, curl] of [['HP11', '1.70'], ['HP21', '2.52']]) {
    const h = build({ pose, body: REF_HAND, level: 2 }), said = h.corrections.filter((k) => k.rule === 'hand-thumb').map((k) => k.detail);
    if (pose === 'HP11') assert.deepEqual(said, [], pose);
    assert.ok(said.every((x) => !x.includes('curl')), `${pose}: ${said.join('; ')}`);
    assert.match(h.diagnostics.find((x) => x.startsWith('thumb solved')), new RegExp(`the library fit's index curl x${curl} kept`), pose);
  }
  // a curl the solver moves from the fit's is one, and names the fit's
  const moved = build({ pose: 'HP11', body: REF_HAND, level: 2, controls: { fingers: { index: { curl: 0.3 } } } });
  assert.match(moved.corrections.find((k) => k.rule === 'hand-thumb')?.detail ?? '', /index curl x[\d.]+ \(the library fit's x1\.70\)/);
});

test('a thumb on another object than the pose\'s own is held to the contact tolerance, not to the miss the fit had on its own (#97)', () => {
  // the fit's miss (HP19's thumb missed its own box by about 6 mm on this mesh then) let any clear local answer hold on
  // a caller's object: on a 35 mm box a 6-year-old's thumb stayed 3.96 mm off where the whole range meets it within
  // 0.7 mm. On the pose's own object the fit holds, not searched again. Since #53 the 6-year-old's thumb meets its own
  // box (measured near the tip of its pad), so the fit's own miss is held where the mesh still cannot meet a contact:
  // HP24's thumb on the reference hand's palm (about 3.5 mm off, one of the README's limits)
  const CHILD = { length: 0.13, months: 72 }, tol = (h) => rig.CONTACT_TOLERANCE * h.dims.length / rig.REF_LENGTH;
  const missed = (h) => h.corrections.find((k) => k.rule === 'hand-contact-missed')?.used ?? 0;
  const other = build({ pose: 'HP19', body: CHILD, level: 2, grip: { ...G0, grip_radius_m: 0.035 } });
  assert.ok(missed(other) <= tol(other), `HP19 on a 35 mm box: the thumb ${(missed(other) / MM).toFixed(2)} mm off`);
  const own = build({ pose: 'HP19', body: CHILD, level: 2 });
  assert.ok(missed(own) <= tol(own), `HP19 on its own box: the thumb ${(missed(own) / MM).toFixed(2)} mm off`);
  assert.doesNotMatch(own.diagnostics.join(' '), /whole range searched/, 'and the fit holds there, not searched again');
  const palm = build({ pose: 'HP24', body: REF_HAND, level: 2 });
  assert.ok(missed(palm) > tol(palm), 'HP24: the fit\'s miss stays (said)');
  assert.doesNotMatch(palm.diagnostics.join(' '), /whole range searched/, 'HP24: the fit holds, not searched again');
});

test('the whole range\'s answer replaces the fit\'s on a tie of rank when it meets the contact nearer (#97)', () => {
  // after the whole range was searched, its answer replaced the local one only on a strictly higher rank: HP06 held on
  // a sphere (both answers clear, both missing) kept the local thumb 24.9 mm off, where the whole range's is 4.3 mm off
  const h = build({ pose: 'HP06', body: REF_HAND, level: 2, grip: { ...G0, object: { shape: 'sphere', orientation_deg: null } } });
  const miss = h.corrections.find((k) => k.rule === 'hand-contact-missed')?.used ?? 0;
  assert.ok(miss < 10 * MM, `HP06 on a sphere: the thumb ${(miss / MM).toFixed(2)} mm off`);
  assert.doesNotMatch(h.diagnostics.join(' '), /found nothing that holds better/);
  // a gain within the contact tolerance is not taken: HP04 on a 12-month hand with finger_length 0, where the whole
  // range's thumb is 1.3 mm off against the fit's 1.6 mm and draws level 1's thumb 0.45 mm into its palm (#151's test)
  const small = build({ pose: 'HP04', body: bodyOf(presetDNA({ sex: 'male', age_months: 12 })), level: 1, controls: { finger_length: 0 } });
  assert.match(small.diagnostics.join(' '), /from the library fit; the whole range searched found nothing that holds better/);
  assert.deepEqual(small.corrections.filter((k) => k.rule === 'hand-collision').map((k) => k.path), []);
});

test('the drawn shells of levels 1 to 3 are checked against each other: a shell moved into its neighbour is found', () => {
  for (const [level, variant, palm, moving, into] of [[1, 'readable', 'L1_Palm', 'L1_Index', 'L1_Middle'], [1, 'budget', 'L1_Palm', 'L1_Ring', 'L1_Middle'], [2, null, 'L2_Main', 'L2_Thumb', 'L2_Main'], [3, null, 'L3_Main', 'L3_Thumb', 'L3_Main']]) {
    const h = build({ pose: 'HP01', body: REF_HAND, level, variant }), s = h.dims.length / rig.REF_LENGTH;
    const deep = (P) => SHELLS.overlaps(P, h.index, h.pieces, { palm }).filter((o) => o.depth > 0.0003 * s);
    assert.deepEqual(deep(h.positions), [], `level ${level} ${variant}: HP01 as built`);
    // every vertex but the base ring moved along the line that takes the shell's far end (its last vertex) onto the
    // neighbour's centre. The whole move leaves the far end at that centre, inside the neighbour: found. Half way to
    // where the far end goes into the neighbour (half way into the gap) nothing is reported. (Not the distance between
    // the two centres: a shell that is a tetrahedron moves only its far end, which then stops outside the neighbour.)
    const centre = (name) => { const pc = h.pieces.find((p) => p.name === name), c = [0, 0, 0]; for (let v = pc.firstVertex; v < pc.firstVertex + pc.vertices; v++) for (let k = 0; k < 3; k++) c[k] += h.positions[3 * v + k] / pc.vertices; return c; };
    const pc = h.pieces.find((p) => p.name === moving), far = V3(h.positions, pc.firstVertex + pc.vertices - 1), whole = sub(centre(into), far);
    const movedBy = (f) => { const P = h.positions.slice(); for (let v = pc.firstVertex + 3; v < pc.firstVertex + pc.vertices; v++) for (let k = 0; k < 3; k++) P[3 * v + k] += f * whole[k]; return P; };
    const N = shells(h, h.positions).find((x) => x.name === into), farIn = (f) => winding(add(far, scl(whole, f)), N.V, N.T) > 0.5;
    assert.ok(meshSd(centre(into), N.V, N.T) > 0.0003 * s, `level ${level} ${variant}: the centre of ${into} is inside it`);
    let enters = 0; while (enters < 100 && !farIn(enters / 100)) enters++;   // the hundredth of the move at which the far end is first inside
    assert.ok(enters > 0, `level ${level} ${variant}: the far end of ${moving} is outside ${into} as built`);
    assert.deepEqual(deep(movedBy(enters / 200)), [], `level ${level} ${variant}: ${moving} moved half way into the gap (${(enters / 200).toFixed(3)} of the way)`);
    const hit = deep(movedBy(1)), pair = (o) => [o.a, o.b].includes(moving) && [o.a, o.b].includes(into);
    assert.ok(hit.some(pair), `level ${level} ${variant}: ${moving} moved into ${into}, found ${JSON.stringify(hit)}`);
    // pushed on through, the far end out again on the other side, no vertex is inside: found by the samples along the
    // edges. On 'budget' alone: the tube of 'readable' is clear of its neighbour again, and level 2's thumb only leaves
    // the volume it is rooted in (against that one only a re-entry counts).
    if (variant === 'budget') {
      let leaves = 100; while (leaves < 300 && farIn(leaves / 100)) leaves++;
      const Q = movedBy(leaves / 100), M = shells(h, Q).find((x) => x.name === moving), through = deep(Q);
      assert.ok(M.V.every((p) => winding(p, N.V, N.T) < 0.5) && N.V.every((p) => winding(p, M.V, M.T) < 0.5), `level ${level} ${variant}: ${moving} pushed through ${into} (${leaves / 100} of the way), a vertex of one is inside the other`);
      assert.ok(through.some(pair), `level ${level} ${variant}: ${moving} pushed through ${into} (${leaves / 100} of the way), found ${JSON.stringify(through)}`);
    }
  }
});

// Two guards of the drawn-shell check (issue #77). A shell whose triangles face inward is still seen to hold what is in
// it (the winding number is -1 inside it): before, turning one shell's triangles hid what went into it. And the palm
// is read in a digit at its vertices: before, the palm was never the shell that goes in, so a corner of the palm
// inside a digit's root was not seen. Neither happens on hands as built (measured 2026-11-28 on 468 hands of levels 1
// and 2: no palm vertex inside a digit).
test('the drawn-shell check: a shell that faces inward still holds what goes into it, and a corner of the palm inside a digit is found', (t) => {
  // level 1 'readable', HP01: every vertex of the index finger's shell but its base ring moved by the distance between
  // its centre and the middle finger's. The same overlaps with the index finger's triangles turned, and every shell's.
  const h = build({ pose: 'HP01', body: REF_HAND, level: 1, variant: 'readable' }), s = h.dims.length / rig.REF_LENGTH, pc = (n) => h.pieces.find((p) => p.name === n);
  const centre = (n) => { const p = pc(n), c = [0, 0, 0]; for (let v = p.firstVertex; v < p.firstVertex + p.vertices; v++) for (let k = 0; k < 3; k++) c[k] += h.positions[3 * v + k] / p.vertices; return c; };
  const whole = sub(centre('L1_Middle'), centre('L1_Index')), P = h.positions.slice(), ix = pc('L1_Index');
  for (let v = ix.firstVertex + 3; v < ix.firstVertex + ix.vertices; v++) for (let k = 0; k < 3; k++) P[3 * v + k] += whole[k];
  const turned = (from, to) => { const o = Array.from(h.index); for (let i = 3 * from; i < 3 * to; i += 3) [o[i + 1], o[i + 2]] = [o[i + 2], o[i + 1]]; return o; };
  const read = (index) => Object.fromEntries(SHELLS.overlaps(P, index, h.pieces, { palm: 'L1_Palm' }).filter((o) => o.depth > 0.0003 * s).map((o) => [`${o.a} in ${o.b}`, o.depth]));
  const said = (r) => Object.entries(r).map(([k, d]) => `${k} ${(d / s / MM).toFixed(2)} mm`).join(', ') || 'nothing';
  const outward = read(h.index);
  t.diagnostic(`'readable' HP01, the index finger moved into the middle finger: ${said(outward)}`);
  for (const k of ['L1_Index in L1_Middle', 'L1_Middle in L1_Index']) assert.ok(k in outward, `${k}: ${said(outward)}`);
  for (const [what, from, to] of [['the index finger\'s triangles', ix.firstTriangle, ix.firstTriangle + ix.triangles], ['every shell\'s triangles', 0, h.index.length / 3]]) {
    const r = read(turned(from, to));   // the same pairs, as deep to within the check's tolerance (about 0.02 mm here)
    assert.deepEqual(Object.keys(r).sort(), Object.keys(outward).sort(), `${what} turned: ${said(r)}`);
    for (const k in r) assert.ok(Math.abs(r[k] - outward[k]) <= 0.00005 * s, `${what} turned: ${said(r)}`);
  }
  // a cube of half-size 5 mm as the palm, and a digit whose base ring is inside it near a corner and whose far end is
  // outside past that corner: the corner is inside the digit, and no point of the digit the check counts is in the palm
  const c = 0.005, a = 0.001, cube = { V: [], T: [] };
  for (const x of [-c, c]) for (const y of [-c, c]) for (const z of [-c, c]) cube.V.push([x, y, z]);
  for (const q of [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]) cube.T.push([q[0], q[1], q[2]], [q[0], q[2], q[3]]);
  const digit = tetrahedron([[c - 3 * a, c - 3 * a, c], [c - 3 * a, c, c - 3 * a], [c, c - 3 * a, c - 3 * a], [c + 3 * a, c + 3 * a, c + 3 * a]].map((p, i) => (i < 3 ? p.map((x) => x - a / 2) : p)));
  assert.ok(digit.V.slice(0, 3).every((p) => meshSd(p, cube.V, cube.T) > 0) && meshSd(digit.V[3], cube.V, cube.T) < 0);
  const corner = cube.V[7], deep = meshSd(corner, digit.V, digit.T);
  const { positions, index, pieces } = asPieces([{ name: 'palm', ...cube }, { name: 'digit', ...digit }]);
  const got = SHELLS.overlaps(positions, index, pieces, { palm: 'palm' }), found = got.find((o) => o.a === 'palm' && o.b === 'digit')?.depth ?? 0;
  t.diagnostic(`the palm's corner ${(deep / MM).toFixed(2)} mm inside a digit; read ${(found / MM).toFixed(2)} mm`);
  assert.ok(deep > 0.0003, `the corner is ${(deep / MM).toFixed(2)} mm inside the digit`);
  assert.ok(Math.abs(found - deep) < 1e-9, `the palm's corner ${(deep / MM).toFixed(2)} mm inside the digit, read ${(found / MM).toFixed(2)} mm: ${JSON.stringify(got)}`);
});

// The drawn-shell check reads the deepest point wherever it lies (issue #75). Before, it read the vertices and 8
// points along each edge: on HP01's 'budget' ring finger moved into the middle finger it read 0.18 mm of an overlap
// of 0.85 mm, under the 0.3 mm allowed, and nothing of one whose deepest point lies inside a face.
// pieces for SHELLS.overlaps from shells given as { name, V, T }
function asPieces(list) {
  const positions = [], index = [], pieces = [];
  for (const { name, V, T } of list) {
    const firstVertex = positions.length / 3, firstTriangle = index.length / 3;
    for (const v of V) positions.push(...v);
    for (const t of T) index.push(...t.map((i) => i + firstVertex));
    pieces.push({ name, firstVertex, vertices: V.length, firstTriangle, triangles: T.length });
  }
  return { positions, index, pieces };
}
// a tetrahedron's four faces, turned to face outward
const tetrahedron = (V) => { const T = [[0, 1, 2], [0, 3, 1], [0, 2, 3], [1, 3, 2]]; return { V, T: signedVolume(V, T) > 0 ? T : T.map(([a, b, c]) => [a, c, b]) }; };
test('the drawn-shell check finds an overlap\'s deepest point at a vertex, along an edge and inside a face, to within its tolerance', (t) => {
  // a cube of half-size 5 mm, and a tetrahedron that goes 0.6 mm into it, its deepest point at one of its vertices,
  // on one of its edges (the edge 100 mm long: none of 8 points along it is in the cube) or inside one of its faces
  // (every vertex and edge outside the cube). The depth of a point of the cube: its distance to the nearest face.
  const h = 0.005, d = 0.0006;
  const cube = { V: [], T: [] };
  for (const x of [-h, h]) for (const y of [-h, h]) for (const z of [-h, h]) cube.V.push([x, y, z]);
  for (const q of [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]) cube.T.push([q[0], q[1], q[2]], [q[0], q[2], q[3]]);
  assert.deepEqual(shellIssues([{ name: 'cube', ...cube }], 1e-12), []);
  const cases = {
    vertex: tetrahedron([[h - d, 0, 0], [h + 0.01, -0.004, -0.004], [h + 0.01, 0.004, -0.004], [h + 0.01, 0, 0.004]]),
    edge: tetrahedron([[h - d, -0.05, 0], [h - d, 0.05, 0], [h + 0.01, 0, -0.004], [h + 0.01, 0, 0.004]]),
    face: tetrahedron([[-0.03, -0.03, h - d], [0.03, -0.03, h - d], [0, 0.03, h - d], [0, 0, h + 0.02]]),
  };
  for (const [where, A] of Object.entries(cases)) {
    const { positions, index, pieces } = asPieces([{ name: 'A', ...A }, { name: 'cube', ...cube }]);
    const box = [Math.min, Math.max].map((f) => [0, 1, 2].map((k) => f(...positions.filter((_, i) => i % 3 === k)))), tol = 1e-4 * len(sub(box[1], box[0]));   // the check's own tolerance
    const got = SHELLS.overlaps(positions, index, pieces).find((o) => o.a === 'A' && o.b === 'cube')?.depth ?? 0;
    const said = `the deepest point ${{ vertex: 'at a vertex', edge: 'along an edge', face: 'inside a face' }[where]}: ${(d / MM).toFixed(2)} mm, read ${(got / MM).toFixed(3)} mm (tolerance ${(tol / MM).toFixed(4)} mm)`;
    t.diagnostic(said);
    assert.ok(got >= d - tol && got <= d + 1e-12, said);
  }
  // the case of the issue: HP01, level 1 'budget', the ring finger's shell but its base ring moved by 1.5 times the
  // distance between its centre and the middle finger's, and the whole shell moved by half of it. What it is: a grid
  // of points 0.2 mm apart on the faces of the shell that goes in (the deepest of them is at most 0.2 mm too shallow).
  const hb = build({ pose: 'HP01', body: REF_HAND, level: 1, variant: 'budget' }), pc = (n) => hb.pieces.find((p) => p.name === n);
  const centre = (n) => { const p = pc(n), c = [0, 0, 0]; for (let v = p.firstVertex; v < p.firstVertex + p.vertices; v++) for (let k = 0; k < 3; k++) c[k] += hb.positions[3 * v + k] / p.vertices; return c; };
  const whole = sub(centre('L1_Middle'), centre('L1_Ring')), g = 0.0002;
  const grid = (A, B) => {
    const lo = [0, 1, 2].map((k) => Math.min(...B.V.map((p) => p[k]))), hi = [0, 1, 2].map((k) => Math.max(...B.V.map((p) => p[k])));
    let m = 0;
    for (const [i, j, k] of A.T) {
      const a = A.V[i], b = A.V[j], c = A.V[k], n = Math.ceil(Math.max(len(sub(b, a)), len(sub(c, a)), len(sub(c, b))) / g);
      for (let u = 0; u <= n; u++) for (let v = 0; u + v <= n; v++) {
        const p = add(a, add(scl(sub(b, a), u / n), scl(sub(c, a), v / n)));
        if (p.every((x, q) => x >= lo[q] && x <= hi[q])) m = Math.max(m, meshSd(p, B.V, B.T));
      }
    }
    return m;
  };
  for (const [what, f, from] of [['every vertex but the base ring moved 1.5 x', 1.5, 3], ['the whole shell moved 0.5 x', 0.5, 0]]) {
    const P = hb.positions.slice(), r = pc('L1_Ring');
    for (let v = r.firstVertex + from; v < r.firstVertex + r.vertices; v++) for (let k = 0; k < 3; k++) P[3 * v + k] += f * whole[k];
    const sh = shells(hb, P), ring = sh.find((x) => x.name === 'L1_Ring'), middle = sh.find((x) => x.name === 'L1_Middle'), got = SHELLS.overlaps(P, hb.index, hb.pieces, { palm: 'L1_Palm' });
    for (const [A, B] of [[ring, middle], [middle, ring]]) {
      const is = grid(A, B), read = got.find((o) => o.a === A.name && o.b === B.name)?.depth ?? 0;
      const said = `'budget' HP01, ${what}: ${A.name} in ${B.name} ${(is / MM).toFixed(3)} mm on the grid, read ${(read / MM).toFixed(3)} mm`;
      t.diagnostic(said);
      assert.ok(read >= is - 0.00003 && read <= is + g, said);   // 0.03 mm: the check's tolerance on this hand, and a margin
      assert.ok(read > 0.0003, `${said}: not beyond the 0.3 mm allowed`);
    }
  }
});

// A digit that leaves the palm and comes back in is reported (issue #82). Against the palm, along an edge from a
// digit's base only what comes back in after the edge has left the palm counts (hands/shells.js); the test "the drawn
// shells of levels 1 and 2 are checked against each other" guards the other half (nothing of a digit as built, its
// first stretch inside the palm). Here a palm shaped like an L (two arms 10 mm wide and thick, 30 mm long) and a digit
// whose base ring is in one arm, whose far end is outside, and whose three edges from the base cross the notch between
// the arms and go up to 5 mm into the other arm: no vertex the check counts is inside the palm (and every face has a
// base vertex), so only the re-entry can be found. Before this test, that test still passed with re-entries never
// counted.
test('the drawn-shell check reports a digit that leaves the palm and comes back in, with no counted vertex inside', (t) => {
  const u = 0.01, L = [[0, 0], [3, 0], [3, 1], [1, 1], [1, 3], [0, 3]];   // the L, counter-clockwise, in u
  const palm = { V: [], T: [] };
  for (const z of [0, u]) for (const [x, y] of L) palm.V.push([x * u, y * u, z]);
  for (let i = 1; i + 1 < L.length; i++) palm.T.push([0, i + 1, i], [6, 6 + i, 7 + i]);   // the caps, a fan from the corner at 0, 0
  for (let i = 0; i < L.length; i++) { const j = (i + 1) % L.length; palm.T.push([i, j, 6 + j], [i, 6 + j, 6 + i]); }
  const digit = { V: [[2.4 * u, 0.4 * u, 0.4 * u], [2.6 * u, 0.5 * u, 0.5 * u], [2.5 * u, 0.6 * u, 0.6 * u], [-u, 3 * u, 0.5 * u]], T: [[0, 1, 2], [0, 3, 1], [0, 2, 3], [1, 3, 2]] };
  if (signedVolume(digit.V, digit.T) < 0) digit.T = digit.T.map(([a, b, c]) => [a, c, b]);
  assert.deepEqual(shellIssues([{ name: 'palm', ...palm }, { name: 'digit', ...digit }], 1e-12), []);
  // the case as described: the base ring inside the palm, the far end outside, and each edge from the base out of the
  // palm, then in again (the deepest point along it, measured here at 1000 points), then out
  assert.ok(digit.V.slice(0, 3).every((p) => meshSd(p, palm.V, palm.T) > 0) && meshSd(digit.V[3], palm.V, palm.T) < 0);
  let deepest = 0;
  for (let b = 0; b < 3; b++) {
    const sd = Array.from({ length: 1001 }, (_, i) => meshSd(lerp(digit.V[b], digit.V[3], i / 1000), palm.V, palm.T));
    const out = sd.findIndex((x) => x < 0), back = sd.findIndex((x, i) => i > out && x > 0);
    assert.ok(out > 0 && back > out, `edge ${b}-3: leaves the palm and comes back in`);
    deepest = Math.max(deepest, ...sd.slice(back));
  }
  const { positions, index, pieces } = asPieces([{ name: 'palm', ...palm }, { name: 'digit', ...digit }]);
  const got = SHELLS.overlaps(positions, index, pieces, { palm: 'palm' }), read = got.find((o) => o.a === 'digit' && o.b === 'palm')?.depth ?? 0;
  t.diagnostic(`a digit's edges from its base come back into the palm ${(deepest / MM).toFixed(2)} mm deep (1000 points an edge); read ${(read / MM).toFixed(2)} mm`);
  assert.ok(deepest > 0.0003, `the re-entry is ${(deepest / MM).toFixed(2)} mm deep`);
  assert.ok(read >= deepest - 0.0001, `a re-entry ${(deepest / MM).toFixed(2)} mm deep, read ${(read / MM).toFixed(2)} mm: ${JSON.stringify(got)}`);
});

// The allowance of the drawn shells on a tripod (issue #92): HP12's solve lets the thumb touch the index and the
// middle finger, and nothing else. hands/index.js drawnOverlaps, handed level 1's shells with one of them moved toward
// its neighbour (every vertex but its base ring, toward the neighbour's centre): the index in the middle by more than
// 0.3 mm on the reference hand is reported (before the fix the tripod's entry '6-9' gave the pair the thumb's 2.2 mm,
// and 0.8 of the way was not reported); the thumb in the index keeps the contact's 2.2 mm.
test('a tripod\'s drawn index and middle shells get 0.3 mm, the thumb and the fingers of its contact 2.2 mm', (t) => {
  const pose = 'HP12', h = build({ pose, body: REF_HAND, level: 1, variant: 'readable' }), d = rig.handDimensions(REF_HAND, {}), s = d.L / rig.REF_LENGTH;
  assert.equal(getPose(pose).contact.type, 'tripod');
  const { allow } = rig.solvedHand(d, getPose(pose), {}, G0);
  const piece = (n) => h.pieces.find((p) => p.name === n);
  const centre = (p) => [0, 1, 2].map((k) => { let c = 0; for (let v = p.firstVertex; v < p.firstVertex + p.vertices; v++) c += h.positions[3 * v + k] / p.vertices; return c; });
  const moved = (name, into, f) => {
    const p = piece(name), w = sub(centre(piece(into)), centre(p)), P = h.positions.slice();
    for (let v = p.firstVertex + 3; v < p.firstVertex + p.vertices; v++) for (let k = 0; k < 3; k++) P[3 * v + k] += f * w[k];
    return P;
  };
  const said = (P) => H.drawnOverlaps({ allow }, 1, 'readable', d, P, h.index, h.pieces);   // a new solve object: nothing kept
  const raw = (P, a, b) => Math.max(0, ...SHELLS.overlaps(P, h.index, h.pieces, { palm: 'L1_Palm' }).filter((o) => [o.a, o.b].includes(a) && [o.a, o.b].includes(b)).map((o) => o.depth));
  const pair = (a, b) => (o) => [o.a, o.b].includes(a) && [o.a, o.b].includes(b);
  assert.deepEqual(said(h.positions), [], `${pose} as built`);
  // the index moved 0.8 of the way into the middle: deeper than 0.3 mm, and reported against 0.3 mm
  const P = moved('L1_Index', 'L1_Middle', 0.8), deep = raw(P, 'L1_Index', 'L1_Middle'), hit = said(P).filter(pair('L1_Index', 'L1_Middle'));
  assert.ok(deep > 0.0003 * s, `the index moved into the middle overlaps by ${(deep / MM).toFixed(2)} mm only`);
  assert.ok(hit.length > 0, `the index ${(deep / MM).toFixed(2)} mm into the middle on a tripod is not reported`);
  for (const o of hit) assert.ok(Math.abs(o.allowed - 0.0003 * s) < 1e-12, `${o.a} in ${o.b}: allowed ${(o.allowed / MM).toFixed(2)} mm, not 0.3`);
  // the thumb moved toward the index, its contact's finger: an overlap between 0.3 and 2.2 mm is not reported, a deeper
  // one is, against 2.2 mm
  let f = 0, mid = null, past = null;
  for (; f <= 1.5 && past === null; f += 0.02) {
    const Q = moved('L1_Thumb', 'L1_Index', f), x = raw(Q, 'L1_Thumb', 'L1_Index');
    if (mid === null && x > 0.0003 * s && x < 0.0022 * s) mid = { f, x, Q };
    if (x > 0.0025 * s) past = { f, x, Q };
  }
  assert.ok(mid && past, 'the thumb moved toward the index never overlaps it between 0.3 and 2.2 mm, then deeper');
  assert.deepEqual(said(mid.Q).filter(pair('L1_Thumb', 'L1_Index')), [], `the thumb ${(mid.x / MM).toFixed(2)} mm into the index on a tripod is reported`);
  const thumb = said(past.Q).filter(pair('L1_Thumb', 'L1_Index'));
  assert.ok(thumb.length > 0 && thumb.every((o) => Math.abs(o.allowed - 0.0022 * s) < 1e-12), `the thumb ${(past.x / MM).toFixed(2)} mm into the index: ${JSON.stringify(thumb)}`);
  t.diagnostic(`HP12 level 1: the index ${(deep / MM).toFixed(2)} mm into the middle reported against ${(hit[0].allowed / MM).toFixed(2)} mm; the thumb ${(mid.x / MM).toFixed(2)} mm into the index not reported, ${(past.x / MM).toFixed(2)} mm reported against ${(thumb[0].allowed / MM).toFixed(2)} mm`);
});

test('finger bones on the character: each one\'s axes are in the body\'s frame, and turning about its flexion axis curls the finger toward the palm', () => {
  // the 15 finger bones of each hand, the thumb's and the distal ones included. Each axis is compared with the mesh,
  // not with the library's frame: twist runs along the bone (to its child's head; a distal bone, to its piece's
  // centroid, 2.4 to 3.9 degrees off on 2026-11-28), spread is flexion x twist (the bone frame's +X, +Y, +Z), and +20
  // degrees about flexion moves the fingertip toward the palm by a share of the distance it moves (0.068 at least,
  // Thumb_03, on 2026-11-28; the per-bone axes differ from the hand frame only for the thumb)
  const c = make(WOMAN, { hands: { mode: 'articulated', ...both('HP01') } }), P = posedPositions(c);
  const angle = (a, b) => Math.acos(Math.max(-1, Math.min(1, dot(a, b) / (len(a) * len(b))))) * 180 / Math.PI;
  for (const [s, side] of [['L', 'left'], ['R', 'right']]) {
    const palm = c.hands[side].wrist.axes.palm;
    for (const n of H.BONE_NAMES.slice(1)) {
      const name = `${n}_${s}`, b = c.bones.find((x) => x.name === name), child = c.bones.find((x) => x.parent === name);
      assert.ok(b && b.axes, name);
      for (const ax of ['flexion', 'twist', 'spread']) assert.ok(Math.abs(len(b.axes[ax]) - 1) < 1e-9, `${name}.axes.${ax}`);
      assert.ok(Math.abs(dot(b.axes.flexion, b.axes.twist)) < 1e-9 && Math.abs(dot(b.axes.twist, b.axes.spread)) < 1e-9 && Math.abs(dot(b.axes.flexion, b.axes.spread)) < 1e-9, `${name}: orthogonal axes`);
      assert.ok(len(sub(b.axes.spread, cross(b.axes.flexion, b.axes.twist))) < 1e-9, `${name}: spread is flexion x twist`);
      const own = c.pieces.find((p) => p.name === `Hand_${n}_${s}`);
      let centroid = [0, 0, 0]; for (let v = own.v0; v < own.v1; v++) centroid = add(centroid, scl(V3(c.positions, v), 1 / (own.v1 - own.v0)));
      const along = child ? angle(b.axes.twist, sub(child.head, b.head)) : angle(b.axes.twist, sub(centroid, b.head));
      assert.ok(along < (child ? 1e-6 : 6), `${name}: its twist axis is ${along.toFixed(2)} degrees from the bone on the mesh (to ${child ? child.name : 'its piece\'s centroid'})`);
      const turned = posedPositions(c, { [name]: qaxis(b.axes.flexion, 20) });
      const tip = c.pieces.find((p) => p.name === `Hand_${n.replace(/_0[12]$/, '_03')}_${s}`);
      let toward = 0, moved = 0;
      for (let v = tip.v0; v < tip.v1; v++) { const d = sub(V3(turned, v), V3(P, v)); toward += dot(d, palm); moved += len(d); }
      assert.ok(moved / (tip.v1 - tip.v0) > 1 * MM && toward / moved > 0.05, `${name}: +20 deg about its flexion axis moves the fingertip ${(moved / (tip.v1 - tip.v0) / MM).toFixed(2)} mm, ${(toward / moved).toFixed(3)} of it toward the palm`);
    }
  }
});

test('hand level 4: what is given for a hand that is not built is said, the block\'s own fields once, a side\'s with its side', () => {
  // each with the value given (#97: asked was null, so the value was lost), and a pose other than the default HP01,
  // not built either, is said too
  const c = make(WOMAN, { hands: { level: 4, size: 0.7, finger_length: 0.4, left: { pose: 'HP06', grip_radius_m: 0.02 }, right: { pose: 'HP01', thumb: { flexion: 1 } } } });
  assert.deepEqual(c.corrections.filter((k) => k.rule === 'hand-control-ignored').map((k) => [k.channel, k.asked, k.used]), [['hands.size', 0.7, null],
    ['hands.finger_length', 0.4, null], ['hands.left.pose', 'HP06', null], ['hands.left.grip_radius_m', 0.02, null], ['hands.right.thumb', { flexion: 1 }, null]]);
  assert.ok(c.solved);
  assert.deepEqual(make(WOMAN, { hands: { level: 4, ...both('HP01') } }).corrections.filter((k) => k.rule.startsWith('hand-')), []);
});

test('buildHand at level 4 solves nothing, and says each value given as ignored, with its value (#97)', () => {
  // the pose was solved before the early return: a control came back as used (hand-control asked 0.5, used 0.5) on a
  // hand with no vertices, while the generator at the same level solves nothing and says hand-control-ignored
  rig.clearSolveCache();
  const h = build({ pose: 'HP02', body: REF_HAND, level: 4, controls: { size: 0.7, fingers: { index: { curl: 0.5 } } }, grip: { ...G0, grip_radius_m: 0.02 } });
  assert.equal(rig.solveCacheSize(), 0, 'a pose was solved');
  assert.equal(h.vertices, 0); assert.equal(h.angles, null); assert.equal(h.contact, null);
  assert.deepEqual(h.corrections.map((k) => [k.rule, k.path, k.asked, k.used]), [['hand-control-ignored', 'size', 0.7, null],
    ['hand-control-ignored', 'fingers', { index: { curl: 0.5 } }, null], ['hand-control-ignored', 'grip_radius_m', 0.02, null], ['hand-control-ignored', 'pose', 'HP02', null]]);
  assert.match(h.diagnostics.join(' '), /hand level 4: no hand; .*ignored: size, fingers, grip_radius_m, pose/);
  assert.deepEqual(build({ pose: 'HP01', body: REF_HAND, level: 4 }).corrections, [], 'the default pose with nothing given: nothing to say');
  assert.deepEqual(h.wrist.ring, H.wristRing(REF_HAND.ring), 'the forearm\'s end is still where the ring is');
});

test('the library\'s fit: hands/fit.js is what tools/fit_hand_poses.mjs writes for these poses on this mesh', (t) => {
  for (const id of POSES) assert.equal(POSE_FIT[id]?.source, rig.poseHash(getPose(id)), `${id}: the pose changed since the fit (run node tools/fit_hand_poses.mjs)`);
  const start = process.hrtime.bigint(), { ok, diff, written } = checkFit(fitLibrary()), sec = Number(process.hrtime.bigint() - start) / 1e9;
  t.diagnostic(`the 24 poses refitted at ${FIT_KNOTS.length} knots in ${sec.toFixed(1)} s: largest difference ${diff} (bound 1e-4)`);
  assert.ok(written, 'the text of hands/fit.js is not the one tools/fit_hand_poses.mjs writes for its data (edited by hand?)');
  assert.ok(ok, `hands/fit.js is out of date (largest difference ${diff}): run node tools/fit_hand_poses.mjs`);
});

// A knot of the library's fit is solved from the knot before it, and where that misses the contact, over the whole range
// too, kept when it meets it (issue #53): the chain of knots drifted past the tolerance on HP06 and HP08 (2.04 to 2.36 mm
// at 72 and 36 months) and HP13 (2.29 and 2.46 at 12 and 0 months), which the whole range meets, and the child of 6
// (HP06, HP08) and the newborn (HP13) were built 2.02 to 2.43 mm off. HP13's knot at 36 months stays 2.08 mm off: the
// whole range does not meet it there either (measured 2026-11-29)
test('the library\'s fit meets a contact at the knots where the whole range meets it: HP06, HP08, HP13 (#53)', () => {
  const MEETS = { HP06: [168, 120, 72, 36, 12, 0], HP08: [168, 120, 72, 36, 12, 0], HP13: [168, 120, 72, 12, 0] };
  for (const [pose, months] of Object.entries(MEETS)) {
    for (const k of POSE_FIT[pose].knots.filter((x) => months.includes(x.months))) assert.ok(k.miss_m <= rig.CONTACT_TOLERANCE, `${pose} at ${k.months} months: the fit misses by ${(k.miss_m / MM).toFixed(2)} mm`);
    for (const it of sweep()) {
      if (it.pose !== pose || it.controlSet !== null) continue;
      const h = it.hands['0 A|right'], k = h.corrections.find((x) => x.rule === 'hand-contact-missed');
      assert.ok(!k, `${it.bodyName} ${pose}: missed by ${((k?.used ?? 0) / (h.dims.length / rig.REF_LENGTH) / MM).toFixed(2)} mm`);
    }
  }
});

test('the library\'s fit check: a fit.js that differs from the fresh fit in anything the tool writes is out of date, either way round', () => {
  // #95: the check read only the source, the months, changed, the thumb, the movers of the fresh fit, miss_m and error_m
  const changed = (change) => { const f = structuredClone(POSE_FIT); Object.values(f).forEach((p) => p.knots.forEach((k) => change(k, p))); return f; };
  const cases = {
    'the weight of the 12-month knot 0.86 -> 0.5': (k) => { if (k.months === 12) k.weight = 0.5; },
    'the detail': (k) => { k.detail = 'anything'; },
    'the authored block': (k, p) => { p.authored = {}; },
    'one authored angle': (k, p) => { p.authored.mcp_flex_deg += 1; },
    'one mover more': (k) => { k.movers?.push(7); },
    'one mover fewer': (k) => { k.movers?.pop(); },
    'changed': (k) => { k.changed = !k.changed; },
    'a field added to a knot': (k) => { k.extra = 1; },
    'a thumb angle 0.001 deg off': (k) => { k.thumb.opposition += 1e-3; },
  };
  for (const [name, change] of Object.entries(cases)) {
    const f = changed(change);
    for (const diff of [fitDifference(POSE_FIT, f), fitDifference(f, POSE_FIT)]) {
      assert.ok(diff > 1e-4 && !Number.isNaN(diff), `${name}: largest difference ${diff}, bound 1e-4`);
    }
    assert.equal(checkFit(POSE_FIT, f, fitText(f)).ok, false, `${name}: checkFit passes`);
  }
  // within the bound, a measured field may differ (another machine's rounding); the text must be the tool's own
  const near = changed((k) => { k.thumb.opposition += 1e-5; });
  assert.ok(fitDifference(POSE_FIT, near) <= 1e-4 && fitDifference(near, POSE_FIT) <= 1e-4);
  assert.equal(checkFit(near).ok, true);
  const text = fitText(POSE_FIT);
  assert.deepEqual(checkFit(POSE_FIT, POSE_FIT, text), { ok: true, diff: 0, written: true });
  assert.equal(checkFit(POSE_FIT, POSE_FIT, text.replace('do not edit by hand', 'edit freely')).ok, false, 'a header edited by hand');
  assert.equal(checkFit(POSE_FIT, POSE_FIT, text.replace('},\n  HP02:', '},\n\n  HP02:')).ok, false, 'a line added between poses');
});

test('tools/fit_hand_poses.mjs writes hands/fit.js again when it is missing or does not parse; a solve from the fit says why it cannot (#97)', (t) => {
  // the tool and hands/rig.js imported hands/fit.js statically, so neither loaded without it: the tool could not run
  // to write the file it exists to write
  const here = fileURLToPath(new URL('..', import.meta.url)), tmp = realpathSync(mkdtempSync(join(tmpdir(), 'fit-missing-')));
  t.after(() => rmSync(tmp, { recursive: true, force: true }));
  for (const f of ['growth.js', 'dna.js', 'generator.js']) cpSync(join(here, f), join(tmp, f));
  for (const dir of ['hands', 'tools']) cpSync(join(here, dir), join(tmp, dir), { recursive: true });
  const fit = join(tmp, 'hands', 'fit.js'), text = readFileSync(join(here, 'hands', 'fit.js'), 'utf8');
  writeFileSync(fit, 'export const POSE_FIT = {\n');   // a merge left half of it
  const probe = spawnSync(process.execPath, ['--input-type=module', '-e', `const rig = await import(${JSON.stringify(pathToFileURL(join(tmp, 'hands', 'rig.js')).href)});
    const H = await import(${JSON.stringify(pathToFileURL(join(tmp, 'hands', 'index.js')).href)});
    let why;
    try { const h = H.buildHand({ pose: 'HP01', level: 2 }); why = h.ok ? 'built' : h.errors[0].message; } catch (e) { why = e.message; }
    console.log(JSON.stringify({ failed: rig.FIT.error !== null, why }));`], { encoding: 'utf8' });
  assert.equal(probe.status, 0, `rig.js and index.js load without a fit.js that parses: ${probe.stderr.split('\n').slice(0, 3).join(' ')}`);
  const said = JSON.parse(probe.stdout.trim().split('\n').at(-1));
  assert.equal(said.failed, true, 'rig.FIT says the fit did not load');
  assert.match(said.why, /hands\/fit\.js could not be loaded \(.+\): run node tools\/fit_hand_poses\.mjs/, 'a hand that starts from the fit says why it cannot');
  const check = spawnSync(process.execPath, [join(tmp, 'tools', 'fit_hand_poses.mjs'), '--check'], { encoding: 'utf8' });
  assert.equal(check.status, 1, `--check on a fit.js that does not parse: exit ${check.status} ${check.stderr.split('\n')[0]}`);
  rmSync(fit);
  const run = spawnSync(process.execPath, [join(tmp, 'tools', 'fit_hand_poses.mjs')], { encoding: 'utf8' });
  assert.equal(run.status, 0, `the tool with no fit.js: exit ${run.status} ${run.stderr.split('\n')[0]}`);
  assert.equal(readFileSync(fit, 'utf8'), text, 'the fit.js it writes is this one');
});

test('tools/fit_hand_poses.mjs refuses an argument it does not know before it fits or writes anything (#97)', () => {
  // the only argument read was --check: --help, -h or a mistyped --chek ran the whole fit and rewrote hands/fit.js
  const tool = fileURLToPath(new URL('../tools/fit_hand_poses.mjs', import.meta.url));
  const file = fileURLToPath(new URL('../hands/fit.js', import.meta.url)), text = readFileSync(file, 'utf8'), mtime = statSync(file).mtimeMs;
  for (const args of [['--chek'], ['--check', '--verbose'], ['check'], ['-c']]) {
    const run = spawnSync(process.execPath, [tool, ...args], { encoding: 'utf8', timeout: 60000 });
    assert.equal(run.status, 2, `${args.join(' ')}: exit ${run.status}, ${run.stdout.split('\n')[0]}`);
    assert.match(run.stderr, /^unknown arguments? .*: nothing fitted, hands\/fit\.js not written\nusage: /, args.join(' '));
  }
  for (const flag of ['--help', '-h']) {
    const run = spawnSync(process.execPath, [tool, flag], { encoding: 'utf8', timeout: 60000 });
    assert.equal(run.status, 0, `${flag}: exit ${run.status}`);
    assert.match(run.stdout, /^usage: node tools\/fit_hand_poses\.mjs \[--check\]/, flag);
  }
  assert.equal(readFileSync(file, 'utf8'), text, 'hands/fit.js was rewritten');
  assert.equal(statSync(file).mtimeMs, mtime, 'hands/fit.js was written');
});

test('neighbouring bodies get neighbouring thumbs: no thumb angle of a pose changes by more than its bound between two neighbours', async (t) => {
  const { continuity, ageLine, idLine, AGE_LINES, ADULT_LINES, BOUND_DEG } = await import('../tools/hand_continuity.mjs');
  // The thumb's search is seeded with the library's fit for the hand's age (rig.solveThumb), so that two bodies next to
  // each other land on answers next to each other: a thumb that jumps shows as a pop when a character ages. The bounds
  // are regression bounds, degrees: the largest change of a thumb angle between two neighbours over the whole sweep of
  // tools/hand_continuity.mjs, as it measured them on 2026-11-28. BOUND_DEG (9 along the ages, 6 between adult
  // neighbours) holds every pose but the ones named here: on the pair where each changes most, both hands miss their
  // contact (hand-contact-missed) and the search lands on two answers that each miss. HP10 (9.000, female 174 -> 177
  // months) and HP19 (6.000, F_H01_C05 -> F_H02_C05) reach BOUND_DEG exactly. A named pose is also measured on the pair
  // where the sweep found its largest change. After a change to the solver, the fit or the proportions, run the tool
  // and write here what it measures. HP23 (the thumb on the little finger) was named at 25.016 along the ages until a
  // young child's folded little finger stopped being opened to under half its fold (issue #78): 6.767 since. HP12 was
  // named at 17.453 along the ages (female 195 -> 198 months) and 13.438 between adults (F_H05_C04 -> F_H05_C05) until
  // its tripod became one the mesh meets (issue #53): 8.859 along the ages since, under BOUND_DEG, and 8.109 between
  // adults, on the pair named. HP21 (the card) was named at 31.952 along the ages (female 3 -> 6 months) and 9.297
  // between adults (M_H05_C09 -> M_H05_C10) until its curl cap of x3 and a thenar that does not rise with the forearm
  // (issue #230): 8.972 along the ages and 3.516 between adults since, on the whole sweep (the next test).
  const NAMED = {
    ages: {},
    adults: { HP12: { bound: 8.2, at: idLine(['M_H08_C05', 'M_H09_C05']) } },  // measured 8.109
  };
  // The sample, every pose on it: each knot of the child weight (the library's fit is kept at them) and the age 3 months
  // after it, the sexes in turn; between adults a pair of builds and a pair of heights, the pairs where the sweep found
  // the two largest changes of the poses not named (HP10 5.500, HP19 6.000).
  const SAMPLE = { ages: rig.CHILD_WEIGHT_KNOTS.map(([months], i) => ageLine(i % 2 ? 'male' : 'female', [months, months + 3])),
    adults: [idLine(['M_H05_C09', 'M_H05_C10']), idLine(['F_H01_C05', 'F_H02_C05'])] };
  const start = process.hrtime.bigint(), cpu0 = process.cpuUsage(), over = [], said = [], f3 = (x) => x.toFixed(3);
  let hands = 0;
  for (const kind of ['ages', 'adults']) {
    const all = continuity(SAMPLE[kind], POSES), worst = { ...all.worst }, sampled = new Set(SAMPLE[kind].flat().map((b) => b.name));
    hands += all.hands;
    for (const [pose, n] of Object.entries(NAMED[kind])) {   // on its own pair only the named pose is solved
      const own = continuity([n.at], [pose]).worst[pose];
      hands += n.at.filter((b) => !sampled.has(b.name)).length;
      if (own.deg > worst[pose].deg) worst[pose] = own;
    }
    for (const pose of POSES) {
      const w = worst[pose], bound = NAMED[kind][pose]?.bound ?? BOUND_DEG[kind];
      if (w.deg > bound) over.push(`${pose} ${w.angle} changes by ${f3(w.deg)} degrees from ${w.from} to ${w.to} (bound ${bound})`);
    }
    const rest = POSES.filter((p) => !NAMED[kind][p]).reduce((a, p) => (worst[p].deg > worst[a].deg ? p : a));
    said.push(`${kind} (${all.pairs} pairs, a named pose also on its own): ${Object.keys(NAMED[kind]).map((p) => `${p} ${f3(worst[p].deg)}`).join(', ') || 'none named'}, the largest of the other poses ${rest} ${f3(worst[rest].deg)} (bound ${BOUND_DEG[kind]})`);
  }
  const cpu = process.cpuUsage(cpu0), sec = Number(process.hrtime.bigint() - start) / 1e9, whole = [AGE_LINES(), ADULT_LINES()].map((lines) => lines.reduce((n, l) => n + l.length - 1, 0));
  t.diagnostic(`${hands} hands in ${sec.toFixed(1)} s (${((cpu.user + cpu.system) / 1e6).toFixed(1)} s of CPU); the largest change of a thumb angle between two neighbours, degrees: ${said.join('; ')}`);
  t.diagnostic(`covered: every pose at each knot of the child weight and 3 months after it (the sexes in turn) and on two pairs of adults, a named pose also where its largest change is; left to tools/hand_continuity.mjs: all ${whole[0]} pairs of ages and ${whole[1]} of adults`);
  assert.equal(over.length, 0, `a thumb jumps between two neighbouring bodies: ${over.join('; ')}. Is the search still seeded with the library's fit (rig.solveThumb)? node tools/hand_continuity.mjs measures every pair`);
});

// Issue #230: HP21 (the card) meets its contact only when the index it holds curls to x3 of its authored angles. With
// that cap the heavy builds landed on thumbs 33.7 degrees apart (M_H05_C09 -> M_H05_C10), the thenar following their
// forearms, so the cap stayed at x2.2 and HP21 missed on every body, 7.6 to 13.0 mm on the tests' four, and jumped
// 31.952 degrees between 3 and 6 months. Measured on 2026-11-30: 0.984 between C09 and C10, 1.478 between 3 and 6
// months; the bounds are BOUND_DEG.
test('HP21, the card: the heavy builds keep one thumb and meet the card, and the young ages keep one thumb (#230)', async (t) => {
  const { continuity, ageLine, idLine, BOUND_DEG } = await import('../tools/hand_continuity.mjs');
  const heavy = idLine(['M_H05_C08', 'M_H05_C09', 'M_H05_C10']), young = ageLine('female', [3, 6]);
  const adults = continuity([heavy], ['HP21']).worst.HP21, ages = continuity([young], ['HP21']).worst.HP21;
  t.diagnostic(`HP21's largest change of a thumb angle: ${adults.deg.toFixed(3)} degrees between ${adults.from} and ${adults.to}, ${ages.deg.toFixed(3)} between ${ages.from} and ${ages.to}`);
  assert.ok(adults.deg <= BOUND_DEG.adults, `${adults.angle} ${adults.deg.toFixed(3)} degrees from ${adults.from} to ${adults.to}`);
  assert.ok(ages.deg <= BOUND_DEG.ages, `${ages.angle} ${ages.deg.toFixed(3)} degrees from ${ages.from} to ${ages.to}`);
  for (const b of heavy) {
    const h = build({ pose: 'HP21', body: bodyOf(b.dna), level: 2 });
    assert.deepEqual(h.corrections.filter((k) => k.rule === 'hand-contact-missed' || k.rule === 'hand-collision').map((k) => k.detail), [], b.name);
  }
});

// ---------------------------------------------------------------- the Hand DNA

test('the Hand DNA: the maintainer\'s three examples validate, and build through generate()', () => {
  for (const ex of EXAMPLES) {
    const v = H.validateHands(ex.hands);
    assert.deepEqual(v.errors, [], ex.id); assert.deepEqual(v.spec, ex.hands, `${ex.id}: nothing changed`);
    const c = make(WOMAN, { hands: ex.hands });
    assert.equal(c.hands.mode, ex.hands.mode); assert.equal(c.hands.level, ex.hands.mode === 'articulated' ? 0 : 1);
    assert.equal(c.hands.left.pose, ex.hands.left.pose); assert.equal(c.hands.right.pose, ex.hands.right.pose);
    assert.equal(c.bones.length, ex.hands.mode === 'articulated' ? 53 : 23);
    assert.ok(c.solved, `${ex.id}: ${JSON.stringify(c.corrections.filter((k) => !k.rule.startsWith('hand-')))}`);
    assert.equal(c.hands.given, true);
  }
});

test('the Hand DNA: HP25 and a negative radius are refused with their codes', () => {
  for (const n of NEGATIVE) {
    const spec = { left: { pose: 'HP01' }, right: n.block }, v = H.validateHands(spec);
    assert.equal(v.ok, false); assert.equal(v.spec, null);
    assert.deepEqual(v.errors.map((e) => [e.stage, e.code, e.path]), [['hands', n.code, n.path]]);
    const c = generate(WOMAN, { hands: spec });
    assert.equal(c.ok, false); assert.deepEqual(c.errors.map((e) => [e.stage, e.code, e.path]), [['hands', n.code, n.path]]);
    assert.ok(c.errors[0].message.length > 10);
  }
});

test('buildHand takes null, and undefined, as the default for each of its own arguments, as its comment says (#97)', () => {
  // side, pose, body.ring, body.months and body.fat null were refused (TYPE), and a body key given as undefined passed
  // the check, then replaced the reference value in handDimensions' spread: { length: undefined } was refused (BODY)
  const ref = build({ body: REF_HAND, level: 2 });
  for (const [what, args] of [['side', { side: null }], ['pose', { pose: null }], ['body.length undefined', { body: { ...REF_HAND, length: undefined } }],
    ['body.length null', { body: { ...REF_HAND, length: null } }], ['body.ring', { body: { ...REF_HAND, ring: null } }], ['body.ring.w', { body: { ...REF_HAND, ring: { ...REF_HAND.ring, w: null } } }],
    ['body.months', { body: { ...REF_HAND, months: null } }], ['body.fem', { body: { ...REF_HAND, fem: undefined } }], ['body.fat', { body: { ...REF_HAND, fat: null } }]]) {
    const h = H.buildHand({ body: REF_HAND, level: 2, ...args });
    assert.ok(h.ok, `${what}: ${JSON.stringify(h.errors)}`);
    assert.deepEqual([h.side, h.pose, h.positions], [ref.side, ref.pose, ref.positions], what);
  }
  // the reference body's own months are 360, REF_HAND's 168: both adult, the same hand
  assert.equal(H.buildHand({ level: 2, body: { months: null } }).dims.key, H.buildHand({ level: 2 }).dims.key);
});

test('the validator\'s lists are frozen: no module can widen what is accepted (#97)', () => {
  // HAND_LEVELS was not frozen and held the validator's own mode lists by reference: after
  // HAND_LEVELS[1].modes.push('articulated') a block with mode articulated at level 1 was accepted
  const block = { mode: 'articulated', level: 1, ...both('HP01') };
  assert.equal(H.validateHands(block).errors?.[0]?.code, 'MODE_LEVEL_MISMATCH');
  const L1 = H.HAND_LEVELS.find((l) => l.level === 1);
  for (const [what, list, value] of [['HAND_LEVELS', H.HAND_LEVELS, {}], ['level 1 modes', L1.modes, 'articulated'], ['rig.FINGERS', rig.FINGERS, 'extra'], ['BONE_NAMES', H.BONE_NAMES, 'X']]) {
    let pushed = false;
    try { list.push(value); pushed = true; } catch (e) { assert.ok(e instanceof TypeError, `${what}: ${e}`); }
    if (pushed) list.pop();
    assert.equal(pushed, false, `${what} took a value`);
  }
  assert.throws(() => { L1.variants.budget.triangles = 1; }, TypeError, 'a variant\'s counts');
  assert.equal(H.validateHands(block).errors?.[0]?.code, 'MODE_LEVEL_MISMATCH');
  assert.equal(H.validateHands({ ...both('HP01'), right: { pose: 'HP01', fingers: { extra: { curl: 1 } } } }).errors?.[0]?.code, 'UNKNOWN_KEY');
});

test('the Hand DNA: unknown keys, wrong types and out-of-range values are refused, nothing is repaired, the input is not touched', () => {
  const base = { left: { pose: 'HP01' }, right: { pose: 'HP01' } };
  const cases = [
    [{ ...base, colour: 'red' }, 'UNKNOWN_KEY', 'colour'],
    [{ ...base, right: { pose: 'HP01', curl: 1 } }, 'UNKNOWN_KEY', 'right.curl'],
    [{ ...base, right: { pose: 'HP01', fingers: { thumb: { curl: 1 } } } }, 'UNKNOWN_KEY', 'right.fingers.thumb'],
    [{ ...base, right: { pose: 'HP01', object: { shape: 'cylinder', size: 1 } } }, 'UNKNOWN_KEY', 'right.object.size'],
    [{ ...base, size: '0.5' }, 'TYPE', 'size'],
    [{ ...base, size: NaN }, 'TYPE', 'size'],
    [{ ...base, size: Infinity }, 'TYPE', 'size'],
    [{ ...base, level: 1.5 }, 'TYPE', 'level'],
    [{ ...base, right: { pose: 1 } }, 'TYPE', 'right.pose'],
    [{ ...base, right: 'HP01' }, 'TYPE', 'right'],
    [{ ...base, right: { pose: 'HP06', grip_radius_m: '2cm' } }, 'TYPE', 'right.grip_radius_m'],
    [{ ...base, right: { pose: 'HP01', fingers: { index: 1 } } }, 'TYPE', 'right.fingers.index'],
    [{ ...base, size: 1.2 }, 'RANGE', 'size'],
    [{ ...base, palm_width: -0.1 }, 'RANGE', 'palm_width'],
    [{ ...base, level: 5 }, 'RANGE', 'level'],
    [{ ...base, right: { pose: 'HP01', fingers: { index: { curl: 2 } } } }, 'RANGE', 'right.fingers.index.curl'],
    [{ ...base, right: { pose: 'HP01', thumb: { opposition: -1.5 } } }, 'RANGE', 'right.thumb.opposition'],
    [{ ...base, right: { pose: 'HP06', grip_radius_m: 0.6 } }, 'RANGE', 'right.grip_radius_m'],
    [{ ...base, right: { pose: 'HP06', grip_strength: 1.5 } }, 'RANGE', 'right.grip_strength'],
    [{ ...base, right: { pose: 'HP06', object: { orientation_deg: 120 } } }, 'RANGE', 'right.object.orientation_deg'],
    [{ ...base, mode: 'rigid' }, 'ENUM', 'mode'],
    [{ ...base, mirror: 'both' }, 'ENUM', 'mirror'],
    [{ ...base, dominant_hand: 'both' }, 'ENUM', 'dominant_hand'],
    [{ ...base, right: { pose: 'HP06', object: { shape: 'cone' } } }, 'ENUM', 'right.object.shape'],
    [{ right: { pose: 'HP01' } }, 'REQUIRED', 'left'],
    [{ ...base, right: {} }, 'REQUIRED', 'right.pose'],
    [{ ...base, mode: 'articulated', level: 2 }, 'MODE_LEVEL_MISMATCH', 'mode'],
    [{ ...base, mode: 'simplified', level: 1 }, 'MODE_LEVEL_MISMATCH', 'mode'],
    [[], 'TYPE', ''],
  ];
  const deepFreeze = (o) => { if (o && typeof o === 'object') { Object.freeze(o); Object.values(o).forEach(deepFreeze); } return o; };
  for (const [spec, code, path] of cases) {
    const before = JSON.stringify(spec); deepFreeze(spec);
    const v = H.validateHands(spec);
    assert.equal(v.ok, false, before); assert.equal(v.spec, null);
    assert.ok(v.errors.some((e) => e.stage === 'hands' && e.code === code && e.path === path), `${before}: ${JSON.stringify(v.errors)}`);
    const c = generate(WOMAN, { hands: spec });
    assert.equal(c.ok, false, before); assert.ok(c.errors.every((e) => e.stage === 'hands'), JSON.stringify(c.errors));
    assert.equal(JSON.stringify(spec), before, 'the input is not touched');
  }
  // a valid block comes back as given (the mirrored side copied, nothing else changed)
  const full = { mode: 'articulated', level: 0, size: 0.3, palm_width: 0.6, finger_length: 0.7, finger_thickness: 0.2, dominant_hand: 'left', mirror: 'none',
    left: { pose: 'HP06', grip_radius_m: 0.018, object: { shape: 'cylinder', orientation_deg: -10 }, grip_strength: 0.7, fingers: { index: { curl: 0.2, spread: -0.3, twist: 0.1, length: 0.4, thickness: 0.6 } }, thumb: { flexion: 0.1, abduction: -0.2, opposition: 0.3 } },
    right: { pose: 'HP10' } };
  assert.deepEqual(H.validateHands(full).spec, full);
  const mirrored = H.validateHands({ mirror: 'right_to_left', right: { pose: 'HP10', fingers: { index: { curl: 0.4 } } } });
  assert.deepEqual(mirrored.spec.left, { pose: 'HP10', fingers: { index: { curl: 0.4 } } });
});

test('generate() options: every error is explicit, with its stage; what is checked is what is built', () => {
  const codeOf = (r) => r.errors.map((e) => `${e.stage} ${e.code} ${e.path}`);
  assert.deepEqual(codeOf(generate(WOMAN, { hand: both('HP01') })), ['generator UNKNOWN_KEY options.hand']);
  assert.deepEqual(codeOf(generate(WOMAN, 'HP01')), ['generator TYPE options']);
  assert.deepEqual(codeOf(generate(WOMAN, { hands: 'HP01' })), ['hands TYPE ']);
  assert.deepEqual(codeOf(generate(WOMAN, { handVariant: 'nope' })), ['hands ENUM handVariant']);
  assert.deepEqual(codeOf(generate(WOMAN, { hands: { level: 2, ...both('HP01') }, handVariant: 'readable' })), ['hands ENUM handVariant']);
  assert.deepEqual(codeOf(generate(WOMAN, { hands: { level: 0, ...both('HP01') }, handVariant: 'budget' })), ['hands ENUM handVariant']);
  // a block that answers differently each time it is read: it is read once, and that is what is built
  let reads = 0;
  const tricky = { left: { pose: 'HP01' }, right: { get pose() { reads++; return reads === 1 ? 'HP10' : 'HP25'; } } };
  const c = generate(WOMAN, { hands: tricky });
  assert.ok(c.ok); assert.equal(c.hands.right.pose, 'HP10'); assert.equal(reads, 1);
});

test('generate() refuses options that are not a plain object, a Map or a Date included, instead of dropping what they carry (#97)', () => {
  // the options were tested after the copy, and the copy of any object that is not an array is a plain {} of its own
  // keys: generate(dna, new Map([['hands', { level: 0 }]])) and generate(dna, new Date()) built the default hands
  const codeOf = (r) => (r.ok ? 'built' : r.errors.map((e) => `${e.stage} ${e.code} ${e.path}`).join('; '));
  class Options { constructor() { this.hands = { level: 0, ...both('HP01') }; } }
  for (const [what, o] of [['a Map', new Map([['hands', { level: 0 }]])], ['a Date', new Date()], ['a class instance', new Options()],
    ['an object inheriting the hands', Object.create({ hands: { level: 0, ...both('HP01') } })], ['an array', []]]) {
    assert.equal(codeOf(generate(WOMAN, o)), 'generator TYPE options', what);
  }
  assert.equal(codeOf(generate(WOMAN, Object.assign(Object.create(null), { hands: { level: 2, ...both('HP01') } }))), 'built', 'a null-prototype object is plain');
  assert.equal(codeOf(generate(WOMAN, undefined)), 'built'); assert.equal(codeOf(generate(WOMAN, null)), 'built');
});

// ---------------------------------------------------------------- the integration

const LEVEL_OPTIONS = [
  ['1', {}], ['1:budget', { handVariant: 'budget' }], ['1:readable', { handVariant: 'readable' }],
  ['0', { hands: { mode: 'articulated', level: 0, ...both('HP04') } }], ['0', { hands: { mode: 'preset', level: 0, ...both('HP04') } }],
  ['2', { hands: { level: 2, ...both('HP04') } }], ['3', { hands: { level: 3, ...both('HP04') } }], ['4', { hands: { level: 4, ...both('HP04') } }],
];
const handTriangles = (c, s) => c.pieces.filter((p) => p.name.startsWith('Hand_') && p.name.endsWith('_' + s)).reduce((n, p) => n + p.t1 - p.t0, 0);

test('the character\'s triangles are the body\'s plus the hands\', at every level and variant', (t) => {
  assert.equal(gen.TRIANGLES[1], gen.CHARACTER_TRIANGLES['1']); assert.equal(gen.TRIANGLES[1], 532);
  assert.equal(gen.BODY_TRIANGLES, 392);
  const rows = [];
  for (const [key, options] of LEVEL_OPTIONS) {
    const c = make(WOMAN, options), hand = gen.HAND_TRIANGLES[key];
    assert.equal(c.measures.triangles, gen.CHARACTER_TRIANGLES[key], key);
    assert.equal(c.index.length / 3, c.measures.triangles);
    for (const s of ['L', 'R']) assert.equal(handTriangles(c, s), hand, `${key} ${s}`);
    assert.deepEqual(c.measures.hand_triangles, { left: hand, right: hand });
    // the body is the same 392 triangles, plus the forearms' end caps when there is no hand
    assert.equal(c.measures.triangles - 2 * hand, gen.BODY_TRIANGLES + (hand ? 0 : 8), key);
    rows.push(`${key}: ${c.measures.triangles}`);
  }
  t.diagnostic(`character triangles by hand level: ${rows.join(', ')}`);
});

const ringDeviation = (c) => {
  let m = 0;
  for (const side of ['left', 'right']) { const w = c.hands[side].wrist; for (let k = 0; k < 6; k++) m = Math.max(m, len(sub(w.forearm_ring[k], w.hand_ring[k]))); }
  return m;
};
const ringCentre = (r) => scl(r.reduce((a, p) => add(a, p), [0, 0, 0]), 1 / 6);
test('the hands meet the forearms on the 52 cases, newborn to 100 (level 1), and on a quarter of them at level 0', (t) => {
  let worst = 0, worstCentre = 0;
  const check = (c, what) => {
    worst = Math.max(worst, ringDeviation(c));
    for (const side of ['left', 'right']) {
      const w = c.hands[side].wrist;
      worstCentre = Math.max(worstCentre, len(sub(ringCentre(w.forearm_ring), w.pivot)));
      assert.deepEqual(c.bones.find((b) => b.name === w.bone).rest, [0, 0, 0, 1], `${what}: the hand bone turns with its forearm`);
      assert.deepEqual(c.hands[side].body.ring, { w: c.hands[side].body.ring.w, f: c.hands[side].body.ring.f, b: c.hands[side].body.ring.f }, 'the forearm\'s ring has b = f');
    }
    assert.ok(c.solved, `${what}: ${JSON.stringify(c.corrections.filter((k) => !k.rule.startsWith('hand-')))}`);
  };
  let worstExcess = -Infinity;   // level 0's collar on each case's rings (issue #93): the forearm's end stays inside
  for (const d of CASES) {
    const c = make(d); check(c, d.id);
    for (const side of ['left', 'right']) worstExcess = Math.max(worstExcess, mesh0._internal.connectorPiece(rig.handDimensions(c.hands[side].body, {})).fit.excess);
  }
  assert.ok(worstExcess <= 0, `the forearm's end ring leaves level 0's collar by ${worstExcess / MM} mm on a case`);
  for (const d of CASES.filter((_, i) => i % 4 === 0)) {
    const c = make(d, { hands: { mode: 'preset', level: 0, ...both('HP01') } }); check(c, `${d.id} level 0`);
    assert.deepEqual(c.corrections.filter((k) => k.rule === 'hand-wrist-open'), [], `${d.id} level 0`);
  }
  // a posed arm carries both rings together
  const c = make(WOMAN), P = posedPositions(c, { UpperArm_L: qaxis([0, 0, 1], -30), LowerArm_L: qaxis([1, 0, 0], 70), UpperArm_R: qaxis([1, 0, 0], 40) });
  for (const s of ['L', 'R']) {
    const fore = c.pieces.find((p) => p.name === 'Forearm_' + s), palm = c.pieces.find((p) => p.name === 'Hand_' + s);
    for (let k = 0; k < 6; k++) worst = Math.max(worst, len(sub(V3(P, fore.v1 - 6 + k), V3(P, palm.v0 + k))));
  }
  t.diagnostic(`the hand's base against the forearm's end: worst ${worst.toExponential(2)} m (float32 positions); the ring's centre against the pivot: ${worstCentre.toExponential(2)} m; level 0's collar holds the forearm's swept end by ${(-worstExcess / MM).toFixed(2)} mm at least`);
  assert.ok(worst < 1e-6, `${worst} m`); assert.ok(worstCentre < 1e-6, `${worstCentre} m`);
});

test('the wrist on the character: the pivot does not move with the pose or the level, and the connector closes the joint through the wrist interface', (t) => {
  const pivots = new Set();
  for (const [, options] of LEVEL_OPTIONS) for (const pose of ['HP01', 'HP10']) {
    const o = options.hands ? { ...options, hands: { ...options.hands, ...both(pose) } } : { ...options, hands: both(pose) };
    const c = make(WOMAN, o);
    pivots.add(JSON.stringify([c.hands.left.wrist.pivot, c.hands.right.wrist.pivot].map((p) => p.map((x) => x.toFixed(9)))));
    // the hand itself on the pivot, for every option that builds one (level 4 has no hand ring): its base ring on the
    // forearm's end, and the ring's centre on the pivot
    if (c.hands.left.triangles) {
      assert.ok(ringDeviation(c) < 1e-6, `${JSON.stringify(o.hands)}: the hand's base ring is ${ringDeviation(c)} m from the forearm's end`);
      for (const side of ['left', 'right']) { const w = c.hands[side].wrist, off = len(sub(ringCentre(w.hand_ring), w.pivot)); assert.ok(off < 1e-6, `${side} ${JSON.stringify(o.hands)}: the hand ring's centre is ${off} m from the pivot`); }
    } else assert.equal(c.hands.left.wrist.hand_ring, null);
    const ax = c.hands.left.wrist.axes;   // the left hand (at +x): fingers down, palm toward the thigh (-x), thumb forward (+z)
    assert.ok(len(sub(ax.fingers, [0, -1, 0])) < 1e-9 && len(sub(ax.palm, [-1, 0, 0])) < 1e-9 && len(sub(ax.thumb, [0, 0, 1])) < 1e-9, JSON.stringify(ax));
  }
  assert.equal(pivots.size, 1, [...pivots].join('\n'));
  const gaps = {};
  for (const [name, options] of [['level 0', { hands: { mode: 'preset', level: 0, ...both('HP01') } }], ['level 1 readable', { hands: both('HP01'), handVariant: 'readable' }], ['level 1 budget', { hands: both('HP01') }]]) {
    const c = make(WOMAN, options), g = characterWristGap(c);
    gaps[name] = g.gap / c.hands.left.body.length;
    t.diagnostic(`${name} on the adult woman: largest gap at the wrist ${(g.gap / MM).toFixed(2)} mm (${gaps[name].toFixed(4)} L)${g.at ? ` at ${JSON.stringify(g.at)}` : ''}, flexion -70..70 and deviation -20..30 in 10 degree steps`);
  }
  assert.ok(gaps['level 0'] <= 1e-6, `level 0: ${gaps['level 0']} L`);
  assert.ok(gaps['level 1 readable'] <= L1_GAP.readable, `readable: ${gaps['level 1 readable']} L`);
  assert.ok(gaps['level 1 budget'] <= L1_GAP.budget, `budget: ${gaps['level 1 budget']} L`);
});

test('every pose builds at every level through generate(), finite and solved, with its colliders inside its pieces', (t) => {
  let n = 0, worstInside = Infinity;
  const check = (c, what) => {
    n++;
    assert.ok(c.positions.every(Number.isFinite), what);
    assert.ok(c.solved, `${what}: ${JSON.stringify(c.corrections.filter((k) => k.rule === 'overlap' || k.rule === 'hand-collision' || (k.rule.endsWith('-limit') && !k.rule.startsWith('hand-'))))}`);
    for (const s of ['L', 'R']) for (const sh of characterShells(c, s)) {
      const k = sh.piece.collider;
      assert.ok(k.r > 0, `${what} ${sh.name}`);
      for (let i = 0; i <= 8; i++) {
        const depth = meshSd(lerp(k.a, k.b, i / 8), sh.V, sh.T);
        worstInside = Math.min(worstInside, depth / k.r);
        assert.ok(depth >= k.r * (1 - 1e-6), `${what} ${sh.name}: the collider reaches out of its piece (${depth} < ${k.r})`);
      }
    }
  };
  for (const pose of POSES) {
    for (const variant of ['budget', 'readable']) check(make(LEAN_MAN, { hands: { level: 1, ...both(pose) }, handVariant: variant }), `${pose} level 1 ${variant}`);
    for (const level of [2, 3]) check(make(LEAN_MAN, { hands: { level, ...both(pose) } }), `${pose} level ${level}`);
    for (const mode of ['articulated', 'preset']) check(make(WOMAN, { hands: { mode, level: 0, ...both(pose) } }), `${pose} level 0 ${mode}`);
  }
  // bodies where a bent finger of level 1 'readable' has no point inside all its faces' planes: generate() failed
  // there (INTERNAL) until the colliders of such pieces were measured by their signed distance
  check(make(WOMAN, { hands: both('HP04'), handVariant: 'readable' }), 'adult woman HP04 level 1 readable');
  check(make(presetDNA({ sex: 'male', age_months: 1020 }), { hands: both('HP10'), handVariant: 'readable' }), 'elderly man HP10 level 1 readable');
  for (const pose of ['HP01', 'HP09']) { const c = make(WOMAN, { hands: { level: 4, ...both(pose) } }); n++; assert.equal(c.hands.left.triangles, 0); assert.equal(c.hands.left.pieces.length, 0); }
  t.diagnostic(`${n} characters; the colliders' axes lie at least ${worstInside.toFixed(2)} of their radius inside their pieces`);
});

// Every vertex of each hand against its thigh's surface: the Thigh piece (a hip ring and a knee ring of six, joined by
// twelve triangles) closed at its two rings, so that inside it is a volume. The clearance is the vertex's distance to
// that surface, negative inside; with the count of hand vertices measured (all of them), and no collider of the hand
// meeting the thigh's.
function thighClearance(c) {
  const P = posedPositions(c); let worst = Infinity, compared = 0;
  for (const s of ['L', 'R']) {
    const th = c.pieces.find((p) => p.name === 'Thigh_' + s), V = [];
    for (let v = th.v0; v < th.v1; v++) V.push(V3(P, v));
    assert.equal(V.length, 12, `Thigh_${s}: two rings of six`);
    const T = []; for (let t = th.t0; t < th.t1; t++) T.push([0, 1, 2].map((k) => c.index[3 * t + k] - th.v0));
    for (const [first, centre] of [[0, 12], [6, 13]]) {
      V.push(scl(V.slice(first, first + 6).reduce((a, p) => add(a, p), [0, 0, 0]), 1 / 6));
      for (let k = 0; k < 6; k++) T.push([centre, first + k, first + (k + 1) % 6]);
    }
    // the caps' winding follows the tube's: each edge of a ring is used once each way
    const tube = T.slice(0, 12), caps = T.slice(12), E = new Set(tube.flatMap(([a, b, d]) => [`${a},${b}`, `${b},${d}`, `${d},${a}`]));
    const closed = caps.map(([m, a, b]) => (E.has(`${a},${b}`) ? [m, b, a] : [m, a, b]));
    const shell = [...tube, ...closed];
    assert.deepEqual(shellIssues([{ name: 'Thigh_' + s, V, T: shell }], 0), [], `Thigh_${s} closed at its rings`);
    for (const sh of characterShells(c, s, P)) for (const v of sh.V) {
      const d = meshDist(v, V, shell), inside = Math.abs(winding(v, V, shell)) > 0.5;
      compared++; worst = Math.min(worst, inside ? -d : d);
    }
  }
  return { worst, compared };
}
test('no overlap with the thigh: 52 cases, the narrowest and the widest poses', (t) => {
  let worst = Infinity, at = '', runs = 0;
  const opened = [];
  for (const d of CASES) {
    const bare = make(d, { hands: { level: 4, ...both('HP01') } }).measures.arm_angle;   // the arms with no hand
    for (const [l, r] of [['HP01', 'HP01'], ['HP09', 'HP18']]) {
      const c = make(d, { hands: { left: { pose: l }, right: { pose: r } } });
      const hits = collisions(c).filter((x) => /^(Hand_|Thigh_)/.test(x.a) && /^(Hand_|Thigh_)/.test(x.b));
      assert.deepEqual(hits, [], d.id);
      const g = thighClearance(c); runs++;
      const vertices = c.hands.left.vertices + c.hands.right.vertices;
      assert.ok(vertices > 0 && g.compared === vertices, `${d.id} ${l}/${r}: ${g.compared} of the hands' ${vertices} vertices measured against the thigh`);
      if (g.worst < worst) { worst = g.worst; at = `${d.id} ${l}/${r}`; }
      assert.ok(g.worst > 0, `${d.id} ${l}/${r}: a hand vertex is ${(-g.worst / MM).toFixed(1)} mm inside the thigh`);
      for (const s of ['L', 'R']) if (Math.abs(c.measures.arm_angle[s] - bare[s]) > 1e-9) opened.push(`${d.id} ${l}/${r} ${s} ${bare[s].toFixed(2)} -> ${c.measures.arm_angle[s].toFixed(2)} deg`);
    }
  }
  t.diagnostic(`the smallest clearance between a hand vertex and its thigh's surface: ${(worst / MM).toFixed(1)} mm (${at}), every hand vertex of ${runs} runs measured`);
  t.diagnostic(`the arms' solver opened an arm for its hand (against the same body with no hand, level 4) in ${opened.length} of ${2 * runs} arms${opened.length ? `: ${opened.join('; ')}` : ''}`);
});

test('the infant\'s recumbent pose works with the hands, at every level', () => {
  const NEWBORN = presetDNA({ sex: 'male', age_months: 0 });
  const runs = [...LEVEL_OPTIONS.map(([key, o]) => [NEWBORN, o, key]), [NEWBORN, { hands: { mode: 'articulated', level: 0, ...both('HP18') } }, '0 A HP18'],
    [NEWBORN, { hands: { left: { pose: 'HP04' }, right: { pose: 'HP18' } } }, '1 HP04/HP18'], ...CASES.filter((d) => d.age_months < 12).map((d) => [d, {}, d.id])];
  for (const [dna, options, what] of runs) {
    const c = make(dna, options);
    assert.ok(c.neutral_pose, what);
    const at = inspect(c, c.neutral_pose), P = posedPositions(c, c.neutral_pose);
    assert.ok(Math.abs(at.min[1]) < 0.5 * MM, `${what}: lies at ${at.min[1]}`); assert.equal(at.nonFinite, 0);
    assert.deepEqual(collisions(c, c.neutral_pose), [], `${what}: collisions in the neutral pose`);
    for (const s of ['L', 'R']) for (const sh of characterShells(c, s, P)) for (const v of sh.V) assert.ok(v[1] > -0.5 * MM, `${what}: ${sh.name} goes under the floor`);
    assert.ok(c.solved, what);
  }
});

test('mode A: 15 finger bones a hand on the body\'s 23, posed as the library poses them; modes B and C add no bone', () => {
  const c = make(WOMAN, { hands: { mode: 'articulated', left: { pose: 'HP12' }, right: { pose: 'HP06' } } });
  assert.equal(c.bones.length, 53);
  assert.deepEqual(c.bones.slice(0, 23).map((b) => [b.name, b.parent]), gen.BONES.map(([n, p]) => [n, p]));
  const byName = Object.fromEntries(c.bones.map((b) => [b.name, b]));
  for (const s of ['L', 'R']) {
    const own = c.bones.slice(23).filter((b) => b.name.endsWith('_' + s));
    assert.deepEqual(own.map((b) => b.name), H.BONE_NAMES.slice(1).map((n) => `${n}_${s}`));
    for (const b of own) { let p = b; while (p.parent && p.parent !== 'Hand_' + s) p = byName[p.parent]; assert.equal(p.parent, 'Hand_' + s, `${b.name} hangs from Hand_${s}`); }
  }
  // every vertex of a hand piece is bound to the piece's bone
  for (const p of c.pieces.filter((x) => x.name.startsWith('Hand_'))) for (let v = p.v0; v < p.v1; v++) assert.equal(c.bones[c.boneIndex[v]].name, p.bone, p.name);
  // posed in the body exactly as the library poses the hand, turned onto the hand bone
  const world = boneWorld(c), P = posedPositions(c);
  for (const [s, side, pose] of [['L', 'left', 'HP12'], ['R', 'right', 'HP06']]) {
    const lib = H.posed(build({ pose, side, mode: 'articulated', level: 0, body: c.hands[side].body }));
    const ax = c.hands[side].wrist.axes, X = s === 'L' ? scl(ax.thumb, -1) : ax.thumb, W = world['Hand_' + s];
    const rot = (q, v) => { const u = [q[0], q[1], q[2]], t2 = scl(cross(u, v), 2); return add(add(v, scl(t2, q[3])), cross(u, t2)); };
    let m = 0, i = 0;
    for (const p of c.pieces.filter((x) => x.name.startsWith('Hand_') && x.name.endsWith('_' + s))) for (let v = p.v0; v < p.v1; v++, i++) {
      const q = V3(lib, i), body = add(add(scl(X, q[0]), scl(ax.fingers, q[1])), scl(ax.palm, q[2]));
      m = Math.max(m, len(sub(add(W.p, rot(W.q, body)), V3(P, v))));
    }
    assert.ok(m < 1e-6, `${side}: ${m} m from the library's pose`);
    assert.deepEqual(c.hands[side].angles, build({ pose, side, mode: 'articulated', level: 0, body: c.hands[side].body }).angles);
  }
  // a finger bone moves its own segments only
  const moved = posedPositions(c, { Index_02_L: qaxis([1, 0, 0], 30) });
  for (const p of c.pieces) {
    let d = 0; for (let v = p.v0; v < p.v1; v++) d = Math.max(d, len(sub(V3(moved, v), V3(P, v))));
    if (['Hand_Index_02_L', 'Hand_Index_03_L'].includes(p.name)) assert.ok(d > 1 * MM, `${p.name} follows its bone`); else assert.ok(d < 1e-7, `${p.name} moved by ${d} m`);
  }
  for (const [key, options] of LEVEL_OPTIONS.filter(([, o]) => o.hands?.mode !== 'articulated')) {
    const b = make(WOMAN, options);
    assert.deepEqual(b.bones.map((x) => x.name), gen.BONES.map(([n]) => n), `${key}: the 23 bones of the mannequins`);
    assert.equal(b.hands.left.bones, b.hands.left.triangles ? 1 : 0);
  }
});

test('a control used as given is not a correction: the diagnostics say what it did (the maintainer\'s decision on #97)', () => {
  // character.corrections holds "what had to be corrected or limited" (generator.js): a finger curl 0.2 used as 0.2
  // was filed as hand-control, asked 0.2, used 0.2
  const c = make(WOMAN, { hands: { left: { pose: 'HP01', fingers: { index: { curl: 0.2 } } }, right: { pose: 'HP01', thumb: { opposition: 1 } } } });
  assert.deepEqual(c.corrections.filter((k) => k.rule === 'hand-control' || (k.asked !== null && k.asked === k.used && k.rule !== 'hand-grip')).map((k) => k.channel), []);
  assert.match(c.hands.left.diagnostics.join('\n'), /^control fingers\.index\.curl 0\.2: MCP /m);
  assert.match(c.hands.right.diagnostics.join('\n'), /^control thumb\.opposition 1: .*\(at the joint limit\)$/m);
  assert.ok(c.solved);
});

test('a mirror\'s copied side says that its corrections come from the source side\'s block (#97)', () => {
  // the copied side's corrections were filed under its own channel with no word of the mirror: with left_to_right and
  // a left block only, hands.right.fingers.index.* named a key the DNA does not have; with a right block given, one
  // whose value was replaced
  for (const right of [undefined, { pose: 'HP01', fingers: { index: { curl: 0.25 } } }]) {
    const hands = { mirror: 'left_to_right', left: { pose: 'HP01', fingers: { index: { curl: 1 } } }, ...(right ? { right } : {}) };
    const c = make(WOMAN, { hands }), of = (side) => c.corrections.filter((k) => k.channel.startsWith(`hands.${side}.`));
    assert.ok(of('right').length > 0, JSON.stringify(c.corrections));
    for (const k of of('right')) {
      assert.equal(k.mirrored_from, 'hands.left', JSON.stringify(k));
      assert.match(k.detail, /^hand right \(HP01, mirrored from the left hand's block\): /);
    }
    for (const k of of('left')) assert.equal(k.mirrored_from, undefined, JSON.stringify(k));
    assert.deepEqual(of('right').map((k) => [k.rule, k.channel.replace('right', 'left'), k.asked, k.used]), of('left').map((k) => [k.rule, k.channel, k.asked, k.used]));
  }
  assert.ok(make(WOMAN, { hands: both('HP04') }).corrections.every((k) => !('mirrored_from' in k)), 'no mirror: nothing said');
});

test('corrections: the hands\' join the body\'s with their side; a joint limit is not a failure, an overlap left is', () => {
  const c = make(TALL_LEAN_MAN);
  const thumb = c.corrections.filter((k) => k.rule === 'hand-thumb');
  assert.deepEqual(thumb.map((k) => k.channel), ['hands.left.thumb', 'hands.right.thumb']);
  for (const k of thumb) { assert.match(k.detail, /^hand (left|right) \(HP01\): /); assert.ok('asked' in k && 'used' in k); }
  assert.ok(c.solved);
  // where the library's fit holds on a body (the woman of the tests), its default hands need nothing
  assert.deepEqual(make(WOMAN).corrections.filter((k) => k.rule === 'hand-thumb'), []);
  assert.equal(gen.isSolved([{ rule: 'hand-joint-limit' }, { rule: 'hand-thumb' }, { rule: 'hand-grip' }, { rule: 'hand-control' }]), true);
  for (const rule of ['hand-collision', 'overlap', 'arms-limit']) assert.equal(gen.isSolved([{ rule }]), false, rule);
  // the corrections of the sweep: every rule is one the library names, each with a path and a detail
  const rules = new Set();
  for (const it of sweep()) for (const k of it.hands['0 A|right'].corrections) { if (it.controlSet === null) rules.add(k.rule); assert.ok(k.rule.startsWith('hand-') && typeof k.path === 'string' && k.detail.length > 0, JSON.stringify(k)); }
  assert.ok(!rules.has('hand-collision'), 'the 24 poses are cleared on every body of the sweep');
  // an overlap the hand's solver cannot clear leaves the character unsolved, and says where
  const tight = make(LEAN_MAN, { hands: { left: { pose: 'HP01' }, right: { pose: 'HP01', fingers: CONTROL_SETS[1].fingers, thumb: CONTROL_SETS[1].thumb } } });
  const left = tight.corrections.filter((k) => k.rule === 'hand-collision');
  assert.ok(left.length > 0 && left.every((k) => k.channel.startsWith('hands.right.')), JSON.stringify(left));
  assert.equal(tight.solved, false);
});

test('the defaults: both hands in HP01 at the level of the character\'s level of detail; a mode not built there takes its own level, with a note', () => {
  const c = make(WOMAN);
  assert.deepEqual(c.topology.hands, { level: 1, mode: 'preset', variant: 'readable' });   // #52, item 2
  assert.equal(c.hands.given, false); assert.deepEqual(c.hands.notes, []); assert.equal(c.hands.mirror, 'none');
  assert.equal(c.hands.left.pose, 'HP01'); assert.equal(c.hands.right.pose, 'HP01');
  for (const side of ['left', 'right']) for (const k of ['pose', 'angles', 'contact', 'triangles', 'wrist', 'body', 'corrections', 'diagnostics']) assert.ok(k in c.hands[side], `${side}.${k}`);
  assert.equal(c.hands.limits, null);
  const a = make(WOMAN, { hands: { mode: 'articulated', ...both('HP01') } });
  assert.equal(a.hands.level, 0); assert.match(a.hands.notes.join(' '), /level 0, the mode's own/); assert.deepEqual(a.hands.limits, clone(rig.LIMITS));
  const s = make(WOMAN, { hands: { mode: 'simplified', ...both('HP01') } });
  assert.equal(s.hands.level, 2); assert.match(s.hands.notes.join(' '), /level 2, the mode's own/);
  const l3 = make(WOMAN, { hands: { level: 3, ...both('HP01') } });
  assert.equal(l3.hands.mode, 'simplified'); assert.deepEqual(l3.hands.notes, []);
  const l4 = make(WOMAN, { hands: { level: 4, ...both('HP01') } });
  assert.equal(l4.hands.mode, null); assert.equal(l4.measures.triangles, gen.CHARACTER_TRIANGLES['4']);
  // the left and right are independent; mirroring copies one side onto the other, reflected
  const lr = make(WOMAN, { hands: { left: { pose: 'HP04' }, right: { pose: 'HP10' } } });
  assert.equal(lr.hands.left.pose, 'HP04'); assert.equal(lr.hands.right.pose, 'HP10');
  for (const options of [{ hands: { mirror: 'right_to_left', right: { pose: 'HP10' } } }, { hands: { mirror: 'left_to_right', mode: 'articulated', level: 0, left: { pose: 'HP12' } } }]) {
    const m = make(WOMAN, options), P = posedPositions(m);
    assert.equal(m.hands.left.pose, m.hands.right.pose); assert.equal(m.hands.mirror, options.hands.mirror);
    const L = characterShells(m, 'L', P), R = characterShells(m, 'R', P);
    let d = 0; L.forEach((sh, i) => sh.V.forEach((v, k) => { d = Math.max(d, len(sub(v, [-R[i].V[k][0], R[i].V[k][1], R[i].V[k][2]]))); }));
    assert.ok(d < 1e-6, `${options.hands.mirror}: the left hand is the right reflected (${d} m)`);
  }
});

test('levels 1 to 3 on the character are built for its body exactly: the same as building its hand directly', (t) => {
  // the right hand back in the hand frame: the inverse of the bind mapping (x, y, z) -> (z, -y, x) about the pivot
  const handFrame = (c) => { const w = c.hands.right.wrist.pivot, out = []; for (const sh of characterShells(c, 'R')) for (const b of sh.V) out.push(b[2] - w[2], w[1] - b[1], b[0] - w[0]); return out; };
  // with the sex preset's weight each body should give its hands: 1 for the adult woman, 0 for a male or a child
  const bodies = [['newborn', presetDNA({ sex: 'male', age_months: 0 }), 0], ['child of 6', presetDNA({ sex: 'female', age_months: 72 }), 0], ['adult woman', WOMAN, 1], ['elderly man', presetDNA({ sex: 'male', age_months: 1020 }), 0]];
  let worst = 0, at = '';
  for (const [level, variant] of [[1, 'budget'], [1, 'readable'], [2, null], [3, null]]) {
    for (const [name, dna, fem] of bodies) for (const pose of ['HP01', 'HP10']) {
      const c = make(dna, { hands: { level, ...both(pose) }, ...(variant ? { handVariant: variant } : {}) });
      assert.ok(c.solved, `${name} ${pose} level ${level}: ${JSON.stringify(c.corrections.filter((k) => !gen.isSolved([k])))}`);
      // the block the hand is built for, against what does not pass through it: the DNA's age, the sex preset's
      // weight, the arms' fat (none, or some: it is a share of the most they hold), and the hand's length against the
      // DNA's height (0.1025 of it for the adult woman to 0.131 for the newborn on 2026-11-28; 0.09 to 0.15 allowed)
      for (const side of ['left', 'right']) {
        const bd = c.hands[side].body, what = `${name} ${pose} level ${level} ${side}`;
        assert.equal(bd.months, dna.age_months, `${what}: months`);
        assert.ok(Math.abs(bd.fem - fem) < 1e-9, `${what}: fem ${bd.fem}, ${fem} expected`);
        assert.ok(bd.fat >= 0 && bd.fat <= 1 && (bd.fat > 0) === (c.resolved.fat_level.arms > 0), `${what}: fat ${bd.fat} with the arms' fat level at ${c.resolved.fat_level.arms}`);
        assert.ok(bd.length / dna.height_m > 0.09 && bd.length / dna.height_m < 0.15, `${what}: a hand of ${bd.length.toFixed(4)} m on a body of ${dna.height_m} m`);
      }
      const ex = build({ pose, side: 'right', level, variant, body: c.hands.right.body }), P = handFrame(c);
      assert.equal(P.length, ex.positions.length, `${name} ${pose} level ${level}: the same vertices`);
      let m = 0; for (let v = 0; v < ex.vertices; v++) m = Math.max(m, len(sub(V3(P, v), V3(ex.positions, v))));
      if (m > worst) { worst = m; at = `level ${level}${variant ? ` '${variant}'` : ''}, ${name} ${pose}`; }
      assert.ok(m < 1e-7, `${name} ${pose} level ${level} ${variant}: ${m} m from the direct build (rounding through the body's frame is under 0.1 micrometre)`);
      assert.deepEqual(c.hands.right.angles, ex.angles, `${name} ${pose} level ${level}: the same angles`);
    }
  }
  t.diagnostic(`the farthest vertex from the direct build: ${worst.toExponential(2)} m (${at}); 4 bodies, 2 poses, levels 1 to 3`);
});

test('the budget: triangles, vertices and bones of each level, measured', (t) => {
  const rows = [['level', 'mode', 'variant', 'triangles a hand', 'vertices a hand', 'bones a hand', 'character triangles', 'character bones', 'target a hand']];
  const targets = { 0: '160-260 (design)', 1: '24-40, and a readable one', 2: '12-20', 3: '6-12', 4: '0' };
  for (const [key, options] of LEVEL_OPTIONS) {
    const c = make(WOMAN, options), h = c.hands.left;
    rows.push([h.level, h.mode ?? '-', h.variant ?? '-', h.triangles, h.vertices, h.bones, c.measures.triangles, c.bones.length, targets[h.level]]);
    assert.equal(h.triangles, gen.HAND_TRIANGLES[key]);
  }
  for (const r of rows) t.diagnostic(r.join(' | '));
  t.diagnostic(`level 0 pieces (triangles, vertices): ${Object.entries(mesh0.PIECE_COUNTS).map(([k, [a, b]]) => `${k} ${a}/${b}`).join(', ')}; 1 palm, 1 connector, 10 segments, 5 tips`);
  assert.equal(mesh0.TRIANGLES, 40 + 32 + 10 * 20 + 5 * 12);
});
