// Fits the thumb of each of the library's 24 poses to this mesh with no controls and no grip, on the generator's preset
// hand at each knot of the child weight, and writes hands/fit.js, the thumb every hand starts from
// (rig.solveHand, "THE LIBRARY'S FIT").
//
//   node blocking-studio/human-generator/tools/fit_hand_poses.mjs           writes hands/fit.js
//   node blocking-studio/human-generator/tools/fit_hand_poses.mjs --check   exits 1 if hands/fit.js is not what it writes:
//     every field of every pose and knot (the measured ones within 1e-4), and the file's text
//   node blocking-studio/human-generator/tools/fit_hand_poses.mjs --help    says this; any other argument is refused
//     (exit 2) before anything is fitted or written, so a mistyped --check never rewrites hands/fit.js
//
// For each pose the solver runs from the authored angles at the adult knot ({ fit: false }), then at each younger knot
// from the knot before it (and over the whole range where that misses the contact, kept when it meets it); where the thumb overlaps the palm or misses its contact on this mesh it moves the thumb, and
// that thumb is kept, with the contact's miss it reaches. Run it again after any change to the proportions, the level-0 pieces or the solver; the
// tests compare hands/fit.js with what this fits.
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { pathToFileURL, fileURLToPath } from 'node:url';
import * as rig from '../hands/rig.js';
import * as mesh0 from '../hands/mesh0.js';
import { POSE_IDS, getPose } from '../hands/poses.js';
import { generate, presetDNA } from '../generator.js';

const r6 = (x) => Math.round(x * 1e6) / 1e6, r9 = (x) => Math.round(x * 1e9) / 1e9, f1 = (x) => (Math.round(x * 10) / 10).toString();
const DATA = { cmc: 'cmc_flex_deg', mcp: 'mcp_flex_deg', ip: 'ip_flex_deg', opposition: 'opposition_deg', abduction: 'abduction_deg' };

// The knots, adult first: the knots of the child weight; the weight-0 knot is fitted on an adult (360 months).
export const FIT_KNOTS = rig.CHILD_WEIGHT_KNOTS.slice().reverse().map(([months, weight]) => ({ months, weight }));
// The hand a knot is fitted on: the generator's own presets at that age (the mean of the male and female preset's
// hand length and wrist ring; no fat, the sex preset's weight 0), so the fit is the pose on the hand the generator
// builds at that age and a preset character needs no correction of its own.
export function knotBody(months) {
  const age = months === 168 ? 360 : months, hands = { level: 4, left: { pose: 'HP01' }, right: { pose: 'HP01' } };
  const bodies = ['male', 'female'].map((sex) => {
    const c = generate(presetDNA({ sex, age_months: age }), { hands });
    if (!c.ok) throw new Error(`the ${sex} preset at ${age} months did not build: ${JSON.stringify(c.errors)}`);
    return c.hands.right.body;
  });
  const mean = (f) => (f(bodies[0]) + f(bodies[1])) / 2;
  return { length: mean((b) => b.length), ring: { w: mean((b) => b.ring.w), f: mean((b) => b.ring.f), b: mean((b) => b.ring.b) }, months: age, fem: 0, fat: 0 };
}
function contextAt(months) {
  const d = rig.handDimensions(knotBody(months), {});
  const bones = rig.skeleton(d), P = mesh0.pieces(d, bones);
  return rig.makeRig(d, bones, P.bones);
}

export function fitLibrary() {
  const ctxs = FIT_KNOTS.map((k) => contextAt(k.months)), out = {};
  for (const id of POSE_IDS) {
    const pose = getPose(id), authored = rig.readPose(pose).thumb, knots = [];
    let prev = null;
    FIT_KNOTS.forEach((k, i) => {
      // the adult knot from the authored angles, every younger one from the knot before it
      let r = rig.solveHand(ctxs[i], pose, {}, {}, { fit: prev ?? false });
      // a knot whose search from the knot before it misses the contact is searched over the whole range too (a thumb
      // control of 1e-9 makes solveHand search it from the same start), and that answer kept when it is clear and meets
      // the contact (issue #53: the chain of knots drifted past the tolerance on HP06, HP08 and HP13, which the whole
      // range meets; an answer that is only nearer is not taken, which made HP19, HP22 and HP24 jump 9 to 11 degrees
      // between neighbouring ages)
      const s = ctxs[i].d.s, tol = rig.CONTACT_TOLERANCE * s;
      if (prev && r.thumb && r.thumb.miss_m > tol) {
        const w = rig.solveHand(ctxs[i], pose, { thumb: { opposition: 1e-9 } }, {}, { fit: prev });
        const clear = (x) => !x.corrections.some((k) => k.rule === 'hand-collision');
        if (w.thumb && clear(w) && w.thumb.miss_m <= tol) r = w;
      }
      const thumb = Object.fromEntries(rig.THUMB_VARS.map((v) => [v, r6(r.angles.thumb[v] ?? 0)]));
      const changes = rig.THUMB_VARS.filter((v) => Math.abs(thumb[v] - (authored[v] ?? 0)) >= 0.05).map((v) => `${v} ${f1(authored[v] ?? 0)}->${f1(thumb[v])}`);
      const knot = { months: k.months, weight: k.weight, thumb, movers: r.thumb ? r.thumb.movers.map(r6) : (prev?.movers ?? null),
        miss_m: r.thumb ? r9(r.thumb.miss_m / ctxs[i].d.s) : 0, error_m: r.thumb ? r9(r.thumb.error_m / ctxs[i].d.s) : 0,
        changed: changes.length > 0, detail: changes.length ? `thumb ${changes.join(', ')} at ${k.months} months` : `the authored thumb kept at ${k.months} months` };
      knots.push(knot);
      prev = knot;
    });
    out[id] = { source: rig.poseHash(pose), authored: Object.fromEntries(Object.entries(DATA).map(([k, n]) => [n, pose.thumb[n]])), knots };
  }
  return out;
}

// The scale of each measured field of a knot in fitDifference: the thumb's angles (degrees) and the curl factors as
// they are, the contact's miss and the solver's error in millimetres. Every other value the tool writes (a pose's
// source and authored block; a knot's months, weight, changed and detail; the keys of every object and the length of
// every array) must be the same in both fits.
const MEASURED = { thumb: 1, movers: 1, miss_m: 1000, error_m: 1000 };
function valueDifference(x, y, scale) {
  if (typeof x === 'number' && typeof y === 'number') {
    if (!scale) return x === y ? 0 : Infinity;
    const d = scale * Math.abs(x - y);
    return Number.isNaN(d) ? Infinity : d;
  }
  if (Array.isArray(x) || Array.isArray(y)) {
    if (!Array.isArray(x) || !Array.isArray(y) || x.length !== y.length) return Infinity;
    return x.reduce((worst, v, i) => Math.max(worst, valueDifference(v, y[i], scale)), 0);
  }
  if (x && y && typeof x === 'object' && typeof y === 'object') {
    let worst = 0;
    for (const k of new Set([...Object.keys(x), ...Object.keys(y)])) {
      if (!(k in x) || !(k in y)) return Infinity;
      worst = Math.max(worst, valueDifference(x[k], y[k], scale || MEASURED[k] || 0));
    }
    return worst;
  }
  return x === y ? 0 : Infinity;
}
// The largest difference between two fits: the measured fields of the knots by their scale (degrees, curl factors and
// millimetres together), and Infinity when anything else the tool writes differs. 0 when they agree, never NaN, and
// the same whichever fit comes first.
export function fitDifference(a, b) {
  return valueDifference(a, b, 0);
}

const HEADER = `// hands/fit.js - GENERATED by tools/fit_hand_poses.mjs; do not edit by hand (tests/test_hands.mjs checks it).
// The thumb of each library pose fitted to this mesh (no controls, no grip) on the generator's preset hand at each knot
// of the child weight (tools/fit_hand_poses.mjs knotBody), adult first, each knot solved from the one before it: source (a hash of the pose's
// data in poses.js), authored (the pose's thumb as given), knots [{ months, weight (the child weight), thumb (the rig's
// angles a hand of that age starts from, degrees), movers (the curl factors of the fingers a tip contact moves, or
// null), miss_m and error_m (the contact's miss and the solver's error, metres scaled to the reference hand's length,
// as CONTACT_TOLERANCE is), changed,
// detail }].
`;
// The text of hands/fit.js for a fit, as this tool writes it.
export function fitText(fit) {
  const lines = Object.entries(fit).map(([id, f]) => `  ${id}: ${JSON.stringify(f)},`);
  return `${HEADER}export const POSE_FIT = {\n${lines.join('\n')}\n};\n`;
}
export const FIT_FILE = fileURLToPath(new URL('../hands/fit.js', import.meta.url));

// What --check finds: whether the text of hands/fit.js is the one this tool writes for the data it holds, and the
// largest difference between that data and a fresh fit. The file is up to date when the text is that and the
// difference is at most 1e-4.
// hands/fit.js as rig.js loaded it (rig.FIT): a file that is missing or does not parse is out of date.
export function checkFit(fresh, file = rig.FIT.table, text = existsSync(FIT_FILE) ? readFileSync(FIT_FILE, 'utf8') : null) {
  if (file === null || text === null) return { ok: false, diff: Infinity, written: false };
  const diff = fitDifference(fresh, file), written = text === fitText(file);
  return { ok: written && diff <= 1e-4, diff, written };
}

// What the command line asks: 'write' with no argument, 'check' with --check alone, 'help' with --help or -h alone,
// and 'refuse' (with the reason) for anything else.
export function parseArgs(args) {
  if (args.length === 0) return { action: 'write' };
  if (args.length === 1 && args[0] === '--check') return { action: 'check' };
  if (args.length === 1 && (args[0] === '--help' || args[0] === '-h')) return { action: 'help' };
  return { action: 'refuse', reason: `unknown argument${args.length > 1 ? 's' : ''} ${args.join(' ')}` };
}
const USAGE = 'usage: node tools/fit_hand_poses.mjs [--check]\n  no argument: writes hands/fit.js\n'
  + '  --check: exits 1 if hands/fit.js is not what this tool writes, and writes nothing\n  --help, -h: this';

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const { action, reason } = parseArgs(process.argv.slice(2));
  if (action === 'help') { console.log(USAGE); process.exit(0); }
  if (action === 'refuse') { console.error(`${reason}: nothing fitted, hands/fit.js not written\n${USAGE}`); process.exit(2); }
  const t0 = performance.now(), fit = fitLibrary();
  if (action === 'check') {
    const { ok, diff, written } = checkFit(fit);
    const text = written ? '' : '; its text is not the one this tool writes (edited by hand?)';
    console.log(`hands/fit.js is ${ok ? 'up to date' : 'out of date'} (largest difference ${diff}${text})${ok ? '' : ': run this tool again'}`);
    process.exit(ok ? 0 : 1);
  }
  writeFileSync(FIT_FILE, fitText(fit));
  for (const [id, f] of Object.entries(fit)) {
    console.log(id, f.knots.map((k) => `${k.months}m: ${rig.THUMB_VARS.map((v) => f1(k.thumb[v])).join('/')} miss ${(k.miss_m * 1000).toFixed(1)}`).join(' | '));
  }
  console.log(`hands/fit.js written in ${((performance.now() - t0) / 1000).toFixed(1)} s`);
}
