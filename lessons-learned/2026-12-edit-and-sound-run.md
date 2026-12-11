# Lessons from the picture and sound edit of a short

Collected on 2026-12-10 from one production made with the skill through the Higgsfield connector: a short with several
characters at 16:9, generated as keyframes and video clips, then cut, scored and mixed in local tools after an AI
upscale of the approved takes, and the reviewer's notes on the final cut. This file keeps what the edit and the
sound taught; most of it belongs to the tools the
skill hands that work to, and is recorded for whoever does that step.

**What comes here, and what never does.** The generic lesson only. Nothing of the production comes here: no story,
script, character, prop, place, prompt, image, clip, track or price. They stay in the operator's project folder.

```mermaid
flowchart LR
    C["Approved takes<br/>upscaled"] --> P["Picture edit<br/>blacks, holds, cuts"]
    P --> M["Time map<br/>old → new"]
    M --> S["Sound<br/>conformed to the<br/>new picture"]
    S --> R["Review<br/>onsets, endings,<br/>levels measured"]
```

Strength: **low** when it was seen once in this production. Every lesson comes from one production and one reviewer
(the operator), so none is strong. Evidence says whether a lesson was **measured** or **said** (the reviewer's note on
viewing, or a practice applied without a comparison). A **dated record** is what was measured on 2026-12-10, not
advice. A lesson that changed the skill names the file; the rest are recorded, with the reason.

## Picture

| # | Lesson | Evidence | Strength | Where it went |
|---|---|---|---|---|
| 1 | Jumps of time or place between generated shots read as one continuous moment: consecutive shots from the same models share their look and palette, and the viewer did not take the cut as "later" or "elsewhere". A hard cut through one or two frames of black at each change of time or place made the jump read; about half a second of black closed a whole scene. **Revised by [lesson 10](#the-final-cuts-review):** on the final cut, the hard blacks read as abrupt and the long one as a gap; a soft separator replaced them. | said: the reviewer's note on viewing; the blacks were then applied at every change of time or place, with no side-by-side comparison | low (said) | nothing: an editing device; the skill hands editing to other tools (`SKILL.md`) |
| 2 | A short freeze on a reaction close-up (one frame held for about half a second) underlined the emotion (astonishment). Pick a frame with the eyes open, not mid-blink, and let the sound hold with it. A deliberate hold on a reaction is a different thing from a clip frozen to fill a window, which shows ([institutional run, lesson 20](2026-12-institutional-video-run.md#edit-and-sync)). | applied in the cut; no version without it was compared | low (said) | nothing: an editing detail |
| 3 | A shot that reads as something else (a character who seemed to fly, which was not the intent) was cut rather than fixed. The runtime stayed under its limit without it, and no credit went to a new attempt. | one shot removed | low | `references/workflow.md` §8, "What the edit cannot fix" |
| 4 | A digital zoom into a tiny distant element cannot reveal what it is: it only enlarges the blur the take holds (as the [institutional run's lesson 18](2026-12-institutional-video-run.md#clips-seedance-25-drafts-at-480p) saw on a soft background). What read at once: a fast digital crash-zoom from the master toward the point, cut on a new generated close-up of the revealed subject, made with the same keyframe as its start and its end frame so it stays still. Small light sources composited in post (glows with a faint beam, lighting up one after another) extended the ending with no generation, and read well at that distance. | said: the zoom alone did not read for the reviewer; the zoom cut to the generated close-up did | low | `references/workflow.md` §8, "What the edit cannot fix" (a distant subject that must be recognized gets its own close-up) |

## Sound

| # | Lesson | Evidence | Strength | Where it went |
|---|---|---|---|---|
| 5 | Tension has to be audible from its trigger. A music crescendo that began pianissimo on the danger beat was heard as "no sound". What worked: the score's tension cue starting with a clear onset on the triggering event (a thunder hit), then growing; the beds (a heartbeat, an ambience) sit under the music, not instead of it. Measure the music's level in that stretch: the reviewer did not hear a bed below about −24 dBFS RMS as music. | measured: the stretch's RMS level against the reviewer's note | low (one stretch, one listener); the level is a dated record | nothing: audio goes to an audio skill or tool (`SKILL.md`) |
| 6 | No dry endings for music. Every cue that stops either decays over a few seconds or ends on a phrase boundary; a hard stop is kept only where it is a deliberate cut on a picture cut. Audit every cue's end, not only the last. | said: the reviewer's note; the audit then applied to every cue | low (said) | nothing: audio goes to an audio skill or tool |
| 7 | Hear the threat before it appears: a pre-lap of about 0.4 to 1 s. A moment of insight gets its own small sound: a dip in the ambience, a reverse swell and a tiny tick landing exactly on the frame where the gaze switches, with no melodic note that fights the score. | applied in the mix; no version without them was compared | low (said) | nothing: audio goes to an audio skill or tool |
| 8 | Every picture re-edit moves the sound. Conform it with an explicit map from the old times to the new (each black or freeze inserted, each shot removed), then check each cue's onset against the new picture. | the re-edits of this cut | low | nothing: audio goes to an audio skill or tool |

## Upscale

| # | Lesson | Evidence | Strength | Where it went |
|---|---|---|---|---|
| 9 | Dated record (2026-12-10): one AI upscaler shifted a saturated lime green, a key colour of a character, by about −4° of hue. A hue rotation masked to that colour range restored it. After an upscale, measure the hue of each key colour (a character's, a brand's) against the source, not only by eye. | measured: the hue of that colour range in the source and in the upscaled take | a dated record | nothing new: `references/quality.md`, "An upscaled take", already treats a shift in colour as a defect; the measure and the fix are recorded here |

## The final cut's review

Lessons 10 to 17 come from the reviewer's notes on the final cut, after the lessons above were applied. They are
**said** unless the evidence says otherwise.

| # | Lesson | Evidence | Strength | Where it went |
|---|---|---|---|---|
| 10 | A soft separator beat a hard black at a scene break: the outgoing image fading through a few darkened copies of itself (falling exposure and contrast), then **one** black frame, then a few darkened copies of the incoming image brightening. About five frames each side at a change of scene (about 0.45 s), about two at a change of shot (about 0.2 s). Hard blacks of one or two frames read as abrupt; long blacks read as gaps. The sound does not stop at a separator: the ambience and the music carry through it or crossfade, since a dead room tone under the black felt like a hole. | said: the reviewer's notes on the hard and the soft versions of the same breaks | low (said) | nothing: an editing device. It revises lesson 1 |
| 11 | Inside one continuous scene (same place, same time), a single hard black frame works as a blink for an ellipsis, when a character jumps between poses across cuts (lying on its back, then standing, then doing something else). The sound runs straight through it. | said: the reviewer's note | low (said) | nothing: an editing detail |
| 12 | After reaction close-ups on several faces, return to the wide and push in on the cause of the reaction (here, the one object of a different colour in the group), so a first-time viewer understands why everyone reacts. On landing, a single small pulse of the cause's own visual motif, with one soft note of the score's motif, ties it to what it pays off later. The wide → close-ups → wide rhythm is in [the wide-masters run](2026-12-wide-masters-run.md). | said: the reviewer's note | low (said) | nothing: an editing detail |
| 13 | Keep it simple for first-time viewers. A one-second insert that relied on a subtle detail (one small light in an eye that later becomes two) was not decoded in time; removing it and going straight from the action to the decisive image read better. An antagonist's shot that overstayed was shortened. | said: the reviewer's note on the cut with and without the insert | low (said) | nothing: an editing choice |
| 14 | Generated on-screen text came with artifacts (a tiny garbled mark beside a title). Generate the plate without text and set the title in post, with a system font matched to the reference in size, tracking, stroke weight and colour; the same for an end card. | the artifact seen on the generated title | low | nothing new: `references/prompt.md` already says to add text in post when it matters; the [institutional run's lesson 10](2026-12-institutional-video-run.md#keyframes) saw the same on a document |
| 15 | An end card: one short question in two lines (a setup, a turn), over the film's title image restyled in monochrome, high contrast, at about 10% opacity. It bookends the film, which opens on that image in colour and closes on it as a shadow under the question; the score's resolution rings under it and fades to the last frame. The card's time came from trimming the ends of a few shots by about half a second each, not from one large cut. | said: the reviewer's note | low (said) | nothing: an editing choice |
| 16 | A destination's rule (a contest's or a platform's) was taken as a blocker from a local summary of it, and a paid step was done again because of it. The rule's own text allowed what the summary left out (an external upscaler). Before treating a rule as a blocker that costs credits or rework, read the rule's source itself, not a summary. | measured: one full paid redo, against the rule's text read afterwards | low (one case) | `references/workflow.md` §8, "When the plan uses it" |
| 17 | Lesson 8, made stricter: the frame map (each source frame to its output frame, with every hold, black and removal) was kept as code, the sound was conformed from it on each re-edit, and both were checked against the rendered picture. The check caught one-frame offsets on both sides. | measured: the offsets found against the render | low | nothing: audio and editing go to other tools (`SKILL.md`) |

## Decisions

- **Changed the skill (lessons 3, 4 and 16).** Lessons 3 and 4 decide whether to spend a generation, which is the
  skill's part: a shot that reads wrong can be cut rather than generated again when the runtime allows, and a distant
  subject that must be recognized gets a close-up of its own, since a digital zoom only enlarges what the take holds.
  One short paragraph in `references/workflow.md` §8, "What the edit cannot fix", carries both, with no figure.
  Lesson 16 decides whether to pay for a redo: one sentence in §8, "When the plan uses it", says to read a
  destination's rule at its source before a paid redo. `SKILL.md` and `references/prompt.md` do not change.
- **Editing and sound (lessons 1, 2, 5 to 8, 10 to 13, 15 and 17)** stay here: the skill hands editing and audio
  to other tools (`SKILL.md`), as the [institutional run](2026-12-institutional-video-run.md#decisions) decided. The levels and
  durations in them are what this production used, not rules.
- **Text in post (lesson 14)** changes nothing: `references/prompt.md` already says to add text in post when it
  matters.
- **Lesson 1 is revised, not deleted** (lesson 10), as the [lessons README](README.md#how-a-lesson-is-written) asks.
- **The upscale's hue (lesson 9)** is a dated record. A command that measures the hue of a colour range in the source
  and in the upscaled take, and reports the shift, is a candidate for `hfd.py compare`
  ([Scripts before the model](../AGENTS.md#scripts-before-the-model)); none is built here.
- **No reproduction card.** The lessons are of low strength, seen once in one production, and several rest on the
  reviewer's note. A later production that sees one of them again, or does not, is marked here.
