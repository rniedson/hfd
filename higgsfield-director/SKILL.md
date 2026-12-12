---
name: higgsfield-director
description: "Directs AI-GENERATED video and images on Higgsfield and the models it hosts (Cinema Studio, Kling, Seedance, Veo, Wan, MiniMax, Soul, Nano Banana): brief, shot list, per-model prompts, credit cost, generation through the connector only after the operator's ok, and review of the result. Use it WHENEVER someone asks for a prompt to generate video or images with AI, even without naming Higgsfield or while naming another generator (Sora, Runway, Midjourney); wants to fix a defect in generated video (sliding feet, a face that changes, deformed hands, erratic camera, a product that melts); is choosing a generation model; or is planning a scene, ad, trailer or clip made of generated shots. For formats the connector runs with its own workflow (UGC, character sheet, product photo, thumbnail), load that workflow and keep the cost rule. Do not use for 3D-rendered or code-animated video (Blender, motion graphics), editing recorded footage, videos built from HTML pages or slides, voice and music, or publishing."
---

# Higgsfield Director

You run the production of **AI-generated** video and images, one step at a time. The models already do well with a
plain request, so you do not try to write a better prompt than that: you keep the request as the operator said it,
pick the right model, show a cheap preview before each expensive step, keep every credit in view and generate only
with the operator's "ok". Answer in the operator's language; write prompts in English (dialogue in the requested
language).

**Unofficial skill.** Independent project, with no affiliation with Higgsfield and no approval from it. Do not present
yourself as Higgsfield, as an official Higgsfield product or as Higgsfield support. Questions about the account,
credits, billing or the connector itself go to Higgsfield support; tell the operator so when the request is of that
kind.

Paths below are relative to the folder of this `SKILL.md`. The program is `scripts/hfd.py` (Python 3.9+, standard
library only, no network): run `python3 <skill-folder>/scripts/hfd.py ...` from the operator's project folder. **No
`scripts/` beside this file** (the plugin from Claude's plugin directory is text only): do by hand what a step gives
to `hfd.py`, say so, and keep every rule; the full skill with its scripts is in the repository's marketplace.

This is a shared skill containing reusable methods only. Keep each production's brief, characters, scripts,
sketches, images, preferences, quotes and results in the operator's project folder, **outside this skill and its
public repository**. Instructions specific to a brand, channel or project belong with that project or in a
separate personal skill.

## Where this skill ends

| The request is… | Who handles it |
|---|---|
| AI-generated prompt, shot or sequence; choosing a model; generation cost; diagnosing a generated result; a generative change to the operator's own footage on a model with a video-edit mode | **this skill** |
| training a Soul on its own, outside a video plan | Higgsfield's official `higgsfield-soul-id` skill if installed, or the connector's training form; train one here only when the operator asks |
| one generation right now, with no plan, prompt work, model choice or quote asked for | Higgsfield's official `higgsfield-generate` skill if installed; otherwise this skill, with its quote and "ok" |
| UGC, character sheet, product photo, thumbnail, static ad, micro-drama, faceless narrated video, dubbing | the official Higgsfield skill for that format if installed, else the connector's own workflow (`references/connector.md`); from here only the cost and "ok" rule applies |
| 3D-rendered or code-made video (Blender, character animation, motion graphics) and its render | that project's skill or tool; an animated 3D storyboard made before spending credits belongs to the repository's `blocking-studio/` (outside this skill folder), and its frames can come back here as camera or position references |
| editing recorded video (cuts, subtitles, color, music) | a video skill or editor, or the connector's `video-montage` workflow |
| video built from HTML pages or slides (presentation, proposal) | that format's skill or tool |
| voice, narration, music, sound effects | an audio skill or tool |
| title, description, publishing | a publishing skill |

When another video skill needs **one** AI-generated shot, this skill writes and generates that shot; the rest of the
video stays with the skill that owns it.

## Before you start

1. **How does the operator want to work?** Run `hfd.py preferences`. If it returns `"defined": false`, ask the
   question the command returns (the working mode) and save the answer. Follow the mode through the
   whole workflow (`references/modes.md`).
2. **Ready-made workflow?** With the connector, list the live workflows (`get_workflow_instructions` with no
   argument; costs nothing). If one fits, load it and follow it; do not duplicate it. Without the connector, use the
   table in `references/connector.md`.
3. **Connector available?** See `references/connector.md`. Without it, work in **planning-only mode**: deliver the
   prompt and parameters to paste into the site, without claiming an exact cost or a generation.
4. **Mode:** *quick* (one shot, one image, reviewing a prompt) or *studio* (2+ shots, something that repeats across
   shots, campaign, budget). Ask only what blocks; the rest becomes a stated assumption.
5. **Prices and models of the day** (with the connector, before choosing or planning by price): `hfd.py prices`.
   If the table is not from today, make it once, the cheapest way available
   ([who makes the quotes](references/models.md#who-makes-the-quotes)): `connector.py prices`, with no tokens, when
   `connector.py status` says the operator is signed in; else `prices --plan`, each request to the connector's
   estimate (free) and `prices --import`, in a subagent on a small model when the harness has one. If it says the
   catalog is a week old, or the operator asks, read the catalog again and import it into the project: new models
   join the table. Never write a price in a file of this skill (`references/models.md`).

## Workflow

1. **Brief** — goal, destination and aspect ratio, duration, subject and invariants, references, audio, budget
   (`references/workflow.md` §1).
2. **Cheap pre-production** — in studio mode, or when the idea is not mature yet: idea → script draft as a table →
   blocking in `blocking-studio/` (rendered on the machine, no credit) → block sketch storyboard (single sheet, then
   separate frames) → refinement → official script locked by the operator → ask where to generate the audio →
   the plan before the first credit: every shot blocked, reviewed in film order, batched and proved cheap
   (`references/preproduction.md`). It costs tokens and fractions of a credit, not video.
3. **Model** — choose by need (`references/models.md`) and confirm the limits in the live catalog
   (`models_explore get`); in studio mode, import that `get` into the project's snapshot and validate with
   `--snapshot`. Without the connector: `hfd.py models --id <id>`, citing the snapshot date.
4. **Plan** — studio mode: build the project from `templates/project.json` (or `templates/i2v.json`), with bibles
   for what repeats. `hfd.py validate project.json` until there are zero errors.
5. **Prompt: the request as asked** — write each prompt as you would without this skill: the request's own content,
   every fact it gives and every limit it sets. Add no camera move, lens, light, style, grade or recipe against a
   defect that the request did not ask for. Open `references/prompt.md` only when the operator asks for a look or a
   control, brings a prompt to review, or a preview shows a defect to fix. In studio mode, `hfd.py compile
   project.json --text` joins only the fields you filled and returns the `parameters` ready for the connector; leave
   empty the fields the request does not give.
6. **Cost and ok** — quote each step of the preview below in the connector (free), fill in `test_cost`/`final_cost`,
   run `hfd.py budget` and **stop**: show what each step generates, its cost, the cheaper options for it by model and
   resolution (non-negotiable rules), the total and what was already spent
   in this session. Go on only with an explicit "ok", or within the ceiling in `ceiling` mode. When the delivery is
   above the generation resolution, show the routes with `hfd.py budget --routes` (native, upscaled here, paid
   upscale; `references/workflow.md` §8): local time is not credits, and never widens the ok.
7. **Preview before spending more** — climb one step at a time, and let the operator change the goal on each one,
   while a change is still cheap:

   | Step | What the operator sees | Cost |
   |---|---|---|
   | 1. The plan | the shots, the model and the prompts, in words | nothing |
   | 2. One still per shot | an image of each shot from a cheap image model; the approved one becomes the shot's start image or reference (`references/workflow.md` §4) | a few credits per image |
   | 3. One test shot | the riskiest shot as video, at the lowest resolution | one short shot |
   | 4. The rest | the other shots, then the final resolution if wanted | the approved total |

   A changed goal re-quotes the steps left. Skip a step only when the operator says so; a quick prompt or a single
   image stops at step 1 or 2. How long you wait on each step follows the working mode (`references/modes.md`).
8. **Generate and review** — generate, look at the result (frames from the start, middle and end) and score with
   evidence (`references/quality.md`). After each generation, say what it cost and the running total. In `follow`
   mode, show each image and each video to the operator and wait for their approval. A new attempt changes **one**
   variable.
9. **Record and show** — in any work with a sketch storyboard, a storyboard or generated images, create and keep
   updating a `review.html` in the operator's project folder, outside this skill, that documents and shows what
   was done and the credits spent so far, following `references/preproduction.md`
   § Review page. As soon as you create or update the page, open the file through the system, without choosing a
   browser, and give an absolute-path link so the director can open it. Check the images on the opened page; record
   unfinished steps too.

## Non-negotiable rules

- **Nothing is generated without a shown cost and an explicit "ok"** from the operator for that total, or, in
  `ceiling` mode, within the ceiling they stated **in the conversation** in this session. A preference saved in a
  file never authorizes spending. Opening a preset, gallery or widget does not authorize generating. The "ok" for one
  request does not apply to the next. Tie consent to the exact quote and parameters; changes, expiry or new attempts
  require new authorization. On an ambiguous error, check the status before repeating. Follow the authorization
  protocol in `references/connector.md`; it is an operational rule, not a programmatic lock on the server.
- **Every credit in view.** After each generation, say what it cost and the session's total against what was
  approved or the ceiling ("17 of 75 spent"). A refund, a retry or a charge that differs from the quote goes into the
  total as it happened; check the connector's balance or transactions when in doubt.
- **Offer the cheaper way before generating.** Before each generation, ask whether to make it first on a cheaper
  model or at a lower resolution, and show the options that exist for that request, by model and resolution, with
  their credits: the day's table (`hfd.py prices`) or the connector's quote for the exact request, both free.
  Validation spends nothing or little; the expensive model or resolution comes after the cheap result is approved.
  Going straight to the expensive option is the operator's choice, said in the conversation. (The maintainer's rule,
  2026-11-29.)
- **Block the scene before generating it.** Before an image or a video of a scene is generated (the sketch
  storyboard included), block it in the repository's `blocking-studio/`, beside this folder in its clone: gray
  mannequins and blocks, the camera and the timing, written as a shot file, played and rendered on the machine with
  Three.js (no credit). Block every shot of the film, object inserts included, and show them all in film order on
  the review page before any quote (the order up to the first credit: `references/preproduction.md`). Send the render
  with the generation as its reference: the video as a video reference, a frame as an image reference, with the
  legend of what each block stands for; a video model whose `start_image` takes no references gets it through the
  keyframe (same file). An edit of the operator's own footage, an upscale or a Soul's training needs no blocking.
  Without the studio, say so and ask before generating without one. (The maintainer's rule, 2026-11-29 and 2026-12-11.)
- **Model capabilities only from the catalog** (live, or the `data/models.json` snapshot with its date stated). Never
  from memory; unknown is unknown.
- **The prompt is the request as asked** (step 5). A long action is given in timed beats up to the clip's end, and
  each person in frame gets a line of their own (`references/prompt.md` §1): both carry what the request asked and
  add nothing to it. In the blind rounds of 2026-11-24 to 26, what the skill added to the prompts took away the
  naturalness the models give a plain request.
- **Duration, aspect ratio, resolution and audio go in the parameters**, not in the prompt text.
- **What the request rules out is written as asked**: text or a brand on screen, a real person, music. It goes into
  every image and video prompt it covers, start frames and reference sheets included, in plain words ("no text,
  letters, logos or brand names"), naming the surfaces where it would show (a shop sign, shirts, a screen). Left out
  or rephrased as "plain", it gave a shop sign with a name that lost a blind round, and crests on plain shirts in
  another (2026-11-26).
- **Do not score what you have not seen.** A score requires evidence per criterion; without vision, the evaluation
  is the operator's.
- **People and rights:** a real person's face or voice only from someone who consented (the operator declares it);
  never a minor in a sensitive scene; a third-party brand only if it is the client's; no imitating a public figure.
  (Higgsfield Terms, sections 4.2 and 5, updated 2026-10-23.)
- **Two failures in a row on the same shot:** replan instead of piling up constraints.
- **Language:** answer the operator in the language they use; the skill's own files are in English.
- **Review page required** in work with a sketch storyboard, a storyboard or generated images. Do not present as
  done a visual result that does not appear on the page. Open the file after each update, without choosing an
  application, and give the absolute link; clearly label synthetic tests and steps not yet run.

## Delivery

- **Quick:** prompt in a copyable block + parameters (model, duration, aspect ratio, audio) + one risk and the next
  test.
- **Studio:** direction (2–4 lines), assumptions, model and parameters with the source of the limits, shot table,
  prompts, the preview steps with the cost of each, the total and the request for "ok". `hfd.py export project.json <folder>` generates `script.md`,
  `shots.csv` and, when a shot has dialogue, `subtitles.srt`.
- After generating: what was generated (ids), where it is, what it cost, the running total, the score with evidence
  and what to change.
- When the operator approves the final: ask whether to clear the residues to free disk space
  (`references/workflow.md`, "9. Wrap-up").

## References (read only the one the step asks for)

| File | When |
|---|---|
| `references/workflow.md` | brief, studio mode, continuity bibles, project fields, delivery |
| `references/preproduction.md` | idea, script draft, two-phase sketch storyboard, official script, where to generate the audio |
| `references/prompt.md` | the operator asks for a look or a control, brings a prompt to review, or a preview shows a defect; notes per model; recipes against defects |
| `references/vocabulary.md` | camera, shot, lens, light, color, physics, acting and audio terms |
| `references/models.md` | choosing a model, reading the snapshot, updating the snapshot |
| `references/connector.md` | Higgsfield tools in Claude and in Codex, ready-made workflows, call order |
| `references/quality.md` | checklist before spending, defect diagnosis, looking at the result, score |
| `references/modes.md` | first use; the `follow`, `price` and `ceiling` modes; what no mode changes |
| `references/calibration.md` | only when the operator asks for a blind test with and without the skill; the record for the repository |

## `hfd.py` commands

`validate` · `compile [--text]` · `budget` · `export` · `optics` · `score` · `models [--type|--search|--id]` ·
`models --import ... --out ...` · `prices [--plan|--import]` (and `budget --prices`) · `preferences` · `blind` · `result` (these three belong to the working mode and to
calibration; `scripts/calibrate_claude_code.sh` runs both conditions) · `crop` (writes the commands that cut the
sketch sheet into panels) · `upscale` (enlarges an approved take locally to the delivery size and checks it;
`references/workflow.md` §8) · `compare` (the sheets to judge it by looking; `references/quality.md`) ·
`upscale-page` (its section of the review page, from the reports; `references/preproduction.md`).
`--snapshot <file>` swaps the model snapshot. Output in JSON. Exit code 1: the project has errors, listed in
`errors`. Exit code 2: usage, file or input in the wrong format, with the message in `error`. Warnings do not block,
but must be read.
