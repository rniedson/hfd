# Quality: before and after generating

## Before spending (checklist)

- [ ] The format is not a ready-made connector workflow (`references/connector.md`).
- [ ] Model confirmed in the live catalog; duration, aspect ratio, resolution and audio within the limits.
- [ ] `hfd.py validate` with no errors; warnings read and accepted or resolved.
- [ ] Every fact and every limit of the request is in the prompts it covers. What it rules out (no text, no brand,
      nobody real) is written as asked, in every image and video prompt, with the surfaces that would show it.
- [ ] Nothing the request did not ask for was added: a camera move, a lens, a light, a style, a recipe against a
      defect not yet seen. Two camera moves at once asked for: say the risk and let the operator choose.
- [ ] **Does the scene happen like this in real life?** Someone who knows the subject confirms it. The score measures
      whether the video obeyed the prompt, not whether the scene is plausible: a test scored 80 showed a scene that
      people in the trade have never seen.
- [ ] The final state matches the action (does not undo it).
- [ ] The framing where the camera movement ends contains the final state: a push-in to a close-up does not end with
      the whole product in frame.
- [ ] The blocking render, at the instant each still or clip starts, matches the script there: each prop's state at
      that point of the story, the screen direction and the place's geography, the relative sizes the bible sets as
      the camera sees them (its place changes them), each prop's key detail inside the frame and readable from the
      camera's angle, and the face visible at the decisive moment. A fix costs a render, not a credit (one
      production: nine such errors in three blockings).
- [ ] A product that appears in more than one shot has a reference image: the client's, or one generated and approved
      beforehand.
- [ ] A character sheet has one face; a scene with several people, or a count that matters, has a layout map
      (`references/workflow.md` §4).
- [ ] The speech fits the duration; the speaker is labeled.
- [ ] Uploaded references belong to the operator or are authorized; a real person only with consent.
- [ ] The step comes after the cheaper one: stills before video, one test shot before the rest, unless the operator
      skipped it. For a batch of many similar generations, a few of them come first.
- [ ] Cost estimated by the connector and an explicit "ok" from the operator with the total, and the credits already
      spent in this session shown beside it.

## Diagnosis (symptom → hypothesis → change → how to check)

| Symptom | Likely hypothesis | Change (one thing) | Check |
|---|---|---|---|
| Face changes between frames | weak reference, large rotation, a reference sheet with several faces | lock the reference (one face per sheet, the other panels from the neck down; or edit the face panel with the approved face, `references/workflow.md` §4), reduce the orbit, shorten | compare the face at the start and at the end |
| A character keeps its reference sheet's expression (a smile) where the shot needs another | the sheet's expression travels with the reference | write the mouth and the expression the frame needs; make two candidates and keep the one without it; or use a sheet with a neutral face (not tried) (one production: with the mouth written, 9 of 11 candidates held it; with only a mood, 3 of 4 smiled, on another character) | the mouth at full size |
| Deformed hands/fingers | simultaneous gestures, hand in the foreground | a single gesture, hand smaller in frame | frame by frame on the hand |
| A creature without hands gets arms with fingers, or runs like a person | the still names a manual action or a gait (draping, reaching, walking in) | describe the result and where things already are, keep the limbs as the sheet has them, and leave the motion to the video prompt (one production: four poses of two sheets) | the limbs at full size |
| Sliding feet | walk with no contact described | "each planted foot stays fixed until lifted"; simple path | contact with the ground |
| Erratic camera | two movements, or none defined | one movement, constant speed | path from start to end |
| Deformed product / label melts | occlusion, fast orbit, small text | slower orbit, less occlusion, text in post | label readable in every frame |
| Unreadable text | models render text poorly | text and logo in post; for images, `nano_banana_pro`/`ideogram` | human reading |
| Light flicker | lighting not locked | "constant key light and exposure throughout" | luminance over time |
| A light's colour lands on a surface as its own colour: a face asked to be lit by another character's glow came out painted that colour; a glowing body asked to glow less, or to look sad, came out dull | the light and the surface's colour read as one | write the surface's own colour (the face keeps its colours; the body stays saturated) and put the light only where it falls: a faint reflection, the ground under its source, a smaller halo (one production: one pose in both candidates; two panels of one sheet; the fix not compared) | the lit surface against its sheet |
| Odd physics (liquid, fabric) | force and material not described | direction of the force, material, delay | motion consistent with the weight |
| Poor lip sync | long line, face moving a lot | shorter line, less head movement | mouth on the stressed syllables |
| Loop with a jump | different ends | align pose, camera, light and speed | first × last frame |
| Ignores the request | prompt too long or contradictory, or patched many times | shorten; remove what conflicts; after many patches, rewrite it whole from the approved plan | does each requested element appear? |
| Static camera when the prompt asks for movement | the model rewrites the prompt (Cinema Studio 4.0 has automatic direction) | test the same shot in another model; in one test, Kling 3.0 did the tracking move that Cinema Studio ignored (one sample) | path from start to end |
| Invented symbol or flag | a "film still" model draws from memory | reference with the real symbol; switch models | compare with the original |
| Product changes between shots | text only; detail shot without a feature that identifies the product | product reference image in every shot | compare the product shot by shot |
| Product cropped in the final frame | the movement ends on a tighter framing than the final state needs | make the movement end on a shot that contains the final state | last frame |
| Cuts inside a shot that nobody asked for | the model edited several shots together on its own (Cinema Studio 4.0: 3 of 11 shots of 4 to 5 s in one test, around the 2 s mark; in two blind rounds, 2 of 12
| The cuts of a multi-shot clip land away from the prompt's times (`Shot 2 [3–6 s]`) | the model places the cut; offsets of up to about 1.7 s were measured (one production, 16 clips) | cut the edit from the measured cuts, not from the prompt's times | a peak of the mean frame difference, well above its neighbours, in each clip |
| An object takes a blocking proxy's shape or motion (boxes for an organic object come back as boxes; a mass that grows in the blocking grows by itself) | the blocking video went in as a video reference and passed its shapes with the camera | the blocking for camera, size and timing; an approved image of the object for its shape; proxies close to the object's silhouette (one production) | each object against its approved sheet |
shots, both the first shot of the video, at about 2.1 and 3.6 s, once on each side); the prompt split the action into beats, timed or as separate paragraphs (Seedance 2.0, one tutorial, despite a "no cuts" line; not reproduced here in 7 attempts, on Seedance 2.5 and on 2.0 with the tutorial's prompt structure) | one continuous shot with a single movement, the action written as one continuous motion; "Single continuous shot" | scene change frame by frame (`ffmpeg -vf "select='gt(scene,0.3)',showinfo"`); the 0.3 threshold missed a cut to a similar shot, and 0.15 missed a hard cut between two similar dark shots in a control, so also divide each frame's difference from the previous one by the median of its neighbours' (an isolated spike is a cut: ×7.8 in that control, at most ×3.4 in seven uncut 15 s and 9 s shots) and look at a sheet of frames every 0.5 s; before trusting a "no cut", check that the measure finds a cut made on purpose |
| An accessory from the bible disappears (hat, glasses) | hypothesis: in a wide shot the accessory is small and the opening frame weighs more than the bible (one sample) | the accessory visible in the approved storyboard frame; a tighter shot when it matters | compare with the bible, frame by frame |
| People or objects swap places, or their count changes | positions given only in the text | a top-view layout map as a reference, with the same colors named in the prompt (`references/workflow.md` §4) | count and positions in each frame |
| Geometry changes between attempts (where something lands, its scale) | words do not fix the geometry | an annotated image as a reference: arrows, marks, positions | compare the attempts frame by frame |
| A reference comes back as a still picture filling the screen | its role is not written, or nothing anchors it | write what it brings and that it is a reference, not the first frame (`references/prompt.md` §1); for a place, a layout map | the first second of each attempt |
| An image model returns an attached picture's own framing, relit, instead of the new place asked | the image model took the attached picture as the one to edit; its role did not say what stays out | for a new place, drop the picture and describe the place in words (one production: with a top-view map attached, 6 of 6 came back as the map; without it, 6 of 6 were the places asked); attach a whole picture only when its framing is wanted, as with a blocking frame | the whole frame against the attached picture |
| Something no reference shows is invented (a second window, hair under a helmet) | the camera turned to a side, or the shot revealed a part, that no reference covers | a reference for that side or part (`references/workflow.md` §4) | the frames after the turn or the reveal |
| A picture of an empty place comes out with invented characters | the style text describes characters and nothing says the place is empty | say it as the request's limit: "an empty place: no people, no animals, no characters of any kind" (one production: invented characters in 2 of 2 without it; none in the 16 empty places made with it afterwards, not side by side) | the whole frame |
| A changed state snaps back (torn clothes mend, wet hair dries) | the change is only in the text | a new approved reference in the new state | the state in every frame after the change |
| A new image repeats a reference's own set (its sun, ground, props) or its arrangement (a line-up) | the reference was made on a set or as a line-up and went in whole, attached or as an Element | a sheet on a plain background, or a crop with only the character's views, and a role that takes only the character, never its layout, background, ground or light (one production: a group sheet made on a set gave its line-up to 4 of 4 scenes) | the background and the arrangement against the reference |
| Background objects multiply (cars, booths, signs) | clutter in the location image | clean the location image before the video (`references/workflow.md` §4) | count the objects at the start and at the end |
| Faces break in an image with many people | too many people in one generation | one person per generation, assembled in an image editor | each face against its sheet |
| Music comes in although the prompt says "No music" | the text is only a request | `generate_audio` off when no sound is needed; otherwise listen and choose | listen |
| Choppy motion | duplicated frames in the output | count them before editing (below); none of the four models checked on 2026-11-25 (Seedance 2.5, Cinema Studio 4.0 and 3.5, Kling 3.0) has a frame-rate parameter | number of duplicated frames |
| Generation refused by the content filter (status `nsfw`) | every attempt refused (eight of eight in one tutorial): the text, such as a kiss described in a bed or wet clothes clinging to the body; one refusal among passes (one of two identical, neutral requests here): not the text; a reference photo with a weapon in the foreground (one production: the scene described in words, without that photo, passed, and the refused job was not charged) | all refused: rewrite the text, describe less of what a reference already shows, keep the images, except a reference that shows what was refused: drop it and describe the scene; one refused: check the refund in the transactions and, with the operator's ok, retry once unchanged | the job's status and the transactions |
| A shot added later does not look like the rest of the film | its references came from another image model or from a later part of the film, the close frame was cropped from a wide still, or a rejected image went back in as a reference | start the keyframe from an exact frame of the film in the generator that made the film; take each character's references from the part where its design was set; generate the close frame instead of cropping it; never pass a rejected image | a crop of the new shot beside a crop of the film, at the same scale, before showing it (2026-12-17) |
| A finalization at a higher resolution is refused (`nsfw`) though its draft completed | the filter read the higher-resolution render differently (two refusals on one fight scene, neither charged, 2026-12-17) | do not insist; upscale the approved draft to the delivery size | the upscale's frame count against the draft's |
| Lines of drawn animation turn darker and thicker after an AI upscale | the upscaler redraws thin ink lines and wipes texture on clips that were already sharp (seen at 100%, 2026-12-17) | upscale only the low-resolution sources and resample the sharp ones; upscale source clips, not the assembled cut | a sheet of crops at the delivery size, plain resampling beside the AI upscale |
| Extras look like clones | the reference shows one person, or one line of text describes the whole group (three boys with one face in a blind round) | a group reference with different people; without a reference, a line per visible person with their own age, hair, build and action (`references/prompt.md` §1); once the defect is seen, "no twins, no look-alikes" (one production) | the extras' faces, each cropped at full size (in one production a thumbnail hid look-alikes and facial hair) |
| A generated reference image looks flat | the image model | the same prompt in another image model; compare (one sample) | depth and shadows |
| Correct but lukewarm shot | only camera and setting, nothing happens | one moment of impact per shot, with sound tied to it | blind vote against an alternative version |
| The action ends early and the shot holds still | the action was written for less time than the clip: one continuous motion and a described final frame (a 10 s fight over at about 6.5 s, one blind round) | timed beats up to the clip's end, with the final state in the last beat (`references/prompt.md` §1) | motion in the last third of the shot |
| Clean but artificial, "looks made with AI" | recipes against defects in every prompt as prevention (constant light and exposure, a camera at constant speed), posed people, interface sounds (one blind round, both request types) | keep only the recipes for a defect seen; the atmosphere the place would have; people acting among themselves; the place's own sound (`references/prompt.md` §1 and §3) | blind vote against an alternative version |
| A sign, label or shirt with lettering or a made-up name | the request's "no text, no brand" left out of the image or video prompt, or rephrased as "plain" for one surface (a bakery's sign in one blind round, crests on shirts in another) | write the limit as asked, in every prompt, and name each surface that could carry lettering (`references/prompt.md` §1) | the frame at full size: signs, clothes, packaging, screens |
| The famous landmarks of another, better-known city appear in a street scene | the place given only by its country (5 of 13 stills in one production) | name the city and its terrain, and what is not there: "flat, no hills, no mountains", the local trees | the background of every still |
| One image comes out as two or more panels | two actions asked of one frame (signing, then stamping; one production) | one action per frame, and "one single continuous frame, no panels, no split screen" | the whole frame |
| A motion the start frame already shows is done again, in full | the prompt names a motion the start frame has already finished: a person already facing the camera, asked to complete the turn toward it, made a full 360° turn (Seedance 2.5, one production) | describe only what is left to happen from the start frame | the first second against the start frame |
| A screen shows its content to the camera while the person at it faces the camera too | the shot asks for both the person's face and the screen's content (one production) | with the person facing the camera, show only the back of the monitor; the screen's content goes in the reverse shot, over the shoulder | which way each screen faces |

Two failures in a row on the same shot: **replan** (another framing, another model, a shorter shot) instead of
piling up constraints. A hypothesis is not a cause: record what changed and what happened. When every attempt fails
the same way, look upstream first: a reference can carry the defect (in one tutorial, the car's reference had the
steering wheel on the wrong side; in another, a frame grabbed from a good take for its framing had lost the
character's headphones, and every new take lost them too until they were painted back), so fix the reference before
rewriting the prompt, and check a grabbed frame against the sheet before it becomes a reference; when the shot is nearly right, more attempts of the same prompt may be enough.

Give each defect one short, concrete note (where it is, and how it should look or move) and regenerate only the shot
it affects. Before paying for another attempt, look for a usable piece: one or two seconds of a failed generation
may be enough for the edit. Notes pile up: after several patches, rewrite the prompt whole from the approved plan, and generate an
image anew instead of editing it again.

A cut written on purpose is allowed after a test, on a model with a multi-shot control (2026-11-25 catalog: Cinema
Studio 3.5, `multi_shot_mode: "custom"` with each shot's prompt and duration in `multi_prompt`). Its `auto` mode, in
which the model plans the cuts, serves to explore angles, with a quote; there the cuts are expected. Only a cut nobody
asked for is a defect.

## Look at the result

A final cut is checked against the brief's hard requirements (a runtime, a framing limit, a technique a shot must use) on the cut itself: a cleanup of the edit can drop the shot that met one (one production).

Do not score a video you have not seen. To look at a generated video, extract frames from the **start, middle and end
of each shot** (a single frame from the middle hides defects at the entry and at the exit):

```bash
ffprobe -v error -show_entries format=duration -of csv=p=0 video.mp4
ffmpeg -v error -ss 0.2 -i video.mp4 -frames:v 1 frame_start.jpg
ffmpeg -v error -ss <middle> -i video.mp4 -frames:v 1 frame_middle.jpg
ffmpeg -v error -sseof -0.2 -i video.mp4 -frames:v 1 frame_end.jpg
```


Checks that spend no credits:

- **Speech:** transcribe the audio locally and compare it with the requested speech
  (`ffmpeg -i video.mp4 -vn -ac 1 -ar 16000 a.wav` and `whisper a.wav --language pt --model small`). The video model
  generated the speech; Whisper only checks it. Check the first speaking clip before the rest: face, voice, eyes, lip
  sync and pronunciation. A clip can look right and still drop words, add a phrase or end early, so compare the
  transcript with the script and listen at normal speed (one tutorial, to test).
- **Loop:** compare the first and the last frame (`ffmpeg -i frame_start.png -i frame_end.png -lavfi ssim -f null -`).
  In a test with the same image as the first and the last frame, SSIM came out at 0.97 and a jump was still visible
  at the wrap: plan a short dissolve in the edit. For a motion that repeats, take the frames at uneven fractions of
  its period (0, 0.23, 0.41, 0.68, 0.87): frames taken at a step that divides the period land on the same phase and
  look identical, so a working loop looks stuck.
- **Frozen frames:** a generated clip can start or end on a still frame.
  `ffmpeg -i video.mp4 -vf freezedetect=n=0.003:d=0.5 -map 0:v -f null - 2>&1 | grep freeze_` lists each still
  stretch; one that lasts to the end prints only `freeze_start`. On synthetic clips here, a still first second came
  out as 0 to 1.04 s, and a clip that kept moving printed nothing.
- **Duplicated frames:** when the motion looks choppy, count them before editing:
  `ffmpeg -i video.mp4 -vf mpdecimate -loglevel debug -f null - 2>&1 | grep -c ' drop '`. In a synthetic test, a
  clean 96-frame clip gave 0 and a 12 fps clip doubled to 24 fps gave 48.
- **Small details in a still:** count markings, holes, parts and letters on crops at full resolution, never on a
  reduced copy: `hfd.py crop image.png crops/ q1:0,0,0.5,0.5 q2:0.5,0,1,0.5 q3:0,0.5,0.5,1 q4:0.5,0.5,1,1 --margin 0`
  writes the commands for the four quarters. A detail the angle hides is not missing: say how many are visible and
  whether that fits the view. In one production, counts made on reduced copies had to be corrected, and small marks
  could not be counted at all.
- **Model that ran:** check the `model` field of `jobs_wait`. In one test, a request for `nano_banana_pro` came back
  as `nano_banana_2`. In the connector these are two models (2026-11-25), even though a command-line catalog calls
  `nano_banana_2` an alias of the Pro.
- **Parameters that ran:** the submission result lists the `params` the server will use, and `adjustments` when it
  changed a value (an unsupported value becomes the nearest allowed one). Compare the aspect ratio, duration,
  resolution, audio and count with the plan before waiting. In two tutorials the prompt text asked for 9:16 or 21:9
  while the panel sent 16:9, and nobody noticed.
Without the ability to see images, ask the operator for a description and say that the evaluation is the operator's.

### An upscaled take

`hfd.py upscale` checks the numbers: size, frames, rate, duration, audio and its offset. A paid upscale gets the same checks against its source, frame by frame (each frame matched to its own source frame, not a neighbour), and the edit's own audio goes back over the upscaled picture. Whether the picture is better
is a look, never a score from a file nobody saw.

**1. Make the sheets.** Make a Lanczos version too (`hfd.py upscale take.mp4 --out take-lanczos.mp4 --backend
lanczos`), then:

```bash
python3 <skill>/scripts/hfd.py compare take.mp4 take-ai.mp4 take-lanczos.mp4 --out review/ \
  --crop face:0.40,0.10,0.60,0.45 --crop logo:0.70,0.80,0.95,0.95
```

- Add a take generated at the delivery resolution, when there is one, as one more candidate.
- The `--crop` boxes are fractions of the frame, noted by looking at a whole frame first; with none, the centre.
- The columns are always the original, then the candidates in the order given (`columns` in the report).
- The original is enlarged by nearest neighbour, so its own pixels show.

What `compare` writes into the folder:
- the whole start, middle and end frames;
- each crop at 1:1 at those three moments;
- a flicker sheet: the first crop on the middle frame, with the next frame below it.

The report also carries:
- `upscale`'s checks against the original;
- two numbers: SSIM against the original scaled up, and a PSNR of the frame-to-frame differences (higher is steadier).
  Both favour Lanczos (#59), so they are read beside the sheets, never instead;
- `verdict: null`: the verdict is written by whoever looked.

**2. Look, region by region**, the candidate against the original and against Lanczos:

| What | A critical defect (reject) | A minor one (say it, deliver) |
|---|---|---|
| Faces and hands | another face, eyes or teeth changed, fingers added or merged | skin smoother than the original |
| Product, text, logos | a letter, number or logo shape changed or invented | edges sharper or slightly heavier |
| Grain and texture | grain the operator wants is gone | grain a little finer |
| Colour and light | a shift in colour or contrast | – |
| Flicker | detail that changes between two frames where the original is still | – |
| Timing and audio | any check of the report that failed | – |

**Small text from 480p** (2026-12-01, `scripts/upscale_bench.py`): the AI rewrote timecode digits about 6 px tall,
where Lanczos kept them soft but right; from 1080p they were right in both. Check every small letter and number
against the original.

**What a measurement on synthetic clips found** (#59, 2026-11-28):
- The AI made small text and fine lines sharper than Lanczos.
- It erased intentional grain and smoothed dark gradients.
- `realesrgan-x4plus` drew a light halo around letters.

**3. Decide and say why.**
- **A critical defect:** reject the enhanced take. Deliver the Lanczos version, named as conventional scaling, or
  plan the delivery resolution natively, and keep the original as it is.
- **When the AI step failed:** `upscale` already left the original untouched and gave the Lanczos command. Run it only
  when the operator agrees to conventional scaling.
- **What stays off:** face enhancement, frame interpolation and creative transforms. `upscale` has none; add one only
  when the operator asks for it.

## Score with evidence

`templates/evaluation.json` → `hfd.py score`. Criteria and weights (`data/weights.json`): identity 20, motion 15,
camera 15, briefing 15, lighting 10, materials 10, continuity 10, audio 5. Each criterion takes a score of 0–10
**and** the evidence (what was seen, at which second); "not applicable" requires the reason. 90+ excellent; 80–89
approved with adjustments; 65–79 revise; below 65 rejected. **A critical failure blocks** any average: altered
identity of a real person, the client's label or brand deformed, improper text or a watermark, content outside the
policy.
