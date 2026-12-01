# Documentation: `docs/`

Everything here is for people. The skill never loads this folder: what the agent reads is in
[`higgsfield-director/`](../higgsfield-director/README.md).

```mermaid
flowchart TD
    N([New here]) --> DE[demo/<br/>a 10 s shot, step by step]
    N --> MA[manual/<br/>the illustrated manual]
    MA --> V[manual/visual/<br/>65 images · 100 optical studies · 20 styles]
    C([Contributing]) --> BS[behavior-scenarios.md<br/>15 requests and how to score the answer]
    U([Upgrading]) --> MI[MIGRATION-6.md<br/>old names → new names]
    H([History]) --> RC[RC3-EVALUATION.md<br/>what v5 kept from v4.1]
    A[assets/<br/>emblem · social preview] -.-> MA
```

| Path | What it is | Read it when |
|---|---|---|
| [demo/](demo/README.md) | a 10 s kung fu fight, made one step at a time, with each step's credits, the prompt and the sound | you want to see the process on a real shot |
| [manual/](manual/README.md) | the illustrated direction manual: 11 parts, from camera to production | you want to see what a camera move, a lens or a light does |
| [manual/visual/](manual/visual/README.md) | the manual's images, indexed with their rights: 65 images and animations, 100 optical studies, 20 style cards | you need one image, or its rights |
| [behavior-scenarios.md](behavior-scenarios.md) | 15 requests, what the skill must do with each, and how to score the answer | you changed the skill and want to check its behavior |
| [MIGRATION-6.md](MIGRATION-6.md) | the commands, fields and files renamed when the skill moved to English in 6.0 | you have projects or records from before 6.0 |
| [RC3-EVALUATION.md](RC3-EVALUATION.md) | the measured evaluation of the v4.1 RC3/RC4 package made with ChatGPT, and what v5 kept from it | you want to know where a part of the skill came from |
| [assets/](assets/) | the emblem and the image GitHub shows when the repository is shared | — |

## A look inside

| | | | |
|:---:|:---:|:---:|:---:|
| <a href="demo/README.md"><img src="demo/kung-fu-vs-robot-clone.jpg" width="200" alt="The demo's poster"></a><br>**The demo** | <a href="manual/README.md"><img src="manual/visual/assets/GIF001.gif" width="200" alt="Dolly in"></a><br>**Camera: dolly in** | <a href="manual/README.md"><img src="manual/visual/assets/LGT002.png" width="200" alt="Side light on a sphere"></a><br>**Light: side light** | <a href="manual/README.md"><img src="manual/visual/atlas/AT001.png" width="200" alt="Optical study: 24 mm at 2 m"></a><br>**Optics: 24 mm at 2 m** |

The manual and its images are licensed CC BY-SA 4.0 ([LICENSE-DOCS.md](manual/LICENSE-DOCS.md)); the demo is not,
and [its folder](demo/README.md) says why.

## Repository map

Every folder at the root, and what is in it. Each folder has its own guide.

```text
higgsfield-director/            the skill: install THIS folder
  SKILL.md                      entry point: scope, flow, hard rules, routing
  agents/openai.yaml            display name and default prompt for the Codex UI
  references/
    workflow.md                 brief, studio mode, bibles, project fields, delivery
    preproduction.md            idea, script draft, two-phase sketch storyboard, locked script, audio route
    prompt.md                   on request: golden order, per-model notes, recipes, examples
    vocabulary.md               camera, framing, lens, light, color, physics, acting, audio
    models.md                   choosing a model, snapshot table, refreshing the snapshot
    connector.md                Higgsfield MCP in Claude and Codex, bundled workflows, call order
    quality.md                  pre-spend checklist, diagnostics, frames, scoring
    modes.md                    first use; follow, price and ceiling modes
    calibration.md              blind test with and without the skill, only on request
  scripts/hfd.py                validate, compile, budget, export, optics, score, models, crop,
                                upscale, compare, upscale-page, blind, result
  scripts/connector.py          the day's quotes with no model, on the operator's own sign-in
  scripts/calibrate_claude_code.sh  runs both calibration conditions in Claude Code
  data/models.json              dated snapshot of the connector catalog (122 models)
  data/weights.json             scoring weights
  templates/                    3-shot commercial, image-to-video, evaluation
  tests/                        162 unittest cases
examples/references/            three reference images and the prompts that made them
calibration/                    records of the blind rounds run while the skill was built, and their scoreboard
lessons-learned/                lessons that changed the skill, each with its source
price-history/                  the connector's quotes, one record a week, with a chart of how they move
blocking-studio/                animated 3D storyboards before spending credits: two mannequins (GLB), a procedural human generator, Blender scripts, a Three.js viewer
website/                        the GitHub Pages site (landing page), deployed by .github/workflows/static.yml
docs/
  MIGRATION-6.md                every name from before 6.0 and its English name
  RC3-EVALUATION.md             evaluation of the previous package and what v5 kept
  assets/emblem.svg             emblem
  manual/                       illustrated direction manual: README (11 parts), visual/ (185 images + catalog)
tools/check_repo.py             skill format, JSON, links, anchors and language (run by CI)
tools/aggregate_calibration.py  builds the scoreboard in calibration/README.md from the records
.github/                        CI workflow, issue and pull request templates
AGENTS.md · CLAUDE.md · CHANGELOG.md · CONTRIBUTING.md · SECURITY.md
```
