# Lessons from a two-minute macro short

Collected on 2026-12-13 from one production made with the skill through the Higgsfield connector: a wordless short of
exactly 120 s at 16:9 for a challenge that ruled out any shot wider than a medium shot and asked for at least one shot
continued through video-to-video. Every shot was blocked on the stage, built from approved sheets (faces, outfits,
hands, props, states of an object being made), proved on a few test shots, then generated in one batch of multi-shot
Seedance 2.5 clips at 720p with native sound. The edit was cut to the beat of a score, graded, mixed and sent to a paid
upscale; the project was then organized in Higgsfield, and a key art was made. This file keeps what it taught.

**What comes here, and what never does.** The generic lesson only. Nothing of the production comes here: no story,
script, character, prop, place, prompt, image, clip, track or price. They stay in the operator's project folder.

```mermaid
flowchart LR
    B["Blocking<br/>camera and timing"] --> R["Sheets<br/>one per face, hand,<br/>prop and state"]
    R --> P["Proof shots"]
    P --> G["Batch<br/>multi-shot clips"]
    G --> M["Measure the real cuts"]
    M --> E["Edit<br/>cut, grade, mix"]
    E --> U["Paid upscale<br/>tested on 5 s first"]
    U --> J["Project<br/>attach what is outside it"]
```

Strength: **low** when it was seen once in this production; every lesson comes from one production and one reviewer
(the operator). A **dated record** is what was measured on 2026-12-13, not advice: a model, an upscaler or the
connector can change it. A lesson that changed the skill names the file; the rest are recorded, with the reason.

## References and blocking

| # | Lesson | Evidence | Strength | Where it went |
|---|---|---|---|---|
| 1 | A blocking video passed its shapes and their motion, not only the camera. Coloured proxy boxes standing for an organic object came back as boxes; a gray mass that grew in the blocking, standing for an object being built, made the object grow by itself in the clip. Use the blocking for camera, size and timing; let an approved image of the object give its shape, and keep a proxy's silhouette close to the object's. | two shots of the batch, seen by the operator | low | `references/quality.md`, Diagnosis (a new row) |
| 2 | A sheet of several props, attached for one of them, brought the others into the shot at the wrong scale (a small tool came back as large as the frame). It agrees with the [animated short's lesson 3](2026-12-animated-short-keyframes-run.md): a reference brings its whole contents. Crop the sheet to the one prop the shot needs. | one shot | low | nothing new: `references/quality.md` already has the row |
| 3 | One hand sheet per person (a sleeve, the jewellery, the nails that tell them apart), attached to every shot with that person's hands, let two people's hands share a frame without merging. | the batch: every shot with both people's hands came out with two distinct pairs | low | `references/workflow.md` §4 (a sentence) |
| 4 | Dated record (2026-12-13): a Seedance 2.5 job whose video reference was shorter than 2 s was refused (HTTP 422) and not charged; the same reference stretched to 2.5 s by holding its last frame passed. The live catalog that day stated the output's duration (4–30 s) and nothing about a reference's. | one refusal, the transaction list, the resend | low | `references/prompt.md`, the Sequence row (check a short reference's length) |

## Generation

| # | Lesson | Evidence | Strength | Where it went |
|---|---|---|---|---|
| 5 | The hard cuts of a multi-shot clip did not land where the prompt timed them (`Shot 2 [3–6 s]`): measured offsets up to about 1.7 s. Editing from the prompt's times let a frame of the next shot into the cut, and twice made two windows of one clip the same shot. Measure each clip's real cuts (a peak of the mean frame difference, well above its neighbours) and cut from those. | 49 clips measured with a frame-difference detector, 16 of them with cuts; two errors in the edit before the measure, none after | medium (measured on 16 multi-shot clips) | `references/quality.md`, Diagnosis (a new row) |
| 6 | A frame of an earlier take, attached as an image reference to remake a hard shot, carried that take's framing back in twice. Locking the shot between two approved keyframes (`start_image` and `end_image`) and attaching no frame of an earlier take gave the framing asked for at the first try. | three attempts on one shot | low | `references/prompt.md`, the Start and end frames row |
| 7 | Seedance 2.5's `video_edit` changed a look (it added an accessory to a face, kept the rest) but did not change where a moving object went, in two attempts. What fixed the motion was a short cutaway, generated on its own and placed in the edit. The catalog says the edit is billed by the source clip's whole duration. | two edits of motion, one of a look | low | `references/prompt.md`, the Edit real footage row |
| 8 | A brief's hard requirement (one shot continued through video-to-video) was almost cut while the edit was being cleaned up. Check the brief's hard requirements on the final cut itself, not only on the plan. | the edit's history | low | `references/quality.md`, Look at the result (the final cut against the brief) |

## The edit

| # | Lesson | Evidence | Strength | Where it went |
|---|---|---|---|---|
| 9 | Review cuts in film order, never in generation order: a sheet of clips in the batch's order hid how the story read. | the operator's notes on both kinds of review | low | nothing new: the review page in `SKILL.md` is in film order |
| 10 | Two people's parallel processes, intercut shot by shot, were hard to follow; one whole process, then the other, then the crossing, read at once. A shot that names whose turn it is (a colour each owns) opened each process. | two cuts, seen by the operator | low | nothing: the edit belongs to other tools |
| 11 | Two similar shots back to back read as a loop. A check of the normalized correlation of small gray frames between each shot and the next two (above about 0.8) found every case the operator had seen, and one more. | the check on the cut, against the operator's notes | low | nothing: the edit belongs to other tools |
| 12 | A runtime fixed to the frame (120.000 s, 2,880 frames at 24 fps) held only with frame-exact segments: a cumulative frame target per shot, each segment trimmed by frame count, audio padded to the segment. Durations in seconds drifted by up to a second. | the edit's renders, measured | low | nothing: the edit belongs to other tools |

## Paid upscale

| # | Lesson | Evidence | Strength | Where it went |
|---|---|---|---|---|
| 13 | Dated record (2026-12-13): on a 5 s test with faces, Higgsfield's ByteDance upscaler (AIGC preset) at 1080p kept pores and curls; Topaz at 1080p smoothed the skin; ByteDance at 2K, seen at 1080p, held about 35 % less fine detail (variance of the Laplacian on face crops) than its 1080p output, for twice the credits. Test a few seconds on each candidate before the whole film. | the three outputs and a plain Lanczos resize, measured on the same crops | low (one clip) | `references/models.md`, Paid upscalers (test a few seconds first) |
| 14 | The upscaler enlarges compression too. The edit's preview-grade encode was remade at a high quality before upload (about four times the bitrate), so its blocks would not be sharpened. | reasoning; not compared | low (said) | `references/models.md`, Paid upscalers |
| 15 | After the paid upscale: the same 2,880 frames and 120.000 s; every frame matched its source frame (correlation of small gray frames at least 0.999, no neighbour matched better), and the edit's own mixed audio was put back over the picture. | measured on the whole film | low | `references/quality.md`, An upscaled take (a paid upscale gets the same checks) |

## The project in Higgsfield

| # | Lesson | Evidence | Strength | Where it went |
|---|---|---|---|---|
| 16 | Dated record (2026-12-13): a generation made without a `folder_id` (the paid upscale) and the uploads used as references were not in the project until attached with `attach_project_asset`. A challenge that asks for every generation and upload used to stay in the project needs that step. | an inventory of the project: 307 items, all generations, no upload | low | `references/connector.md`, Useful tools beyond generation |
| 17 | Dated record (2026-12-13): `list_project_assets` returned 14 to 16 items a page whatever size was asked. Follow the cursor until `has_more` is false. | 21 pages for 307 items | low | `references/connector.md` |
| 18 | Dated record (2026-12-13): an audio upload named `.m4a` came back with an `.mp3` URL and an `audio/mpeg` type to PUT. The file was converted to MP3 first. Match the type the upload returns. | one upload | low | `references/connector.md` |

## Key art

| # | Lesson | Evidence | Strength | Where it went |
|---|---|---|---|---|
| 19 | An image brought from outside as a look to copy carried C2PA provenance from another generator. Where the rules allow only the platform's own AI imagery, such an image is for the eye only: it is not uploaded, not attached and not the cover. Read the provenance of any image someone brings before it goes near a generation. | the file's C2PA manifest; the challenge's rules | low | `references/workflow.md` §4 |
| 20 | Dated record (2026-12-13): one layout prompt, with each element's place given in percent of the frame and a macro lens, on three image models with the same references: GPT Image 2.6 kept the framing and the proportions; Nano Banana 3 kept the faces but opened the frame; Seedream 5.5 changed the objects' shapes. Frames of the film itself, attached as face references, kept the characters' look. | six images in one round, chosen by the operator | low | nothing: a dated record |
| 21 | The title read first once the picture behind it was softened in post with a smooth gradient of blur, while everything on the title's focal plane (the objects, a hand touching them) stayed sharp. A hard-edged ellipse of focus looked applied; a gradient with a drawn mask for the sharp objects looked like a real macro lens. | four rounds of the key art, chosen by the operator | low | nothing: post-production belongs to other tools |

## Decisions

- **Changed the skill (lessons 1, 3 to 8 and 13 to 19).** Each is one row or one sentence in the file named,
  next to what the skill already says on that subject; none adds a line to every prompt
  ([own runs, row 17](2026-11-own-runs.md#index)). The figures that can change (the reference length the connector
  refused, the upscaler's comparison, the page size, the upload type) stay here as records dated 2026-12-13; the skill
  only says what to check ([No data that goes stale](../AGENTS.md#no-data-that-goes-stale)).
- **Measuring the real cuts (lesson 5)** is work a script can do ([Scripts before the model](../AGENTS.md#scripts-before-the-model)):
  a `hfd.py` command that lists the cuts of a clip is a candidate for its own pull request. Until then the skill names
  the check.
- **The edit and the key art (lessons 9 to 12, 20, 21)** stay here: the skill hands that work to other tools.
- **No reproduction card.** Lesson 5 is measured across 16 multi-shot clips but on one model; a card would time the cuts of the
  same multi-shot prompt on two models.
