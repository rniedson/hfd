# Production workflow

## 1. Brief (ask only what blocks; the rest becomes a stated assumption)

Goal and audience · format and destination (aspect ratio) · total duration · subject and what must not change in it ·
who appears (the operator, another person whose consent the operator declares, or a generated character; never
chosen silently) · for the people of a real organization, its appearance rules (uniform, headgear, insignia,
grooming), which a client corrects first · references the operator has (and the right to use them) · tone and intent · audio (generated, post or none) ·
budget in credits · preferred model (if any).

## 2. Mode

- **Quick** (one shot, one image, reviewing a prompt): no project.json. Write the prompt from the request as asked
  (`SKILL.md`, step 5), check the limits in the catalog and deliver; `references/prompt.md` only when the operator
  asks for a look or a control, or brings a prompt to review.
- **Studio** (2+ shots, a character/product that repeats, campaign, budget): build the project from
  `templates/project.json` (or `templates/i2v.json`), validate and compile with `scripts/hfd.py`.

## 3. Structure by format

A starting point when the operator asks for a structure or the request gives none. A request that lists its shots
keeps them as asked.

| Format | Skeleton |
|---|---|
| Product commercial | reference image of the product (the client's, or one generated and approved first) → detail/material with one moment of impact → demonstration or benefit → hero frame (whole product, centered, readable label); text and CTA in post |
| Trailer | premise → escalation → title (in post) |
| Music video | beat map supplied by the operator; shots cut on the beat; music rights are not assumed |
| Documentary | observation → context → verifiable fact; available light, few cuts |
| Narrative scene | establishing → action → reaction; 180° axis respected |
| Dialogue or several people | establishing wide shot first, to fix who stands where; one background anchor per person (the window behind A, the shelf behind B); a reference of the set from both sides for shot and reverse shot; a layout map (§4) when they move |
| Loop | last frame = first frame (pose, camera, light, speed) |
| Campaign | same bibles; vary **one** dimension per piece |

## 4. Bibles and continuity

Each character, product, place or brand that repeats gets a bible in `bibles`:

```json
"P01": {"type": "product", "description": "A black glass perfume bottle with a faceted gold cap...",
        "fixed": {"color": "black", "cap": "gold"}, "variable": {"position": "can change"}}
```

- `description` is copied **verbatim** at the start of the prompt of every shot that lists the entity in `entities`
  (after the opening sentence of an edit or an extension): the same sentence in all of them is what best holds
  identity across generations. In `i2v` it is left out, because the start image already shows the subject; there the
  prompt is about motion and camera.
- A bible for a group (a class, a team, a crowd) holds only what the members share: the uniform, the age range, how
  many. Each member seen in a close or medium shot is described on their own, in the shot's action or in a bible of
  their own. One line for the whole group made three boys with one face in a blind round (`references/prompt.md` §1).
- When two people's hands share a frame, each person gets a hand sheet of their own (the sleeve, the jewellery, the
  nails that tell them apart), attached to every shot with those hands: in one production, every such shot kept two
  distinct pairs.
- An image someone brings from outside, as a look to copy, can carry another generator's provenance (C2PA). Read it
  before the image goes near a generation: where the rules allow only the platform's own AI imagery, it is for the
  eye only, never an upload, a reference or the cover (one production).
- `fixed` are invariants; `validate` flags a state that contradicts the bible.
- A bible can also hold the identity the connector keeps as an image: `element_id` (an Element's UUID), `soul_id` (a
  trained Soul character) and `sheet` (the image job of the approved character sheet). On a model that takes Elements
  (the snapshot's `elements` capability), `compile` opens the shot with `<<<element_id>>>` and the `fixed` attributes
  instead of the description, and adds nothing to the medias (the connector injects the image); on any other model
  the description stays, word for word. `soul_id` goes to the parameters, never to the prompt, and only on a model
  with the `soul` capability. `validate` checks their form, and stops what the connector would refuse or drop: a
  Soul on a model without one, two Souls in one shot (one Soul a generation: the others get Elements), an Element on
  a model that needs a start frame without one (Kling 3.0: use `i2v`), an Element with SVG output. An Element on a
  model without Elements, or a bible with an `element_id` and no `description`, is a warning. That they exist is
  checked live before generating (`elements_search`: only `status: completed` is usable; `show_characters` for a
  Soul). Example: `templates/character.json`.
- Each shot can record `start` and `end` per entity; `validate` compares the end of one with the start of the next.
  A deliberate change goes in `approved_changes: ["P01.position"]`. Record a person's posture there too
  (`"posture": "seated"`): standing, seated, then standing again in consecutive shots was the first defect a client
  saw in one production's cut. A change of posture the viewer must see (seated, then standing) goes in one
  continuous shot; as two cuts it did not join in either order.
- To chain shots, generate shot N, extract the last frame (or any good frame, cutting the clip there) and use it as
  the `start_image` of N+1.
- **Examples** of a character sheet, a location in two views and a set detail, with the prompts that made them,
  are in the repository's `examples/references/` folder, at the top of a clone, beside this skill's folder; online at https://github.com/rniedson/hfd/tree/main/examples/references); show them when the operator asks what a reference should look
  like.
- **One face per reference sheet.** A character sheet carries one face close-up; the other panels (full body, front
  and back) are cropped from the neck down, so the model has a single face to read. Neutral mid-grey background, soft
  even light, no strong highlights. With several faces on the sheet, the model picks one and drifts. (Higgsfield YouTube tutorials, 2026.)
  The sheet's light travels into every shot: one tutorial picked the sheet with no hard shadow on the face and no
  glare on the hair.
- **A face that drifts from the approved one is fixed on the sheet:** edit the face panel with the character's
  approved face and keep the body panels from the neck down, instead of rewriting the prompt. A real person's face
  only with the consent the operator declares; swapping faces with another tool is outside this skill. Another way:
  fit the approved head onto a body from another batch in an image edit (`Fit the head from IMAGE 1 onto the body
  from IMAGE 2`, matching scale, neck, perspective, skin tone and light); an outfit goes on the same way, the outfit
  and the sheet as two references (two tutorials, shown on screen).
- **The connector's `character-sheet` workflow** (v2.0, read 2026-11-25) builds a live-action character in three
  pictures and stops for approval after each: a face with no reference, an outfit flat-lay, then a three-panel sheet
  (front, back, and the portrait in the right panel) with the face and the outfit attached, in that order. It fixes
  the models: faces `soul_2` (Realism, 90s, Coming of Age), Realism sheets `gpt_image_2_6` (16:9, 2K), the rest
  `seedream_5_5`. It keeps one face per sheet too: a sheet with a face in another panel is made again once. A look
  whose face changes (an injury, another age) starts from an edit of the approved face. For the same person at
  another age it keeps the base's origin, skin tone, hair colour and texture and eye colour, each written as "as in
  the base look", and leaves out the base's age, clothes and role. Inside a production planned here, the workflow
  makes only the sheet; the bible keeps the description it approved, word for word.
- **A change of state is a new reference.** When a character or product changes on purpose (wet, sweaty, torn
  clothes, a dent, the same person as a child), generate and approve a reference in the new state and use it from
  that shot on, together with `approved_changes`; note which shots each state covers. Written only in the prompt, the change tends to snap back. Images are cheap; video is not. A
  change planned for the middle of a scene (he takes off a moustache) may work better as a removable prop in the
  reference (one tutorial; to test).
- **Positions: a layout map.** When several people or objects must keep their places or their count, generate a
  top-view map first: flat silhouettes with no faces, one muted color per person, the fixed anchors of the set (a
  table, a door, a tree) and the positions in plain words or as percentages of the frame. Pass it as an image
  reference and name the same colors in the prompt. The map fixes where they are; the text says how they move. When
  the positions change from shot to shot, draw one map or rough sketch per shot and pass it as that shot's reference.
  Give the distances that matter and the orientation (a street's width and the gap between two marks in metres, a
  compass, where the camera starts): in one tutorial, without such an anchor, a goal moved at every generation.
  On an image model, an attached map came back as the map's own framing, relit (one production; `references/quality.md`,
  diagnosis); for a still that had to keep a layout, a blocking frame from the shot's own camera worked instead.
- **The location is built for the action.** A three-quarter view of the place (a frontal view leaves the model
  guessing the rest of the room), free space where the action happens and the clutter at the sides, and a crowd that
  belongs in the scene already in the location image. Fix the place and the angle before adding the people. Before
  any video, clean the location image: remove text, background cars and whatever the model tends to multiply.
  Cover every side the camera will face: in a test here, the camera turned toward a wall that no reference showed
  from that side, and the model added a second window there in four of four attempts (2026-11-25). The same holds
  for every part the shot reveals: what no reference shows, the model invents (the hair under a helmet that comes
  off, in one tutorial). A prop whose shape is hard to read (a blade that is part of the hand) gets its own sheet,
  outside and inside, or the model gives it the usual shape; an empty vehicle filled with invented people until the
  characters were in the references.
- **One change per image edit**, everything else kept: the product's name, an object removed. Many people in one
  image break the faces: generate them one at a time and assemble the picture in an image editor.
- **An approved sheet can become an Element.** The connector's `elements_create` saves it under a name; a prompt
  calls it with `<<<element_id>>>` and the server inserts the image. An Element brings its whole picture: save only a
  sheet that shows the character on a plain background (in one production, two sheets asked on neutral grey came
  back on a set, and the scenes made with one of them copied its line-up). Only completed Elements work, and only on
  the models the connector's elements tools name: the snapshot keeps them as a dated record, read from that tool
  description (`hfd.py models --id <model>` shows `elements` and where it comes from; the record of 2026-11-28 has
  Seedance 2.0, **not Seedance 2.5**). Check `elements_search` live. The tutorials save every sheet this way and call it by its `@` name on the website.
  Creating one writes to the operator's library: ask first.

**Pre-production before the storyboard.** While the idea is still changing, work on the block sketch storyboard and
the script draft (`references/preproduction.md`); the storyboard below comes after the official script.

**Storyboard before video (studio mode).** Before generating any shot as video, generate one image frame per shot,
with the same bibles and references, and show the sheet with each shot's timing, action, camera and sound written
underneath. The image costs a fraction of the video and shows early what gets rejected most often: a swapped product,
a swapped face, framing that cuts off the final state. The approved frame becomes the start image (`start_image`) or
the shot's reference. The sheet approves the **look**; motion, action, emotion and sound are approved only in the
video test. In `follow` mode, the operator sees and approves each frame (`references/modes.md`).

## 5. The project (fields `hfd.py` understands)

| Level | Field | What it is |
|---|---|---|
| project | `title`, `model` (catalog id), `mode` (`t2v`, `i2v`, `edit`, `extend`, `image`), `aspect_ratio`, `resolution`, `output_format` (image: png, svg...; sent only to a model with that parameter) | global choices |
| project | `bibles`, `constraints` (positive sentences), `references`, `preserve` (i2v), `target` (edit), `axis` [[x,y],[x,y]] | continuity |
| shot | `id`, `duration` (s), `entities` or `subject`, `setting`, `action`, `micro_action`, `framing`, `camera`, `optics`, `lighting`, `aesthetic`, `atmosphere`, `secondary`, `final` | the prompt, in this order |
| shot | `sound`, `dialogue` [{`speaker`, `language`, `text`}] | audio block |
| shot | `start`, `end`, `approved_changes`, `camera_xy`, `motivated_crossing`, `timeline` [{`track`,`from`,`to`}] | checks |
| shot | `test_cost`, `final_cost`, `attempts` | budget (price taken from the connector's estimate) |

Current limit: **one model and one mode per project**. Shots in different models or modes (one text-to-video,
another from an image, another in Kling) go in separate project files.

## 6. Commands

```bash
S=<skill-folder>
python3 $S/scripts/hfd.py validate project.json         # errors (exit 1) and warnings
python3 $S/scripts/hfd.py compile project.json --text   # prompts + parameters ready for the connector
python3 $S/scripts/hfd.py budget project.json --reserve 20
python3 $S/scripts/hfd.py budget --routes routes.json      # native vs upscaled routes, credits and local time apart
python3 $S/scripts/hfd.py upscale take.mp4 --out take-1080p.mp4 --target 1080p   # §8
python3 $S/scripts/hfd.py export project.json out/      # script.md, shots.csv, subtitles.srt
python3 $S/scripts/hfd.py optics 85 2 1.8               # field of view and focus range
```

The commands read and write only the files given; work in the operator's project folder, never inside the skill
folder.

## 7. Delivery

**Direction** (intent and approach, 2–4 lines) · **Assumptions** · **Model and parameters** (with the date/source of
the limits) · **Prompt(s)** in a copyable block · **Shot plan** (studio) · **Cost** (studio, or whenever generating:
each preview step, the total and what was already spent) · **Risks and next test**. Simple request: only the prompt, parameters and one risk.

The cost counts the expected attempts per shot (`attempts`): an ad is often cut from the best part of several takes,
and a quote prices one take.

**A contest or platform delivery.** Check the delivery file itself against the rules before the operator submits:
the watermark from the current organizer's files, in the delivery's aspect ratio, scaled (never stretched), applied
last and checked on a sheet of its corner cropped every few seconds; a margin under an inclusive duration limit
(trim a black frame rather than sit on the limit); the loudness and true peak measured on the final file, after the
limiter; every character limit counted by script, line breaks as one and as two; a vertical version chosen from the
rule's own wording, read in full; and the project made complete (final film, outside sounds, folders) before
submitting, since submitting can close it to changes.

## 8. After generation

**Local upscaling.** An approved take generated at 480p or 720p can be enlarged here, with no credits:
`hfd.py upscale take.mp4 --out take-1080p.mp4 --target 1080p`.
- **What it does.** Keeps the aspect ratio (never crops or stretches), copies the audio, and checks the size, frame
  count, duration and audio against the source before it writes the output.
- **Backends.** With `--backend auto` it uses the AI upscaler when installed (`realesrgan-ncnn-vulkan`; the
  repository's `THIRD_PARTY_NOTICES.md` says how) and otherwise Lanczos, and the report says which ran.
- **What to tell the operator first.** Credits saved and time spent are separate: zero credits is not zero time. In
  the measurement of 2026-11-28 (#59, an M1), the AI upscaler took 0.7 to 2 s a frame, about 1.5 to 4 min for a 5 s
  take; Lanczos takes seconds.
- **Where it sits.** Approved take → local upscaling → final review (`references/quality.md`) → delivery. Never on
  a rejected take. Do not regenerate a shot only to raise its resolution when an approved upscale meets the delivery;
  keep the native route when it is clearly better for the shot (faces, grain, logos).
- **When the plan uses it.** Before the "ok", whenever the delivery is above the resolution the plan generates at.
  Put the routes side by side with `hfd.py budget --routes routes.json` (`templates/routes.json`):
  - native at the delivery resolution;
  - low resolution plus the AI upscaler here;
  - low resolution plus Lanczos here;
  - low resolution plus Higgsfield's own paid upscaler (`bytedance_video_upscale` in the snapshot, quoted once per
    approved take).

  When a destination's rule (a contest's, a platform's) seems to rule a route out, read the rule's own text, not a
  summary of it, before choosing a paid redo (one production redid a paid step on a summary's word).
- **What `budget --routes` asks and gives.** With a quote missing, it lists each distinct estimate to ask the connector
  for (free). With all of them, it gives each route's credits and what it saves against native, and the local time
  apart. The local time is priced only from a measurement on this machine: the `seconds_per_frame` of an
  `hfd.py upscale` report, written as `local_seconds_per_frame`. Without one, the time shows as not measured.
- **After it runs.** Make the sheets with `hfd.py compare` and look at them as `references/quality.md` says ("An
  upscaled take") before delivering it. Record it on the review page with `hfd.py upscale-page`
  (`references/preproduction.md`, "Review page").
- **When it fails.** The original stays as it was and the report gives the Lanczos command as a fallback, named as
  conventional scaling.

Editing, music, voice and subtitles belong to other tools: an audio skill or tool for voice and music, a local video
editor, or the connector's `video-montage` workflow. Tell the operator where each generated file is.

**On-screen titles,** when the edit adds them (names, systems, captions): better no title than a dirty frame.
- A title sits in the footer (a lower third), never across the top of the shot, where it covers a face, an emblem or
  the action at the top of the frame.
- Before placing one, look at the footer band at the start, the middle and the end of its shot. With action, hands,
  an object of the story, a screen with text, a key vehicle or an emblem there, leave the title out; in doubt, leave
  it out.
- Text the image already shows (a name on a screen) needs no title.
- Fit the font to the frame's width; shorten a long name rather than let it run off the edge.
- The exception: a small label that covers garbled generated text (a document held to the camera), moving with it.

**What the edit cannot fix,** and what it can, before spending a new generation (one production):
- A digital zoom enlarges only what the take holds. A distant subject the audience must recognize gets a close-up of
  its own, cut in after the zoom; a still one can use the same keyframe as its start and end frame.
- A shot that reads as something else (an action the scene does not mean) can be cut rather than generated again,
  when the story and the runtime allow.

A shot found missing in the edit is generated later with the same bibles, references and light. Listing the
cutaways and B-roll in the script draft (`references/preproduction.md`) avoids most of these.

**Coverage from a wide master.** A video model gives one camera per generation; another angle of the same moment is
a new generation and a continuity risk. When the plan chooses it, generate the shot as a wide or medium master with
room around the action and the faces, and let the edit cut the reaction close-ups and follow an action by cropping
and scaling (one production). The shot list names, per master, the punch-ins it is framed for: who, which expression
or action, when. The master's prompt asks for that framing like any other; keep the faces off the frame's edges for
the whole take (a crop has nothing beyond the frame) and each expression held long enough to cut to. How tight a crop
holds depends on the source, the upscale and the delivery: check the tightest planned crop at full size on the
approved take.

## 9. Wrap-up

When the operator approves the final, ask whether to clear the residues to free disk space. Do it only after the
answer, never on your own.
- **List first, with sizes:** intermediate cuts and animatics, previews and comparisons, superseded mixes and takes,
  work folders of frames and segments. Show what goes and what stays, and the total.
- **What stays:** the approved final and its audio; everything that was paid for (references, keyframes, clips,
  music, effects), even the takes not used; the sources (narration, script, references from the operator); the
  scripts and files that rebuild the cut; the project file and the review pages.
- **How:** move the residues to the system trash (on macOS, through the Finder, so "Put Back" restores them), never
  delete them for good. Check that each one left the folder.
- **Report:** the space freed, what stayed, and that the trash still holds the rest until it is emptied. Review pages
  that pointed at a removed preview now point at nothing; say so.

