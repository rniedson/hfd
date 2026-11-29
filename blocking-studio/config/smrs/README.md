# SMRS anatomy map

The Semantic Motion Reference System's map for every humanoid of the blocking studio: which **segment** a bone, a
generated piece or a material stands for, and its colour. [`humanoid_v1.json`](humanoid_v1.json) is the only place
these values live; nothing else in the studio writes a segment ID or a segment colour. The plan and the diagnosis are
in [`docs/semantic-references.md`](../../docs/semantic-references.md) (milestone 6, #195).

## Rules

- **A segment comes from the bone, never from a colour or a display name.** The rig is the contract: a modelled
  mannequin's vertex takes the segment of the bone that moves it (their skinning is rigid), a generated piece takes
  the segment of its `bone`.
- **Sides are the character's own.** `_R` is the character's right. **Seen from the front, the character's R appears
  on the left of the screen.** The front is +Z, measured on both mannequins and the generator.
- **Joints are a colour, not a segment:** the modelled mannequins' `joint` material and the generator's ball pieces
  (`Shoulder_*`, `Elbow_*`, `Knee_*`) are painted `#505762`.
- **The shoulder has no block of its own:** `SHOULDER_R`/`SHOULDER_L` are aliases of the upper arm, with its colour.
- **Bones with no segment** (`Root`, `Spine_02`, `Clavicle_*`, `Toe_*`) move no vertex; they are listed in
  `no_segment`, and a bone that is in neither list fails the test.
- A change to the map is a new `version`; a new kind of humanoid is a new file (`humanoid_v2.json`), not an edit
  that changes what an old export meant.

## Use

```js
import { loadMap, segmentOfBone, segmentOfPiece, segmentOfVertex, colorOf } from './smrs.js';
const smrs = loadMap(await (await fetch('config/smrs/humanoid_v1.json')).json());
segmentOfBone(smrs, 'LowerArm_R');   // 'FOREARM_R'
colorOf(smrs, 'SHOULDER_L');         // '#507FBD', the upper arm's
```

`smrs.js` has no dependency, so the stage, the viewer and the tests share it. `loadMap` refuses a map with problems
and lists every one.

## Test

```bash
node --test blocking-studio/config/smrs/tests/test_smrs.mjs
```

It reads both GLBs (with [`tools/inspect_glb.mjs`](../../tools/inspect_glb.mjs)) and five generated characters, and
fails when a vertex, a bone or a piece has no segment, when an ID has no colour, when a joint piece is missing from
the joints list, when two segments share a colour or a bone, or when the measured front and sides disagree with the
file.
