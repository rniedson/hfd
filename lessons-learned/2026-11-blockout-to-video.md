# Lessons from two blockout workflows: a 3D blocking as the video's reference

Collected on 2026-11-29 from two tutorials in which an agent builds a gray 3D blockout, renders it, and a video model
follows the render. One is from Higgsfield's channel and was read in [batch 1](2026-11-higgsfield-channel.md) (video
01); this batch reads the part where the blocking becomes a video file. The other is a creator's commercial made
the same way, in Blender, with the images and videos generated on another platform (Artlist), not on Higgsfield.
The question is what such a workflow needs from this repository's [blocking studio](../blocking-studio/README.md),
and what it means for the prompt.

The video and its frames were collected on the Mac, with the transcript made there by Whisper. Every frame cited as
**shown** below was opened full size here, and the prompts were read from the screen. Neither video measures
anything: "it worked" is the presenter's eye.

```mermaid
flowchart LR
    S["2 tutorials:<br/>blockout → video"] --> C["frames, transcript,<br/>prompts read off the screen"]
    C --> L["12 lessons"]
    L --> T["the stage: a shot file<br/>rendered to an MP4<br/>(built from this batch)"]
    L --> X["2 prompt shapes to test<br/>with that render"]
```

Strength: **medium** when one video shows it; **low** when it is only said.

## Sources

| # | Video | Published | What the screen shows |
|---|---|---|---|
| 01 | [How To Save AI Credits With Higgsfield + Blender (No One Talks About This Workflow)](https://www.youtube.com/watch?v=OiULPvTJ-0E), Higgsfield's channel | 2026-08-28 | Blender with the agent's corridor blocking, its render settings, and the same shot generated with and without the blocking |
| 51 | [Claude + Blender Is The Best Way To Make AI Commercials](https://www.youtube.com/watch?v=jc0Qh09Qrlo) | 2026-11-20 | the shot list, four blockout versions, the agent's revision notes, both prompts on screen, drafts at 480p and finals at 1080p, the cost |

Video 51 generates on Seedream 5.5 and Seedance 2.5 inside Artlist, and its images were free on that platform's
yearly plan. A lesson about the workflow carries over; a model's behavior seen there is a lead, not a fact about the
same model on Higgsfield.

## Adopted in the blocking studio

These shaped [`blocking-studio/stage/`](../blocking-studio/stage/README.md), built from this batch. None changes the
installed skill.

| # | Lesson | Source | Evidence | Strength | Where |
|---|---|---|---|---|---|
| 1 | The blocking is rendered as a plain viewport capture, not a final render: in 01, 1920×1080, 24 fps, MPEG-4, "15 seconds of rendering, and we've got a reference". The reference must be cheap to make again after every note. | 01 [3:17](https://www.youtube.com/watch?v=OiULPvTJ-0E&t=197s)–[3:50](https://www.youtube.com/watch?v=OiULPvTJ-0E&t=230s) | shown, said | medium | `render_shot.mjs`: headless, exact frames, an H.264 MP4 at the shot's fps (the 6 s example: 144 frames in 2.6 s on an Apple M3 Pro, measured here) |
| 2 | The blocking is revised in rounds, shot by shot, in plain words, and a note can name frames: "There's a jank between frames 685 and 697. Fix it." The agent keeps the scene file and changes only what the note asks. | 51 [5:17](https://www.youtube.com/watch?v=jc0Qh09Qrlo&t=317s), [6:26](https://www.youtube.com/watch?v=jc0Qh09Qrlo&t=386s); the note on screen at [6:44](https://www.youtube.com/watch?v=jc0Qh09Qrlo&t=404s) | shown | medium | the shot is a JSON file the agent edits; the page shows the frame number and reloads the file at the same time |
| 3 | A long sequence is cut into sections of whole seconds, one per generation, because the video model takes whole seconds: a 50 s blockout became 19 s, 20 s and 13 s. | 51 [9:34](https://www.youtube.com/watch?v=jc0Qh09Qrlo&t=574s), the request on screen at [9:45](https://www.youtube.com/watch?v=jc0Qh09Qrlo&t=585s) | shown | medium | `render_shot.mjs` notes a duration that is not whole; the split itself is listed under the stage's "Not yet" |
| 4 | Each coloured block is named in the prompt as what it stands for ("Yellow boxes on the capsule = the headphones", "Black box = the laptop"). | 51 [12:32](https://www.youtube.com/watch?v=jc0Qh09Qrlo&t=752s) | shown | medium | each object can carry `means`; the page and the render write the legend (`legend.txt`) from it, so the agent copies it instead of composing it |

## To test

| # | Lesson | Source | Evidence | Card |
|---|---|---|---|---|
| 5 | A still from the blockout, then an image model turns it into the location: "Turn this grey blockout into a photorealistic frame […]. Keep the big pieces exactly where the blockout has them and at the same size: [camera, lens, walls, each piece named]. The small black box […] is the computer mouse: render it in that exact spot as a real […] mouse, never a box or a block. Everything else is free: [how the room is dressed]." Three parts: what stays fixed, what each small block becomes, what is free. | 51 [7:35](https://www.youtube.com/watch?v=jc0Qh09Qrlo&t=455s); the prompt on screen at [7:57](https://www.youtube.com/watch?v=jc0Qh09Qrlo&t=477s) | shown | [a blockout frame to a location still](tests/to-test.md#a-blockout-frame-to-a-location-still) |
| 6 | The video prompt carries one section on how to use the blockout: it is "a coarse grey blockout"; follow it "exactly for camera position, camera movement, lens perspective and the timing" of each cut, and cut where it cuts; a marker "shows where she is […], heading and how fast. It says nothing about her pose"; and never copy how the blockout looks ("diamonds, tiles, cards, cubes, blocks"). | 51 [9:55](https://www.youtube.com/watch?v=jc0Qh09Qrlo&t=595s); the prompt on screen at [12:32](https://www.youtube.com/watch?v=jc0Qh09Qrlo&t=752s) | shown | [a blockout with a legend as the video reference](tests/to-test.md#a-blockout-with-a-legend-as-the-video-reference) |

## Recorded, no change

| # | Lesson | Source | Evidence | Why no change |
|---|---|---|---|---|
| 7 | The video model copied the blockout's placeholder shape: flowers drawn as white diamonds came out diamond-shaped. The fix went into the blockout, not the prompt. | 51 [12:13](https://www.youtube.com/watch?v=jc0Qh09Qrlo&t=733s); the diamonds at [5:17](https://www.youtube.com/watch?v=jc0Qh09Qrlo&t=317s) | shown | it confirms the skill's line that "with more detail the model copied the render's shapes" (`references/prompt.md`, "Motion from a blocking render"); for the stage it means a placeholder should be a plain shape. Seen again on an image model (2026-12, [animated short, lesson 13](2026-12-animated-short-keyframes-run.md#blocking)): the blocks' proportions and a separate head carried too |
| 8 | The first blockout was "kind of terrible" because the brief gave no style, no camera move and no lens; the presenter's later blockout skill asks for those three first. | 51 [4:20](https://www.youtube.com/watch?v=jc0Qh09Qrlo&t=260s) | said | it belongs to whoever writes the shot file; the stage takes a camera and a lens per key, and asking for them is the agent's job, not a rule here yet |
| 9 | Every section was generated first as a 480p draft, checked, then made at 1080p. The draft caught two mice on a desk (a prompt fix), a location left undefined that took the gray background of a character sheet (an asset fix), and the blockout's diamonds (lesson 7). | 51 [10:34](https://www.youtube.com/watch?v=jc0Qh09Qrlo&t=634s)–[11:34](https://www.youtube.com/watch?v=jc0Qh09Qrlo&t=694s), "First draft 480p" and "Final 1080p" on screen | shown | the skill already makes a cheap draft before an expensive step |
| 10 | The blockout and the assets are shown to the client before any video credit is spent. | 51 [9:08](https://www.youtube.com/watch?v=jc0Qh09Qrlo&t=548s) | said | the skill already stops for the operator's ok |
| 11 | The same shot with and without the blocking: without it, the presenter says the camera "drifts around". | 01 [5:14](https://www.youtube.com/watch?v=OiULPvTJ-0E&t=314s)–[5:33](https://www.youtube.com/watch?v=OiULPvTJ-0E&t=333s) | shown, one pair | batch 1 adopted the blocking as a reference on this video; one pair adds no measure |
| 12 | Cost of the commercial as said, dated 2026-11-20 and on another platform: four drafts and three 1080p generations, "about 32 dollars", the images on an unlimited yearly plan. | 51 [15:47](https://www.youtube.com/watch?v=jc0Qh09Qrlo&t=947s) | said | a figure from another platform's prices; recorded, never used to quote |

## Decisions

- **Lessons 1 to 4** made the stage. Its render is the blocking reference the skill already takes ("Motion from a
  blocking render" in `references/prompt.md`); the stage only makes that reference without Blender and without a
  credit.
- **Lessons 5 and 6** change no prompt until their test is run with a stage render, as the skill changes a prompt
  only on a result ([own runs, row 17](2026-11-own-runs.md)).
- The stage's mannequins carry a pose, which a capsule marker does not. Lesson 6's "it says nothing about her pose"
  may not hold for them: the test should say whether the model follows the mannequin's pose or only its place.
