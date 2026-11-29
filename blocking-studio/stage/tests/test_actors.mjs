// SAIS, the actors' identities (#196). No dependency: node --test blocking-studio/stage/tests/test_actors.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, writeFileSync, mkdtempSync, rmSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import { identify, validatePalette, validateIdentities, markingsFor, duplicateActor, removeActor, getActorRecord, Resources, ANATOMY } from '../actors.js';
import { validateShot } from '../shot.js';

const here = dirname(fileURLToPath(import.meta.url));
const palette = JSON.parse(readFileSync(join(here, '..', '..', 'config', 'sais', 'identity_v1.json'), 'utf8'));
const example = JSON.parse(readFileSync(join(here, '..', 'shots', 'window-point.json'), 'utf8'));
const person = (i) => { const a = structuredClone(example.actors[0]); a.name = `person ${i}`; for (const p of a.props || []) p.name += ` ${i}`; return a; };
const crowd = (n) => ({ ...structuredClone(example), actors: Array.from({ length: n }, (_, i) => person(i + 1)) });
const sig = (a) => `${a.identity.color} ${a.identity.symbol} ${a.identity.number}`;
const strip = (shot) => ({ ...shot, actors: shot.actors.map(({ id, group, identity, anatomy, ...rest }) => rest) });

test('the identity palette is valid', () => {
  assert.deepEqual(validatePalette(palette), []);
});

test('identify gives every actor an id, a group, markings and an anatomy, and keeps what is there', () => {
  const s = identify(strip(crowd(3)), palette);
  assert.deepEqual(s.actors.map((a) => a.id), ['ACTOR_01', 'ACTOR_02', 'ACTOR_03']);
  assert.deepEqual(s.actors[0].identity, { color: palette.palette[0].color, symbol: palette.palette[0].symbol, number: '01' });
  assert.ok(s.actors.every((a) => a.group === palette.default_group && a.anatomy === ANATOMY));
  assert.deepEqual(identify(s, palette), s, 'a second identify changes nothing');
  const hero = structuredClone(s); hero.actors[1].id = 'HERO'; hero.actors[1].identity.symbol = 'star';
  assert.deepEqual(identify(hero, palette).actors[1], hero.actors[1], 'an id and markings written by hand stay');
});

test('save and reopen keep every id', () => {
  const s = identify(strip(crowd(4)), palette);
  const reopened = identify(JSON.parse(JSON.stringify(s)), palette);
  assert.deepEqual(reopened.actors.map((a) => [a.id, sig(a)]), s.actors.map((a) => [a.id, sig(a)]));
});

test('identify.mjs --write keeps the ids in the file, and a second run changes nothing', () => {
  const dir = mkdtempSync(join(tmpdir(), 'sais-')), file = join(dir, 'shot.json');
  try {
    const original = readFileSync(join(here, '..', 'shots', 'window-point.json'), 'utf8');
    writeFileSync(file, JSON.stringify(strip(JSON.parse(original)), null, 2));
    const tool = join(here, '..', 'identify.mjs');
    execFileSync(process.execPath, [tool, file, '--write'], { stdio: 'pipe' });
    const once = readFileSync(file, 'utf8'), saved = JSON.parse(once);
    assert.equal(saved.actors[0].id, 'ACTOR_01');
    assert.deepEqual(validateShot(saved), []);
    execFileSync(process.execPath, [tool, file, '--write'], { stdio: 'pipe' });
    assert.equal(readFileSync(file, 'utf8'), once);
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test('a duplicate gets a new id and new markings, and the original is untouched', () => {
  const s = identify(strip(crowd(2)), palette);
  const d = duplicateActor(s, 'ACTOR_01', palette);
  assert.equal(d.actors.length, 3);
  const [orig, dup] = [getActorRecord(d, 'ACTOR_01'), d.actors[1]];
  assert.deepEqual(orig, s.actors[0]);
  assert.equal(dup.id, 'ACTOR_03');
  assert.notEqual(dup.name, orig.name);
  assert.notEqual(sig(dup), sig(orig));
  assert.deepEqual(dup.keys, orig.keys); assert.equal(dup.glb, orig.glb);
  assert.notEqual(dup.props[0].name, orig.props[0].name, 'the props are renamed too');
  assert.deepEqual(validateShot(d), []);
  assert.deepEqual(s.actors.length, 2, 'the shot given is not changed');
});

test('removing an actor renumbers nobody, its id is not handed out again, and its resources are freed', () => {
  const s = identify(strip(crowd(4)), palette);
  const r = removeActor(s, 'ACTOR_02');
  assert.deepEqual(r.actors.map((a) => [a.id, sig(a)]), s.actors.filter((a) => a.id !== 'ACTOR_02').map((a) => [a.id, sig(a)]));
  const grown = identify({ ...r, actors: [...r.actors, { ...strip(crowd(1)).actors[0], name: 'newcomer' }] }, palette);
  assert.equal(grown.actors.at(-1).id, 'ACTOR_05');

  const res = new Resources(), disposed = [];
  const thing = (label) => ({ label, dispose: () => disposed.push(label) });
  for (const a of s.actors) res.hold(a.id, thing(`${a.id} body`), thing(`${a.id} prop`));
  assert.equal(res.release('ACTOR_02'), 2);
  assert.deepEqual(disposed, ['ACTOR_02 body', 'ACTOR_02 prop']);
  assert.equal(res.count('ACTOR_02'), 0);
  assert.equal(res.count(), 6);
  assert.equal(res.releaseAll(), 6);
  assert.equal(disposed.length, 8);
});

test('no two actors share a colour + symbol + number signature, even in a crowd', () => {
  const k = palette.palette.length, n = k * k + 4;
  const s = identify(strip(crowd(n)), palette);
  assert.equal(new Set(s.actors.map(sig)).size, n);
  const pairs = s.actors.slice(0, k * k).map((a) => `${a.identity.color} ${a.identity.symbol}`);
  assert.equal(new Set(pairs).size, k * k, 'the first palette² actors differ in colour and symbol together');
  assert.deepEqual(validateIdentities(s), []);
  assert.deepEqual(markingsFor(palette, k + 1), { color: palette.palette[0].color, symbol: palette.palette[1].symbol, number: String(k + 1).padStart(2, '0') });
});

test('a shot with a repeated id, number or signature is refused', () => {
  const s = identify(strip(crowd(3)), palette);
  const twin = structuredClone(s); twin.actors[2].id = 'ACTOR_01';
  assert.ok(validateShot(twin).some((e) => /id ACTOR_01 is also/.test(e)));
  const clone = structuredClone(s); clone.actors[2].identity = { ...clone.actors[0].identity };
  const errors = validateIdentities(clone);
  assert.ok(errors.some((e) => /number 01 is also/.test(e)) && errors.some((e) => /signature .* is also/.test(e)), errors.join('\n'));
  const bad = structuredClone(s); bad.actors[0].identity.number = 1;
  assert.ok(validateIdentities(bad).some((e) => /digits, as a string/.test(e)));
});
