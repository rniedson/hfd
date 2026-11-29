// Run: node --test blocking-studio/stage/tests/test_shot.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { validateShot, channelAt, ease, frameTimes, colorName, legend, posedBones, FORMAT } from '../shot.js';

const HERE = dirname(fileURLToPath(import.meta.url));
const SHOTS = join(HERE, '..', 'shots');
const base = () => ({
  format: FORMAT, fps: 24, duration: 4, size: [1280, 720],
  set: [{ name: 'floor', shape: 'box', size: [4, 0.05, 4], at: [0, 0, 0], color: '#b0b0b0' }],
  actors: [{ name: 'a', glb: 'x.glb', keys: [{ t: 0, at: [0, 0, 0] }] }],
  camera: [{ t: 0, at: [0, 1.6, 4], look: [0, 1, 0], lens: 35 }],
});

test('every shot in shots/ is valid', () => {
  const files = readdirSync(SHOTS).filter((f) => f.endsWith('.json'));
  assert.ok(files.length > 0);
  for (const f of files) assert.deepEqual(validateShot(JSON.parse(readFileSync(join(SHOTS, f), 'utf8'))), [], f);
});

test('a minimal shot is valid', () => assert.deepEqual(validateShot(base()), []));

test('validation names each problem', () => {
  const s = base();
  s.format = 'x'; s.duration = 0; s.size = [10, 720];
  s.set.push({ name: 'floor', shape: 'cone', size: [1, 0, 1], color: 'red' });
  s.actors[0].keys = [{ t: 2, at: [0, 0] }, { t: 1, yaw: 'a', fly: 1 }];
  s.camera = [{ t: 0, lens: 1 }];
  const e = validateShot(s).join('\n');
  for (const want of ['format:', 'duration:', 'size:', 'used twice', 'shape is one of', 'size is [x, y, z]', 'color is #rrggbb',
    'at is [x, y, z]', 'time order', 'yaw is a number', 'unknown channel "fly"', 'lens is in mm', 'no key gives "at"', 'no key gives "look"']) {
    assert.ok(e.includes(want), `missing "${want}" in:\n${e}`);
  }
});

test('a key outside the shot is refused', () => {
  const s = base(); s.camera.push({ t: 5, at: [0, 0, 0] });
  assert.match(validateShot(s).join(), /outside 0\.\.4/);
});

test('ease curves start at 0, end at 1, and inout is symmetric', () => {
  for (const n of ['inout', 'linear', 'in', 'out']) { assert.equal(ease(n, 0), 0); assert.equal(ease(n, 1), 1); }
  assert.equal(ease('inout', 0.5), 0.5);
  assert.ok(ease('in', 0.5) < 0.5 && ease('out', 0.5) > 0.5);
  assert.equal(ease('linear', 2), 1);
});

test('a channel holds before its first key and after its last', () => {
  const keys = [{ t: 1, yaw: 10 }, { t: 3, yaw: 30 }];
  assert.deepEqual(channelAt(keys, 'yaw', 0), { a: 10, b: 10, u: 0 });
  assert.deepEqual(channelAt(keys, 'yaw', 9), { a: 30, b: 30, u: 0 });
  assert.equal(channelAt(keys, 'at', 1), null);
});

test('a channel skips the keys that leave it out', () => {
  const keys = [{ t: 0, yaw: 0, ease: 'linear' }, { t: 1, at: [1, 0, 0] }, { t: 4, yaw: 40 }];
  const c = channelAt(keys, 'yaw', 2);
  assert.equal(c.a, 0); assert.equal(c.b, 40); assert.equal(c.u, 0.5);
});

test('a cut holds the value before it, then jumps', () => {
  const keys = [{ t: 0, at: [0, 0, 0] }, { t: 2, at: [5, 0, 0], cut: true }, { t: 4, at: [9, 0, 0] }];
  assert.deepEqual(channelAt(keys, 'at', 1.99), { a: [0, 0, 0], b: [0, 0, 0], u: 0 });
  assert.deepEqual(channelAt(keys, 'at', 2).a, [5, 0, 0]);
});

test('frame times run from 0 at the fps, without the end', () => {
  const t = frameTimes({ fps: 24, duration: 2 });
  assert.equal(t.length, 48); assert.equal(t[0], 0); assert.equal(t[24], 1); assert.ok(t[47] < 2);
});

test('colour names', () => {
  const cases = { '#c0392b': 'red', '#f1c40f': 'yellow', '#111111': 'black', '#ffffff': 'white', '#808080': 'grey',
    '#2e86de': 'blue', '#27ae60': 'green', '#e67e22': 'orange', '#8e44ad': 'purple', '#d0d3d6': 'light grey', '#6d4c41': 'brown' };
  for (const [hex, name] of Object.entries(cases)) assert.equal(colorName(hex), name, hex);
});

test('the legend says what each meaningful object stands for', () => {
  const s = base();
  s.actors[0].color = '#c0392b'; s.actors[0].means = 'the woman';
  s.actors[0].props = [{ name: 'phones', shape: 'box', size: [0.2, 0.1, 0.1], bone: 'Head', color: '#f1c40f', means: 'her headphones' }];
  s.set.push({ name: 'laptop', shape: 'box', size: [0.3, 0.02, 0.2], color: '#111111', means: 'an open laptop' });
  assert.deepEqual(legend(s), ['red mannequin "a" = the woman', "yellow box on a's Head = her headphones", 'black box "laptop" = an open laptop']);
});

test('posed bones are the ones any key names', () => {
  assert.deepEqual(posedBones([{ t: 0, pose: { Head: [0, 1, 0] } }, { t: 1, pose: { Head: [0, 2, 0], Neck: [1, 0, 0] } }]), ['Head', 'Neck']);
});
