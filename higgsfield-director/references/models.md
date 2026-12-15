# Choosing the model

**The source of truth is the live catalog** of the connector (`models_explore`: `recommend` to suggest, `get` for
one model's limits). `data/models.json` is a **dated snapshot** of the same catalog, for working without the connector
and for `hfd.py validate` to check duration, aspect ratio, resolution and audio. When citing a limit, say where it
came from and its date. If the import updates only part of the catalog, each model keeps its own update date; the
file's overall date records when the snapshot was saved. The old-snapshot warning uses the date of the chosen model.

```bash
python3 <skill>/scripts/hfd.py models --type video            # summary of all
python3 <skill>/scripts/hfd.py models --search end_image      # every word must appear in the entry: here, a last frame
python3 <skill>/scripts/hfd.py models --id seedance_2_5       # full entry
```

**Elements and Soul.** Whether a model takes a Soul, the catalog says (a `soul_id` parameter). Whether it takes an
Element, `models_explore` does not say: the snapshot keeps a dated record (`capabilities.elements`), read from the
connector's elements tool description, with each name mapped to a catalog id. `models --id` shows both with their
source; `models --import` keeps the record and names any of its models that left the catalog, which is the cue to
read the elements tools again.

## By need (snapshot of 2026-11-24: 66 video models, 56 image models)

| I need… | Start with | Why |
|---|---|---|
| Shot up to 30 s long | `cinematic_studio_video_4_0`, `seedance_2_5`, `kling4_0`, `magi_2`, `wan3_0` | maximum duration 30 s in the catalog |
| Cinema control (lens, camera, era, light) | `cinematic_studio_video_4_0` | has `camera_model_id`, `camera_lens_id`, `camera_aperture_id`, `era_id`, `genre_id`, `pacing_id`, `light`, `color_palette` |
| Many references (product, identity, style) | `cinematic_studio_video_4_0`, `seedance_2_5` | up to 30 images, 10 videos, 10 audio files (`omni_reference` mode) |
| First **and** last frame | `kling3_0`, `seedance_2_5`, `cinematic_studio_video_4_0` (`omni_reference` mode), `cinematic_studio_video_3_5`, `wan3_0`, `minimax_h3`, `veo3_1_lite`, `gemini_omni_flash_1_2` | `end_image` role in the catalog |
| Several shots in one generation, each with its own prompt and duration | `cinematic_studio_video_3_5` | `multi_shots` and `multi_prompt` (up to 6 shots) in the 2026-11-25 catalog; `kling3_0` is tagged multi-shot and has a per-shot mode on the website (one tutorial, shown), but no control in the connector |
| Native audio and speech | `cinematic_studio_video_4_0`, `seedance_2_5`, `kling3_0` (`sound`), `veo3_1`, `wan3_0` | audio parameter or "audio" tag |
| Edit or extend a video | `cinematic_studio_video_4_0`, `seedance_2_5` (`video_edit`, `video_extension`), `kling4_0` | modes in the catalog |
| Test composition cheaply | on the same model, at the lowest resolution it accepts (quote the test and the final); `seedance_2_5` has `draft` (480p) and `draft_job_id`, which finalizes a draft at a higher resolution within seven days, billed for the draft's whole duration (2026-11-25 catalog). The final repeats the draft's motion; in one run here it also kept the draft's silence although sound was asked, so make the draft with sound when the final needs it | a test on another model does not predict the final result |
| Realistic image of a person/fashion/UGC | `soul_2` | "Realistic UGC, fashion editorial and character" |
| Cinema still / concept art | `soul_cinematic`, `cinematic_studio_image` | "Cinema-grade stills and concept art" |
| Readable text in the image, diagram | `nano_banana_pro`, `ideogram_4_6` | "text and diagrams"; masked editing |
| General image use, GIF/SVG | `gpt_image_2_6` | the connector's default for images |
| Transparent background, PNG | `seedream_5_5` | "optional transparent background" |
| Vector, logo, icon | `recraft_v4_1` | `model_type` for vector |

Price is not stored in this skill: it changes with model, duration, resolution, mode, sound and plan, and over
time. For choosing and planning, use the day's table ([Price of the day](#price-of-the-day)); before generating,
quote the exact request with `estimate_video_cost` / `estimate_image_cost` (costs nothing, returns `quote_ref`).
Never use a remembered number.

## Video generation models in the snapshot (2026-11-24)

| id | name | duration (s) | audio | 1st/last frame | refs | modes |
|---|---|---|---|---|---|---|
| `cinematic_studio_video_4_0` | Cinema Studio 4.0 | 4–30 | yes | 1st+last | audio, image, video | t2v, omni_reference, video_edit, video_extension |
| `cinematic_studio_video_3_5` | Cinematic Studio 3.5 | 4 or more (default 15) | yes (off by default) | 1st+last | audio, image, video | multi-shot (`multi_prompt`), checked live 2026-11-25 |
| `seedance_2_5` | Seedance 2.5 | 4–30 | yes | 1st+last | audio, image, video | t2v, omni_reference, video_edit, video_extension |
| `seedance_2_5_flash` | Seedance 2.5 Flash | 4–30 | yes | 1st+last | audio, image, video | same |
| `seedance_2_0` | Seedance 2.0 | 4–15 | yes | 1st+last | audio, image, video | std, fast |
| `kling4_0` | Kling 4.0 | 3–30 | ? | 1st+last | image, video | text/image/reference-to-video, video-edit |
| `kling_4_0_flash` | Kling 4.0 Flash | 3–20 | ? | 1st | image, video | same |
| `kling3_0` | Kling 3.0 | 3–15 | yes (`sound`) | 1st+last | — | std, pro, 4k (quality) |
| `kling_o3_image_reference` | Kling 3.0 Omni | 3–15 | yes (`sound`) | — | image | std, pro, 4k; multi-shot |
| `veo3_1` | Google Veo 3.1 | 4/6/8 | yes | 1st | — | preview/fast variant |
| `veo3_1_lite` | Google Veo 3.1 Lite | 4/6/8 | yes | 1st+last | — | — |
| `gemini_omni_flash_1_2` | Gemini Omni Flash 1.2 | 3–15 | yes | 1st+last | image, video | t2v, i2v, ref, edit, extend |
| `wan3_0` | Wan 3.0 | up to 30 | yes | 1st+last | audio, image, video | — |
| `wan2_7` | Wan 2.7 | 2–15 | yes | 1st+last | audio | — |
| `minimax_h3` | MiniMax H3 | 4–15 | ? | 1st+last | audio, image, video | — |
| `minimax_hailuo` | MiniMax Hailuo | 6/10 | ? | 1st+last | — | — |
| `magi_2` | MAGI-2 | 4–30 | yes | 1st+last | audio, image, video | — (has `seed`) |
| `flux_3_video` | FLUX 3 Video | 5–20 | yes | 1st+last | image, video | — |
| `grok_video_v15` | Grok Video 1.5 | 2–15 | yes | 1st | audio, image | — |

"?" = the catalog does not show it; check with `models_explore get`. Left out of this table are the tool models
(upscale, background removal, dubbing, lipsync, reframe, Genjutsu, Editing Room…): see `references/connector.md`.

## Warnings as of 2026-11-24

- **Sora 2:** it is not in the Higgsfield catalog; the press (CBS, Axios, 2026-03-24) reported it was discontinued.
- **Veo 3.1 "preview":** Google's documentation says Veo 3.1 Preview was shut down on 2026-10-22; the connector
  still offers the `veo-3-1-preview` variant. Prefer `veo-3-1-fast` or check live.
- **Cinema Studio 3.5:** `prompt_language` defaults to `zh` and `generate_audio` to off (live catalog, 2026-11-25).
- **MiniMax:** there is a third-party report that Hailuo 2.3 became legacy and H3 is the current one (not confirmed).

## Paid upscalers

The snapshot lists Higgsfield's own upscalers: `bytedance_video_upscale` (resolution 1080p, 2k or 4k in the snapshot of
2026-11-24), `video_upscale` and `bytedance_image_upscale`. Check them live (`models_explore get`) and quote each
approved take before planning with one. They are one of the routes `hfd.py budget --routes` compares with generating
at the delivery resolution and with upscaling here, which costs no credits (`references/workflow.md` §8). Test a few
seconds with faces on each candidate upscaler and size before the whole film, and send the upscaler a high-quality
encode: it enlarges compression blocks too (one production, 2026-12-13).

## Validate against the live limits (studio mode, with connector)

Save the `models_explore get` response for the chosen model in a project file and import only that one:
`python3 <skill>/scripts/hfd.py models --import <project>/get.json --out <project>/models.json`. The `get` adds or
updates that model without removing any other. Then use `--snapshot <project>/models.json` in `validate`, `compile`
and `export`: validation then uses today's limits, not those of the snapshot that ships with the skill.

## Update the whole snapshot (when it is more than 30 days old or a cited model is not in it)

1. Call `models_explore` with `action: list`, `type: video`, `limit: 100`; save the JSON response in a file.
   Repeat with `type: image`. (In Claude Code, a large response already comes saved in a file; use that path.)
2. Build the new snapshot **outside the skill folder**, with all lists in the same command:
   `python3 <skill>/scripts/hfd.py models --import video.json image.json --out <project>/models.json`.
   For each imported type, whatever did not come in the list leaves the snapshot; check `removed` in the response
   (a list cut off at 100 items removes models that still exist: import all pages together).
3. Use that snapshot with `--snapshot <project>/models.json` in `validate`, `compile`, `export` and `models`.
4. Updating the snapshot that ships with the skill is work for whoever maintains the repository:
   `--out <clone>/higgsfield-director/data/models.json`, run `python3 -m unittest discover -s <skill>/tests`, review
   the table above if something big changed and commit.

## Price of the day

The price decides which model to use when the operator wants to save or to plan, and it can change any day. So the
skill keeps a table of the day's prices in the project folder, `.higgsfield-director/prices.json`, never in this
repository. The table is read on every day of use and made again when it is not from today:

```bash
python3 <skill>/scripts/hfd.py prices                        # today: true or false; the cheapest per second
python3 <skill>/scripts/hfd.py prices --plan > plan.json     # one request per model and tier, video by default
# send each request to its tool (estimate_video_cost / estimate_image_cost, free) and save the credits
# (credits_exact) in the order of the requests, null where an answer has no price: [15, 35, 80, ...]
python3 <skill>/scripts/hfd.py prices --import credits.json --plan-file plan.json
# or, with the params typed again: --import answers.json with [{"params": {...}, "credits": N}, ...]
python3 <skill>/scripts/hfd.py budget project.json --prices  # a shot with no quote is planned from the table
```

- The default list is what the live catalog recommends today, the connector's shortlist (`purpose`) and the models
  new in the catalog, plus the "start with" models of the table above: one quote per model and price tier (the count
  is in `prices --plan`), for video at 5 s (the nearest option when the model has fixed durations), with sound on
  where the model has it. `--type image` or `--type all` adds the
  image models; `--models a,b` quotes only those, on request.
- Each row keeps the credits and, for video, the credits per second. In the quotes checked on 2026-11-27, 10 s cost
  twice 5 s (Cinema Studio 4.0 and Kling 3.0) and sound off cost the same, so `budget --prices` multiplies the price
  per second by the shot's duration and plans the draft at the model's cheapest tier. Its result says
  `"planning": true`: it is for choosing and planning, not for the ok.
- `budget --prices` refuses a table that is not from today, and a model or tier the table does not have.

### Who makes the quotes

Each quote is a small tool call. In the main conversation, though, the large model writes every request and re-reads
the whole conversation on each turn. Take the cheapest way available:

1. **The script, with no model** ([`scripts/connector.py`](../scripts/README.md#the-connector-script)). It talks to
   the connector's server itself, with the operator's own sign-in, and runs the whole routine: the plan, one quote per
   request, the import.

   ```bash
   python3 <skill>/scripts/connector.py status    # signed in? does the server still have the tools it uses?
   python3 <skill>/scripts/connector.py prices    # in the project folder: the summary and what changed
   ```

   The first time, ask the operator, then run `connector.py login`: the browser opens on Higgsfield's sign-in page
   and the operator signs in and approves, once; the agent types nothing there. The sign-in can do whatever the
   connector can, so it stays on that computer, in a file only the operator can read, and `connector.py logout`
   revokes it. The script itself calls only free tools; any other is refused in code.
2. **A subagent on a small model**, when there is no sign-in and the harness has subagents (in Claude Code, the Agent
   tool with `model: haiku`), with this brief:
   1. In the project folder, run `hfd.py prices --plan > plan.json`.
   2. Call the connector's estimate once per request, with that request's `params` unchanged, all in one message.
      Call no other tool of the connector: no generation, no upload.
   3. Write the credits in the order of the requests, as a JSON list of numbers, `null` where an answer has no
      price, in `credits.json`.
   4. Run `hfd.py prices --import credits.json --plan-file plan.json` and return only its `summary` and `changes`.
3. **The main conversation**, when neither is available.

Measured on 2026-11-27, with that day's 29 quotes, which came back with the same 29 prices each way: the script took
43.2 s and no model at all; the subagent took 23.5 s and 5 turns of the small model, plus one turn of the main
conversation to hand over the brief and one to read the summary; the main conversation alone took two turns of the
large model, which wrote 5,276 units of output and re-read 550,485 of input (the whole conversation, each turn).

### New models

New models come out often. Reading the whole catalog (`models_explore list`, video and image, every page, about 7
pages) costs tens of thousands of units of model input, so it happens once a week or when the operator asks, not every day.
`hfd.py prices` says when the project's catalog is more than 7 days old.

```bash
python3 <skill>/scripts/hfd.py models --import video-1.json video-2.json ... image-1.json ... \
        --snapshot .higgsfield-director/models.json --out .higgsfield-director/models.json   # no --snapshot the first time
```

The result lists the models that appeared (`added`) and disappeared (`removed`). A new model is dated (`added_at`)
and joins the day's price table for its first 30 days, so its price is known the day after it appears. Tell the
operator what is new; then run the commands of the project with `--snapshot .higgsfield-director/models.json`.

