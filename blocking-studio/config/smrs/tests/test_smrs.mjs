// The SMRS map (#195): every bone that moves a vertex and every generated piece has a segment, every segment has a
// colour, and the sides are the character's own. No dependency: node --test blocking-studio/config/smrs/tests/test_smrs.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import { loadMap, validateMap, resolveId, segmentOfBone, segmentOfPiece, segmentOfVertex, colorOf, JOINTS } from '../smrs.js';
import { inspectGlb } from '../../../tools/inspect_glb.mjs';
import { generate } from '../../../human-generator/generator.js';
import { blankDNA } from '../../../human-generator/dna.js';

const here = dirname(fileURLToPath(import.meta.url));
const studio = join(here, '..', '..', '..');
const raw = JSON.parse(readFileSync(join(here, '..', 'humanoid_v1.json'), 'utf8'));
const m = loadMap(raw);
const GLBS = ['assets/characters/mannequin/mannequin.glb', 'assets/characters/mannequin-female/mannequin-female.glb'];
// lod 1 is the only level of detail the generator builds today.
const DNAS = [{}, { sex: 'female' }, { age_months: 96, height_m: 1.28 }, { age_months: 900, build: 7 }, { sex: 'female', build: 1, seed: 3 }];
const characters = DNAS.map((f) => [JSON.stringify(f), generate(blankDNA(f))]);

test('the map is valid', () => {
  assert.deepEqual(validateMap(raw), []);
});

test('the proposal\'s IDs are all there, each with a colour', () => {
  const ids = ['HEAD', 'NECK', 'CHEST', 'ABDOMEN', 'PELVIS',
    ...['SHOULDER', 'UPPER_ARM', 'FOREARM', 'HAND', 'THIGH', 'SHIN', 'FOOT'].flatMap((s) => [`${s}_R`, `${s}_L`])];
  for (const id of ids) {
    assert.ok(resolveId(m, id), `${id} resolves to no segment`);
    assert.match(colorOf(m, id), /^#[0-9A-F]{6}$/, `${id} has no colour`);
  }
  assert.equal(colorOf(m, JOINTS), '#505762');
  assert.equal(colorOf(m, 'SHOULDER_R'), colorOf(m, 'UPPER_ARM_R'));
});

for (const file of GLBS) {
  test(`every vertex of ${file} has a segment`, () => {
    const r = inspectGlb(join(studio, file));
    for (const p of r.primitives) for (const bone of Object.keys(p.vertices_per_bone)) {
      const s = segmentOfVertex(m, p.material, bone);
      assert.ok(s, `${p.material} vertices on ${bone} have no SMRS segment`);
    }
    for (const bone of r.bone_names) {
      assert.notEqual(segmentOfBone(m, bone), undefined, `bone ${bone} is neither a segment nor in no_segment`);
    }
    for (const bone of r.bones_without_vertices) assert.equal(segmentOfBone(m, bone), null, `${bone} moves no vertex: list it in no_segment`);
  });

  test(`${file}: front +Z and the character's own sides, as the map says`, () => {
    const r = inspectGlb(join(studio, file));
    assert.equal(r.checks.front_axis, raw.front_axis);
    assert.equal(r.checks.sides_are_the_characters_own, true);
  });
}

for (const [dna, c] of characters) {
  test(`every piece of a generated character ${dna} has a segment`, () => {
    assert.ok(c.ok, `generate failed: ${JSON.stringify(c.errors)}`);
    for (const p of c.pieces) assert.ok(segmentOfPiece(m, p), `piece ${p.name} (bone ${p.bone}) has no SMRS segment`);
    for (const b of c.bones) assert.notEqual(segmentOfBone(m, b.name), undefined, `bone ${b.name} is unknown to the map`);
  });
}

// The generator does not mark its joint pieces, so the list in the map is checked by structure: apart from the
// fingers, a bone carries one block piece; any other piece on that bone is a ball joint and must be listed as one.
test('the generator\'s joint pieces are all listed as joints', () => {
  for (const [dna, c] of characters) {
    const blocks = {};
    for (const p of c.pieces) {
      if (segmentOfPiece(m, p) === JOINTS) continue;
      if (/^Hand_/.test(p.bone) && p.name.startsWith('Hand_')) continue;
      (blocks[p.bone] ||= []).push(p.name);
    }
    for (const [bone, names] of Object.entries(blocks)) {
      assert.equal(names.length, 1, `${dna}: bone ${bone} carries ${names.join(', ')}; the extra ones are joints missing from joints.pieces`);
    }
  }
  for (const name of raw.joints.pieces) assert.ok(characters[0][1].pieces.some((p) => p.name === name), `joints.pieces names ${name}, which the generator does not build`);
});

test('a right piece goes to a right segment, a left piece to a left one', () => {
  for (const [, c] of characters) for (const p of c.pieces) {
    const side = (p.name.match(/_([LR])$/) || [])[1], s = segmentOfPiece(m, p);
    if (side && s !== JOINTS) assert.ok(s.endsWith(`_${side}`), `${p.name} → ${s}`);
  }
  assert.equal(segmentOfBone(m, 'Hand_L'), 'HAND_L');
  assert.equal(segmentOfBone(m, 'Calf_R'), 'SHIN_R');
});

test('a broken map is refused with the reason', () => {
  const broken = structuredClone(raw);
  broken.segments[1].color = broken.segments[0].color;
  broken.segments.push({ id: 'TAIL_R', color: '#123456', bones: ['Head'] });
  broken.aliases.WING = 'NOPE';
  const errors = validateMap(broken);
  assert.ok(errors.some((e) => /already/.test(e) && /color/.test(e)), errors.join('\n'));
  assert.ok(errors.some((e) => /bone Head is already in HEAD/.test(e)), errors.join('\n'));
  assert.ok(errors.some((e) => /left twin/.test(e)), errors.join('\n'));
  assert.ok(errors.some((e) => /WING/.test(e)), errors.join('\n'));
  assert.throws(() => loadMap(broken), /problem/);
});
