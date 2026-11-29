// The actor palette stays distinguishable (#199). No dependency: node --test blocking-studio/config/sais/tests/test_palette.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { checkPalette } from '../palette_check.mjs';
import { validatePalette, paletteNames } from '../../../stage/actors.js';
import { legend } from '../../../stage/shot.js';

const here = dirname(fileURLToPath(import.meta.url));
const palette = JSON.parse(readFileSync(join(here, '..', 'identity_v1.json'), 'utf8'));
const smrs = JSON.parse(readFileSync(join(here, '..', '..', 'smrs', 'humanoid_v1.json'), 'utf8'));
const withColors = (colors) => ({ ...structuredClone(palette), palette: colors.map((color, i) => ({ color, name: `colour ${'abcdefghijklmnop'[i]}`, symbol: `s${i}` })) });

test('the palette passes its own check, with every vision and against the HYBRID segments', () => {
  const r = checkPalette(palette, smrs);
  assert.deepEqual(r.failures, []);
  assert.ok(palette.palette.length >= 12, 'at least twelve colours');
});

test('the check fails a palette with two colours too close, and names them', () => {
  const near = withColors([...palette.palette.map((e) => e.color), '#FFD800']);   // next to the yellow
  const r = checkPalette(near, smrs);
  assert.ok(r.failures.some((f) => f.startsWith('normal vision') && f.includes('colour a')), r.failures.join('; '));
});

test('the check fails the first palette, whose yellow and green a protanope could not tell apart', () => {
  const v1 = withColors(['#EFC52E', '#36D4B0', '#DA60D6', '#F28B35', '#6954DC', '#9BCD3D']);
  const r = checkPalette(v1, smrs);
  assert.ok(r.visions.protanopia.min < 2, `protanopia ${r.visions.protanopia.min}`);
  assert.ok(r.failures.some((f) => f.startsWith('protanopia')), r.failures.join('; '));
});

test('the check fails a colour that sits on an SMRS segment colour', () => {
  const seg = smrs.segments[0].color.toUpperCase();
  const r = checkPalette(withColors([...palette.palette.map((e) => e.color).slice(0, 11), seg]), smrs);
  assert.ok(r.failures.some((f) => f.startsWith('against SMRS')), r.failures.join('; '));
});

test('every colour has its own name, and the legend says it', () => {
  assert.deepEqual(validatePalette(palette), []);
  const dup = structuredClone(palette); dup.palette[1].name = dup.palette[0].name;
  assert.ok(validatePalette(dup).some((e) => e.includes('used twice')));
  const names = paletteNames(palette);
  assert.equal(names.size, palette.palette.length);
  const e = palette.palette[6];
  const shot = { actors: [{ name: 'a', means: 'the woman', id: 'ACTOR_07', identity: { color: e.color, symbol: e.symbol, number: '07' } }] };
  assert.match(legend(shot, 'IDENTITY', names)[0], new RegExp(`^${e.name} mannequin "a" .*${e.name} bands\\)`));
});
