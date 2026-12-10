# The stage

The stage plays a blocking shot (a set of gray and coloured blocks, mannequins posed in time and a camera that moves)
and renders it to a video file. That file is the "playblast" a video model takes as a reference: it fixes the camera
position, the camera move, the lens and the timing of every cut before a credit is spent. A frame of it can go to an
image model as the layout of a location or a start frame.

The shot is a JSON file the agent writes and edits on request, so a revision round costs one edit and one click, not a
generation. Nothing here spends credits.

```mermaid
flowchart LR
    B([brief]) --> S["shot file<br/>set · actors · camera keys"]
    S --> P["stage page<br/>play, scrub, free camera"]
    P -->|revision: frame N to M| S
    S --> R["render_shot.mjs<br/>headless, exact frames"]
    R --> V["shot.mp4 + legend.txt"]
    V --> I["image model<br/>blockout frame → location still"]
    V --> M["video model<br/>video reference · draft first"]
```

## Look at a shot

From the repository root, serve it and open the page:

```bash
python3 -m http.server 8766 --bind 127.0.0.1
```

Then go to <http://localhost:8766/blocking-studio/stage/index.html>. `?shot=<path>` opens another shot file, relative
to the page (the default is [`shots/window-point.json`](shots/window-point.json)).

- **Play and scrub:** the time and the frame number are shown, so a note can say "between frames 60 and 75".
- **Reload shot:** reads the file again and keeps the time, after the agent edits it.
- **Free camera:** orbits the scene to look around; the shot camera is what gets rendered.
- **Save frame (PNG):** the current frame at the shot's own size.
- **Legend for the prompt:** one line per object that has a `means`, with its colour and shape.

## Render it

```bash
node blocking-studio/stage/render_shot.mjs shots/window-point.json --out /tmp/window-point
node blocking-studio/stage/render_shot.mjs shots/window-point.json --out /tmp/window-stills --still 0 --still 3.8
```

It serves the repository on this machine only, opens a headless Chrome with a new, temporary profile, asks the page
for each frame at its exact time, and closes both. Out: `frames/`, `shot.mp4` (H.264 at the shot's fps),
`legend.txt` and `report.json` (frames, seconds taken, the GPU). It needs Node 22 or newer, Chrome or Chromium, and
ffmpeg for the MP4; Three.js comes from the jsDelivr CDN, as in the viewer. `--swiftshader` draws on the CPU, for the
same pixels on any machine. On an Apple M3 Pro, the 144 frames of the example took 2.6 s. `--mode` picks the
[view mode](#view-modes) and `--markers` shows the [markers](#cues-on-the-body); `report.json` records both.

The output folder must be new or empty, or the render stops. Each `--still T` writes `still_<T>s.png` with the point
as an underscore (`--still 3.8` gives `still_3_8s.png`) and no MP4. Renders can run at the same time: each one opens
its own server port and browser profile.

## The shot file

```json
{
  "format": "blocking-shot/1", "name": "window-point", "fps": 24, "duration": 6, "size": [1280, 720],
  "set":    [{ "name": "desk", "shape": "box", "size": [1.4, 0.75, 0.7], "at": [0.8, 0.375, -1.8],
               "color": "#8d8f93", "means": "a wooden desk" }],
  "actors": [{ "name": "woman", "glb": "../assets/characters/mannequin-female/mannequin-female.glb",
               "color": "#c0392b", "means": "a woman in her thirties",
               "keys": [{ "t": 0, "at": [-1.6, 0, -0.6], "yaw": 30 },
                        { "t": 3.8, "yaw": -90, "pose": { "UpperArm_R": [78, 0, 0] } }],
               "props": [{ "name": "phone", "shape": "box", "size": [0.08, 0.15, 0.012], "bone": "Hand_L",
                           "offset": [0, -0.06, 0.03], "color": "#f1c40f", "means": "a phone in her left hand" }] }],
  "camera": [{ "t": 0, "at": [2.6, 2.5, 3.2], "look": [-1.2, 1, -0.8], "lens": 20 },
             { "t": 6, "at": [-1.4, 1.45, 1.7], "look": [-2.3, 1.35, -0.6], "lens": 40 }]
}
```

| Field | What it is |
|---|---|
| units | metres; `y` is up; a mannequin faces `+z` at `yaw` 0, and `+x` is its left |
| `set` | boxes, cylinders and spheres: `size` is the full width, height and depth; `at` is the centre; `rot` in degrees; optional `keys` with `at` and `rot` to move them |
| `actors` | a mannequin from a GLB; each key may give `at` (the point between the feet), `yaw` and `pose` |
| `markers` | `true` shows the pivot markers ([cues on the body](#cues-on-the-body)) in IDENTITY and HYBRID |
| `view` | the [view mode](#view-modes) it renders in by default: `NEUTRAL`, `IDENTITY`, `ANATOMY` or `HYBRID` |
| an actor's identity | `id` (`ACTOR_01`, written once and never changed or reused), `group` (`GROUP_A`), `identity` (`color`, `symbol`, `number`: the colour + symbol + number signature is unique in the shot) and `anatomy` (`HUMANOID_V1`, the [SMRS map](../config/smrs/README.md) its parts are named by). See [Actors and their identity](#actors-and-their-identity) |
| `pose` | per bone, `[x, y, z]` in degrees, the same numbers as the viewer's sliders, so a pose found there is copied here |
| `props` | a block that follows a bone (a phone in a hand, headphones on a head); `offset` is from the bone at rest, in the actor's own axes |
| `camera` | keys with `at`, `look` (the point it aims at) and `lens` in mm on a full-frame sensor |
| a key | `t` in seconds and any channel it changes; a channel a key leaves out keeps its course. `ease` (`inout`, `linear`, `in`, `out`) shapes the way to the next key; `cut: true` makes a cut: the value before it holds until its time, then jumps |
| `means` | what the block stands for in the real shot; it makes the legend a prompt quotes |

`node --test blocking-studio/stage/tests/test_shot.mjs` checks the format, the keys and the legend, and that every
file in `shots/` is valid; `tests/test_actors.mjs` checks the identities and `tests/test_modes.mjs` the view modes. In a browser,
`tests/test_modes_browser.mjs` takes a round trip through the four modes and checks that no transform, bone or camera
value moved, that NEUTRAL comes back with its very materials and the same pixels, and that nothing a mode made is left;
`tests/test_cues_browser.mjs` checks that every cue hangs from a bone and follows it, shows only in IDENTITY and HYBRID,
and is seen from the right fixed views (the face band and sternum from the front, the spine dots from behind);
`tests/test_render_browser.mjs` checks that a frame after a cut has the same pixels whatever frame came before it. The page and the render refuse a shot with problems and name each one.

## Actors and their identity

Each actor has an identity of its own (SAIS, [#196](https://github.com/rniedson/hfd/issues/196)), not tied to where it
stands or when the page loaded it: never Three.js's `Object3D.uuid`, which changes on every load. The colours, their
names and the symbols come from [`config/sais/identity_v1.json`](../config/sais/identity_v1.json), handed out in order;
the legend says each colour by its palette name ("turquoise", "plum"), not by its hue family. The palette is checked:

```bash
node blocking-studio/config/sais/palette_check.mjs                       # the smallest differences; fails under the thresholds
node blocking-studio/config/sais/palette_check.mjs --sheet palette.html  # and a page of swatches as each vision sees them
```

Twelve colours, chosen by search ([#199](https://github.com/rniedson/hfd/issues/199)) so that any two stay apart in
CIEDE2000 with normal vision and with simulated protanopia, deuteranopia and tritanopia (Machado et al. 2009), and stay
away from the HYBRID segment colours; the earliest actors take the most distinct. Measured on 2026-11-29:

| Between | Smallest difference | Threshold (`check` in the palette) |
|---|---|---|
| two colours, normal vision | 15.9 (rose and crimson) | 15 |
| two colours, protanopia | 9.9 (indigo and purple) | 9 |
| two colours, deuteranopia | 9.6 (brown and crimson) | 9 |
| two colours, tritanopia | 10.8 (brown and crimson) | 9 |
| a colour and an SMRS segment | 10.2 (crimson and THIGH_R) | 10 |

The first six alone keep 27.7 with normal vision and 19.4 with the worst deficiency. Version 1, the PDF's six colours,
had 1.7 between its yellow and its green for a protanope: one colour. Twelve is a trade: each colour more takes from
the smallest difference (six could keep 30.9, fourteen only 14.3). From actor 13 the colours come round again, and the
number on the plates tells the actors apart. A colour difference is measured on the flat colours; the stage's light
and shadow change them on the body.

```bash
node blocking-studio/stage/identify.mjs blocking-studio/stage/shots/window-point.json           # who is who
node blocking-studio/stage/identify.mjs blocking-studio/stage/shots/window-point.json --write   # keep it in the file
```

`--write` gives the actors that have none an id, a group, markings and an anatomy, after each one's `"name"` line,
without reformatting the file; an id already there never changes. A new actor takes the next number above every number
in the file, so removing an actor renumbers nobody. The stage gives an actor without an id one in memory and says so in
its panel: that id lasts until the next load. `actors.js` also duplicates an actor (a new id and markings; its props
get new names) and removes one, as pure functions on the shot.

On the page, by identity:

| Call | Returns |
|---|---|
| `stage.getActor('ACTOR_01')` | name, group, identity, anatomy, world position and rotation, and how many resources the stage made for it |
| `stage.getPart('ACTOR_01', 'HAND_R')` | the SMRS segment (an alias such as `SHOULDER_L` resolves to its segment) and the bones that move it, local and world |
| `stage.removeActor('ACTOR_01')` | takes it off the stage and disposes of the materials and geometries made for it; the others keep their ids |

Each bone carries `userData = { actorId, partId }` and each actor's group `{ actorId, groupId }`. The colours on screen
do not change yet: the view modes that paint by identity or by anatomy are [#197](https://github.com/rniedson/hfd/issues/197).

## View modes

The same actors, the same pose and the same camera, in four looks ([#197](https://github.com/rniedson/hfd/issues/197)).
A mode changes materials only; switching never moves a block, a bone or the camera, and that is tested.

| Mode | The actors are painted | For |
|---|---|---|
| `NEUTRAL` | as the stage builds them: the shot's `color`, else gray. The default | the reference when control colours are not wanted |
| `IDENTITY` | each in its own SAIS colour (`identity.color`), blocks and joints | groups, wide shots |
| `ANATOMY` | each vertex in its [SMRS](../config/smrs/README.md) segment's colour, warm on the right, cool on the left; joints in the joints' gray | one actor in a complex action |
| `HYBRID` | as ANATOMY, with the joints in the actor's colour | contact, partial occlusion |

In IDENTITY and HYBRID the actors also carry their [cues on the body](#cues-on-the-body).

Pick it with the shot's `"view"` field, `render_shot.mjs --mode`, `?mode=` in the page's address, or the selector in
the panel; on the page, `stage.setViewMode('ANATOMY')`. The legend follows the mode, so a prompt quotes the colours
that are on screen. NEUTRAL wears back the very material objects it was built with; what the other modes make is
disposed of on the next change and when an actor is removed. The [viewer](../viewer/index.html) has the same selector
for its one mannequin.

## Cues on the body

Identity and orientation signals bound to the bones ([#198](https://github.com/rniedson/hfd/issues/198)), so they
survive any angle and follow every move. `cues.js` builds them from each mannequin's own triangles at rest (cross-sections
for the bands, rays for the depth of the chest and back), so they fit any body the SMRS map can read.

| Cue | What it says |
|---|---|
| bands | identity: a head band, and bands on the upper arms, wrists, thighs and ankles, each hugging its block (the actor's colour in HYBRID, a darker shade of it in IDENTITY, so it stands out from the body) |
| plates | identity: the actor's number alone, in bold Verdana filling almost all of a wide, low white plate, on the chest and on the back; the colour says the rest, so the symbol is not on it |
| face band | orientation: a dark band across the front half of the head; from the side it shows which way the head looks, from behind it is not seen |
| sternum mark | orientation: a dark bar on the front of the chest, under the plate |
| spine dots | orientation: four dark dots down the back |
| markers | optional: small white spheres on the pivots (head, neck, pelvis, shoulders, elbows, wrists, hips, knees, ankles), on the surface, as a mocap suit carries them |

They show in IDENTITY and HYBRID and are hidden in NEUTRAL and ANATOMY; no floating label. Markers are off until the
shot says `"markers": true`, `render_shot.mjs --markers`, `?markers=1`, or the panel's box. The legend names the
plates and bands. On the page, `stage.frameFrom(id, 'front' | 'back' | 'left' | 'right')` renders an actor alone from a
fixed view, and `stage.cuePixels(id, view)` counts the pixels each kind of cue covers there.

## Not yet

A walk cycle (today a step is posed key by key), the [human generator](../human-generator/README.md)'s characters as
actors, more shapes (vehicles and buildings, [#66](https://github.com/rniedson/hfd/issues/66)), and an `hfd.py`
command that splits a long sequence into whole-second sections, one per generation.
