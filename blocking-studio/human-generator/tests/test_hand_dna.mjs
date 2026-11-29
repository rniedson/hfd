// The Hand DNA's contract (hands/index.js: validateHands, validateHandSide, buildHand, blendHands, buildHands, and the
// options of generate()): what is checked is what is built, nothing is refused or accepted silently, and no input
// throws. One test for each finding of the contract review. Run from the repository's root with:
//   node --test blocking-studio/human-generator/tests/test_hand_dna.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import * as gen from '../generator.js';
import * as H from '../hands/index.js';
import { getPose } from '../hands/poses.js';
import { DEFAULT_HANDS, completeHands, handOptionsOf, handVariantError, HAND_VARIANTS } from '../editor_hands.js';

const { generate, presetDNA, dnaFromId } = gen;
const WOMAN = dnaFromId('F_H05_C04');
const L = () => ({ pose: 'HP01' }), R = () => ({ pose: 'HP01' });
const both = () => ({ left: L(), right: R() });
const clone = (o) => JSON.parse(JSON.stringify(o));
const codes = (r) => r.errors.map((e) => `${e.stage} ${e.code} ${e.path}`);
const has = (r, code, path) => r.errors.some((e) => e.stage === 'hands' && e.code === code && e.path === path);
const refused = (r, code, path, what) => { assert.equal(r.ok, false, what); assert.ok(has(r, code, path), `${what}: ${JSON.stringify(codes(r))}`); };
const accepted = (r, what) => { assert.ok(r.ok, `${what}: ${JSON.stringify(r.errors)}`); return r; };
const README = readFileSync(fileURLToPath(new URL('../README.md', import.meta.url)), 'utf8');
const handDnaSection = () => { const at = README.indexOf('### The Hand DNA'), next = README.indexOf('\n### ', at + 1); return README.slice(at, next); };

test('validateHands reads the block once: a getter, a Proxy or a toJSON cannot change what is checked, and buildHands builds that copy', () => {
  // toJSON on the prototype answers a different block (level 7, HP25): the own data is what is checked and returned
  class Spec { constructor() { this.left = { pose: 'HP01' }; this.right = { pose: 'HP01' }; } toJSON() { return { mode: 'preset', level: 7, left: { pose: 'HP25' }, right: { pose: 'HP01' } }; } }
  const v = accepted(H.validateHands(new Spec()), 'own data, toJSON ignored');
  assert.deepEqual(v.spec, both()); assert.equal(v.spec.level, undefined);
  const built = accepted(H.buildHands(new Spec(), { level: 1 }), 'buildHands of the same block');
  assert.equal(built.left.pose, 'HP01'); assert.equal(built.right.pose, 'HP01'); assert.equal(built.level, 1);
  // a getter is refused and never called (it could answer differently each time)
  let reads = 0;
  const getter = { left: L(), right: { get pose() { reads++; return reads <= 4 ? 'HP01' : 'HP24'; } } };
  refused(H.validateHands(getter), 'TYPE', 'right.pose', 'a getter');
  refused(H.buildHands(getter), 'TYPE', 'right.pose', 'a getter, buildHands');
  assert.equal(reads, 0, 'the getter is never called');
  let dom = 0;
  refused(H.validateHands({ ...both(), get dominant_hand() { dom++; return dom === 1 ? 'right' : 'banana'; } }), 'TYPE', 'dominant_hand', 'a getter on the top level');
  // a Proxy whose traps throw is refused, never thrown
  const boom = new Proxy({}, { ownKeys() { throw new Error('nope'); } });
  refused(H.validateHands(boom), 'TYPE', '', 'a Proxy whose ownKeys throws');
  refused(H.validateHands({ left: L(), right: new Proxy({ pose: 'HP01' }, { getOwnPropertyDescriptor() { throw new Error('no descriptor'); } }) }), 'TYPE', 'right.pose', 'a Proxy whose descriptor trap throws');
  // the spec is a copy: changing the block afterwards does not change it
  const block = { left: L(), right: { pose: 'HP06', fingers: { index: { curl: 0.5 } } } };
  const s = accepted(H.validateHands(block), 'a plain block').spec;
  block.right.pose = 'HP25'; block.right.fingers.index.curl = 7;
  assert.equal(s.right.pose, 'HP06'); assert.equal(s.right.fingers.index.curl, 0.5);
  assert.notEqual(s.right, block.right); assert.notEqual(s.right.fingers, block.right.fingers);
});

test('inherited sides do not count (the direct API and generate() agree), and buildHands never throws', () => {
  for (const inherited of [Object.create(both()), { __proto__: both() }]) {
    const v = H.validateHands(inherited);
    assert.equal(v.ok, false); assert.equal(v.spec, null);
    assert.deepEqual(codes(v), ['hands REQUIRED left', 'hands REQUIRED right']);
    let b;
    assert.doesNotThrow(() => { b = H.buildHands(inherited); });
    assert.deepEqual(codes(b), codes(v));
    assert.deepEqual(codes(generate(WOMAN, { hands: inherited })), codes(v), 'generate() says the same');
  }
  // an inherited key of a side does not count either
  refused(H.validateHands({ left: L(), right: Object.create({ pose: 'HP01' }) }), 'REQUIRED', 'right.pose', 'an inherited pose');
  // whatever is handed in, buildHands returns { ok: false, errors }
  const odd = [null, undefined, 7, 'HP01', [], new Proxy({}, { ownKeys() { throw new Error('nope'); } }), { ...both(), level: 7 }, { left: L(), right: { pose: 1n } }];
  for (const x of odd) {
    let r;
    assert.doesNotThrow(() => { r = H.buildHands(x); }, String(x));
    assert.equal(r.ok, false); assert.ok(r.errors.length > 0 && r.errors.every((e) => e.stage === 'hands' && typeof e.path === 'string' && e.message.length > 0), JSON.stringify(r.errors));
  }
  // and its own options are checked: a level that is not one, an option bag that is not an object
  refused(H.buildHands(both(), { level: 7 }), 'RANGE', 'opts.level', 'opts.level 7');
  refused(H.buildHands(both(), { level: '1' }), 'TYPE', 'opts.level', 'opts.level "1"');
  refused(H.buildHands(both(), 'x'), 'TYPE', 'opts', 'opts a string');
});

test('unknown keys that are symbols or non-enumerable are refused, on the direct API and through generate()', () => {
  refused(H.validateHands({ [Symbol('x')]: 1, ...both() }), 'UNKNOWN_KEY', 'Symbol(x)', 'a symbol key');
  refused(H.validateHands({ left: L(), right: { pose: 'HP01', [Symbol('curl')]: 1 } }), 'UNKNOWN_KEY', 'right.Symbol(curl)', 'a symbol key of a side');
  refused(H.validateHands(Object.defineProperty(both(), 'extra', { value: 1, enumerable: false })), 'UNKNOWN_KEY', 'extra', 'a non-enumerable unknown key');
  const nonEnumFinger = { left: L(), right: { pose: 'HP01', fingers: Object.defineProperty({}, 'thumb', { value: { curl: 1 }, enumerable: false }) } };
  refused(H.validateHands(nonEnumFinger), 'UNKNOWN_KEY', 'right.fingers.thumb', 'a non-enumerable unknown key of fingers');
  // a key the schema has, but not enumerable: refused (JSON and Object.keys would not see it, so it is not "given")
  refused(H.validateHands(Object.defineProperty(both(), 'size', { value: 0.9, enumerable: false })), 'TYPE', 'size', 'a non-enumerable allowed key');
  assert.equal(H.validateHandSide({ pose: 'HP01', [Symbol('s')]: 0 }, 'right').map((e) => `${e.code} ${e.path}`).join(), 'UNKNOWN_KEY right.Symbol(s)');
  // through generate(): the hands block and generate()'s own options
  assert.deepEqual(codes(generate(WOMAN, { hands: { [Symbol('x')]: 1, ...both() } })), ['hands UNKNOWN_KEY Symbol(x)']);
  const curl = { left: L(), right: Object.defineProperty({ pose: 'HP01' }, 'curl', { value: 1, enumerable: false }) };
  assert.deepEqual(codes(generate(WOMAN, { hands: curl })), ['hands UNKNOWN_KEY right.curl']);
  assert.deepEqual(codes(generate(WOMAN, { [Symbol('x')]: 1 })), ['generator UNKNOWN_KEY options.Symbol(x)']);
  assert.deepEqual(codes(generate(WOMAN, Object.defineProperty({}, 'hands', { value: both(), enumerable: false }))), ['generator TYPE options.hands']);
  // the read-once copy through generate() still reads a getter once (tests/test_hands.mjs), and builds that value
  let reads = 0;
  const c = generate(WOMAN, { hands: { left: L(), right: { get pose() { reads++; return reads === 1 ? 'HP10' : 'HP25'; } } } });
  assert.ok(c.ok); assert.equal(c.hands.right.pose, 'HP10'); assert.equal(reads, 1);
});

test('a mirror with both sides given keeps the source side and says, in notes, which block it replaced', () => {
  const spec = { mirror: 'right_to_left', left: { pose: 'HP05', fingers: { index: { curl: 0.5 } } }, right: { pose: 'HP07' } };
  const v = accepted(H.validateHands(spec), 'both sides and a mirror (index.html sends that)');
  assert.deepEqual(v.spec.left, { pose: 'HP07' }); assert.notEqual(v.spec.left, v.spec.right);
  assert.equal(v.notes.length, 1); assert.match(v.notes[0], /right_to_left/); assert.match(v.notes[0], /left/); assert.match(v.notes[0], /HP05/); assert.match(v.notes[0], /HP07/);
  const ltr = accepted(H.validateHands({ mirror: 'left_to_right', left: { pose: 'HP10' }, right: { pose: 'HP04' } }), 'left_to_right');
  assert.equal(ltr.spec.right.pose, 'HP10'); assert.match(ltr.notes.join(' '), /the right hand's block given \(pose HP04\)/);
  // nothing replaced, nothing said
  assert.deepEqual(accepted(H.validateHands({ mirror: 'right_to_left', right: { pose: 'HP07' } }), 'only the source').notes, []);
  assert.deepEqual(accepted(H.validateHands(both()), 'no mirror').notes, []);
  assert.deepEqual(H.validateHands({ left: L() }).notes, [], 'a refused block has no notes');
  // buildHands and generate() carry the note
  assert.deepEqual(accepted(H.buildHands(spec, { level: 1 }), 'buildHands').notes, v.notes);
  const c = accepted(generate(WOMAN, { hands: spec }), 'generate()');
  assert.equal(c.hands.left.pose, 'HP07'); assert.ok(c.hands.notes.includes(v.notes[0]), JSON.stringify(c.hands.notes));
});

test('the editor completes a block it is handed: a mirror\'s copied side, a grip radius, mode, level and mirror (#96)', () => {
  // index.html keeps the block __hg.setHands or &hands= gives it, and its controls read every field of it: a copied
  // side left out threw in refreshSliders (hands.left.grip_radius_m), a side with only a pose showed "NaN mm", and a
  // block with no mode or level sent no level 1 variant
  const page = readFileSync(fileURLToPath(new URL('../index.html', import.meta.url)), 'utf8');
  assert.match(page, /setHands: \(spec, variant\) => \{ const done = setHands\(\(\) => \{ hands = completeHands\(spec\);/, '__hg.setHands completes');
  assert.match(page, /hands = completeHands\(\{ \.\.\.hands, \.\.\.JSON\.parse\(q\.get\('hands'\)\) \}\)/, '&hands= completes');
  assert.match(page, /const handOptions = \(\) => handOptionsOf\(hands, handVariant\);/);
  const blocks = {
    'right_to_left, the left left out (the issue\'s)': { mode: null, level: null, mirror: 'right_to_left', right: { pose: 'HP05', grip_radius_m: null } },
    'left_to_right, the right left out': { mirror: 'left_to_right', left: { pose: 'HP07', grip_radius_m: 0.02 } },
    'only the poses': { left: { pose: 'HP05' }, right: { pose: 'HP05' } },
    '&hands={"left":{"pose":"HP05"}} over the default block': { ...clone(DEFAULT_HANDS), left: { pose: 'HP05' } },
    'a mode and controls, the copied side given': { mode: 'preset', mirror: 'right_to_left', left: { pose: 'HP02' }, right: { pose: 'HP06', grip_strength: 0.5, thumb: { flexion: 0.2 } } },
  };
  for (const [what, spec] of Object.entries(blocks)) {
    const before = clone(spec), done = completeHands(spec);
    assert.deepEqual(spec, before, `${what}: the block handed is not changed`);
    for (const k of ['mode', 'level', 'mirror']) assert.ok(k in done, `${what}: ${k}`);
    for (const side of ['left', 'right']) {
      assert.equal(typeof done[side]?.pose, 'string', `${what}: ${side}.pose`);
      assert.ok(done[side].grip_radius_m === null || Number.isFinite(done[side].grip_radius_m), `${what}: ${side}.grip_radius_m ${done[side].grip_radius_m}`);
    }
    for (const [k, v] of Object.entries(spec)) {   // what was given is kept as given; a side only gains a grip radius
      if (k === 'left' || k === 'right') assert.deepEqual(done[k], { grip_radius_m: null, ...v }, `${what}: ${k}`);
      else assert.deepEqual(done[k], v, `${what}: ${k}`);
    }
    // the same hands are built from the block given and from the completed one, and the variant asked is the one built
    const a = accepted(generate(WOMAN, { hands: spec }), `${what}: given`), b = accepted(generate(WOMAN, { hands: done }), `${what}: completed`);
    for (const k of ['level', 'mode', 'mirror']) assert.equal(b.hands[k], a.hands[k], `${what}: ${k}`);
    for (const side of ['left', 'right']) {
      for (const k of ['pose', 'triangles']) assert.equal(b.hands[side][k], a.hands[side][k], `${what}: ${side}.${k}`);
      assert.deepEqual(b.hands[side].angles, a.hands[side].angles, `${what}: ${side} angles`);
    }
    if (b.hands.level === 1) for (const variant of ['budget', 'readable']) {
      assert.equal(accepted(generate(WOMAN, handOptionsOf(done, variant)), `${what}: ${variant}`).hands.variant, variant, `${what}: the variant asked`);
    }
  }
  // a copied side left out becomes a copy of the source side, not the source itself
  const r = completeHands(blocks['right_to_left, the left left out (the issue\'s)']);
  assert.deepEqual(r.left, r.right); assert.notEqual(r.left, r.right);
  // nothing is repaired: a block the validator refuses comes back as given, and the generator still refuses it
  for (const bad of [{ right: { pose: 'HP05' } }, { mirror: 'none', left: { pose: 'HP05' } }, { left: { pose: 'HP25' }, right: R() }]) {
    assert.deepEqual(completeHands(bad), bad);
    assert.equal(generate(WOMAN, { hands: completeHands(bad) }).ok, false, JSON.stringify(bad));
  }
});

test('the editor keeps a level 1 variant only when it is one, at every level: ?hands={"level":0}&handVariant=foo (#97)', () => {
  // the variant is sent only at level 1, so at level 0 the generator accepted "foo" (not sent) and the page kept it;
  // every later change to level 1 or auto was then refused (ENUM handVariant), and the buttons that set a valid
  // variant are disabled off level 1
  const page = readFileSync(fileURLToPath(new URL('../index.html', import.meta.url)), 'utf8');
  assert.match(page, /const bad = handVariantError\(handVariant\), c = bad \? \{ ok: false, errors: \[bad\] \} : gen\(dna\);/, 'setHands checks the variant');
  assert.match(page, /if \(handVariantError\(handVariant\) \|\| !gen\(dna\)\.ok\) \{ hands = before; handVariant = variant; \}/, '&handVariant= is checked');
  const level0 = completeHands({ ...clone(DEFAULT_HANDS), level: 0 });
  assert.equal(generate(WOMAN, handOptionsOf(level0, 'foo')).ok, true, 'level 0 sends no variant: the generator alone cannot refuse it');
  assert.deepEqual(HAND_VARIANTS, Object.keys(H.HAND_LEVELS.find((l) => l.level === 1).variants));
  // the page's check and the generator's at level 1 agree, variant by variant
  const level1 = completeHands({ ...clone(DEFAULT_HANDS), level: 1 });
  for (const v of [...HAND_VARIANTS, null, 'foo', '', 'Budget', 1, 2n, {}, []]) {
    const c = generate(WOMAN, handOptionsOf(level1, v)), e = handVariantError(v), shown = typeof v === 'bigint' ? `${v}n` : JSON.stringify(v);
    assert.equal(e === null, c.ok, `${shown}: the page ${e ? 'refuses' : 'keeps'} it, the generator ${c.ok ? 'builds' : 'refuses'} it`);
    if (e) {
      const g = c.errors.find((x) => x.path === 'handVariant');
      assert.deepEqual([e.code, e.path, e.message], [g.code, g.path, g.message], `${shown}: the generator's own error`);
    }
  }
});

test('NaN, Infinity and BigInt are named in the messages, never shown as null, and never throw', () => {
  const msg = (r, path) => r.errors.find((e) => e.path === path)?.message ?? `(no error at ${path}: ${JSON.stringify(r.errors)})`;
  for (const [v, shown] of [[NaN, 'NaN'], [Infinity, 'Infinity'], [-Infinity, '-Infinity']]) {
    const r = H.validateHands({ ...both(), size: v });
    assert.match(msg(r, 'size'), new RegExp(`got ${shown}\\)`)); assert.doesNotMatch(msg(r, 'size'), /got null/);
    assert.match(msg(H.validateHands({ left: L(), right: { pose: 'HP06', grip_radius_m: v } }), 'right.grip_radius_m'), new RegExp(`got ${shown}\\)`));
    assert.match(msg(H.validateHands({ left: L(), right: { pose: 'HP06', fingers: { index: { curl: v } } } }), 'right.fingers.index.curl'), new RegExp(`got ${shown}\\)`));
  }
  let r;
  assert.doesNotThrow(() => { r = H.validateHands({ ...both(), size: 1n, level: 2n, mode: 3n }); });
  assert.match(msg(r, 'size'), /got 1n/); assert.match(msg(r, 'level'), /got 2n/); assert.match(msg(r, 'mode'), /got 3n/);
  assert.doesNotThrow(() => { r = H.buildHand({ pose: 'HP01', level: 0, variant: 5n }); });
  assert.equal(r.ok, false);
  const a = accepted(H.buildHand({ pose: 'HP01', level: 3 }), 'a level 3 hand');
  assert.match(H.blendHands(a, a, NaN).errors[0].message, /got NaN\)/);
});

test('buildHand returns INVALID_POSE for a malformed pose object instead of throwing', () => {
  const nan = clone(getPose('HP01')); nan.fingers.index.mcp_flex_deg = NaN;   // JSON turned it to null: set it back
  const cases = [
    [nan, /index\.mcp/],
    [{ fingers: {}, thumb: {} }, /index/],
    [{ ...clone(getPose('HP01')), thumb: { ...clone(getPose('HP01')).thumb, ip_flex_deg: Infinity } }, /thumb\.ip/],
    [{ ...clone(getPose('HP06')), contact: { type: 'cylinder', radius_m: -0.01 } }, /radius/],
    [{ ...clone(getPose('HP06')), contact: 'cylinder' }, /contact/],
    [{ ...clone(getPose('HP06')), contact: { type: 'banana', radius_m: 0.02 } }, /contact type/],
    [{ ...clone(getPose('HP01')), id: 1n }, /BigInt|serialize/i],
  ];
  for (const [pose, why] of cases) {
    let r;
    assert.doesNotThrow(() => { r = H.buildHand({ pose, level: 0 }); });
    assert.equal(r.ok, false); assert.deepEqual(r.errors.map((e) => `${e.code} ${e.path}`), ['INVALID_POSE pose']); assert.match(r.errors[0].message, why);
  }
  assert.deepEqual(H.buildHand({ pose: [], level: 0 }).errors.map((e) => `${e.code} ${e.path}`), ['TYPE pose']);
  // a well-formed pose object still builds, as its id does
  const own = accepted(H.buildHand({ pose: clone(getPose('HP04')), level: 3 }), 'a copied pose object');
  assert.deepEqual(own.positions, accepted(H.buildHand({ pose: 'HP04', level: 3 }), 'HP04').positions);
});

// A pose object is read once into a copy of its own data (hands/index.js readPoseOnce, issue #90): what is checked is
// what is keyed in the solve cache and solved. (a) An inherited toJSON that answers HP01's fingers over the object's
// own (HP04's, the fist) is built from its own fingers, and the id 'HP01' builds after it what it builds on a clean
// cache. (b) A class that shows its data through getters on its prototype has no own data: refused. (c) An own getter
// is refused, never called, and nothing throws.
test('a pose object is read once, from its own data: it cannot take the place of a library pose in the solve cache', () => {
  const lib = Object.fromEntries(H.HAND_POSE_LIBRARY.poses.map((p) => [p.id, p]));
  const mcp = (h) => h.angles.fingers.index.mcp_flex_deg, same = (x, y, what) => { assert.deepEqual(x.positions, y.positions, what); assert.deepEqual(x.angles, y.angles, what); };
  H.clearHandCaches();
  const clean = H.buildHand({ pose: 'HP01', level: 3 }), own = H.buildHand({ pose: { ...lib.HP01, fingers: { ...lib.HP04.fingers } }, level: 3 });
  assert.ok(clean.ok && own.ok);
  H.clearHandCaches();
  const made = { ...lib.HP01, fingers: Object.assign(Object.create({ toJSON: () => lib.HP01.fingers }), lib.HP04.fingers) };   // (a)
  assert.equal(JSON.stringify(made), JSON.stringify(lib.HP01), 'the object of (a) has the JSON of HP01');
  const first = H.buildHand({ pose: made, level: 3 }), after = H.buildHand({ pose: 'HP01', level: 3 });
  assert.ok(first.ok, JSON.stringify(first.errors));
  same(first, own, '(a) is built from its own fingers, as a plain copy of them is');
  same(after, clean, "the id 'HP01' after (a) builds what it builds on a clean cache");
  assert.notEqual(mcp(first), mcp(after), "(a) and 'HP01' are not the same hand");
  const late = H.buildHand({ pose: made, level: 3 });
  same(late, own, "(a) after 'HP01' is still built from its own fingers");
  class Pose { #d; constructor(d) { this.#d = d; } get fingers() { return this.#d.fingers; } get thumb() { return this.#d.thumb; } get contact() { return this.#d.contact; } }   // (b)
  for (const id of ['HP02', 'HP04']) {
    let r; assert.doesNotThrow(() => { r = H.buildHand({ pose: new Pose(lib[id]), level: 4 }); }, `(b) ${id}`);
    assert.equal(r.ok, false, `(b) a pose whose data is on its prototype (${id}) is built`);
    assert.equal(r.errors[0].path, 'pose');
  }
  let reads = 0;   // (c)
  const getter = { ...lib.HP01, id: 'mine', get fingers() { reads++; return lib.HP01.fingers; } };
  let r; assert.doesNotThrow(() => { r = H.buildHand({ pose: getter, level: 4 }); }, '(c)');
  assert.equal(r.ok, false, '(c) a pose object with a getter is built');
  assert.deepEqual([r.errors[0].code, r.errors[0].path], ['INVALID_POSE', 'pose']);
  assert.match(r.errors[0].message, /getter/);
  assert.equal(reads, 0, '(c) the getter was called');
  same(H.buildHand({ pose: 'HP01', level: 3 }), clean, "the id 'HP01' at the end builds what it builds on a clean cache");
  // a caller that changes its pose object after the build changes nothing the library kept
  const mine = { ...lib.HP01, id: 'mine2', fingers: JSON.parse(JSON.stringify(lib.HP01.fingers)) }, before = H.buildHand({ pose: mine, level: 3 });
  mine.fingers.index.mcp_flex_deg = 80;
  same(H.buildHand({ pose: { ...lib.HP01, id: 'mine2', fingers: JSON.parse(JSON.stringify(lib.HP01.fingers)) }, level: 3 }), before, 'an edit of the pose object after the build reached the cache');
});

// What buildHand, buildHands and generate() return is the caller's own (hands/index.js, issue #91): the library keeps
// each solve, and before this an edit of a hand's corrections or contact reached every later build of the same solve.
// Edited on both sides at every level, the next build of the same solve is what a clean cache builds.
test('a hand returned is the caller\'s own: an edit of its corrections or its contact changes no later build', () => {
  // finger_thickness 1 cuts two finger widths (hand-finger-width): a correction at every level, now that a control used
  // as given (the index curl) is none (#97, option A)
  const ask = (side, level) => ({ pose: 'HP06', side, level, controls: { finger_thickness: 1, fingers: { index: { curl: 0.3 } } } });
  const keep = (h) => JSON.stringify({ corrections: h.corrections, contact: h.contact, angles: h.angles, positions: h.positions });
  const spoil = (h) => {
    h.corrections.push({ rule: 'mine' }); if (h.corrections[0]) { h.corrections[0].detail = 'edited'; h.corrections[0].used = -1; }
    h.contact.radius = 9; h.contact.object.p[0] = 9; h.contact.object.R = 9; h.contact.type = 'edited';
  };
  for (const side of ['right', 'left']) for (const level of [0, 1, 2, 3]) {   // level 4 solves nothing: no contact (#97)
    H.clearHandCaches();
    const clean = H.buildHand(ask(side, level));
    assert.ok(clean.ok && clean.contact && clean.corrections.length, `${side} ${level}`);
    spoil(clean);
    H.clearHandCaches();
    const want = keep(H.buildHand(ask(side, level))), first = H.buildHand(ask(side, level));
    spoil(first);
    assert.equal(keep(H.buildHand(ask(side, level))), want, `${side} hand at level ${level}: an edit of what buildHand returned reached the next build`);
  }
  H.clearHandCaches();
  const block = { right: { pose: 'HP06', fingers: { index: { curl: 0.3 } } }, left: { pose: 'HP06' } };
  const hands = (r) => JSON.stringify(['left', 'right'].map((s) => ({ c: r[s].corrections, k: r[s].contact })));
  const viaDna = H.buildHands(block), wantDna = hands(viaDna);
  for (const s of ['left', 'right']) spoil(viaDna[s]);
  assert.equal(hands(H.buildHands(block)), wantDna, 'an edit of what buildHands returned reached the next build');
  const dna = gen.dnaFromId('F_H05_C04'), chars = (c) => JSON.stringify([c.corrections, c.hands.left.contact, c.hands.right.contact, c.hands.right.corrections]);
  const one = gen.generate(dna, { hands: block }), wantChar = chars(one);
  one.corrections.push({ rule: 'mine' }); for (const s of ['left', 'right']) spoil(one.hands[s]);
  assert.equal(chars(gen.generate(dna, { hands: block })), wantChar, 'an edit of what generate() returned reached the next character');
});

test('blendHands refuses two hands built on different bodies (BLEND_INCOMPATIBLE body)', () => {
  const small = { length: 0.15, ring: { w: 0.017, f: 0.024, b: 0.024 } };
  const a = accepted(H.buildHand({ pose: 'HP01', level: 1 }), 'reference body'), b = accepted(H.buildHand({ pose: 'HP06', level: 1, body: small }), 'small body');
  const r = H.blendHands(a, b, 0.5);
  assert.equal(r.ok, false); assert.deepEqual(r.errors.map((e) => `${e.code} ${e.path}`), ['BLEND_INCOMPATIBLE body']);
  // a hand-level control changes the dimensions too
  const big = accepted(H.buildHand({ pose: 'HP06', level: 1, controls: { size: 0.9 } }), 'size 0.9');
  assert.deepEqual(H.blendHands(a, big, 0.5).errors.map((e) => `${e.code} ${e.path}`), ['BLEND_INCOMPATIBLE body']);
  // one body: blended, every coordinate of the half-way frame the mean of the two hands' (84 of its 141 differ between
  // the two poses on 2026-11-28), and the wrist record is the base's: its six ring points are the frame's first six
  // vertices
  const c = accepted(H.buildHand({ pose: 'HP06', level: 1 }), 'HP06 reference');
  const m = accepted(H.blendHands(a, c, 0.5), 'one body');
  assert.equal(m.positions.length, a.positions.length);
  let off = 0; m.positions.forEach((v, i) => { off = Math.max(off, Math.abs(v - (a.positions[i] + c.positions[i]) / 2)); });
  assert.ok(off < 1e-12, `the half-way frame is ${off} m from the mean of the two hands`);
  for (let k = 0; k < 6; k++) for (let a3 = 0; a3 < 3; a3++) assert.ok(Math.abs(m.wrist.ring[k][a3] - m.positions[3 * k + a3]) < 1e-12, `the wrist record's point ${k} matches vertex ${k}`);
  // something that is not a built hand is refused, not thrown
  assert.deepEqual(H.blendHands({ ok: true }, a, 0.5).errors.map((e) => e.code), ['TYPE']);
});

test('the Hand DNA takes null only where its schema lists it', () => {
  const side = (block) => ({ left: L(), right: { pose: 'HP06', ...block } });
  const refusedNull = [
    [side({ grip_strength: null }), 'right.grip_strength'], [side({ object: null }), 'right.object'],
    [side({ fingers: null }), 'right.fingers'], [side({ fingers: { index: null } }), 'right.fingers.index'],
    ...['curl', 'spread', 'twist', 'length', 'thickness'].map((k) => [side({ fingers: { ring: { [k]: null } } }), `right.fingers.ring.${k}`]),
    [side({ thumb: null }), 'right.thumb'], ...['flexion', 'abduction', 'opposition'].map((k) => [side({ thumb: { [k]: null } }), `right.thumb.${k}`]),
    [{ ...both(), mirror: null }, 'mirror'], [{ left: L(), right: null }, 'right'], [{ left: L(), right: { pose: null } }, 'right.pose'],
  ];
  for (const [spec, path] of refusedNull) {
    const v = H.validateHands(spec);
    assert.equal(v.ok, false, path); assert.ok(v.errors.some((e) => e.path === path && (e.code === 'TYPE' || e.code === 'REQUIRED')), `${path}: ${JSON.stringify(codes(v))}`);
    assert.equal(generate(WOMAN, { hands: spec }).ok, false, `${path} through generate()`);
  }
  // the schema's nulls: the default
  const nulls = { mode: null, level: null, size: null, palm_width: null, finger_length: null, finger_thickness: null, dominant_hand: null,
    left: L(), right: { pose: 'HP06', grip_radius_m: null, object: { shape: null, orientation_deg: null } } };
  assert.deepEqual(accepted(H.validateHands(nulls), 'the listed nulls').spec, nulls);
  // the README says so
  assert.match(handDnaSection(), /null[^.]*only where the schema lists it/i);
  // buildHand's own grip and controls still take null as the default (what the generator hands it)
  accepted(H.buildHand({ pose: 'HP06', level: 3, grip: { grip_radius_m: null, object: null, grip_strength: null }, controls: { fingers: null, thumb: null } }), 'buildHand nulls');
});

test('buildHand refuses unknown argument and body keys, and a body outside the range of hands', () => {
  const at = (args) => H.buildHand(args).errors?.map((e) => `${e.code} ${e.path}`) ?? [];
  assert.deepEqual(at({ pose: 'HP01', level: 0, sid: 'left' }), ['UNKNOWN_KEY sid']);
  assert.deepEqual(at({ pose: 'HP01', level: 0, [Symbol('side')]: 'left' }), ['UNKNOWN_KEY Symbol(side)']);
  assert.deepEqual(at({ level: 0, body: { colour: 'red' } }), ['UNKNOWN_KEY body.colour']);
  assert.deepEqual(at({ level: 0, body: { ring: { w: 0.02, f: 0.03, b: 0.03, x: 1 } } }), ['UNKNOWN_KEY body.ring.x']);
  assert.deepEqual(at({ level: 0, body: { length: 1e200 } }), ['RANGE body.length']);
  assert.deepEqual(at({ level: 0, body: { length: 0.001 } }), ['RANGE body.length']);
  assert.deepEqual(at({ level: 0, body: { length: '0.18' } }), ['TYPE body.length']);
  assert.deepEqual(at({ level: 0, body: { ring: { w: 1e300 } } }), ['RANGE body.ring.w']);
  assert.deepEqual(at({ level: 0, body: { ring: { f: 1e-5 } } }), ['RANGE body.ring.f']);
  assert.deepEqual(at({ level: 0, body: { fem: 2 } }), ['RANGE body.fem']);
  assert.deepEqual(at({ level: 0, body: { months: -1 } }), ['RANGE body.months']);
  assert.deepEqual(at({ level: 0, body: 'adult' }), ['TYPE body']);
  assert.deepEqual(at(null), ['TYPE ']);
  assert.deepEqual(H.HAND_BODY_RANGE, { length: [0.02, 0.45], ring: [0.0015, 0.08] });
  // the range holds every hand generate() gives: the smallest bodies the human DNA allows build at hand level 0
  for (const [sex, months, muscle] of [['female', 215, null], ['female', 144, 0]]) {
    const dna = { ...presetDNA({ sex, age_months: months, level: 1, build: 1 }), height_m: 0.25, muscle_mass: muscle, bone_structure: muscle };
    const c = accepted(generate(dna, { hands: { level: 0, ...both() } }), `${sex} ${months} months at 0.25 m`);
    const b = c.hands.left.body;
    assert.ok(b.length >= H.HAND_BODY_RANGE.length[0] && Math.min(b.ring.w, b.ring.f, b.ring.b) >= H.HAND_BODY_RANGE.ring[0], JSON.stringify(b));
  }
});

test('every control key is checked at its own path: unknown keys, numbers given as strings, and both ends of every range', () => {
  const only = (spec, code, path, what) => {
    const v = H.validateHands(spec);
    assert.equal(v.ok, false, what); assert.deepEqual(v.errors.map((e) => `${e.stage} ${e.code} ${e.path}`), [`hands ${code} ${path}`], what);
  };
  const side = (block) => ({ left: L(), right: { pose: 'HP06', ...block } });
  // unknown keys inside each finger, an unknown finger, inside the thumb and the object
  for (const f of ['index', 'middle', 'ring', 'pinky']) only(side({ fingers: { [f]: { bend: 1 } } }), 'UNKNOWN_KEY', `right.fingers.${f}.bend`, `fingers.${f}.bend`);
  for (const f of ['thumb', 'little', 'Index']) only(side({ fingers: { [f]: { curl: 0 } } }), 'UNKNOWN_KEY', `right.fingers.${f}`, `fingers.${f}`);
  for (const k of ['curl', 'bend', 'twist']) only(side({ thumb: { [k]: 0 } }), 'UNKNOWN_KEY', `right.thumb.${k}`, `thumb.${k}`);
  only(side({ object: { shape: 'cylinder', radius: 0.02 } }), 'UNKNOWN_KEY', 'right.object.radius', 'object.radius');
  // numbers given as strings
  for (const [block, path] of [[{ thumb: { flexion: '0.5' } }, 'right.thumb.flexion'], [{ fingers: { index: { curl: '1' } } }, 'right.fingers.index.curl'],
    [{ grip_strength: '0.5' }, 'right.grip_strength'], [{ grip_radius_m: '0.02' }, 'right.grip_radius_m'], [{ object: { orientation_deg: '10' } }, 'right.object.orientation_deg'],
    [{ fingers: { pinky: { thickness: '0.5' } } }, 'right.fingers.pinky.thickness'], [{ thumb: { opposition: new Number(0.5) } }, 'right.thumb.opposition']]) only(side(block), 'TYPE', path, path);
  only({ ...both(), size: '0.5' }, 'TYPE', 'size', 'size "0.5"');
  // both ends of every range: the end is taken, just past it is refused (and the same in buildHand's own arguments)
  const past = (x, dir) => x + dir * Math.max(1, Math.abs(x)) * 1e-9;
  const ranges = [];
  for (const f of ['index', 'middle', 'ring', 'pinky']) {
    for (const k of ['curl', 'spread', 'twist']) ranges.push([`right.fingers.${f}.${k}`, -1, 1, (x) => side({ fingers: { [f]: { [k]: x } } }), (x) => ({ controls: { fingers: { [f]: { [k]: x } } } }), `controls.fingers.${f}.${k}`]);
    for (const k of ['length', 'thickness']) ranges.push([`right.fingers.${f}.${k}`, 0, 1, (x) => side({ fingers: { [f]: { [k]: x } } }), (x) => ({ controls: { fingers: { [f]: { [k]: x } } } }), `controls.fingers.${f}.${k}`]);
  }
  for (const k of ['flexion', 'abduction', 'opposition']) ranges.push([`right.thumb.${k}`, -1, 1, (x) => side({ thumb: { [k]: x } }), (x) => ({ controls: { thumb: { [k]: x } } }), `controls.thumb.${k}`]);
  for (const k of ['size', 'palm_width', 'finger_length', 'finger_thickness']) ranges.push([k, 0, 1, (x) => ({ ...both(), [k]: x }), (x) => ({ controls: { [k]: x } }), `controls.${k}`]);
  ranges.push(['right.grip_strength', 0, 1, (x) => side({ grip_strength: x }), (x) => ({ grip: { grip_strength: x } }), 'grip.grip_strength']);
  ranges.push(['right.grip_radius_m', 0, H.MAX_GRIP_RADIUS_M, (x) => side({ grip_radius_m: x }), (x) => ({ grip: { grip_radius_m: x } }), 'grip.grip_radius_m']);
  ranges.push(['right.object.orientation_deg', -90, 90, (x) => side({ object: { orientation_deg: x } }), (x) => ({ grip: { object: { orientation_deg: x } } }), 'grip.object.orientation_deg']);
  ranges.push(['level', 0, 4, (x) => ({ ...both(), level: x }), null, null]);
  for (const [path, lo, hi, dna, args, argPath] of ranges) {
    for (const end of [lo, hi]) accepted(H.validateHands(dna(end)), `${path} = ${end}`);
    // below the radius's range is its own code (README: NEGATIVE_RADIUS); a level is an integer, so 1 past its ends
    const low = path === 'level' ? lo - 1 : past(lo, -1), high = path === 'level' ? hi + 1 : past(hi, 1);
    only(dna(low), path === 'right.grip_radius_m' ? 'NEGATIVE_RADIUS' : 'RANGE', path, `${path} = ${low}`);
    only(dna(high), 'RANGE', path, `${path} = ${high}`);
    if (!args) continue;
    for (const [x, code] of [[low, path === 'right.grip_radius_m' ? 'NEGATIVE_RADIUS' : 'RANGE'], [high, 'RANGE'], ['0.5', 'TYPE']]) {
      assert.deepEqual(H.buildHand({ pose: 'HP06', level: 3, ...args(x) }).errors?.map((e) => `${e.code} ${e.path}`), [`${code} ${argPath}`], `buildHand ${argPath} = ${x}`);
    }
  }
});

test('the exported pose list and the pose library are frozen: no module can change what validates', () => {
  assert.ok(Object.isFrozen(H.POSES)); assert.throws(() => H.POSES.push('HP25'), TypeError);
  assert.equal(H.POSES.length, 24);
  refused(H.validateHands({ left: L(), right: { pose: 'HP25' } }), 'UNKNOWN_POSE', 'right.pose', 'HP25 after the push');
  for (const list of [H.HAND_MODES, H.MIRROR_MODES, H.OBJECT_SHAPES]) { assert.ok(Object.isFrozen(list)); assert.throws(() => list.push('x'), TypeError); }
  const lib = H.HAND_POSE_LIBRARY, p = lib.poses[0];
  for (const o of [lib, lib.poses, lib.notes, p, p.fingers, p.fingers.index, p.thumb, p.contact]) assert.ok(Object.isFrozen(o));
  assert.throws(() => { p.fingers.index.mcp_flex_deg = 90; }, TypeError);
  assert.throws(() => { lib.poses.push({}); }, TypeError);
  assert.equal(getPose('HP01').fingers.index.mcp_flex_deg, 15, 'HP01 is unchanged');
});

test('the 0.5 m bound on grip_radius_m is documented in the README\'s Hand DNA schema', () => {
  assert.equal(H.MAX_GRIP_RADIUS_M, 0.5);
  assert.match(handDnaSection(), /"grip_radius_m": "null \| 0\.\.0\.5 \(metres\)"/);
  accepted(H.validateHands({ left: L(), right: { pose: 'HP06', grip_radius_m: 0.5 } }), '0.5');
  const v = H.validateHands({ left: L(), right: { pose: 'HP06', grip_radius_m: 0.5000001 } });
  refused(v, 'RANGE', 'right.grip_radius_m', '0.5000001'); assert.match(v.errors[0].message, /0\.\.0\.5 m/);
});

test('buildHands names, in the errors of buildHand, paths that exist in the Hand DNA (or the option they came from)', () => {
  // the mapping of buildHand's argument paths
  const map = [['controls.size', 'size'], ['controls.finger_thickness', 'finger_thickness'], ['controls.fingers.index.curl', 'right.fingers.index.curl'],
    ['controls.thumb', 'right.thumb'], ['controls', 'right'], ['grip.grip_radius_m', 'right.grip_radius_m'], ['grip.object.shape', 'right.object.shape'],
    ['grip', 'right'], ['pose', 'right.pose'], ['mode', 'mode'], ['level', 'level'], ['', 'right']];
  for (const [from, to] of map) assert.equal(H.handDnaPath('right', from), to, from);
  assert.equal(H.handDnaPath('left', 'body.ring.w', 'bodyLeft'), 'opts.bodyLeft.ring.w');
  assert.equal(H.handDnaPath('left', 'body.length'), 'body.length');
  // through buildHands: a body that cannot be a hand names the option it came from, for the side it was given
  assert.deepEqual(codes(H.buildHands(both(), { bodyRight: { length: 1e200 }, level: 3 })), ['hands RANGE opts.bodyRight.length']);
  assert.deepEqual(codes(H.buildHands(both(), { body: { length: '0.18' }, level: 3 })), ['hands TYPE opts.body.length', 'hands TYPE opts.body.length']);
  // a block that validateHands refuses never reaches buildHand: buildHands returns validateHands' own errors, every
  // one of them and unchanged, each at a path the block can have. So the pose, controls and grip branches of the
  // mapping are not reached through buildHands (buildHand checks those fields after validateHands has): the table of
  // handDnaPath above is what checks them; through buildHands only the body's branch is, by the two lines above
  const top = ['', 'mode', 'level', 'size', 'palm_width', 'finger_length', 'finger_thickness', 'dominant_hand', 'mirror', 'left', 'right'];
  const block = { size: 2, left: { pose: 'HP06', grip_radius_m: -1, fingers: { index: { curl: 3 } } }, right: { pose: 'HP99', object: { shape: 'cone' } } };
  const r = H.buildHands(block), v = H.validateHands(block);
  assert.equal(r.ok, false); assert.equal(v.ok, false);
  assert.deepEqual(r.errors.map((e) => `${e.code} ${e.path}`), v.errors.map((e) => `${e.code} ${e.path}`), 'the paths of validateHands, unchanged');
  for (const e of r.errors) assert.ok(top.includes(e.path.split('.')[0]) && !/(^|\.)(grip|controls)(\.|$)/.test(e.path), e.path);
});
