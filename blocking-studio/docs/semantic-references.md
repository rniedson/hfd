# Semantic references (SMRS + SAIS)

The plan to make the studio's mannequins say **who** moves, **which segment** moves and **which way** the body faces,
and to export that as a performance reference for a video model. The plan is the milestone
[Blocking studio: semantic references](https://github.com/rniedson/hfd/milestone/6) (tracker #193). Everything here runs on the
machine, with Three.js and the agent, and spends no Higgsfield credit; only the comparison on Seedance (#202) does.

## Diagnosis

Issue #194, 2026-11-29. Read only: no geometry, rig or material was changed. The GLB numbers come from
[`tools/inspect_glb.mjs`](../tools/inspect_glb.mjs), which anyone can run again:

```bash
node blocking-studio/tools/inspect_glb.mjs blocking-studio/assets/characters/mannequin/mannequin.glb
```

### What a mannequin is

| | Male mannequin | Female mannequin | Human generator |
|---|---|---|---|
| Meshes | 1 skinned mesh (`output_unwrapped`) | 1 skinned mesh | 1 mesh per character, in **33 named pieces** with vertex ranges (`pieces[]` of `generate()`) |
| Materials | 2: `gray` (the blocks) and `joint` (the ball joints) | the same 2 | none in the output; the editor draws with one gray material, or with `vertexColors` per piece ([`human-generator/index.html:91-92`](../human-generator/index.html)) |
| Vertices | 11 297 gray + 3 120 joint | 12 535 gray + 3 120 joint | by level of detail |
| Skinning | **100 % rigid**: every vertex follows one bone (weight ≥ 0.99) | **100 % rigid** | each piece follows one bone (`piece.bone`) |
| Bones | 23, the shared skeleton ([`human-generator/generator.js:102`](../human-generator/generator.js)) | the same 23 | the same 23 |

A "piece" of a modelled mannequin is not a separate mesh: it is the set of vertices that one bone moves. Since the
skinning is rigid, **the bone of each vertex is its segment, exactly**: colouring by segment needs no new geometry
and no guess, only a colour per vertex read from its bone.

### Pieces to bones

| SMRS ID (proposal) | Modelled mannequins: the bone that moves it | Generator: the piece (its bone) |
|---|---|---|
| HEAD | `Head` | `Head` |
| NECK | `Neck` | `Neck` |
| CHEST | `Spine_03` | `Chest` (`Spine_03`) |
| ABDOMEN | `Spine_01` (`Spine_02` moves no vertex) | `Abdomen` (`Spine_01`) |
| PELVIS | `Pelvis` | `Pelvis` |
| SHOULDER_R/L | no piece of its own: `Clavicle_*` moves no vertex, and the shoulder cap belongs to `UpperArm_*` | `Shoulder_*` (`Clavicle_*`) is a **ball joint**, not a block |
| UPPER_ARM_R/L | `UpperArm_*` | `UpperArm_*` |
| FOREARM_R/L | `LowerArm_*` | `Forearm_*` (`LowerArm_*`) |
| HAND_R/L | `Hand_*` | `Hand_*` and its five finger pieces (`Hand_Index_*` … `Hand_Thumb_*`, all on `Hand_*`) |
| THIGH_R/L | `Thigh_*` | `Thigh_*` |
| SHIN_R/L | `Calf_*` | `Shin_*` (`Calf_*`) |
| FOOT_R/L | `Foot_*` (`Toe_*` moves no vertex) | `Foot_*` |
| joints (colour `#505762`) | the `joint` material: 13 balls, on `UpperArm_*`, `LowerArm_*`, `Thigh_*`, `Calf_*`, `Foot_*`, `Neck`, `Spine_01`, `Pelvis` | `Shoulder_*`, `Elbow_*`, `Knee_*` (6 balls) |

Answers to the issue's open questions:

- **CHEST is `Spine_03`; ABDOMEN is `Spine_01`.** `Spine_02` moves no vertex in either GLB, and the generator hangs
  `Abdomen` on `Spine_01` ([`generator.js:999-1002`](../human-generator/generator.js)).
- **SHOULDER has no block of its own.** In the GLBs the clavicles move nothing and the shoulder cap is part of the
  upper arm; the proposal's table already gives "shoulder / upper arm" one colour. Proposal for #195: keep
  SHOULDER_R/L as IDs that resolve to the upper-arm region (same colour), and treat the generator's `Shoulder_*` as a
  joint.
- **Bones that carry no segment:** `Root`, `Spine_02`, `Clavicle_L`, `Clavicle_R`, `Toe_L`, `Toe_R` move no vertex
  in either GLB. They are the exception list #195's test needs.

### Sides and front, measured

- **Front axis: +Z**, in both GLBs and in the generator: the toes sit ahead of the feet at rest (male `Toe_L` z 0.039
  against `Foot_L` −0.056; female 0.043 against −0.043; generator 0.133 against −0.010).
- **`_L`/`_R` are the character's own sides**, in all three: with the front on +Z and Y up, the character's left is
  +X, and `Hand_L` sits at +X (male +0.487, female +0.410, generator +0.205). Seen from the front, the character's
  right is on the left of the screen, as the proposal's front view says.
- The stage already uses this convention: an actor faces +z at yaw 0 and +x is its left
  ([`stage/README.md`](../stage/README.md)).

### Materials today

| Where | What happens to the GLB's materials |
|---|---|
| Viewer | every mesh gets one new gray material ([`viewer/index.html:86`](../viewer/index.html)): the `joint` material is lost on screen |
| Stage | every mesh of an actor gets one new material in the actor's `color` ([`stage/index.html:117`](../stage/index.html)): one colour per actor, close to the proposal's IDENTITY mode, and the joints take that colour too |
| Generator editor | one shared gray material, or one shared `vertexColors` material for "pieces coloured by bone" ([`human-generator/index.html:130`, `:228`](../human-generator/index.html)) |

Three.js loads a mesh with two materials as two skinned meshes, one per material, so the blocks and the joints can
already be coloured apart by the material's name. Per-instance materials exist in the stage (one new material per
actor and mesh); nothing yet keeps the original material to restore it, which #197 asks for.

### State and export today

- **Stage** ([`stage/`](../stage/README.md)): a shot file (`blocking-shot/1`) holds the set, the actors (each from a
  GLB, with keys for position, heading and per-bone pose, and props that follow a bone) and the camera keys.
  `render_shot.mjs` renders it headless to PNG frames, an MP4 at the shot's fps, `legend.txt` and `report.json`.
- **Actors:** each is a clone of its GLB (`SkeletonUtils.clone`, [`stage/index.html:114`](../stage/index.html)) with
  its own materials, so two actors from one GLB already have separate pieces. Their only identity is the shot file's
  `name`, unique in the file ([`stage/shot.js:35`](../stage/shot.js)); no ID, number, symbol or group yet.
- **Viewer:** one mannequin, per-bone sliders, fixed views; no scene and no export beyond a screenshot.
- **Generator:** builds a character from a DNA in memory; the stage cannot load one as an actor yet.

### What this changes in the other issues

Done for #195: [`config/smrs/`](../config/smrs/README.md) holds the map, its resolver and its test. Done for #196:
the actors' [identities](../stage/README.md#actors-and-their-identity), with [`config/sais/`](../config/sais/identity_v1.json)
for the palette. Done for #197: the [view modes](../stage/README.md#view-modes), on the stage and in the viewer. Done for #198: the
[cues on the body](../stage/README.md#cues-on-the-body). Done for #199: twelve colours and their
[check](../stage/README.md#actors-and-their-identity).


- **#195 (SMRS map):** the aliases above; SHOULDER resolves to the upper arm; the exception list is `Root`,
  `Spine_02`, `Clavicle_*`, `Toe_*`; the joints are a material (GLBs) or joint pieces (generator), coloured
  `#505762`.
- **#196 (SAIS registry):** the shot file's actor is the natural home of `actorId`, `groupId`, number and symbol; its
  unique `name` is where an ID starts.
- **#197 (view modes):** ANATOMY and HYBRID can colour per vertex from the bone, exactly (rigid skinning); the
  original materials must be kept to restore NEUTRAL; the stage's `color` is IDENTITY's starting point.
- **#200 (export):** the control video already exists (`render_shot.mjs`); the mode and the manifest are added to it.
- The generator's characters as stage actors are not in the milestone; they are needed for crowds (#196's scale).
