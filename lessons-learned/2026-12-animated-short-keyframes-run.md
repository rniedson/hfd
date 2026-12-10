# Lessons from the keyframes of an animated short

Collected on 2026-12-09 from one production made with the skill through the Higgsfield connector: the keyframes of an
animated short at 16:9, made from blocking renders and approved model sheets. The work so far: model sheets of the
characters, props and places from image models, chosen by the operator in rounds; the shots blocked in the
repository's [stage](../blocking-studio/stage/README.md), and a free animatic made of the renders; a blind test of
four image models on the riskiest shot; and the keyframes of the three riskiest shots, each made from its blocking
frame and the approved sheets, all approved by the operator. No clip is made yet, so nothing here is about video.

**What comes here, and what never does.** The generic lesson only. Nothing of the production comes here: no story,
script, character, prop, place, prompt, image or price. They stay in the operator's project folder. A phrase in quotes
below is the generic fix, not a line of the production's prompts.

```mermaid
flowchart LR
    S["Model sheets<br/>characters, props, places"] --> B["Blocking<br/>the stage, per shot,<br/>no credit"]
    B --> A["Block animatic<br/>the renders at the<br/>edit's durations"]
    B --> T["Model test<br/>the riskiest shot,<br/>four image models, blind"]
    T --> K["Keyframes<br/>the blocking frame<br/>and the sheets"]
```

Strength: **low** when it was seen once in this production; **medium** when it was measured over many cases in it.
Every lesson comes from one production and one reviewer (the operator), so none is strong. A **dated record** is what
was measured on 2026-12-09, not advice: a model, what it returns and how the connector behaves can change. A lesson
that changed the skill names the file; the rest are recorded, with the reason.

## Model sheets and references

| # | Lesson | Evidence | Strength | Where it went |
|---|---|---|---|---|
| 1 | A light's colour landed on a surface as that surface's own colour. A pose that asked for a face lit by another character's glow came out with the face painted that colour; two panels of one sheet that asked a glowing body to glow less, or only to look sad, came out dull. Write the surface's own colour (the face keeps its colours; the body stays saturated) and put the light only where it falls: a faint reflection, the ground under its source, a smaller halo. | one pose in both of its candidates, and no other pose of the sheet; the two panels counted (the pixels of the body's colour fell from about 17,400 in a normal panel to about 5,000, then to none); the fix was used in the keyframes, not compared | low | `references/quality.md`, Diagnosis: a new row |
| 2 | A creature without hands got arms with fingers, or ran like a person, when its pose named a manual action or a gait (draping, reaching, walking in). Describe the result and where things already are, keep the limbs as the sheet has them, and leave the motion to the video prompt. | four poses on two sheets; none of 16 keyframe images showed it once the requests dropped such verbs (no control) | low | `references/quality.md`, Diagnosis: a new row |
| 3 | A reference brought its own set and its arrangement. A group sheet and a scale sheet, both asked on a neutral grey background, came back on a set; scenes made with the group sheet as an Element copied its line-up in 4 of 4, and once its sun and its ground. An Element, like an attached image, brings its whole picture: a sheet on a plain background, or a crop with only the character's views, and a role that takes only the character. | the two sheets and the four scenes; with crops and roles, none of 6 keyframe images repeated a set or a line-up (no control) | low | `references/quality.md`, Diagnosis: a new row; `references/workflow.md` §4, the Elements bullet |
| 4 | Pictures of an empty place came out with invented characters when the style text described characters and nothing said the place was empty. Say it as the request's limit: "an empty place: no people, no animals, no characters of any kind". | without it, invented characters in 2 of 2; with it, none in the 16 empty places made afterwards, 10 of them with the characters' own kind named only in that negative (one image model; different requests, not side by side) | low | `references/quality.md`, Diagnosis: a new row |
| 5 | An image model returned an attached picture's own framing, relit, instead of the new place asked. With a top-view layout map attached and a sentence on what it brings, 6 of 6 images of three places came back as the map; without the map, 6 of 6 were the places asked, and most other images made with the map kept its framing. For a new place, drop the picture and describe the place in words; attach a whole picture only when its framing is wanted, as a blocking frame's is (lesson 16). The top-view map stays for a video model; on an image model, a still's layout is a frame from the shot's own camera. | 12 images of three places on one image model, with one thing changed between the two rounds: the map and its sentence | medium (one production, one variable) | `references/quality.md`, Diagnosis: a new row; `references/workflow.md` §4, the layout map; a card: [an attached picture on an image model](tests/to-test.md#an-attached-picture-on-an-image-model) |
| 6 | A size relation in words was not kept: in one scale sheet made with five Elements, a prop asked at ten times a character's size came out about three times. A layout image did not settle it either: on one shot, one image model of four kept the blocks' sizes, and the model chosen made a prop 1.8 times its block. | the sheet; the model test (lesson 25), measured on the blocks' boxes | low (one sheet, made with Elements: the cause not isolated) | nothing new: `references/quality.md`, "Geometry changes between attempts". Beside `references/preproduction.md`, "State the scale": stated, the scale still shrank; the rule stays |
| 7 | References made without credit from approved images: a crop that keeps only a character's views, so the sheet's set and poses stay out; a crop of a place without the part that contradicts the shot (a storm sky for a sunny shot); and a composite of a prop's other side, mirrored and patched from the approved image. The composite was marked as derived and shown to the operator, who approved the keyframe made with it. | the keyframes made with them, approved | low (one composite) | the crop is the fix of lesson 3 in `references/quality.md`; the role per shot is in `references/prompt.md` §1 and §2; the composite is recorded only |
| 8 | An "ok" that came while the next sheet was being prepared was recorded against the wrong sheet, and corrected when the operator's list of choices arrived. Record each approval with the sheet and the candidate it names, and ask when it is unclear. | the operator's list | low (one case) | nothing |

## Blocking

| # | Lesson | Evidence | Strength | Where it went |
|---|---|---|---|---|
| 9 | Checked at the instant each keyframe starts, the blocking renders had errors a keyframe would have carried, among them sizes the bible sets that the camera undid (from a camera beside the smaller character, the larger one covered less of the frame than the smaller one), the face hidden at the decisive moment, a prop's key detail cut by the frame's edge, and two key details that no turn of the camera could keep in frame together. Each was fixed in the blocking, for a render and no credit, with no line added to a prompt. Before the quote, check the render against the script at that instant: each prop's state, the screen direction and the place's geography, the sizes as the camera sees them, each key detail in frame and readable, the face at the decisive moment. | nine errors in three blockings, found in review before any keyframe | low (three blockings) | `references/quality.md`, "Before spending": a new item |
| 10 | A size measured on the normal blocking render, by its colours, missed the shaded part of a block, and a review page published "twice the height (measured)" for 1.7 times. A measure of a blocking frame comes from the scene, not from the shaded picture: each block drawn in its own flat, unlit colour gives its box in fractions of the frame, its visible area, the ratios between blocks and whether it touches the frame's edge. A number is checked on a known case before it is published. | the published figure against a measure on flat colours | low | nothing yet: proposed for the stage (Decisions) |
| 11 | The stage renders only shot files inside the repository: `render_shot.mjs` refuses any other, and its server serves only the repository. So two productions linked their own folders into the clone, hidden only by a local git exclude, against the rule that a production's material stays outside it ([AGENTS.md](../AGENTS.md#also)). Let the renderer take a shot file from any folder, serving that folder read-only on 127.0.0.1 beside the repository's assets. | the two productions' setups; the code | low (seen in two productions) | nothing yet: proposed for the stage (Decisions) |
| 12 | The stage's backdrop colour, its fixed sun and its all-sharp render can carry into a still sent to an image model. On one model, its three images showed a bright area where a dark one was asked, a sky at the backdrop's tone (luminance 212, against the backdrop's 226 and the place reference's 135), flat light, and deep focus where shallow focus was asked; on the model chosen, none did. The prompts already named the backdrop and said the frame's colours, backdrop and shadows stay out, so that sentence is not a fix. | the three images against their blocking frames | low (one model, three images) | nothing yet: proposed for the stage's shot format (Decisions) |
| 13 | An image model can keep a blocking's look without keeping any block. On one image, both characters took the blocks' stretched proportions and a separate ball for a head. On three images of two models, a character's colour moved toward its block's hue (the cause not isolated). Nothing of it survived on the model chosen. | the blind counted check (lesson 26) | low | nothing new: `references/prompt.md` §2, "Motion from a blocking render"; [blockout batch, lesson 7](2026-11-blockout-to-video.md#recorded-no-change), marked as seen again |
| 14 | A block that stands for a creature says nothing about where it faces; a small dark block on the side it faces said it. Calling that block one that "marks" the head, rather than one that "is" the head, did not stop one model from drawing a separate ball for a head on both characters (lesson 13). | one reviewer's finding; no image compared | low (said) | nothing: the stage's facing cues exist for mannequins only |
| 15 | A free block animatic before any keyframe: the blocking renders joined at the edit's durations, each stretched or shrunk evenly so its whole action fits; a grey card with its caption for a shot not yet blocked, so the total stays true; the total checked against the limit; each caption in a band under the picture, so nothing covers it. | one rehearsal; the operator has not judged it | low | nothing yet: it extends the animatic command left as an `hfd.py` candidate ([institutional run, Decisions](2026-12-institutional-video-run.md#decisions)) |

## Keyframes

| # | Lesson | Evidence | Strength | Where it went |
|---|---|---|---|---|
| 16 | A keyframe that must keep a blocking's layout and approved characters is a control, and it was asked for as one. The blocking frame at the instant the shot starts went first, as Image 1, then each approved sheet or a crop of only its views. Each image had its role: the frame gives where each piece sits, its size, the camera height and the lens, never its flat colours, backdrop or shadows; a sheet gives only its character or prop. The text had one line per visible block from the stage's legend (where it is, what it becomes), what may be dressed freely, and who is in frame and how many; the request's own style text went in unchanged. | three keyframes, all approved by the operator, and approved again when re-made in the production's folder on the connector. The prompts ran to about 4,000 characters, and they wrote the aspect ratio in the text, where it does not belong | low (not compared with a one-paragraph prompt or with Elements) | `references/prompt.md` §2, a new row: "Still from a blocking frame"; the card [a blockout frame to a location still](tests/to-test.md#a-blockout-frame-to-a-location-still) stays open, with a dated line |
| 17 | A character kept its reference sheet's expression (a smile) where the shot needed another. With the mouth and the expression written, 9 of 11 candidates held them; the two that drifted (a smile at one corner, an almost smile) had the line too, and the operator chose the other candidate. With only a mood written, 3 of 4 smiled, on another character. Writing the mouth helps and is not enough; a sheet with a neutral face was not tried. | the candidates of three rounds, at full size | low | `references/quality.md`, Diagnosis: a new row |
| 18 | Dated record (2026-12-09): on four image models, references named "Image 1" to "Image 5" in the order of the media list, each with a role sentence, were followed: the layout came from Image 1 and each character looked like its own sheet. The characters differed in colour and were described in words, so this does not show that the number bound the reference. | the images against their references | a dated record | nothing: it agrees with `references/prompt.md` §1 (each reference gets a fixed name and says what it brings) |
| 19 | A script assembles each multi-reference still request for the shots still to make: the references numbered in media order with the blocking frame first, each role from a catalog, the style text copied unchanged. It refuses a prompt that cites an image beyond the media count, leaves a placeholder, or has no block line at all. The keyframes made so far came from an earlier script without these refusals. | the script; no generated request has gone through it yet | low | nothing yet: a candidate for `hfd.py validate` (Decisions) |
| 20 | Before spending, a review panel read each keyframe prompt against its own images: one size per thing (the layout's), no reference role that contradicts the shot, every region of the layout named, no action a still cannot show. It removed conflicts in three prompts and kept them at about the same length. | the panel's notes; its effect on the images was not measured | low (said) | nothing: the role per shot is in `references/prompt.md` §2, "Still from a blocking frame" |
| 21 | Dated record (2026-12-09): four image models asked for 2k at 16:9 returned 2688×1520, 2720×1530, 2752×1536 and 2720×1536 (ratios 1.768 to 1.792). Compare a result with a 16:9 blocking frame in fractions of the frame, not in pixels. | the files' sizes | a dated record | nothing |
| 22 | An approved image made again with the same request is a new image: re-made in the production's folder, the second candidate drifted in two of three shots (an almost smile, a gaze off its target), and the operator chose again. | the review of the re-made keyframes | low | nothing new: in `follow` mode each image goes to the operator (`references/modes.md`) |

## The model test and the checks

| # | Lesson | Evidence | Strength | Where it went |
|---|---|---|---|---|
| 23 | Dated record (2026-12-09): on one shot with a blocking frame and four approved references, one image per model, the operator's blind pick by eye and a blind counted check both put GPT Image 2.6 at medium quality first, ahead of Nano Banana 3, Nano Banana 2.1 and Seedream 5.5. Two research passes found no public comparison for stylized characters with several references and a layout image. One image per model says nothing of a model's own variance, and the next round changed the model and the prompt together, so the defects it no longer showed cannot be credited to the model. Recorded, not adopted: when no row of the needs table decides, test the candidates blind on the riskiest shot, with the same request and references, before choosing. | the pick, made before the key was opened; the counted check | low; a dated record | nothing: no ranking goes into `references/models.md` |
| 24 | The comparison was shown blind: a letter drawn per image and shot from a fixed seed, the key (model and credits) closed under the images, the operator's pick recorded before it was opened, and four full-resolution quarters of each image for the detail. The pick and the blind counted check agreed. The draw, the key and the crops were a script's work. | the review page and its key | low (one comparison) | nothing yet: a candidate for `hfd.py` (Decisions) |
| 25 | An eye check of layout fidelity was optimistic. The test's review page said all four models followed the blocking's composition; counted, one of four kept the blocks within 1 to 2 points of the frame, and the others were 1.3 to 1.8 times off or seen from a higher camera. Judge layout fidelity by each subject's box in fractions of the frame against the blocking frame, not by eye. | the review page against the blind counted check | low (one shot, four images) | it backs the check of lesson 16's row: the result against the frame (`references/prompt.md` §2) |
| 26 | Dated record (2026-12-09): six candidate images were checked in two passes, blind to the model. First, one evaluator per image filled a counted rubric on full-resolution crops; then one reviewer per shot counted again before reading the evaluator, and ruled on each defect. The second pass confirmed 49 of the 52 defects reported and 3 in part, overturned none and found 17 more, a quarter of all found. On the one shot with four candidates, its ranking matched the operator's blind pick. It compared images with their sheets, not how natural they look, and it took nine agent runs. | the two passes' records | a dated record | nothing: `references/calibration.md`, step 6, unchanged |
| 27 | Counts of small details (markings, holes, parts, letters) made on reduced copies had to be corrected, and small marks could not be counted at all; the blind check counted on full-resolution quarters only, and said how many were visible where the angle hid some. Count small details on crops at full resolution: a detail the angle hides is not missing. | the first counts, on 1,568-pixel copies, against the quarters | low; with the [institutional run's lesson 4](2026-12-institutional-video-run.md#references-and-stills) (thumbnails hid look-alikes), seen in two productions | `references/quality.md`, "Look at the result": a new check, with `hfd.py crop` writing the commands for the quarters |

## The connector and the credits

| # | Lesson | Evidence | Strength | Where it went |
|---|---|---|---|---|
| 28 | The balance fell by a job another session ran on the same account, while this one only quoted. The balance moves with any spending on the account: when a charge may differ from the quote, check the transaction list, entry by entry. | the balance against the transaction list | low (one case) | `references/modes.md`, "What no mode changes" |
| 29 | Dated record (2026-12-09): for two identical candidates, one quote reference sent twice in one batch made two jobs, each charged at the quote; quoting the same parameters twice returned the same reference. A connector behaviour that can change. | two references, each sent twice: four jobs, four charges | a dated record | nothing: `references/connector.md` already generates from the quote reference |
| 30 | Dated record (2026-12-09): each upload returned a signed URL of about 1,800 characters. The PUT ran from a small script, so the URL was never retyped and never written to a project file. One `media_confirm` that answered with a reset connection passed on an identical retry; confirming spends nothing. | the uploads | a dated record | nothing yet: an upload command in `scripts/connector.py` is the maintainer's decision (Decisions) |
| 31 | Dated record (2026-12-09): in a terminal agent, two calls to the viewer (`show_generation_by_ids`) on six image jobs returned about 37,000 to 39,000 characters each: the jobs' parameters, with prompts of about 4,000 characters. `jobs_wait` had already given each finished job's `result_url` in a short reply. | the two replies, measured | a dated record | `references/connector.md`, "The order of calls", step 6: the viewer only where it displays the results |
| 32 | A session dropped while sending an eight-image batch: all eight ran and were charged, as the generation history and the balance showed. | the history and the balance | low (one batch) | nothing new: `references/connector.md` checks the status or the transactions before any repeat |

## Decisions

- **Changed the skill (lessons 1 to 5, 9, 16, 17, 27, 28 and 31).** The defects of the stills are rows of the defect
  table of `references/quality.md`, symptom, cause and fix, opened when a preview shows the defect, so no fix goes
  into every prompt. Two are checks: one before spending (the blocking render against the script) and one after
  (small details on full-resolution crops). The keyframe method (lesson 16) is a row of `references/prompt.md` §2,
  read only when a still must keep a blocking's layout and approved characters: a control the operator asks for,
  with the request's own style text unchanged. `references/workflow.md` gains two sentences (an Element brings its
  whole picture; on an image model, a still's layout is a blocking frame), `references/modes.md` one (the
  transaction list, entry by entry) and `references/connector.md` one (the viewer only where it displays the
  results). `SKILL.md` does not change: the prompt is still the request as asked
  ([own runs, row 17](2026-11-own-runs.md#index)).
- **Dated records (lessons 18, 21, 23, 26 and 29 to 31)** stay here: which model the operator picked, what the models
  returned and how the connector behaved, as measured on 2026-12-09. No ranking goes into `references/models.md`, and
  no figure of the connector's goes into the skill ([No data that goes stale](../AGENTS.md#no-data-that-goes-stale)).
- **Candidates for a script** ([Scripts before the model](../AGENTS.md#scripts-before-the-model)), none built here:
  - a blind display of a model comparison in `hfd.py` (lesson 24): the letters drawn, the key kept closed, the
    quarters cut. Today `blind` draws only a calibration's pair and `compare` reads only video. If the process of
    lesson 23 ever enters the skill, this comes with it: the review page captions each image with its model and
    cost (`references/preproduction.md`), which would bias the pick;
  - two checks in `hfd.py validate` for a multi-reference still (lesson 19): an image cited beyond the media count,
    and a placeholder left, each with a test that fails first;
  - the block animatic (lesson 15), as part of the animatic command left as a candidate by the
    [institutional run](2026-12-institutional-video-run.md#decisions);
  - an upload command in `scripts/connector.py` (lesson 30): it would send media, which needs the operator's ok for
    each upload, so it is the maintainer's decision.
- **The stage (lessons 10 to 12)** changes in pull requests of its own, each with a test that fails first
  ([CONTRIBUTING.md](../CONTRIBUTING.md#rules-for-changes)): a measuring option of `render_shot.mjs` that writes each
  block's box, visible area and contact with the frame's edge into `report.json`; a shot file taken from any folder,
  served read-only on 127.0.0.1 beside the repository's assets, so no production links its folder into a clone; and
  a backdrop colour and the light per shot, with cast shadows off. Those pull requests name no production, link or
  folder. Here, the stage's README only gains what its code already does ("Render it"): the output folder must be
  new or empty, how `--still` names its files, and that renders can run at the same time.
- **Not adopted:** "a negative that names a creature appearing nowhere else in the request may plant it". The draft
  negative that raised it was cut before any image was made with it. The empty places of lesson 4 named people and
  animals only in a negative in all 16 images, and the characters' own kind only there in 10 of them, and none of them
  appeared. The rule stays: what the request rules out is written as a plain negative (`SKILL.md`).
- **Reproduction cards.** Lesson 5, of medium strength, gets a card:
  [an attached picture on an image model](tests/to-test.md#an-attached-picture-on-an-image-model). Lesson 16 used
  version A of the open card
  [a blockout frame to a location still](tests/to-test.md#a-blockout-frame-to-a-location-still), with approved
  references added and no version B, so that card stays open, with a dated line. The other lessons that changed the
  skill are of low strength, seen in one production, and are fixes opened only when a preview shows the defect; as
  in the [institutional run](2026-12-institutional-video-run.md#decisions), they get no card. A later production
  that sees one of these defects again, or does not, is marked here.
