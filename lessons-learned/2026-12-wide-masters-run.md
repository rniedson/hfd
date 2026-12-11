# Lessons from cutting close-ups out of wide masters

Collected on 2026-12-10 from one production made with the skill through the Higgsfield connector: a short with several
characters at 16:9, generated as keyframes and video clips and cut in a local editor. Most shots were generated as
wide or medium "masters", with room around the action and the faces, and the edit took its reaction close-ups and its
follow shots out of them by cropping and scaling (digital punch-ins), with no new generation. This file keeps what
that taught.

**What comes here, and what never does.** The generic lesson only. Nothing of the production comes here: no story,
script, character, prop, place, prompt, image, clip or price. They stay in the operator's project folder.

```mermaid
flowchart LR
    P["Shot list<br/>each master with its<br/>planned punch-ins"] --> M["Master<br/>wide or medium,<br/>room around faces"]
    M --> U["Upscale<br/>the approved take"]
    U --> E["Edit<br/>wide → close-ups → wide,<br/>crop and scale"]
    E --> O["Overlays<br/>after the reframe"]
```

Strength: **low** when it was seen once in this production. Every lesson comes from one production and one reviewer
(the operator), so none is strong. A **dated record** is what was measured on 2026-12-10, not advice: a model, an
upscaler and a delivery size change what a crop can hold. A lesson that changed the skill names the file; the rest are
recorded, with the reason.

## The master and its punch-ins

| # | Lesson | Evidence | Strength | Where it went |
|---|---|---|---|---|
| 1 | A wide or medium master gave the edit its coverage for free. From one take, the edit cut to a close-up of each character's reaction (astonishment, curiosity, welcome) by cropping and scaling, with hard cuts, and followed one character's action (a fall) with a slow reframe that tracked it. The scene's emotion was followed shot by shot with no new generation. | the edit of one short, seen at full screen | low | `references/workflow.md` §8, "Coverage from a wide master"; `references/preproduction.md`, Order, step 2 |
| 2 | Why it worked: a video model gives one camera per generation. Another angle of the same moment is a new generation, paid and at risk of a continuity break (a face, a prop, a light that changes). A master keeps every character in one take, consistent with each other, and the edit chooses where the audience looks. | the reasoning behind the choice; no generated reverse angle was compared | low (said) | `references/workflow.md` §8, the same paragraph |
| 3 | Dated record (2026-12-10): after an upscale of the masters to 1080p, crops of about 2 to 2.6 times stayed readable at full screen, a little softer than the wides; a mild unsharp mask after the scale helped. Upscaling the master with an AI upscaler before cropping raises that ceiling. It agrees with the [institutional run's lesson 18](2026-12-institutional-video-run.md#clips-seedance-25-drafts-at-480p): a zoom into a soft 480p background went soft. | the crops seen at full screen, against the wides | a dated record | nothing: the ceiling depends on the source, the upscaler and the delivery, so the skill says to check the tightest crop on the approved take |
| 4 | A crop is planned when the master is generated, not found in the edit. A character who drifts to the frame's edge cannot be followed by a reframe, since the crop has nothing beyond the frame. Frame wide enough that the faces stay off the edges for the whole take, hold each expression the edit will cut to for at least about 0.4 s, and keep the light and the effects readable both in the wide and in the crops. | the reframes and the held expressions the edit used | low | `references/workflow.md` §8, the same paragraph (faces off the edges, the expression held long enough) |
| 5 | The shot list should say, for each master, the punch-ins it is framed for: who, which expression or action, and when, so the edit has a plan. The master's prompt then asks for what the crops need, as any framing is asked: a wide or medium framing, space around the action, faces readable at a distance. | drawn from this edit; not yet tried from the start of a production | low (said) | `references/preproduction.md`, Order, step 2; `references/workflow.md` §8 |

## The edit

| # | Lesson | Evidence | Strength | Where it went |
|---|---|---|---|---|
| 6 | A reaction punch-in shorter than about 0.4 to 0.5 s did not read. Alternating wide → close-ups → wide kept the geography clear: the audience saw again where each character stood before the next close-up. | the cut, seen by the operator | low | nothing: the skill hands the edit to other tools (`SKILL.md`) |
| 7 | An overlay or a watermark applied before the reframe is scaled with the crop. Apply overlays after the reframe, so they keep their size and their place. | the edit's order of operations | low | nothing: editing belongs to other tools |

## Decisions

- **Changed the skill (lessons 1, 2, 4 and 5).** The skill plans the shots and writes their prompts, so the plan for
  the punch-ins belongs there: one sentence in the script draft step of `references/preproduction.md` (the coverage
  list includes the punch-ins each master is framed for) and one short paragraph in `references/workflow.md` §8, next
  to the note on shots found missing in the edit. Neither changes `SKILL.md` or adds a line to every prompt: a master
  is a framing the plan chooses, written in its prompt like any framing ([own runs, row 17](2026-11-own-runs.md#index)).
- **The crop ceiling (lesson 3)** stays here as a dated record. It depends on the source resolution, the upscaler and
  the delivery size, so the skill does not carry a number; it says to check the tightest planned crop at full size on
  the approved take ([No data that goes stale](../AGENTS.md#no-data-that-goes-stale)).
- **The edit (lessons 6 and 7)** stays here: the skill hands editing to other tools (`SKILL.md`). It is recorded for
  whoever does that step.
- **No reproduction card.** The lessons are of low strength, seen once in one production, and lesson 2 rests on
  reasoning: a card would compare a master with its punch-ins against a generated close-up of the same moment, for
  consistency and cost. A later production that tries it, or sees a punch-in fail, is marked here.
