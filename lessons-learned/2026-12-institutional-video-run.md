# Lessons from a narrated institutional video

Collected on 2026-12-09 from one production made with the skill through the Higgsfield connector: a narrated,
vertical (9:16) institutional video of under three minutes. The work climbed the skill's preview ladder: character
and location references from an image model (GPT Image 2.6), a keyframe per shot made from the approved references, a
free animatic of the keyframes cut to the recorded narration, the clips as Seedance 2.5 drafts at 480p, and the edit
synchronized to the narration. The operator said the process ran smoothly; this file keeps what it taught.

**What comes here, and what never does.** The generic lesson only. Nothing of the production comes here: no brief,
script, prompt, image, clip, person, organization, place or price. They stay in the operator's project folder. A
phrase in quotes below is the generic fix, not a line of the production's prompts.

```mermaid
flowchart LR
    N["Narration<br/>recorded first"] --> R["References<br/>people, places"]
    R --> K["Keyframes<br/>one per shot"]
    K --> A["Animatic<br/>stills on the narration,<br/>no credit"]
    A --> D["Clips<br/>480p drafts"]
    D --> E["Edit<br/>cuts on the words"]
```

Strength: **low** when it was seen once in this production; **medium** when it was measured over many cases in it.
Every lesson comes from one production and one reviewer (the operator), so none is strong. A lesson that changed the
skill names the file; the rest are recorded, with the reason.

## References and stills

| # | Lesson | Evidence | Strength | Where it went |
|---|---|---|---|---|
| 1 | A street described only by its country got the famous hills and landmarks of another, better-known city of that country. Name the city and its terrain, and what is not there: "flat, no hills, no mountains", the local trees. | 5 of 13 stills of one round | low (one run, one image model) | `references/quality.md`, Diagnosis: a new row |
| 2 | The content filter refused a reference photo with a weapon in the foreground; the same scene described in words, without that photo, passed. The refused job was not charged: the balance fell by exactly the accepted jobs' quotes. When a refusal follows a reference, drop that reference and describe the scene. | the job's status; the balance before and after the round, against the accepted jobs | low (one refusal) | `references/quality.md`, Diagnosis: the content-filter row |
| 3 | A sign for a real public body, generated without its emblem, came out in another language. For a real organization: its official emblem as a reference, and "no other text". | the still | low | nothing new: the row "Invented symbol or flag" already asks for the real symbol as a reference, and `references/prompt.md` §1 writes the request's "no text" as asked |
| 4 | Two people came out with one face, and a headgear the organization does not wear was invented (it looked like a bicycle helmet). A reference of the real headgear, and "no twins, no look-alikes". Check each face cropped at full size: the thumbnails hid the look-alikes and the facial hair. | the faces, cropped | low | `references/quality.md`, Diagnosis: the clones row (the fix and the check); the headgear is the row "Something no reference shows is invented" |
| 5 | For the people of a real organization, its appearance rules (grooming, insignia, headgear, uniform) were what the client corrected first, round after round. Ask for them in the brief, before generating people. | the client's notes on each round | low | `references/workflow.md` §1, the brief |
| 6 | An approved image's job, passed as the reference of the next generation (approved reference, then keyframe), kept the people and the places across the keyframes. | the keyframes against their references | low | nothing new: the approved still becomes the shot's reference (`SKILL.md`, step 7; `references/workflow.md` §4) |
| 7 | A review sheet per round, with a one-line pre-check under each image: the operator corrected item by item and approved the rest at once. | the operator's answers | low | nothing new: the review page (`references/preproduction.md`) |

## Keyframes

| # | Lesson | Evidence | Strength | Where it went |
|---|---|---|---|---|
| 8 | Two actions asked of one frame (signing, then stamping) came out as one image in two panels. One action per frame, and "one single continuous frame, no panels, no split screen". | the still | low | `references/quality.md`, Diagnosis: a new row |
| 9 | A person facing the camera at a desk, with the monitor's content in the same frame, came out with the screen's content turned toward the viewer, which a monitor facing the person cannot show. With the person facing the camera, show only the back of the monitor; the screen's content goes in the reverse shot, over the shoulder. | the still | low | `references/quality.md`, Diagnosis: a new row |
| 10 | A document held up to the camera showed scrambled generated text. Plan a text overlay in the edit instead. | the still | low | nothing new: the row "Unreadable text" already puts text in post |
| 11 | A real person in a position of authority, who had to appear, was shown as a generated figure seen from behind, with no face; the client accepted it, and no likeness was generated. | the client's approval | low | nothing new: a real person's likeness only with consent (`references/workflow.md` §1) |

## Animatic

| # | Lesson | Evidence | Strength | Where it went |
|---|---|---|---|---|
| 12 | The approved keyframes, each held still with a slow zoom for its window of the narration, made a free animatic before any video credit: the cuts rounded to whole frames (at 24 fps, round(t × 24)), and the total equal to the narration's length. The shot durations of the clips came from it. | the animatic and the operator's notes on it | low | `references/preproduction.md`, "Audio: ask where" |
| 13 | A slow zoom on a still has to grow until the shot's last frame (in FFmpeg's `zoompan`, a zoom of 1 + k × on / N over the shot's N frames); with a fixed ceiling, the end of the shot freezes. | the animatic, frame by frame | low | nothing: an editing detail |

## Clips (Seedance 2.5 drafts at 480p)

| # | Lesson | Evidence | Strength | Where it went |
|---|---|---|---|---|
| 14 | On the day of the run, the connector quoted a draft (`draft: true`) the same as a plain 480p generation, and a draft can be finalized at a higher resolution within seven days without generating again. Quote both; when they match, make every validation clip a draft. | the two quotes, 2026-12-09 | low (one day's quotes; prices change) | nothing new: `references/models.md`, "Test composition cheaply", already sends the test to the draft |
| 15 | A 9:16 draft at 480p came out at 480×854, 24 fps, 5.04 s for 5 s asked. Read the clip's real length before cutting it to the narration. | `ffprobe` on the clips, 2026-12-09 | a dated record | nothing: a measured record, not a current fact |
| 16 | A motion the start frame had already finished became a new one: the start frame already faced the camera, the prompt asked the person to complete the turn toward it, and the model made a full 360° turn. Describe only what is left to happen from the start frame. | the clip's frames against the start image | low (one clip) | `references/quality.md`, Diagnosis: a new row |
| 17 | Two shots that did not join became one take: stamping seated, then appearing standing, in two cuts, did not flow in either order. One continuous 9 s shot (the stamping keyframe as the start frame, the person rising from the chair in one smooth motion) did, quoted before and measured after. An action that changes a person's posture goes in one shot. | the two orders cut and seen; the one take | low | `references/workflow.md` §4 |
| 18 | A digital zoom into the background, asked for in the edit to build expectation, works for free (`zoompan` with an eased acceleration, on a clip enlarged 3× first), but its end goes soft when the clip's background was already out of focus and the source is 480p. If the background will become the subject, ask for the camera move and the focus on it in the video prompt (a rack focus). | the edit, seen at full size | low | nothing: a look the edit needs is part of the request (`SKILL.md`, step 5) |

## Edit and sync

| # | Lesson | Evidence | Strength | Where it went |
|---|---|---|---|---|
| 19 | The same person standing, then seated, then standing again across three consecutive shots was the first defect the operator saw in the cut. In the shot list, record the posture of whoever repeats in consecutive shots, and order the shots by it. | the operator's note | low | `references/workflow.md` §4: `start` and `end` per entity, which `hfd.py validate` already compares (checked here: a `posture` that ends `standing` and starts `seated` is an error unless approved) |
| 20 | A window of narration longer than its clip (10.5 s for a 5 s clip): slowing the clip down (to 1.25×) and then freezing it shows. Cover the rest with another clip that serves the same words, and check with `freezedetect`. | `freezedetect` on the cut: only two planned stills were left | low | `references/preproduction.md`, "Audio: ask where" (each clip's duration comes from its window); `freezedetect` is already in `references/quality.md` |
| 21 | A cut came in 1.2 s after the word that named the person it shows, and the operator noticed. Anchor each cut on the word that names what the shot shows, two frames (0.08 s) before it: in running speech, at the transcript's word time; after a pause, at the start measured on the audio's level (10 ms windows, the rise out of the floor), because there the transcript's time came early by 0.2 to 0.48 s in 20 of 21 cuts, and late by 0.16 s in one. Do it in the shot list, before the cut. | 21 cuts measured on the level curve | medium (one run, 21 cuts) | `references/preproduction.md`, "Audio: ask where" |
| 22 | The line that authorizes an action had been placed far from the action; the operator asked for it right before. An authorization sits right before the action it releases. | the operator's note | low | nothing: the script's order is the operator's |
| 23 | Checking a frame by its number (`select=eq(n\,K)` in FFmpeg) showed the wrong frames; by time (`-ss t -frames:v 1`), the right ones. The cause was not found. Check frames by time. | the two methods on the same cut | low | nothing new: `references/quality.md`, "Look at the result", already takes frames by time |
| 24 | A source video already cropped (an emblem touching the edges) is not fixed by scaling it down. Use the whole image (a PNG with transparency) and animate it locally (a zoom out and a glow). | the edit | low | nothing: an editing detail |
| 25 | To shorten a narrated cut by about 1 s when the synthetic narration's pauses are short: speed the whole narration up evenly (`atempo`, by under 1%) and divide every cut time by the same factor; the sync holds. Taking 1.5 s out of four pauses of about 0.4 s would have run the words together. Aim the length below the half second (X:XX.4, not X:XX.5), so a player does not round it up to the next second. | the cut before and after | low | nothing: an editing detail |

## Audio

| # | Lesson | Evidence | Strength | Where it went |
|---|---|---|---|---|
| 26 | When a stretch of narration was replaced, the transcript's time for the end of a word came early (0.22 s and 0.28 s on two words). Splice on the volume curve (20 ms windows), at the floor, never on the transcript's time, and confirm the text by transcribing the final file. | the level curve at two splices | low (two splices) | nothing: audio goes to an audio skill or tool (`SKILL.md`) |
| 27 | To match the loudness of two recordings, measure the same sentence in both (one sentence was in both takes: −26.5 and −27.7 LUFS, so +1.2 dB), not the whole files. | the two measures | low | nothing: audio goes to an audio skill or tool |
| 28 | A re-recorded file held one paragraph twice (two takes). Align a re-recording to the script before splicing it: what the alignment leaves over is the repeated take. | the alignment | low | nothing: audio goes to an audio skill or tool |
| 29 | The music could be generated through the connector or on the audio service directly, and the two quotes differed widely on the day (one side was an estimate). Quote the track both ways before choosing; which one is cheaper can change. | the connector's quote and an estimate for the other service, 2026-12-09 | low (one quote) | nothing new: `references/preproduction.md`, "Audio: ask where", already lists both; the comparison is the choice it asks for |

## Titles and wrap-up

| # | Lesson | Evidence | Strength | Where it went |
|---|---|---|---|---|
| 30 | Two music variations asked in one request through the connector were both charged, but the answer gave the id of one; the other was in the generation history. After a batch, check the balance and look for the sibling job before saying a variation is missing. | the balance before and after, and the history | low (one request) | nothing: recorded |
| 31 | Voice over the bed, measured instead of heard: in the windows with speech, the median of voice minus (music + effects) at 12 dB or more and the worst 5% at 0 dB or more. A synthetic narration with a wide gap between its average and its peaks needed light compression on the voice only, and the long effects under speech (sirens, rotor, crowd) went well below the short ones. Prove it by transcribing the mix and comparing it with the narration (every word was there). | the measure before (median 8.6 dB, worst 5% −6.8 dB) and after (13 dB, +1.5 dB); the transcript of the mix | low | nothing: audio goes to an audio skill or tool |
| 32 | On-screen titles: the reviewer had the titles moved to the footer, then had every title whose footer was busy cancelled: "better no title than a dirty frame". Thirty titles became fifteen. Look at the footer band at the start, the middle and the end of each shot; with action, hands, an object of the story, a screen with text, a key vehicle or an emblem there, no title. Text the image already shows needs no title. A long name was cut at the frame's edge: fit the font to the width. A label that covers garbled generated text (a document held to the camera) is the one exception the reviewer kept. | the reviewer's notes on two rounds; a sheet of every titled shot with the footer band marked | low (one reviewer) | `references/workflow.md`, "After generation": on-screen titles |
| 33 | When the final was approved, the reviewer asked to remove the residues to free disk space: about 1.8 GB of intermediate cuts, previews, superseded mixes and work folders went to the system trash, where they can be restored, and what was paid for (references, keyframes, clips, music, effects), the sources and the scripts that rebuild the cut stayed. Ask about it when a job is finished. | the folder before and after | low | `SKILL.md`, Delivery; `references/workflow.md`, "9. Wrap-up" |

## Decisions

- **Changed the skill (lessons 1, 2, 4, 5, 8, 9, 12, 16, 17, 19, 20 and 21).** Each is a row or a line where the
  skill already handles that step: the defect table of `references/quality.md` (opened when a preview shows a
  defect, so no fix goes into every prompt), the brief and the continuity bullets of `references/workflow.md`, and
  the narration paragraph of `references/preproduction.md`. `references/prompt.md` and `SKILL.md` do not change: the
  prompt is still the request as asked ([own runs, row 17](2026-11-own-runs.md#index)).
- **The animatic (lesson 12)** times approved stills on the narration; it does not block a camera path, so it comes
  after the stills and does not replace the blocking ("Block before generating" in [AGENTS.md](../AGENTS.md)). It is
  a step a script could take (the stills, the narration's windows, FFmpeg). No command does it yet; it is left as a
  candidate for `hfd.py`, under [Scripts before the model](../AGENTS.md#scripts-before-the-model).
- **Editing and audio (lessons 13, 18, 22 to 29)** stay here: the skill hands editing and audio to other tools
  (`SKILL.md`). They are recorded for whoever does that step.
- **Titles and wrap-up (lessons 32 and 33) changed the skill.** Titles belong to the edit, which other tools do, but
  the skill plans the shots they sit on, so the rule went next to the edit note in `references/workflow.md`. The
  wrap-up is a question the skill asks when a job ends, so it is one line in `SKILL.md`'s Delivery and a section in
  `references/workflow.md`; it changes no prompt. Lessons 30 and 31 are recorded only.
- **No reproduction card.** The lessons that changed the skill are of low strength, seen once in one production,
  except lesson 21. That one measures a transcription tool on a narration, not a model's generation, so there is no
  generation to reproduce: its measure is in its row, and the next narrated production repeats it the same way. A
  later production that sees one of these defects again, or does not, is marked here.
