// The view modes, without a browser (#197): what each mode paints, the shot's "view" field and the legend per mode.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import { MODES, pickMode, planFor } from '../modes.js';
import { validateShot, legend } from '../shot.js';

const here = dirname(fileURLToPath(import.meta.url));
const shot = JSON.parse(readFileSync(join(here, '..', 'shots', 'window-point.json'), 'utf8'));
const ctx = (joint) => ({ joint, identityColor: '#EFC52E', jointsColor: '#505762' });

test('each mode paints what it says', () => {
  assert.deepEqual(MODES, ['NEUTRAL', 'IDENTITY', 'ANATOMY', 'HYBRID']);
  for (const joint of [false, true]) assert.deepEqual(planFor('NEUTRAL', ctx(joint)), { kind: 'base' });
  assert.deepEqual(planFor('IDENTITY', ctx(false)), { kind: 'color', color: '#EFC52E' });
  assert.deepEqual(planFor('IDENTITY', ctx(true)), { kind: 'color', color: '#EFC52E' });
  assert.deepEqual(planFor('ANATOMY', ctx(false)), { kind: 'vertex' });
  assert.deepEqual(planFor('ANATOMY', ctx(true)), { kind: 'color', color: '#505762', shared: true });
  assert.deepEqual(planFor('HYBRID', ctx(false)), { kind: 'vertex' });
  assert.deepEqual(planFor('HYBRID', ctx(true)), { kind: 'color', color: '#EFC52E' });
  assert.throws(() => planFor('XRAY', ctx(false)), /unknown view mode/);
});

test('the mode asked for wins over the shot\'s view, which wins over NEUTRAL', () => {
  assert.equal(pickMode(null, {}), 'NEUTRAL');
  assert.equal(pickMode(null, { view: 'ANATOMY' }), 'ANATOMY');
  assert.equal(pickMode('hybrid', { view: 'ANATOMY' }), 'HYBRID');
  assert.throws(() => pickMode('xray', {}), /unknown view mode/);
  assert.deepEqual(validateShot({ ...shot, view: 'IDENTITY' }), []);
  assert.ok(validateShot({ ...shot, view: 'XRAY' }).some((e) => /^view: one of/.test(e)));
});

test('the legend says the colours the mode paints', () => {
  const [neutral, identity, anatomy, hybrid] = MODES.map((m) => legend(shot, m)[0]);
  assert.match(neutral, /^red mannequin "woman" = /);
  assert.match(identity, /^yellow mannequin "woman" \(ACTOR_01: number 01 and a circle on chest and back, yellow bands\) = /);
  assert.match(anatomy, /coloured by body segment, warm on its right, cool on its left/);
  assert.match(hybrid, /\(ACTOR_01: number 01 and a circle on chest and back, yellow bands\) coloured by body segment, with yellow joints/);
  assert.deepEqual(legend(shot, 'ANATOMY').slice(1), legend(shot).slice(1), 'props and set lines do not change');
});
