# Changelog

All notable changes to this project are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and versions follow [Semantic Versioning](https://semver.org/).

## Unreleased

### Added

- Lessons from a contest delivery (`lessons-learned/2026-12-contest-delivery-run.md`): one production made with the
  skill, an animated short finished for a contest. 11 generic lessons (watermark, master and mix, texts, vertical
  version and cover, project and wrap-up), with nothing of the production itself; 8 changed the skill through one
  paragraph in `references/workflow.md` §7: the delivery file is checked against the rules before submitting (the
  current organizer's watermark scaled and checked on corner crops, a margin under an inclusive duration limit,
  loudness measured after the limiter, character limits counted by script, the vertical version chosen from the rule's
  wording, the project complete before submitting). The figures stay as records dated 2026-12-18.

- Lessons from a two-minute macro short (`lessons-learned/2026-12-macro-short-run.md`): one production made with the
  skill, from a batch of multi-shot Seedance 2.5 clips to a paid upscale, the project's organization in Higgsfield and a
  key art. 21 generic lessons by stage, with nothing of the production itself; 14 changed the skill: the real cuts of a
  multi-shot clip are measured before the edit, a blocking proxy can pass its shape, start and end frames lock a hard
  shot's framing, `video_edit` changes looks rather than motion, a paid upscale is tested on a few seconds and checked
  frame by frame, a project is kept complete with `attach_project_asset`, one hand sheet per person, and an outside
  image's provenance is read before use. The figures stay as records dated 2026-12-13.

- Lessons from the picture and sound edit of a short (`lessons-learned/2026-12-edit-and-sound-run.md`): one production
  made with the skill, cut, scored and mixed after an AI upscale, and the reviewer's notes on the final cut. 17
  generic lessons (picture, sound, upscale, the final cut's review), each marked measured or said, with nothing of the
  production itself; 3 changed the skill. Lesson 1 (hard blacks at scene breaks) is revised by lesson 10 (a soft
  separator). The levels and the upscaler's hue shift seen there stay as records dated 2026-12-10.

- **Claude's directory gets its own edition: pre-production and budget only** (`directory-edition/`). Claude's plugin
  directory refused 6.5.1 on 2026-12-05 by its policy, with two findings: "AI media generation is the main purpose" and
  "Drafts generation jobs your service renders". The plugin that `tools/build_plugin.py --for claude` (and `--commit`)
  builds is now this edition, named by `directory-edition/listing.json` (`production-planner`, "Production Planner";
  first named `video-preproduction`, "Video Pre-production Director"): brief, stages, script table, shot list and
  coverage, layout and timing, continuity sheet, a budget per stage in the operator's unit with a ceiling and a running
  total, the agent's own tokens, a review page and the production package. It writes no prompt for a media generator,
  generates nothing, runs no job and names no platform; the build stops if one of its texts names a platform the listing
  words flag, or holds anything but Markdown. The skill, the marketplace here and the ZIP for ChatGPT and Codex are
  unchanged. A new name in Claude's directory is a new submission there.

- Lessons from one production made with the skill (`lessons-learned/2026-12-institutional-video-run.md`): a
  narrated vertical video, from character references and keyframes to a free animatic on the narration, Seedance 2.5
  drafts at 480p and the edit. 29 generic lessons by stage (references, keyframes, animatic, clips, edit and sync,
  audio), with nothing of the production itself; 12 changed the skill, the rest are recorded with the reason.

- Lessons from the keyframes of an animated short made with the skill
  (`lessons-learned/2026-12-animated-short-keyframes-run.md`): model sheets, blocking renders, a blind test of four
  image models on the riskiest shot, and keyframes made from a blocking frame and the approved sheets. 32 generic
  lessons by stage, with nothing of the production itself; 11 changed the skill, the rest are recorded with the
  reason. Which model the operator picked, what the models returned and how the connector behaved stay there as
  records dated 2026-12-09.

- Lessons from cutting close-ups out of wide masters (`lessons-learned/2026-12-wide-masters-run.md`): in one
  production, shots generated as wide or medium masters gave the edit its reaction close-ups and follow shots by crop
  and scale, with no new generation. 7 generic lessons, with nothing of the production itself; 4 changed the skill.
  The crop ceiling seen there stays as a record dated 2026-12-10.

### Changed

- **The whole film is planned before the first credit, and every shot is blocked** (`SKILL.md`, "Block the scene
  before generating it" and Workflow step 2; `references/preproduction.md`, new "Before the first credit";
  `blocking-studio/README.md`). The maintainer's rule (2026-12-11): locked script → independent reviews and a
  context-free read of the shot descriptions per script version (stop when two rounds in a row find no story problem)
  → production pack → blocking of every shot, object inserts included → a review page with all blocked shots in film
  order before any quote → sketch storyboard with the blocking frame as image 1 → execution plan in batches → cheap
  proofs of the riskiest shots at their real duration → production. When the chosen video model's `start_image`
  cannot be combined with references (the `medias` note of its `models_explore get`, never a list kept here), the
  blocking reaches the video through the keyframe: the blocking frame is image 1 of the keyframe, the keyframe is the
  start frame, and the blocking's timing becomes the timed beats. Lessons in
  `lessons-learned/2026-12-plan-before-credits.md`.

- **Agents may merge a pull request when the maintainer asks for that specific PR** (`AGENTS.md`, `CONTRIBUTING.md`,
  `CLAUDE.md`). Before, only the maintainer merged. Now the maintainer still merges, or names a PR and asks the agent
  to merge it; the agent merges only that PR, only after every required check passes and the PR has no conflicts,
  with the repository's normal merge method and never an admin override. Pushing to `main`, force-pushing `main` and
  `--no-verify` stay forbidden.

- `references/workflow.md`, "After generation", and `references/preproduction.md`, step 2: coverage from a wide
  master. When the plan chooses it, a shot is generated wide or medium with room around the action and the faces,
  the shot list names the punch-ins each master is framed for, and the tightest planned crop is checked at full size
  on the approved take.
- `SKILL.md`, Delivery, and `references/workflow.md`, new "9. Wrap-up": when the operator approves the final, the
  skill asks whether to clear the residues to free disk space; it lists them with sizes, keeps what was paid for, the
  sources and the scripts, and moves the rest to the system trash, never deleting for good.
- `references/workflow.md`, "After generation": "What the edit cannot fix": a digital zoom enlarges only what the
  take holds, so a distant subject that must be recognized gets its own close-up, and a shot that reads as something
  else can be cut rather than generated again. "When the plan uses it": a destination's rule that seems to rule out a
  route is read at its source, not in a summary, before a paid redo.
- `references/workflow.md`, "After generation": a rule for on-screen titles: footer only, and none where the footer
  carries action, hands, a story object, a screen with text, a key vehicle or an emblem ("better no title than a dirty
  frame"); the font fits the frame's width.
- `lessons-learned/2026-12-institutional-video-run.md`: lessons 30 to 33 (a music batch that returned one id of two,
  voice over the bed measured, on-screen titles, the wrap-up).
- `references/quality.md`, Diagnosis: four new rows (the landmarks of another city when a place is given only by its
  country; an image split into panels by two actions in one frame; a motion the start frame already finished, done
  again in full; a screen showing its content to the camera while its user faces it too). The content-filter row:
  a refused reference (a weapon in the foreground) is dropped and the scene described. The clones row: "no twins, no
  look-alikes" once the defect is seen, and each face checked cropped at full size.
- `references/workflow.md`: the brief asks for a real organization's appearance rules; a person's posture goes in a
  shot's `start` and `end`, which `validate` already compares, and a change of posture the viewer must see goes in one
  shot.
- `references/preproduction.md`: a free animatic of the approved stills on the narration before any video; each
  clip's duration comes from its window, and each cut lands just before the word that names the shot.
- `references/prompt.md` §2: a row "Still from a blocking frame", for a still that must keep a blocking's layout and
  approved characters, a control the operator asks for: the blocking frame first, then each sheet or a crop of its
  views, each with its role; one line per visible block from the legend; the request's style text unchanged; the
  result checked against the frame.
- `references/quality.md`: a check before spending (the blocking render matches the script at the instant each still
  or clip starts) and one after ("Small details in a still", counted on full-resolution crops whose ffmpeg commands
  `hfd.py crop` prints). Diagnosis: six new rows (a sheet's expression that travels with it; a creature without hands
  given arms, or a person's run; a light's colour landing as a surface's own; an attached picture's framing returned
  instead of a new place; invented characters in an empty place; a reference's own set or line-up repeated).
- `references/workflow.md` §4: an Element brings its whole picture, so only a sheet on a plain background becomes
  one; on an image model, an attached top-view map came back as its own framing in one production, and a blocking
  frame from the shot's own camera worked instead.
- `references/modes.md`: when a charge may differ from the quote, check the transaction list entry by entry; the
  balance also moves when another session spends on the same account.
- `references/connector.md`, "The order of calls": `jobs_wait` gives each finished job's `result_url`; the viewer
  (`show_generation_by_ids`) is called where it displays the results, and skipped where it returns text and the
  review page shows the images.
- `blocking-studio/stage/README.md`, "Render it": the output folder must be new or empty, how `--still` names its
  files, and that renders can run at the same time.
- `lessons-learned/tests/to-test.md`: a card, "An attached picture on an image model", and a dated line on "A
  blockout frame to a location still", which stays open. `lessons-learned/2026-11-blockout-to-video.md`, lesson 7:
  seen again on an image model.

## [6.5.1] — 2026-12-05

### Fixed

- **The ZIP for ChatGPT and Codex declares how its MCP server authenticates.** The directory refused the 6.5.0 upload
  with "Declare extensions.com.openai.auth.type for the MCP server". The server entry of the ZIP's `mcp.json` now
  carries `extensions["com.openai"].auth` with the type `none`, since the remote server asks for no credential;
  `tools/build_plugin.py` writes it, and its test expects it.

## [6.5.0] — 2026-12-05

The directory of ChatGPT and Codex still read 6.4.0 as "skills only": it counts only a remote MCP server, and it said
the plugin "does not reference any MCP server" (the local one in its `mcp.json` did not count). This release gives it
one.

### Added

- **A remote MCP server, `remote-mcp/`, on Cloudflare Workers at <https://mcp.niedson.com/mcp>.** The offline tools
  of `hfd.py` that need no file of the user's: `validate`, `compile`, `budget`, `optics`, `score` and `models`. A
  remote server cannot read the user's files, so each tool takes the project or the evaluation as JSON. All are
  read-only, with `structuredContent`; none generates, spends credits, calls another service, asks for a credential
  or keeps what it is sent. MCP over Streamable HTTP, stateless, standard library only, run on Python Workers.
  `GET /.well-known/openai-apps-challenge` answers the directory's domain check with a Worker secret.
  `remote-mcp/build.py` assembles what Cloudflare deploys from the repository as it is (the skill's `hfd.py` and its
  data files), so there is no second copy to keep in step. 11 tests, in CI; one loads the built bundle alone, as the
  Worker does, after removing its data files.
- **The review cases of the plugin for ChatGPT and Codex**, in `.codex-plugin/openai-listing.json`: the five positive
  and three negative cases that directory requires for its first review of a plugin with an MCP server. The build
  copies them into the ZIP's `plugin.json` (`extensions["com.openai"].review.test_cases`, which the dashboard shows
  read-only) and stops when there are not exactly five and three, when a case lacks a required field, or when one
  names a flagged platform. A test of `remote-mcp/` checks that each positive case names a tool of the server and that
  the figures it expects are the ones the server computes.
- `CONTRIBUTING.md`: deploy the remote server again on each release, before the ZIP is uploaded; and the maintainer's
  rule that releases after this one raise only the last number (6.5.1 and on).

### Changed

- **The ZIP for ChatGPT and Codex names the remote server in its `mcp.json`**, at the `mcp_url` of
  `.codex-plugin/openai-listing.json`, instead of the local stdio server: a `streamable-http` entry with the Agent
  Plugins MCP schema, as that directory's documentation gives it. `tools/build_plugin.py` requires an https address
  there. The Claude plugin and the repository's own marketplace are unchanged, and the local `mcp_server.py`
  stays in the skill's scripts.
- `PRIVACY.md`: a section on the remote server (what it receives, what it does, that it keeps nothing and writes no
  log), and Cloudflare among the recipients, as the infrastructure that runs it.

## [6.4.0] — 2026-12-05

### Changed

- **The plugin for ChatGPT and Codex names no other AI assistant, model or platform in any name or description**, the
  maintainer's decision after the directory's finding on 6.2.0. `.codex-plugin/openai-listing.json` holds its own
  name, `ai-video-director`, and the skill's neutral description and labels; `tools/build_plugin.py --for openai`
  applies them: the package name, the skill's folder and frontmatter, `agents/openai.yaml`, the skill name in the
  commands and the agent, and the MCP server's name (which `mcp_server.py` now takes from its folder). The build stops
  if a name or description it writes still holds a word the directory flagged (a dated list, `NOT_IN_LISTING`). The
  skill's own text, the Claude plugin and this repository keep the name `higgsfield-director`. In that directory this
  is a new plugin, since its package name changed.
- `agents/quote-runner.md`: its description no longer names the price table's path.

## [6.3.0] — 2026-12-05

What the directory of ChatGPT and Codex reported on 6.2.0, answered where a package can answer it.

### Changed

- **The privacy policy is a full policy, and a page of the site.** `PRIVACY.md` now opens with the publisher, the
  contact and the date, and has the five parts OpenAI's guideline 4.1 asks for under their own headings: personal data
  collected (none), purposes, recipients, retention and the user's controls; it also says the publisher receives no
  metadata. `tools/build_site.py` publishes it at <https://rniedson.github.io/hfd/privacy/>, and `TERMS.md` at
  <https://rniedson.github.io/hfd/terms/>: plain HTML pages instead of GitHub's file view, which the directory's
  automated assessment could not complete. Both plugin manifests point there.
- **The listing in `.codex-plugin/plugin.json` names no other AI assistant, model or platform**, after the directory's
  finding "The plugin's name or description references another AI assistant, model, or platform": the label is
  "AI Video Director", and the descriptions, keywords and default prompt describe what the plugin does without naming
  a service. The package name stays `higgsfield-director`, and the skill and the Claude listing are unchanged.


## [6.2.0] — 2026-12-05

The plugin gets more than one skill: a local MCP server with the offline tools, four slash commands and an agent, and
the terms of use.

### Added

- **A local MCP server, `scripts/mcp_server.py`.** The offline commands of `hfd.py` (`validate`, `compile`,
  `budget`, `prices`, `models`, `optics`, `score`, `export`) as MCP tools over stdio, standard library only, no
  network. Each call runs `hfd.py` with its arguments as a list; an unknown tool or argument, a wrong type and a value
  that starts with `-` are refused before it runs. The plugin from this repository's marketplace declares it for
  Claude Code (`mcpServers` in `.claude-plugin/plugin.json`) and Codex (`.codex-plugin/mcp.json`); both start it
  (checked with Claude Code 2.1.336 and Codex 0.172.0). The plugin for Claude's directory leaves it out, since that
  directory takes a local server only from a Verified organization; the ZIP for ChatGPT and Codex declares it in the
  root `mcp.json` of the Agent Plugins format. 9 tests (`tests/test_mcp_server.py`).
- **Slash commands** (`commands/`): `plan`, `prompt`, `quote` and `review`, each one a step of the skill, Markdown
  only. **An agent** (`agents/quote-runner.md`): the day's price table on a small model, as `references/models.md`
  describes. Both go into every plugin; Claude's directory validates them with nothing to report.
- **`TERMS.md`:** the terms of use (unofficial project, your account and credits, what not to do, no warranty),
  linked from both READMEs and named as the terms address in both plugin manifests (`termsOfServiceUrl`,
  `termsOfServiceURL`). Claude's plugin leaves it out of its manifest, with the other listing addresses.

### Changed

- **Claude's plugin passes the directory's validation with no warning** (2026-12-05). Its manifest leaves out the
  listing fields the directory warns about (`documentationUrl`, `supportUrl`, `privacyPolicyUrl` and `icon`: the
  submission form asks for them, and the icon is found at `.claude-plugin/icon.png`), and a link to a file it leaves
  out becomes the link's text. Two sentences of `references/models.md` that the directory's check read as a
  credential leaving the machine are worded again: "tokens" of the model become units of input and output, and
  "pass `--snapshot`" becomes "run ... with `--snapshot`".
- **The plugin for Claude's plugin directory is the skill's text only.** That directory accepts no script or program
  from an organization that is not Verified: on 2026-12-05 its check blocked `scripts/calibrate_claude_code.sh`, then
  `scripts/connector.py`, and would have refused `tests/test_hfd.py`. `tools/build_plugin.py --for claude|openai`
  builds per directory: Claude's plugin leaves out `scripts/` and `tests/`, carries only its own manifest, and has its
  icon at `.claude-plugin/icon.png`; links to what it leaves out go to GitHub. The ZIP for ChatGPT and Codex keeps the
  scripts (without the tests and the blind-test runner). Built from this change, Claude's plugin passes the
  directory's validation with warnings only. `SKILL.md` says what to do when `scripts/` is missing: do by hand what a
  step gives to `hfd.py`, say so, and keep every rule.

## [6.1.0] — 2026-12-05

The first version since 6.0.0. Local upscaling of an approved take, the blocking studio's stage, mannequins with
posable procedural hands, characters that carry their Element or Soul, the one-command install, and the plugin:
the manifests, the folder Claude's plugin directory takes, its icon and a privacy page.

### Added

- **The plugin for the two plugin directories.** `tools/build_plugin.py` builds the plugin that Claude's plugin
  directory and the directory ChatGPT and Codex share take: the skill alone, in `skills/higgsfield-director/`, with its
  README at the plugin's root, a manifest for each directory, the icon and `LICENSE`. Claude's manifest is the root
  one without `skills`. The other is `plugin.json`, the Agent Plugins manifest ChatGPT and Codex read, made from
  `.codex-plugin/plugin.json` with its `interface` under `extensions["com.openai"]`. `--out DIR` writes the plugin to
  read or validate; `--commit` makes it the next commit of the local branch `plugin`, which Claude's directory follows,
  and pushes nothing; `--zip FILE` writes the ZIP the other directory takes (the same plugin without
  `.claude-plugin/`; the same checkout gives the same bytes), and uploads nothing. A link follows a file of the skill
  to its place in the plugin, one that leaves the skill's folder becomes the address of the same file on GitHub at the
  version's tag, and the build stops on a link that would leave the plugin or point at nothing. It also stops when the
  two manifests disagree on the name or the version, or when the listing breaks what the directory of ChatGPT and
  Codex asked of a manifest on 2026-12-05 (a dated record; that directory has no validation command). Built from this
  version, the plugin passes `claude plugin validate --profile directory --strict` (Claude Code 2.1.336) with nothing
  to report, and its ZIP installs in Codex 0.172.0 from a local marketplace. A manifest inside `higgsfield-director/`
  would have needed no build, but it makes every linked install load as `higgsfield-director@skills-dir` instead of a
  skill, so the build refuses one there. 36 tests (`tools/tests/test_build_plugin.py`); how it works is in
  `tools/README.md`, and when it runs in *Cut a release* of `CONTRIBUTING.md`.
- **The plugin's listing.** `.claude-plugin/plugin.json` names the label people see (`displayName`), the icon, and the
  documentation, support and privacy addresses. In `.codex-plugin/plugin.json` the `interface` gains the logo and the
  composer icon, the brand colour and the support and privacy addresses, and its `shortDescription` is now
  "AI video director (unofficial)", inside the 30 characters that directory takes. The icon is
  `docs/assets/icon.png`, a 1024 px square rendered from `icon.svg`: the mark of the emblem alone, without the name.
- **`PRIVACY.md`:** what the skill does with data. The project receives nothing (no telemetry, no server of its own);
  requests go to the agent's provider and, on the operator's account, to Higgsfield; the page says what
  `connector.py` connects to, sends and stores, and what the skill writes on the computer. Both READMEs link it.
- **`higgsfield-director/README.md` says what the skill runs, sends and fetches**, script by script, and gives the
  one-line plugin install, the support channels and the licenses. It is the README the plugin directory reads.
- Local upscaling, the last task (#65, closing #58):
  - **`scripts/upscale_bench.py`:** a reproducible benchmark of `hfd.py upscale` on clips drawn by ffmpeg. Each clip
    is made at the delivery size as the truth, then shrunk and compressed like a generated take. The script reports
    time, seconds a frame, peak memory, size, PSNR, SSIM, temporal PSNR and the checks.
  - **"Local upscaling" in README.md and README.pt-BR.md:** what the commands do, with the measurement of 2026-12-01
    on an Apple M1. Lanczos took 0.05 s a frame. The AI took 0.65 to 0.71 s a frame from 480p, 1.27 to 1.29 s from
    720p and 3.7 s from 1080p to 2160p, all checks passing.
  - **Findings, also in `references/quality.md`:** from 480p the AI rewrote digits about 6 px tall, and it erased
    grain.
  - **Pending:** real people and logos, Intel Macs, Linux and Windows.
- `hfd.py upscale-page` (#64): the review page's section for an upscaled take, one HTML file written from the
  reports of `upscale`, `compare` and `budget --routes`, with links relative to the page. It shows:
  - the original and upscaled videos and the comparison sheets;
  - the source and delivery sizes, the backend and model, and the processing time;
  - the checks, and the errors and limitations (a failed upscale shows its error and the fallback "offered, not run");
  - the estimated saving from the quotes and the actual one only from `--spent`, the credits the operator confirms,
    kept apart;
  - the verdict and the approval, `pending` until given, with a verdict refused without the sheets.

  It escapes every text, and rewrites only a page it wrote itself. `references/preproduction.md` (Review page),
  `references/workflow.md` §8 and `SKILL.md` say when to make it.
- `hfd.py compare` (#63): the sheets to judge an upscaled take by looking. It writes the original and each candidate
  (the AI take, a Lanczos version, a native take) side by side at the start, middle and end frames. It adds 1:1
  crops of the regions given with `--crop` (the centre by default) and a flicker sheet of two consecutive frames.
  The original is enlarged by nearest neighbour, so its pixels show. Beside the sheets go `upscale`'s checks against
  the original and two numbers, SSIM and a frame-difference PSNR, flagged as favouring Lanczos. `verdict` stays
  `null`. `references/quality.md` ("An upscaled take") says how to make the sheets, what is a critical or a minor
  defect region by region, and when to reject the enhanced take and keep the original.
- `hfd.py budget --routes` (#62): the routes to the delivery resolution side by side. They are native, low
  resolution plus the AI upscaler here, plus Lanczos, and plus Higgsfield's paid upscaler. Each shows its credits
  from the connector's quotes and what it saves against native, with the local time apart. A missing quote is
  listed as the distinct estimates to ask for, and never guessed. The local time comes only from a measurement on
  the operator's machine: `hfd.py upscale` now reports `seconds_per_frame`. `templates/routes.json` is the starting
  point. `references/workflow.md` §8 places the stage (approved take, then upscaling, then final review), and
  `references/modes.md` says local processing never widens an ok or a ceiling. `references/models.md` lists the
  paid upscalers, and step 6 of `SKILL.md` names the routes.
- `hfd.py upscale` (#61): an approved take enlarged locally to the delivery size (`--target 720p|1080p|1440p|2160p`),
  the aspect ratio kept (a source within 1% of a common ratio is delivered at it exactly; nothing is cropped or
  stretched past 1%). It runs ffmpeg and ffprobe, and `realesrgan-ncnn-vulkan` with `realesr-animevideov3` (#59) when
  installed. With `--backend auto` it falls back to Lanczos and names it as conventional scaling. It copies the audio,
  checks size, frames, rate, duration, audio and its offset against the source before writing the output, and
  reports time, memory and zero credits. It refuses a nonfree ffmpeg, never writes over the input, replaces an
  existing output only with `--force`, installs nothing, and with `--dry-run` prints the plan and runs nothing. When
  the AI upscaler fails, the original is untouched and the Lanczos command is offered. The tests run FFmpeg, which
  CI now installs. `references/workflow.md` §8 and `references/quality.md` say when to use it and how to look at
  the result.
- `THIRD_PARTY_NOTICES.md` (#60): the licences of the local upscaling backend chosen in #59 (Real-ESRGAN NCNN
  Vulkan: BSD-3-Clause, MIT, ncnn's BSD-3-Clause with its zlib and BSD parts, libwebp, stb, MoltenVK's Apache-2.0),
  each linked to its source, and how to install it outside the repository, with the checksum measured on 2026-11-28.
  Flagged for the maintainer: the model weights state no licence of their own, and the Homebrew FFmpeg build is
  GPL-3.0-or-later. Nothing is bundled. README.md and README.pt-BR.md point to it.
- Blocking studio, procedural hands (#44, closed by #56): the human generator's hands are one library that adapts to
  every body (`blocking-studio/human-generator/hands/`). It has the maintainer's 24 poses (Hand DNA v1), three modes
  (articulated bones, a baked preset, simplified meshes) and levels of detail 0 to 4 (332, 70 or 40, 20, 16 and 0
  triangles a hand). A pose solver on level 0's convex pieces keeps the contacts, the joint limits and the fingers out
  of each other, grips adapt to an object's radius, shape and tilt, and the library's fit (`hands/fit.js`, written by
  `tools/fit_hand_poses.mjs`) holds neighbouring bodies on neighbouring thumbs. Orthographic sheets come from
  `tools/hand_sheets.mjs`. What the hands cannot do yet is listed, measured, in the generator's README, and every
  correction the solver makes is reported (`hand-*`). The work-in-progress folder `human-generator/handoff/` is removed:
  its tasks are the issues of the "Procedural hands" milestone.
- Blocking studio, actor palette check (#199): `config/sais/palette_check.mjs` measures the smallest CIEDE2000
  difference between palette colours, with normal vision and with simulated protanopia, deuteranopia and
  tritanopia, and against the HYBRID segment colours, and fails under the palette's own thresholds; `--sheet` writes a
  page of swatches. The palette (version 2) grows from six to twelve colours chosen by search, each with a name the
  legend says ("turquoise", "plum"); version 1's yellow and green were one colour to a protanope.
- Blocking studio, cues on the body (#198): identity bands (head, upper arms, wrists, thighs, ankles), the actor's
  number, large and bold on wide chest and back plates, a face band across the front of the head, a sternum mark, spine dots,
  and optional pivot markers on the surface. `stage/cues.js` builds them from each mannequin's triangles at rest and
  binds each to its bone; they show in IDENTITY and HYBRID only, on the stage and in the viewer; the legend names them.
  `stage.frameFrom` renders an actor alone from the four fixed views and `stage.cuePixels` counts what each cue covers
  there; a browser test in CI checks binding, visibility per mode, the four views and that the cues follow the pose.
- Blocking studio, view modes (#197): NEUTRAL, IDENTITY, ANATOMY and HYBRID paint the same actors, pose and camera
  four ways (the stage's look; each actor's SAIS colour; each vertex's SMRS segment colour; segments with the joints
  in the actor's colour). Picked by the shot's `view` field, `render_shot.mjs --mode`, `?mode=` or the panel's
  selector, on the stage and in the viewer; the legend follows the mode. `stage/modes.js` decides, `stage/paint.js`
  applies. A headless-browser test, in CI, takes a round trip through the four modes and checks that no transform,
  bone or camera value moved, that NEUTRAL wears back its very materials with byte-identical pixels, and that what a
  mode made is disposed of. `stage/browser.mjs` is the Chrome driver `render_shot.mjs` and that test share.
- Blocking studio, actors' identities (SAIS, #196): a shot's actor may carry an `id` (written once, never changed or
  reused), a `group`, `identity` markings (colour, symbol, number; the signature is unique in the shot) and an
  `anatomy`. `config/sais/identity_v1.json` holds the PDF's starting palette (six colours, six symbols).
  `stage/actors.js` identifies, duplicates and removes actors without renumbering anyone; `stage/identify.mjs --write`
  keeps the ids in the file without reformatting it. The stage answers `getActor`, `getPart` (by SMRS segment or
  alias) and `removeActor`, which disposes of what it made for that actor; reloading a shot now disposes of the old
  one's materials and geometries. Tests in CI; the rendered frame is byte-identical to before.
- Blocking studio, SMRS anatomy map (#195): `blocking-studio/config/smrs/humanoid_v1.json` is the only place the
  segment IDs, the bones that move them and their colours live (schema `smrs/1`), with the shoulder as an alias of the
  upper arm, the joints as a colour and the bones that carry no segment. `smrs.js` resolves a bone, a generated piece
  or a material to its segment, with no dependency. Its Node test, in CI, reads both GLBs and five generated characters
  and fails on any vertex, bone or piece without a segment, an unlisted joint piece, a shared colour or bone, or front
  and sides that disagree with the file.
- Blocking studio, semantic references (#194, the diagnosis of milestone 6): `blocking-studio/docs/semantic-references.md`
  maps every proposed SMRS segment to the bones and pieces of both mannequins and of the generator, answers the open
  questions (CHEST is `Spine_03`, ABDOMEN `Spine_01`, SHOULDER has no block of its own), lists the bones that move no
  vertex, measures the front axis (+Z) and the sides (the character's own), and says what the viewer, the stage and
  the generator do with materials and export today. `blocking-studio/tools/inspect_glb.mjs` reads a GLB without
  Three.js and gives those numbers: both mannequins are one skinned mesh with two materials and 100 % rigid
  skinning, so a vertex's bone is its segment.
- `blocking-studio/stage/`: the first stage of the blocking studio. A shot file (`blocking-shot/1`: set blocks,
  mannequins with keyed position, heading and per-bone pose, props that follow a bone, camera keys with lens in mm,
  eases and cuts) plays in the browser with a timeline, frame numbers, a free camera, a PNG of the current frame and
  the colour legend a prompt quotes. `render_shot.mjs` renders it headless (Node 22+, Chrome, ffmpeg; no dependency
  to install) to exact frames, an H.264 MP4 at the shot's fps, `legend.txt` and `report.json`. `shot.js` holds the
  pure functions and `tests/test_shot.mjs` their tests, run in CI. The example shot is `shots/window-point.json`.

- `price-history/chart.svg`: the last weekly record side by side, on the price page. For each model, one bar per
  resolution of a 5 s video, each from zero and with its value; a legend whose blues darken as the resolution grows;
  a title and description for screen readers. `tools/aggregate_prices.py` draws it with the page, and `--check`
  (and so `check_repo.py`) fails when it is out of date; `tools/public_boundary.py` allows exactly that file. The
  week-on-week line still starts with the second record.
- Characters (#115, on the decision of #114: an Element by default): a bible can carry `element_id` (an Element's
  UUID), `soul_id` and `sheet` (the approved character sheet's job). `validate` checks their form and says they are
  not verified offline; `compile` opens a shot with `<<<element_id>>>` and the fixed attributes on a model whose
  snapshot entry has the `elements` capability, and puts a `soul_id` in the parameters on one with `soul`; any other
  model keeps the description word for word. `templates/character.json` is the example. The capabilities themselves
  come with #116.
- Model capabilities for identities (#116): `soul` comes from the catalog (a `soul_id` parameter); `elements` from a
  dated record in the snapshot (`capabilities.elements`, read from the connector's elements tool description on
  2026-11-28), with Kling 3.0 marked as needing a start frame and SVG output as taking no references. `models --id`
  shows each with its source, and `models --import` keeps the record and names its models that left the catalog.
  `validate` errors on a Soul on a model without one, two Souls in one shot, an Element on a model that needs a start
  frame outside `i2v`, and an Element with SVG output; it warns on an Element on a model without Elements and on a
  bible with an `element_id` and no `description`. In `i2v` an Element now goes into the prompt too. A project can
  set `output_format`, sent only to a model with that parameter.
- Coexistence with Higgsfield's official skills ([higgsfield-ai/skills](https://github.com/higgsfield-ai/skills), read
  on 2026-11-28), #121: three rows in "Scope and coexistence" of both READMEs (a Soul or Element inside a planned
  sequence stays here; a Soul trained on its own goes to `higgsfield-soul-id`; one generation with no plan, prompt work
  or quote goes to `higgsfield-generate`) and the same split in the table "Where this skill ends" of `SKILL.md`.
  Measured with the 9 official skills installed in the same project, headless: 9 of 9 requests went to the skill
  named, and this skill trained no Soul (README, "Quality and security"; the requests are scenario 16 of
  `docs/behavior-scenarios.md`). The description in `SKILL.md` is unchanged (1,013 of 1,024 characters): the split
  held without it.
- Plugin manifests (#71): `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json` (marketplace `hfd`) for
  Claude Code, and `.codex-plugin/plugin.json` for Codex, which reads the same marketplace. They point at
  `higgsfield-director/` without moving it; checked with `claude plugin validate` and a test install of each agent in
  a throwaway home. `install.sh --plugin` installs through the agent's own command, from the clone, and refuses a
  plugin beside a link (or a link beside the plugin), and an `hfd` marketplace added from somewhere else.
  `tools/check_repo.py` checks that both manifests carry the latest version in this file (tested in
  `tools/tests/test_plugin_manifests.py`).
- Showcases (#70): a "Showcases" section in both READMEs, after "Why use it", and `docs/showcases/` with a case
  told from its record (the request, the steps and credits, what was learned, what changed in the skill): the price
  check measured in tokens on 2026-11-27. The kung fu case of 2026-11-26 was taken out before the release, on the
  maintainer's decision; the demo itself stays in `docs/demo/`.
- `tools/check_repo.py` checks the language line in the header of both READMEs (the first 40 lines): the current
  language in bold and without a link, and a link to each other README that exists (#68). A new language is one more
  entry in `READMES` and one more file. Tested in `tools/tests/test_readme_languages.py`.
- `install.sh` at the root (#69): one command links the skill. It finds the skill next to itself in a clone, or
  clones the repository into `~/hfd` (or `--dir`) when it runs through `curl | bash`; detects Claude Code and Codex
  on the PATH and asks when both are there; for Claude Code offers the project's `.claude/skills/` or
  `~/.claude/skills/`, for Codex `~/.agents/skills/`; never overwrites an existing link or folder; prints the link
  and how to remove it. Plain bash (it runs on macOS's bash 3.2), with `--dry-run` and `--yes`. Tested in
  `tools/tests/test_install.py`; `tools/check_repo.py` checks that it is executable. Both READMEs' Quick start use it.
- Hands tests (#109): the hand caches' rule is tested. `tests/test_generator.mjs` checks, on a cache of two that is not
  registered, that the entry unused for longest leaves and not the first one set (a read and a second set count as
  uses), and that a bound that is not a whole number of 1 or more is refused. The cache test before
  it read sizes only, so a cache that let the oldest entry go first passed it; this one fails on such a cache.
  `hands/rig.js` makes such a cache with `boundedCache(max)`, which `lruCache(name, max)` now registers.
- `blocking-studio/human-generator/`: a procedural generator of ultra low-poly, articulated mannequins of any age,
  from a newborn to an adult of 100, built from the maintainer's Human DNA v1.0 contract (schema, 52 cases, an adult
  grid of 200 and 14 invalid DNAs, now its test fixtures). One topology at level of detail 1 (412 triangles: 392 for
  the body and 20 for placeholder hands, against a proposed 400) on the mannequins' 23 bones. Age is an axis of its
  own: growing is not scaling (WHO stature medians, a curve per segment and per region), children have a neutral
  figure, adult channels never reach a minor (no bust under 18, figure and fat channels held to part of their range,
  each limit measured on the mesh in the tests), and age is not frailty. The DNA is untrusted input: what is checked
  is what is built, nothing is repaired, and whatever the generator could not use as given comes back in
  `corrections`. Plain JavaScript with no dependency, an editor in one page, and 41 tests in Node (`node --test`).
- `blocking-studio/assets/characters/mannequin-female/`: a female mannequin on the same 23 bones, with the same names,
  as the male one, so a pose or clip made for one fits the other. It is 1.68 m tall and has 6,283 triangles, made from
  four views of the author's turnaround sheet sent to Meshy for 25 credits. `convert_meshy_mannequin.py` now reads
  each character's cut heights from its `cuts.json` (`--cuts`), takes seams that rise toward the back, and can keep
  the side of the chest off the upper arm (`arm_radius`). The new `measure_meshy_model.py` prints what a `cuts.json`
  needs. Both mannequins rebuild byte for byte from their sources.
- `blocking-studio/`: the engine for animated 3D storyboards in Three.js, to plan a video before generating it on
  Higgsfield, so no credits go to a shot that was not thought through. It belongs to the first step of the pipeline,
  pre-production and storyboard. It starts with an articulated male mannequin
  built from four design sheets: a GLB with 23 bones, rigid pieces bound one to a bone, ball joints and 5,630
  triangles, made from a Meshy model with a Blender script that rebuilds it, a second script that renders it piece by
  piece, and a one-page Three.js viewer to pose it. The engine that animates the storyboard comes next.
  `tools/public_boundary.py` accepts the folder and allows still images only in each character's `sheets/` and in
  `blocking-studio/docs/`. The skill still renders no 3D: `SKILL.md` sends a 3D storyboard there, and its frames come
  back as camera or position references.
- `price-history/README.md`, "Before the first record": the prices Higgsfield's blog published on 2026-08-03,
  2026-10-24 and 2026-10-30, next to the same requests quoted through the connector on 2026-11-27. They stay out of
  the chart (10-second website prices, not the weekly 5-second table). Only Kling 4.0 differs, 2.5 credits lower.
- `price-history/`: the connector's quotes, one record a week, so a chart shows how prices move. Each record is the
  day's table from `connector.py prices`, added with `tools/aggregate_prices.py --add`, which refuses a second record
  in the same week and redraws the folder's page: a price index (100 = the first week) and a table of every row by
  week. `check_repo.py` fails when the page is out of date. The record is history: the skill never reads it, and a
  test keeps it that way. The first record is 2026-11-27 (29 video quotes).

- Lessons from batch 4 of Higgsfield's channel (`lessons-learned/2026-11-higgsfield-channel-4.md`): four videos in
  which an AI agent drives the connector. In three of them, the agent asks before spending, but the question carries
  no price; the cheap check is offered but is not the default; and the agent adds camera, light and style the request
  did not have. Three lessons go to the test list.

### Fixed

- `hfd.py`'s header and both READMEs said only `hfd.py upscale` runs other programs; `compare` runs FFmpeg too, since
  it draws its sheets from the videos.
- Blocking studio, browser tests (#223): `stage/browser.mjs` gave Chrome 10 s to open its debugging port, and a busy
  CI runner went past that now and then (four runs on 2026-11-29, each passing on the next run). It now waits up to
  30 s (`CHROME_START_MS`), prints a start slower than 2 s so the margin is measured, and fails at once, naming the
  exit code, when the browser stops before it opens the port. `tests/test_browser.mjs` checks the wait without a
  browser, and CI runs it.
- Blocking studio, render: after a cut that took an actor far away while the camera cut to a view of both places, the
  stage drew the actor's body where it had been, in its old pose, a ghost; a frame depended on the frame drawn before
  it. Three.js culls a skinned mesh by a bounding sphere computed once and then skips its skeleton. The bodies are no
  longer culled. `stage/tests/test_render_browser.mjs`, in CI, renders a frame after a cut on a fresh page and after
  the frame before the cut, on the fixture `tests/fixtures/cut-away.json`, and wants the same pixels.
- Blocking studio, hands (#188): with the hand's controls at their ends (`size` 0, `palm_width` 1, `finger_length` 0,
  `finger_thickness` 1) on a baby, level 1 'readable' drew its index into the palm in a fist, where level 0 is clear:
  0.92 mm on HP04 at 6 months (a `hand-collision`, the character not solved), on HP05, HP14 and HP15 too (up to
  1.34 mm), from the newborn to 24 months. The pad corner of the index tube's mitred joint ring (up to 1.5 times the
  joint's depth on the inside of a bend) went through the palm's front. It now stops where the line from the joint
  meets the palm (`hands/mesh1.js`, `padOutOfPalm`); no hand of the four test bodies moves. A test builds the 24 poses
  at every level on a 6-month body with those controls.
- Blocking studio, hands (#222): level 3 drew HP06's thumb 3.2 to 4.0 mm into the mitten (a `hand-collision`
  `L3_Thumb+L3_Main`) on the presets of 24 to 54 months, both sexes, with no controls and the pose's own grip. Level 3
  draws level 2's thumb, whose base is hidden in level 2's main volume but stood out of the thinner mitten. The base is
  now narrowed about its centre, only as far as it must, until it is inside the mitten (`hands/mesh3.js`,
  `baseInMitten`; to 0.78 of level 2's at the narrowest, said in the diagnostics). Of 756 hands measured (the four test
  bodies, the control sets, the presets 0 to 72 months), 15 move, all HP06 at 18 to 60 months; none of the test
  bodies'. A test builds the 24 poses at levels 1 to 3 on the 36-month presets.
- Blocking studio, hands (#221, #188's thumb row): with a grip radius large for a small hand (`grip_radius_m` 0.02 from
  the newborn to 72 months), or with the whole hand's controls at their ends (with the thumb's on a 6-month body), level
  1 'readable' drew the palm's thenar vertex inside the thumb's tube: `hand-collision` `L1_Palm+L1_Thumb`, 0.30 to
  1.28 mm on 18 hands of #221's two sweeps, where level 0 is clear. The vertex is now moved in, only where it is inside
  the tube and only as far as it must (`hands/mesh1.js`, `thenarOutOfThumb`; `THENAR_LEAN` is unchanged): 22 hands
  move, by 0.04 to 2.51 mm, and none of the tests' sweep or of the presets 0 to 72 months. Level 2's thumb inside the
  finger mass on HP12 with 20 mm at 72 months (3.15 and 3.51 mm, hidden) is recorded as a limit in the README; #222's
  fix cleared #221's level-3 rows. A test builds five of #221's rows.
- Blocking studio, hands (#185): the levels sheet of `tools/hand_sheets.mjs` read levels 2 and 3's jump from level 0
  on level 0's wrist connector: "box 26.6 mm" in every pose, the connector's depth below the pivot, where levels 2 and
  3 draw nothing. The sheet now prints the test's measure (what is drawn above the wrist plane, without the connector;
  `levelJump`, which `tests/test_hands.mjs` imports), with the face that moved most: 5.1 to 20.4 mm for level 2 on its
  six poses. The test already measured so; its bounds (`CONFIGS.jump`) are now regression bounds from the sweep,
  rounded up to the next 0.01 L: level 2 0.19 / 0.11 to 0.16 / 0.08 L (box / centroid), level 3 0.19 / 0.16 to
  0.16 / 0.14, level 1 budget 0.13 / 0.07 to 0.12 / 0.06, readable 0.10 / 0.05 to 0.08 / 0.04.
- Blocking studio, hands (#151, after #178): the thumb's search of the whole range replaced the fit's answer on a tie of
  rank when it was more than 0.5 mm nearer its contact (scaled to the hand); on HP04 on a 12-month hand with
  `finger_length` 0 it took a thumb 1.3 mm off against the fit's 1.6 mm, which drew level 1's thumb 0.45 mm into its
  palm (`hand-collision`, allowed 0.15 mm) and failed #151's test. The gain must now be more than the contact
  tolerance (2 mm on the reference hand); HP06 on a sphere still goes from 24.9 to 4.3 mm off.
- Blocking studio, hands (part of #97): the direct API (`hands/index.js`). `HAND_LEVELS` was not frozen and held the
  validator's mode lists by reference, so `HAND_LEVELS[1].modes.push('articulated')` widened what `validateHands`
  accepts; it is now a frozen copy, as are `BONE_NAMES`, the finger names the validator checks and `rig.FINGERS`.
  `blendHands` threw on a hand with `angles: null` and blended positions of unequal lengths into `NaN`; such pairs
  are refused. `buildHand` at level 4 solved the pose and returned its controls as used on a hand with no vertices (the
  audit measured 499 ms of CPU for HP22, once); it now solves nothing and says each value given as `hand-control-ignored`, with its
  value. Its own arguments take null as the default everywhere, as its comment says (`side`, `pose`, `body.ring`,
  `body.months`, `body.fat` null were refused), and a body key given as `undefined` is the reference's, not a `BODY`
  error.
- Blocking studio, hands (part of #97): the rig. A finger width cut to the room the palm leaves was said only in the
  diagnostics; it is now a `hand-finger-width` correction too (`fingers.<finger>.thickness`, widths in metres: 19.0 to
  18.9 mm for the index at `finger_thickness` 1). The thumb's correction compared the curls of the fingers a tip
  contact moves with 1, not with the library fit's, so HP11 and HP21 said `hand-thumb` with no control where the fit
  holds unchanged; the fit's own curl is now said in the diagnostics only. The fit's miss on the pose's own object no
  longer lets a thumb on another object hold at any miss (HP19 on a 35 mm box, a 6-year-old's hand: 3.96 mm off before,
  within the tolerance now), and after a search of the whole range its answer is taken on a tie of rank when it meets
  the contact more than 0.5 mm nearer (HP06 on a sphere: 24.9 mm off before, 4.3 mm now). `hand-collision-margin`
  gives `asked` and `used` as numbers in metres, like `hand-collision`, not strings in millimetres. `hands/rig.js`
  loads `hands/fit.js` so that a missing file or one that does not parse no longer stops it loading:
  `tools/fit_hand_poses.mjs` can write it again, and a hand that starts from the fit says why it cannot. `hands/fit.js`
  is unchanged: the tool writes the same file.
- Blocking studio, hands (#95): `node tools/fit_hand_poses.mjs --check` and the fit test compare everything the tool
  writes. A `hands/fit.js` whose knot weight, detail, `changed`, authored block, number of movers or keys differ from
  the fresh fit was said to be up to date (largest difference 0), or gave `NaN` with a mover fewer; such a file is now
  out of date (Infinity) whichever fit comes first. Only the thumb, the movers, `miss_m` and `error_m` are measured
  against the bound 1e-4, and the file's text must be the one the tool writes for its own data.
- Blocking studio, hands (#81): a folded finger whose joints all reach their limits before its tip meets the palm (a
  pose object with a straight distal phalanx, the little finger spread away from the hand) was said to rest on the
  palm (`hand-folded`, `used` 3: the search's bound). It is now closed to its limits and said as `hand-joint-limit`,
  `used` the factor at which every joint it curls is at its limit (x1.29 for MCP 70 and PIP 85).
- Blocking studio, hands (#78): a folded finger already in the palm at its fold (a fist's little finger on a body up to
  about two years) was opened to the first contact from the open hand, x0.414 of its fold at birth, then jumped to
  x1.007 at 36 months. It now opens to the last clear curl below its fold, where its tip rests on the palm: x0.976 at
  birth to x1.007 at 36 months, said as `hand-folded`. `hands/fit.js` is refitted (HP23 at 12 and 0 months: the
  thumb on that finger misses it by 5.9 and 6.9 mm on the reference hand's scale, not 29.4 and 34.3), and HP23's
  thumb changes by at most 6.8 degrees between neighbouring ages, not 25.0.
- Hands tests (#98): four checks of `tests/test_hands.mjs` that could not fail now do. Mirroring compares the left
  hand with the right one reflected in x (`[-x, y, z]`, and `[q0, -q1, -q2, q3]` for each bone's rest and bind), not
  with the mirror functions the library itself applies; the age and sex factors are asked to go the way the test's
  name says, not only to match their tables; `rig.satDepth` is checked on two cubes of known overlap and gap; and the
  half-way blend frame is the mean of the two hands to 1e-12 m, or in mode A each bone's rest half-way along the arc.
- Blocking studio, hands (#92): on a tripod (HP12, or a pose object whose contact is `tripod`) the solve's list of
  pairs allowed to touch had the index and middle tips (`'6-9'`), which the solver held to 0.3 mm anyway but which
  gave level 1's drawn index and middle shells the thumb contacts' 2.2 mm: an overlap of the two between 0.3 and 2.2 mm
  on the reference hand was not reported. The entry is gone; that pair is checked against 0.3 mm, the thumb's pairs
  keep 2.2 mm, and the solver's result does not change.
- `.github/workflows/static.yml`, the GitHub Pages deploy, never ran: `paths` and its list were indented under
  `branches`, so the file was not valid YAML and every push to `main` showed a failed run with no job. It now runs on
  pushes that change `website/` or the workflow, with the actions' current major versions (`checkout` v7, as in
  `tests.yml`; `configure-pages` v6; `upload-pages-artifact` v5; `deploy-pages` v5).
- Hands tests (#99): four checks of `tests/test_hands.mjs` on the character now check what their names say. The thigh
  test measures every hand vertex against the Thigh piece's surface (closed at its two rings), not against the thigh
  vertices within 2 cm of its height, and its diagnostic says where the arms' solver opened an arm for a hand. The
  exact-levels test checks the body block the hand is built for against the DNA (age, sex preset, arms' fat, hand
  length against height). The wrist test checks the hand's base ring on the forearm's end and on the pivot for every
  option. The finger-bones test reads all 15 bones a hand and checks twist and spread against the mesh.
- `tools/check_repo.py` rejected `website/index.html` as an unreviewed top-level directory, which failed the "skill
  format and links" job on `main`: `website/` is now a reviewed top-level directory, and both READMEs list it.
- Hands (#75): the drawn-shell check (`hands/shells.js`) read an overlap at the vertices and 8 points an edge, never
  inside a face, so it read 0.18 mm of an overlap of 0.85 mm. It now cuts each edge where it crosses the other shell
  and splits each face until the deepest point is found to within 1e-4 of the shells' extent (about 0.02 mm on
  the reference hand), never deeper than it is. No hand as built reports anything new.
- Hands tests (#100, items 1 to 3): `tests/test_hand_dna.mjs` checks that every coordinate of a half-way blend is the
  mean of the two hands' and that the wrist record's six points are its first six vertices, and that `buildHands`
  returns a refused block's errors as `validateHands` gives them (its comment now says that the pose, controls and
  grip branches of the path mapping are not reached through `buildHands`). The CPU performance test of
  `tests/test_generator.mjs` asserts that every character it timed was built, the hand level 4 pass included, and
  takes the triangle counts it prints from them.
- Blocking studio, editor (#96): `__hg.setHands` with a mirror and the copied side left out threw in the panel
  (`hands.left.grip_radius_m`), did not rebuild, and left every control that refreshes the sliders throwing; a side
  with only a pose showed `NaN mm`, and a block with no mode or level sent no level 1 variant. The page now completes
  a block from `__hg.setHands` or `&hands=` before it keeps it (`editor_hands.js`, tested in `test_hand_dna.mjs`);
  the README describes `__hg`.
- Hands (#94): the `ages` sheet of `tools/hand_sheets.mjs` was never written. Its bodies carried two keys the library
  refuses (`source`, `height`), so no hand was built and the sheet threw; their fat was the arms' fat level, 8 to 14
  times the share the generator gives the hand (0.487 to 0.647 against 0.047 to 0.080). Each hand of the sheet is now
  built on `character.hands.right.body`, the body `generate()` gave it, and the comments of `hands/rig.js` say what
  `body.fat` is.
- Blocking studio, hands (#93): on a wrist ring too deep for its narrower side, level 0's collar cannot hold the
  forearm's end over the wrist's range and nothing said so (`fit.closed` was written and read nowhere). The mesh is
  unchanged; `buildHand` at level 0 now adds a `hand-wrist-open` correction (path `wrist`, `used` how far the ring
  leaves the collar, in metres) only when the ring leaves it, and `generate()` passes it on. Measured on 2026-11-29:
  1.21 mm on a 30/30/30 mm ring, 2.52 mm on 21/30/15; none on the 52 cases or the tests' bodies; on adults with the
  fat all on the arms at `body_fat` 1, 66 of 162 female and 35 of 162 male bodies, by 0.01 to 0.22 mm.
- Blocking studio, hands (#89, the operator's decision there: scan on to the joint limits): a gripping finger that met
  neither the object nor the palm by x3 of its authored curl was posed at x3 (the search's bound) and said to have
  stopped on its joint limits, whether its joints were at them or not. It now curls on until the palm, the object or its real joint
  limits stop it, and `hand-grip` says which. On the reference hand: HP03 on a 20 mm ball, the index and little finger
  stop on the palm (x3.63 and x3.28, not x3 "limits"); on 3 mm the middle finger meets the ball at x3.02; HP15 on a
  3 mm bar leaves the middle and ring fingers at their limits (PIP 110, DIP 85), said at x1.55, not x3.00.
- Blocking studio, hands (#151, the operator's decision there: accept the overlap): a fist's little finger with
  `finger_length` 0 on a newborn or a child of 12 months has its middle phalanx in the palm at every curl, and was
  opened all the way (x0 at birth, x0.184 at 12 months). It now rests its distal phalanx on the palm (x0.921 and
  x0.934), its middle phalanx's overlap with the palm allowed up to 1.3 mm on the reference hand (`FOLDED_OVERLAP_MAX`,
  a proposal) and said as `hand-folded-overlap`: 1.24 and 0.31 mm, measured on the reference hand's scale.
- Blocking studio, hands (#89, the operator's decision there: scan on to the joint limits): a gripping finger that met
  neither the object nor the palm by x3 of its authored curl was posed at x3 (the search's bound) and said to have
  stopped on its joint limits, whether its joints were at them or not. It now curls on until the palm, the object or its real joint
  limits stop it, and `hand-grip` says which. On the reference hand: HP03 on a 20 mm ball, the index and little finger
  stop on the palm (x3.63 and x3.28, not x3 "limits"); on 3 mm the middle finger meets the ball at x3.02; HP15 on a
  3 mm bar leaves the middle and ring fingers at their limits (PIP 110, DIP 85), said at x1.55, not x3.00.
- Blocking studio, hands (#79): the thumb's search reuses what it already worked out (a point already costed, the
  posed piece of a bone the step did not move, the exact check of the same two posed pieces); the separating-axis test
  makes no array an axis and the angles are copied without JSON text. Every solve is the same to the last bit (232
  solves compared: the 24 poses on the four test bodies and three presets, the control sets, four grip blocks) and the
  fit is unchanged. A first solve costs 0.56 to 0.80 times what it did; HP12 on the reference hand 0.30 s, not
  0.43 s. The comment above `HAND_LEVEL` said a new body costs about 15 ms a pose: that is the default pose, and the
  README now gives the first solve of each of the 24 poses (up to 0.3 s on the bodies measured: the contacts the mesh
  cannot quite meet).
- Blocking studio, hands (part of #97): the two hand tools. `tools/hand_sheets.mjs` refused a folder inside the
  repository by `!relative(...).startsWith('..')`, which let a folder named `..sheets` in (it wrote there), and took
  the repository for the first folder up with a `.git`, so from a git worktree kept in the main checkout it wrote into
  that checkout; both are now refused. A hand a sheet could not build was red text in its cell only (one cell of the
  wireframes sheet drew nothing) and a poses sheet that threw was said as `FAILED :`: each is now said on the console
  with its sheet's name, and either makes the exit status 1. `tools/fit_hand_poses.mjs` read only `--check`, so
  `--help`, `-h` or a mistyped `--chek` ran the whole fit and rewrote `hands/fit.js`; `--help` and `-h` now print the
  usage, and any other argument is refused (exit 2) before anything is fitted or written.
- Blocking studio, hands (part of #97): the editor page kept a level 1 variant it does not have when the hands were at
  another level (`?hands={"level":0}&handVariant=foo`, or `__hg.setHands(spec, 'foo')`), because the variant is sent
  to the generator only at level 1; every later change to level 1 or auto was then refused (`ENUM handVariant`) while
  the buttons that set a valid variant are disabled off level 1. The page now refuses such a variant at every level,
  with the generator's own error (`editor_hands.js` `handVariantError`).
- Blocking studio, hands (part of #97): the header of `hands/mesh3.js` said that the depth of level 3's end edge is
  "the mean" of the finger mass's and the back knuckles' (half way), while the code puts it at `SHAPE.depth`, 0.15 of
  the way from the finger mass's end to the knuckles. The header now says what the code does; the mesh is unchanged.
- Blocking studio, hands (#97): the generator. On the maintainer's decision on #97 (option A), a hand control used
  exactly as given is no longer a `hand-control` correction, of the hand or of the character: `corrections` hold only
  what was corrected or limited, as the header of `generator.js` says, and the side's diagnostics say what the
  control did. At hand level 4 each `hand-control-ignored` gives the value given in `asked` (it was null), and a pose
  other than HP01 is one too. `generate()` refuses options that are not a plain object (`TYPE options`): a Map, a Date
  or a class instance was copied to an empty object and built the default hands. A mirror's copied side marks its
  corrections `mirrored_from` the source side, and their detail names the source block.

### Changed

- Blocking studio, hands (#230): level 0's palm takes its thenar's height from a wrist no deeper than 1.08 times the
  reference ring's, scaled to the hand, instead of from the forearm's wrist ring, which grows with the build; it rises
  back toward the forearm's ring only as far as the palm needs to stay convex and to hold the wrist collar. With that,
  HP21's curl cap of x3 is taken: the card is met on the reference hand, the child of 6 and the adult woman (the
  newborn stays 9.9 mm off, and children under about 4.5 years still miss), and `M_H05_C09` -> `M_H05_C10` changes by
  0.98 degrees instead of 33.7 with the cap (9.3 before it). HP21 is no longer named with its own continuity bounds.
  `hands/fit.js` changes for HP21 only. Only bodies whose forearm ring is deeper than that change: none of the tests'
  four bodies, the fit's knots or the age line; the heavy and short adults.
- Blocking studio, hands (#209): HP21's curl cap of x3 stays out, the maintainer's decision of 2026-11-30, and the
  README's limit now says why. Its jump between neighbouring heavy builds comes from the forearm's wrist ring, which
  the palm's base takes and which grows with the build, not from the fat: swapping two bodies' rings swaps their
  thumbs. Three searches and fits were measured and none kept those builds within the 9.3-degree bound (#209's
  comment). How far the ring should shape the palm is #230.
- Validate cheap first, the maintainer's rule of 2026-11-29: before each generation, the skill asks whether to make it
  first on a cheaper model or at a lower resolution, and shows the options for that request by model and resolution
  with their credits (`hfd.py prices` or the connector's free quote). Spend nothing or little to validate; the
  expensive option comes after the cheap result is approved, or when the operator says so. A non-negotiable rule in
  `SKILL.md`, the cost step of its workflow, and a section of `AGENTS.md`.
- Block before generating, the maintainer's rule of 2026-11-29: before an image or a video of a scene is
  generated, the scene is blocked in `blocking-studio/` (gray mannequins and blocks, camera and timing, rendered on
  the machine, no credit), shown to the operator before the quote and sent with the generation as its reference.
  A non-negotiable rule in `SKILL.md`, step 2 of the workflow, step 3 of the pre-production order, and a section of
  `AGENTS.md`. Edits of the operator's own footage, upscales and Soul training need none; without the studio, the
  skill says so and asks.

- Hands (#53, on the maintainer's decisions): contacts the mesh can meet are measured so. The thumb on a folded finger
  (HP07, HP22, HP23) is met when its distal piece touches the middle phalanx it holds; the thumb on the palm (HP24) and
  on the phone's screen (HP19) is measured at 0.85 of its pad (`rig.PAD_POINT`); the tripod's middle fingertip may be
  6 mm farther from the pinch (`rig.TRIPOD_MIDDLE_SLACK`); a knot of the library's fit that misses its contact is
  searched over the whole range too, kept when it meets it (HP06, HP08, HP13); level 1's thenar leans 0.2
  (`mesh1.THENAR_LEAN`, from 0.15), so that no thumb comes back into the palm. On the four test bodies at level 0 the
  hands that miss a contact go from 31 to 13 of 96; HP12's largest change between neighbouring ages from 17.5 to 8.9
  degrees. `hands/fit.js` is written again (HP06, HP07, HP08, HP12, HP13, HP19, HP22, HP23, HP24). What still misses,
  and why, is in the README (HP21, HP04, HP24, HP19); HP21's curl cap of x3 is not taken (heavy builds jump 34 degrees).
- The README, the README.pt-BR and the site open with what the project stands for: "Great productions plan first,
  test small, then spend", the same sentence as the repository's description. The badges now update themselves
  (the latest release instead of a version typed by hand, the last commit, the repository's size) and say what a
  visitor checks first:
  which agents it works with and that it has no dependencies.
- Blocking studio, hands (#165, the maintainer's decision): level 0's wrist collar stands out of the palm wherever the
  forearm's end ring does, and the connector's header in `hands/mesh0.js` and the README's limits now say so, where
  the header said its upper end was inside the palm. The mesh is unchanged. Measured on 2026-11-29: inside on the
  tests' four bodies; on 12 of the 52 cases the upper ring's back edge stands out, by 0.06 to 4.27 mm (EXT_M_H01_C10,
  0.029 of the hand's length), and on 4 of them its palm-side ulnar corner too, by up to 2.45 mm. A test holds it
  under 0.030 of the hand's length (a regression bound) and those three vertices.
- Blocking studio, hands (#76, the maintainer's decision): the README's limits say what the drawn-shell check cannot
  see, a digit drawn under the palm's surface for most of its length, with the numbers measured on #76.
- Hands tests (#106, and the fourth item of #100): the memory test of `tests/test_generator.mjs` reads the same inside
  its file and alone. It empties the hand caches first, compiles the code on 20 bodies, ten times, before the first
  reading, and reads the heap after six collections; its diagnostic says how much of the 8 MB the full hand caches
  take. Without `--expose-gc` it is reported as skipped, not passed, and what it checked then is a test of its own,
  which now also edits a hands record in place (contact, corrections, angles, body) and compares the next character's
  with a copy. `CONTRIBUTING.md` and the generator's README say that the heap test is skipped without the flag.
- Blocking studio, hands (#141, the maintainer's decision on #52): level 1's default hand variant is `readable`
  (70 triangles a hand), not `budget` (40); the character at level of detail 1 has 532 triangles, not 472, and
  its topology version is 3. `handVariant: 'budget'` still gives the 40-triangle hand.
- Hands (#77): two guards of the drawn-shell check (`hands/shells.js`). Inside is where the winding number is above
  0.5 in size, so a shell whose triangles face inward still holds what goes into it; and the palm is read in each
  digit at its own vertices (a corner of the palm inside a digit's root was never seen). Hands as built report nothing
  new: no palm vertex is inside a digit on 468 hands of levels 1 and 2.
- Blocking studio, hands (#142, the maintainer's decision on #52): hand level 3 has a thumb, level 2's tetrahedron,
  so it has 16 triangles and 12 vertices, not 12 and 8, and the character with level 3 hands has 424 triangles. Its
  drawn shells are checked against each other like levels 1 and 2. Its bounding box now stays within 0.167 of the
  hand's length of level 0's, against 0.386 without the thumb.
- Both READMEs are shorter (from about 780 lines to about 130): what the skill does, why, how to install it, what is
  in the repository, and the disclaimer. The rest moved, word for word, to where it belongs: the five examples to
  `docs/examples.md` (the site's Examples page now comes from there), the quality and security results to
  `docs/quality.md`, "Scope and coexistence" to `higgsfield-director/README.md`, and the file tree to
  `docs/README.md`. What already lived elsewhere left the README only: the `hfd.py` reference
  (`scripts/README.md`), choosing a model (`references/models.md`), the token measurement (its showcase), what
  changed in 6.0 and v5 (this changelog, `docs/RC3-EVALUATION.md`) and the roadmap (the issues).
- The repository is now `rniedson/hfd` (it was `rniedson/higgsfield-director-pro-skill`), named after `hfd.py`. GitHub
  redirects the old address, including `git clone`, `fetch` and `push`; the links in the repository use the new one.
  A clone made with the new address is a folder named `hfd`, so the install commands in both READMEs now use
  `R="$PWD/hfd/higgsfield-director"`.
- Blocking studio, hands (#77, the maintainer's decision): the same limits say the check does not report a digit's
  base vertex left outside the palm, which no hand of 468 measured has.
- `references/connector.md`: checking the balance is not quoting; the question that asks for the "ok" states the
  quoted credits.
- `references/quality.md`: for a batch of many similar generations, a few of them come first; the first speaking clip
  is checked for face, voice, eyes, lip sync and pronunciation, and its words against the script, before the rest.

## [6.0.0] — 2026-11-27

Everything is in English now, which breaks the old Portuguese names: they still work through 6.x with a warning,
and every one is in [`docs/MIGRATION-6.md`](docs/MIGRATION-6.md).

### Added

- The day's price table (`hfd.py prices`, `references/models.md`). On each day of use, or on request, the agent asks
  the connector for free quotes of the models the live catalog recommends (its shortlist and the models new in it)
  and of the skill's starting list, one per model and price tier (video by default; images on request), and imports them into `.higgsfield-director/prices.json` in the project folder, never into this
  repository. The import says what changed since the previous table, or that nothing did. `budget --prices` plans
  the shots without a quote from today's table (price per second times the duration, the draft at the model's
  cheapest tier) and marks the result `"planning": true`; the ok still waits for the exact quote.
- `scripts/connector.py`: the day's quotes with no model. It talks to the Higgsfield connector's server itself, on
  the operator's own sign-in (`login`, once, in the browser; kept in `~/.config/higgsfield-director/`, readable by the
  operator alone; `logout` revokes it), plans, quotes and imports with `hfd.py`, and calls only free tools, refusing
  any other in code. On 2026-11-27 it made that day's 29 quotes in 43.2 s and brought the same 29 prices. 7 tests,
  with no network.
- The day's quotes can go to a subagent on a small model (`references/models.md`, "Who makes the quotes"), which
  types only the credits: `prices --import credits.json --plan-file plan.json` matches them to the saved plan.
- New models: `models --import` dates each model that was not in the previous snapshot (`added_at`), lists the
  models that appeared and disappeared, or says that none did, and a new model joins the day's price table for 30
  days. `hfd.py prices` says when the project's catalog is more than 7 days old.
- A rule for every contributor and agent (`AGENTS.md`, `CONTRIBUTING.md`): question every piece of hard-coded data;
  what can go stale becomes a routine that refreshes it and reports what changed.
- A second rule (`AGENTS.md`, `CONTRIBUTING.md`): what a script can do, a script does, so that the agent spends no
  tokens on it.
- Tests: the made-up prices are now 0 or at least 1000 credits, so that none can pass for a model's price, and a test
  keeps it so. They used to copy that day's real quotes (15, 35, 80, 12.5).
- A guide in each main folder (`higgsfield-director/` and its `references/`, `scripts/`, `templates/`, `data/` and
  `tests/`; `docs/`, `tools/`, `examples/`): what the folder is for, with a diagram and, where it helps, pictures.
  The skill never loads them; `check_repo.py` and the public boundary allow a `README.md` there.
- Illustrated lessons: six side-by-side images from the blind rounds (the version made with the skill beside the one
  made without it, at the same instants) and a card per illustrated lesson in `lessons-learned/2026-11-own-runs.md`;
  the folder's README traces a lesson's life in a diagram.
- A demo in the README: a 10 s kung fu fight between the maintainer's own character and a robot clone of himself,
  made one step at a time (four stills, a draft, the 1080p final), with how it was made, the prompt and the sound in
  `docs/demo/`. `tools/public_boundary.py` allows exactly those three media files, by the maintainer's decision.
  The video plays in the page from a GitHub attachment of the same file; a link to the `.mp4` in the repository
  only opened a download.

- `references/preproduction.md`: the sketch storyboard in two phases, tested once. Phase A draws every shot in one
  sheet with the cheapest image model (same drawing inside the sheet, but count and order are not obeyed); phase B
  crops each panel and uses it as the reference for its own frame in a cheap model that accepts references (same
  figures in every frame, each frame redone alone). Drawing rules: block figures, a face only when the expression
  matters, one identifying trait and the same shape description in every frame, stated scale, only who is in the
  frame, no numbers in the prompt, camera notes on the sheet instead of the prompt. Token-saving rules for the phase.
  The displayed quote can be rounded; the charge was `credits_exact`.
- `hfd.py crop <sheet> <folder> name:x0,y0,x1,y1 ...` writes the ffmpeg commands that crop a sketch sheet into
  frames, from boxes noted while looking at the sheet; it runs nothing and never overwrites. 4 new tests.
- Lessons from a 16-piece generated test, written as general rules: recipes for crowds, hands of two people, the
  final state, emotional gestures, official symbols and branded objects (`references/prompt.md`); a plausibility
  check before spending, two new diagnoses and three free checks after generation: speech by local transcription,
  loops by SSIM, and the model that actually ran (`references/quality.md`); the one-model, one-mode-per-project
  limit (`references/workflow.md`).
- Lessons from a blind with/without comparison (6 generated shots, scored by a blind judge and voted on by a person
  who did not know which was which): one moment of impact per ad shot, with sound tied to it; the end framing of the
  camera move must contain the final state; a product reference image before any multi-shot product work; generated
  audio comes out quiet, so normalize it in post. Four recipes in `references/prompt.md`, three checks and four
  diagnoses in `references/quality.md`, and the product-ad outline in `references/workflow.md`.
- READMEs: a "With and without the skill" section, with what was measured (18 automated sessions and one blind
  generated round). The round was a tie, and the blind human vote went to the version made without the skill.
- `models --import` accepts a single-model `get` response and merges it without removing other models.
- The 20 visual styles of the illustrated manual, with their descriptors, in `references/vocabulary.md`.
- Working modes (`references/modes.md`, `hfd.py preferences`). On first use in a project the skill asks whether the
  operator wants to approve every step (`follow`), see only the total price (`price`), or give a spending ceiling
  for the session in the conversation (`ceiling`). The preference file stores how to work, never how much to spend:
  `hfd.py` rejects any other field, and the cost protocol in `references/connector.md` covers the ceiling.
- Blind calibration with and without the skill (`references/calibration.md`). `scripts/calibrate_claude_code.sh` runs
  both conditions in fresh Claude Code sessions with generation blocked. `hfd.py blind` checks that both ask for the
  same format, draws X and Y and, separately, which one is shown first, and writes the key (mode 600) without showing
  it. `hfd.py result` turns the vote into an allowlisted record.
- `calibration/` with the first three records, `tools/aggregate_calibration.py`, and a calibration scoreboard in both
  READMEs. `tools/check_repo.py` checks every record against the allowlist and fails when the scoreboard is stale.
  CONTRIBUTING explains how to send a record.
- Storyboard before video in studio mode (`references/workflow.md`, `SKILL.md`): one still per shot, approved before
  any video is generated. Not yet measured blind.
- READMEs: the rematch after the fixes (2 rounds, 152 credits). The blind vote and the blind judge both chose the
  version with the skill in both rounds; the voter noted that it was also shown first both times.
- 21 tests.
- A price is never written in the repository. The templates carry no `test_cost` or `final_cost`, and the READMEs no
  table of quotes: prices change at any time, so the agent quotes each step with the connector and `budget` refuses a
  shot without a price.
- `hfd.py` warns when a resolution cannot be sent (the model has no resolution parameter, or is not in the snapshot)
  and when image mode drops `action`, `micro_action`, `secondary` or `final`; it stops on edit or extend with a model
  that has no such mode, on edit without a `target`, on an unknown score criterion, and on a calibration record whose
  date does not exist.
- Usage errors come out as JSON with exit 2, like every other error.
- 53 skill tests (one per mutant that lived through the suite, one per defect a review reproduced) and 10 tests of the
  public boundary, one per hole a review found.

### Changed

- The example references moved from `higgsfield-director/examples/references/` to `examples/references/`, at the
  root, where new users see them first. The skill points to them beside its own folder, or online.
- The skill's work is now the process, not a better prompt. After five blind rounds, where what the skill added to
  the prompts took away the naturalness the models give a plain request, the prompt is the request as asked: every
  fact and every limit, with no camera, lens, light, style or recipe the request did not ask for;
  `references/prompt.md` comes in only on request or to fix a defect a preview showed. Before each expensive step
  the skill shows a cheaper one (the plan in words, one still per shot, one test shot at the lowest resolution, then
  the rest), each quoted and approved, and after each generation it shows what it cost and the running total, in
  every mode. The first-use question asks only the working mode; a blind test runs only when the operator asks. The
  READMEs no longer report the blind rounds: their records and the scoreboard moved to `calibration/README.md`,
  which `tools/aggregate_calibration.py` now builds. A new behavior scenario, and scenario 13 no longer asks for a
  documentary register.
- Calibration: a fifth blind round, on two new requests (a bakery commercial, a fishing teaser), with
  `5.1.0+0f8bcfb`. The person chose the version without the skill in 2 of 2; in round 1 the blind vote was for the
  skill and changed after the key showed a shop sign with a name the request had ruled out. What changed because of
  it: the request's own limits (no text, no brand, nobody real) go into every image and video prompt in plain words,
  naming the surfaces that stay blank, with a behavior scenario. The other differences of the round (studio
  references with tidy clothes, an arrival the model skipped) are lessons only, not rules.
- Calibration: a fourth blind round ran the same two requests again with the fix below (`5.1.0+0717197`), with new
  videos on both sides. The person chose the version with the skill in 2 of 2 ("could pass for real footage"); the
  blind judge's score chose the other in both, so it is now a second opinion only. The READMEs' lead starts there.
- Calibration: a third blind round with the current skill (`5.1.0+7b60cfa`), on two request types not measured
  before (a fight scene, a corporate video). The person chose the version without the skill in 2 of 2; the blind
  judge chose the version with it in both. The READMEs' lead now says so. What changed because of it: a recipe
  against a defect goes in after the defect is seen, not into every prompt; a shot of 8 s or more is written in
  timed beats up to its end; each person in frame gets a line of their own, and a group bible holds only what the
  members share; a piece about real life keeps a documentary register and the place's own sound, without interface
  chimes or a line nobody asked for; the blind judge's score is a second opinion. Two new behavior scenarios.
- The READMEs' results start from where the skill stands: the latest blind rounds (2 of 2 with the skill) first; the
  first round kept as it came out, now with its skill version; and what changed since, which no blind round has
  measured yet. `references/calibration.md` says what is not a round (a video the voter has seen, one side only,
  post-production on one side). `references/models.md`: a Seedance 2.5 final made from a draft repeats the draft's
  motion and, in one run, kept its silence; new `lessons-learned/2026-11-own-runs.md`.
- Lessons from Higgsfield's official skills repository, checked against the connector's live catalog: the list of
  connector workflows (34, with `musical-cards`, `video-redub`, `playable` and `playable-ad`); `draw_to_video` for
  marking a change on a frame of the footage; the first citation form the connector's catalog writes (`@Audio 1`,
  Seed Audio only); the brief asks who appears; frozen frames found with `freezedetect`; uneven frames for a loop.
  The repository check fails on a references file that `SKILL.md` never cites. New `docs/behavior-scenarios.md`.
  The connector's `character-sheet` and `narration` workflows, read in full: how a sheet is built and approved, and
  the narration rules that hold for any recorded line; `get_preset_instructions` loads a workflow when loading it by
  name fails.
- Public/private boundary: production files stay in their own project; the repository check and CI reject personal
  directories, review pages, working media and machine-specific paths. Contributions use an updated topic branch
  and PR; direct pushes to `main` are forbidden, and only the maintainer merges through GitHub.
- `SKILL.md` no longer carries the repository's commit and pull-request rules: it is loaded in every project that
  uses the skill, and those rules serve only who changes this repository. They stay in `AGENTS.md`, `CLAUDE.md`,
  `CONTRIBUTING.md` and the pull-request template.
- **Breaking: everything in the repository is in English.** `SKILL.md`, the references, the docs, `hfd.py`
  (commands, options, JSON fields and values, messages), the templates, the tests, the tools and the calibration
  records now use English names, and the reference files, templates, data files, tools and the calibration folder were
  renamed. The skill still answers each person in their own language. `README.pt-BR.md` stays as the Portuguese
  translation of the README. The Portuguese commands, options and fields keep working for one version with a warning
  that names the new one, and will be removed in 7.0. Every old name and its new one is in `docs/MIGRATION-6.md`.
- `CONTRIBUTING.md` states the rule: files, file names, code, commits and pull requests in English; issues may be in
  English or Portuguese.
- Lessons from the twelve most-viewed tutorials on Higgsfield's YouTube channel, recorded in `lessons-learned/` with
  the video, the minute and where each one went: one face per reference sheet, a top-view layout map for positions,
  a new reference for a change of state, show instead of describe, named gestures, extras without clones, shot and
  reverse shot, the previous clip as a video reference, edits of the operator's own footage (`video_edit`), a 3D
  blocking render as a camera reference, coverage and attempts in the plan, and one short note per defect. A cut
  written on purpose inside a shot is allowed after a test; one camera movement per shot stays.
- A second batch from the channel (ten more tutorials), in `lessons-learned/2026-11-higgsfield-channel-2.md`: a
  continuous action written as one continuous motion, since timed beats made the model cut; Cinema Studio 3.5's
  multi-shot control and its defaults; start and end frames for a change inside a shot; any good frame as the next
  start; rewriting instead of piling up patches; no repeated description of a referenced subject; the camera anchored
  to the set; clean, three-quarter locations built for the action; one change per image edit; a face fixed on the
  sheet; a free check for duplicated frames. Five more are marked as things to test.
- Three example references in `higgsfield-director/examples/references/` (a character sheet, a location in two
  views, a set detail), with the prompts that made them, shown in both READMEs; the boundary check accepts still
  images in that folder.
- The second part of batch 3 of the channel's lessons (videos 36 to 43, and 19): a reference's line also says what
  it does not bring, with an override when the scene differs; the parameters that came back are compared with the
  plan; dialogue from recordings passed as audio references (to test); when to use a blocking render and how to frame
  it; what no reference shows, the model invents; a grabbed frame carries its take's defects; one sheet per state;
  where to split a long piece; a whip pan with a length (to test); the sheet's light. How references are cited on
  the website (`<<<image_1>>>`) and in the help center (`@Image 1`) is recorded, the connector's form not confirmed.
  Six new entries in `lessons-learned/tests/to-test.md`.
- A closer reproduction of the timed-beats lesson (Seedance 2.0, three references, the tutorial's prompt
  structure, 21:9, 15 s): 0 of 4 cut, 0 of 7 with the first test, so timed beats are one suspect among others.
  Cut detection gains a positive control and a spike measure, because scene detection missed a hard cut between
  two similar dark shots even at 0.15. A location reference covers every side the camera faces: a wall that no
  reference showed got an invented window in four of four attempts.
- A third batch of lessons from Higgsfield's channel, part 1 (videos 24 to 35), read for what the screen shows.
  Each reference now says what it brings and what stays out; a small critical detail goes in words even when the
  reference shows it (to test); approved sheets can become Elements (not on Seedance 2.5); layout maps carry
  distances and orientation; a defect that repeats in every attempt is looked for in the references first; filmed
  footage as a motion reference and a measure instead of an adjective (both to test); real footage edited in pieces
  of at least 4 s; locked parts in an image edit; Kling 3.0's per-shot mode exists on the website only. Six new
  entries in `lessons-learned/tests/to-test.md`.
- Reproduction cards in `lessons-learned/tests/`: what each testable lesson's source showed (model, mode, references,
  prompt structure, attempts), how to run the test, the difference from the original, and the result. The first test
  (timed beats, Seedance 2.5) did not reproduce the cut in a simpler form, so timed beats became the first suspect
  for an unwanted cut rather than a rule. A content-filter refusal now tells two cases apart: every attempt refused
  points to the text; one refusal among passes (one of two identical requests here, refunded) is retried once. Every source time in the lessons links to that second of the video. The boundary check accepts
  still frame sheets under `lessons-learned/tests/`.
- The unofficial status is now stated in more places: a notice and a badge at the top of both READMEs, a
  *Disclaimer* / *Aviso* section, a note in the quick start that the connector is Higgsfield's own, a line in
  `SKILL.md` telling the agent not to present itself as Higgsfield or its support, and notes in the illustrated
  manual, `agents/openai.yaml`, `hfd.py`, `CONTRIBUTING.md` and `SECURITY.md`.
- `AGENTS.md` and `CLAUDE.md` state the rule for every coding agent: every change goes through a pull request,
  nobody pushes to `main`, and the maintainer merges. `CONTRIBUTING.md` says the same.
- The flow has a cheap pre-production step before the storyboard: idea, script draft as a table, sketch storyboard,
  refinement, a script locked by the operator, and then the question of where to make the audio (the connector, a
  service the operator already uses, a recorded voice, a free local voice for drafts, or none).
- Work with a sketch storyboard, a storyboard or generated images keeps a local `review.html` that shows each
  frame, its cost and the decision on it, and is opened for the director after every update (step 9 of
  `SKILL.md`, a non-negotiable rule, and *Review page* in `references/preproduction.md`). The page lives in the
  operator's project folder, not in this repository.
- `references/quality.md`: unrequested cuts inside a shot were seen in 3 of 11 shots of 4 to 5 s on Cinema Studio
  4.0, near the 2 s mark, and the scene detector at 0.3 missed one cut, so also look at a contact sheet; new row for an
  accessory from the bible that disappears.
- The skill starts from the connector's live list of workflows (`get_workflow_instructions` with no argument). The
  table in `references/connector.md` is now an offline snapshot, updated with the workflows added since
  (`video-editing`, `katana`, `angles-hf`, `lighting-hf`, `grade-hf`, `narration`, `musical-cards`).
- `references/connector.md` states where the skill works: the connector has no workflow for multi-shot cinematic
  generation and sends it to ordinary generation, which the skill plans, checks and gates.
- In studio mode, the chosen model's live limits (`models_explore get`) go into the project's snapshot and are used
  for validation.
- `references/models.md` no longer stores prices: always quote.
- The tests and the offline workflow snapshot are dated 24/11/2026, Brasília time (they had been written as 25/11).
- The offline workflow table in `references/connector.md` is refreshed (34 workflows by 2026-11-25; adds
  `website-builder-flow`, `short-drama`, `shorts-studio`, `reel-effects`, `manga-engine`, `layer-reveal-hf`,
  `property-studio`, `autobadge`, `color-grade`), and it covers presets, desktop-app commands that install a local
  MCP server (operator approval first) and rented GPUs (billed while running).
- The READMEs now mark the local Codex workflow as tested: the skill tests, the public/private boundary tests, the
  repository check, project validation and 3-shot compilation passed there on 2026-11-25. Authenticated Higgsfield
  quoting and generation from Codex remain untested.
- The READMEs record two more routing rounds (14/14 each, 42/42 in total) and a text-only pilot with and without
  the skill.

### Fixed

- `compile` keeps the project subject when a shot's entity has no description, no longer turns audio on for an
  empty `sound` or dialogue line, and keeps the capitals of a first word such as iPhone or eBay.
- `blind` compares every format and price field the compiler sends (`quality`, `mode`, `sound` too), and refuses a
  round folder that already holds the key under its old name.
- Two camera moves joined by "and" warn as simultaneous, also when a later phase follows.
- The preferences file refuses a `calibrate` or `updated_at` that is not one of the allowed values, not only an
  unknown key.
- `budget` totals add up to the figures it shows (the total is the base plus the rounded reserve); `optics` computes
  the frame width with the same thin lens as the focus range; an import of one model keeps the snapshot's oldest
  date in its header.
- `python3 tests/test_hfd.py` run directly used to skip the 4 crop tests: `unittest.main()` sat in the middle of the
  file.
- The public boundary knows media by its first bytes (a video renamed `.jpg` or saved with no extension), refuses a
  symbolic link, follows git (an ignored `.DS_Store` no longer fails the check; a `node_modules` below the top is no
  longer skipped), reads every file's text and a binary file's metadata for machine paths, catches more forms of
  them, and catches project folders in Portuguese and inside longer names.
- `check_repo.py` checks the links and anchors of every published Markdown file (14 had been left out), reads more
  link forms and refuses a link that leaves the repository or differs in case; the language check reads more text
  files and no longer flags loanwords such as café.
- `scripts/calibrate_claude_code.sh` runs each session with `--permission-mode dontAsk` in its own new folder, lets
  the session with the skill run only the skill's helper, finds a user-wide install in more places, and exits 1 when
  a condition wrote no `params.json`.
- Docs that had drifted from the code: how a bible's description enters an image-to-video prompt, a fixed attribute
  versus `approved_changes`, `export` writing subtitles only when there is dialogue, where an import writes, the
  search for first-and-last-frame models, the v5.1.0 figures, the recipe count, and the old Portuguese file names
  still used as link labels.

## [5.1.0] — 2026-11-24

### Fixed

- `hfd.py` no longer crashes with a traceback and exit code 1 on malformed input. A type check now runs before the
  rules and reports the problem in `errors`, with exit code 1. Anything unexpected exits with code 2 and
  `{"error": ...}`; set `HFD_DEBUG=1` to see the traceback.
- `models --import` no longer writes inside the skill folder. It requires `--out`, accepts several lists at
  once, and removes models that left the catalog, reported as `removed`.
- `budget` rounds subtotals and the base to 2 decimals. It also warns when a shot's own `attempts` overrides
  `--attempts`.
- `export` gives each line of dialogue in a shot its own subtitle, split by word count. They used to share one
  time range.

### Added

- `--snapshot <file>` on `validate`, `compile`, `export` and `models`, to use another model snapshot.
- CI on GitHub Actions: the tests on Python 3.9 to 3.13, plus `tools/check_repo.py`, which checks the skill
  frontmatter as YAML, every JSON file, and the links and anchors of the Markdown files.
- 9 tests (50 in total). Each one fails on the previous code.
- CHANGELOG, CONTRIBUTING, SECURITY, and issue and pull request templates.

### Changed

- `SKILL.md` and `references/workflow.md` no longer name private skills. Other tools are described by what they do.
- The skill `description` is in English, and the skill replies in the operator's language. Prompts are still
  written in English; the body of `SKILL.md` and the references stay in Portuguese for now.
- The `description` names no private projects. It excludes 3D-rendered or code-animated video, editing recorded
  footage, videos built from HTML pages or slides, voice and music, and publishing.
- The manual's 185 images and the emblem are licensed under CC BY-SA 4.0 by the rights holder, the same license as
  the manual's text. The v4.1 package had marked them private.
- `docs/manual/visual/README.md` describes the 185 images. The v4.1 production notes are gone, and `external.json`
  and `protocol.md` were removed.

## [5.0.0] — 2026-11-24

Rewrite of the v4.1 RC3/RC4 package (generated in ChatGPT) for Claude Code and Codex.
Evaluation of the old package: [docs/RC3-EVALUATION.md](docs/RC3-EVALUATION.md).

- A lean skill: `SKILL.md` of 91 lines plus 6 references read on demand, replacing 328 files and 116 "commands".
- One `hfd.py` that uses only the Python standard library, replacing 3 compilers, 2 optics modules and 3 budget
  modules.
- Model limits come from a dated snapshot of 122 models taken from the connector's catalog, which can be refreshed.
- The camera check understands negation and phases, and it warns instead of blocking.
- Generation goes through the official Higgsfield MCP, only after the cost is shown and the operator says "ok".
- The trigger is tied to *AI-generated* video and to Higgsfield, with named exclusions.
- 41 tests with no dependencies; 4 planted defects, 4 caught.
- An illustrated manual: 11 parts, 185 schematic images.

## Earlier editions

Generated in ChatGPT and kept out of this repository.

| Version | Focus |
|---|---|
| v1.0 | cinema skill and prompt vocabulary |
| v2.0 – v2.1 | structured production, catalogs, quality rules, schematic references |
| v3.0 | cinematic intelligence, experiments, offline labs |
| v4.0 | master modules and illustrated manual |
| v4.1 RC1 – RC4 | packaging, hardening, public/private split, AAA illustrated README |

[6.5.1]: https://github.com/rniedson/hfd/compare/v6.5.0...v6.5.1
[6.5.0]: https://github.com/rniedson/hfd/compare/v6.4.0...v6.5.0
[6.4.0]: https://github.com/rniedson/hfd/compare/v6.3.0...v6.4.0
[6.3.0]: https://github.com/rniedson/hfd/compare/v6.2.0...v6.3.0
[6.2.0]: https://github.com/rniedson/hfd/compare/v6.1.0...v6.2.0
[6.1.0]: https://github.com/rniedson/hfd/compare/v6.0.0...v6.1.0
[6.0.0]: https://github.com/rniedson/hfd/compare/v5.1.0...v6.0.0
[5.1.0]: https://github.com/rniedson/hfd/compare/v5.0.0...v5.1.0
[5.0.0]: https://github.com/rniedson/hfd/tree/v5.0.0
