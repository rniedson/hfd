<div align="center">

<img src="docs/assets/emblem.svg" alt="Higgsfield Director PRO emblem" width="420">

# HIGGSFIELD DIRECTOR PRO

### Great productions plan first, test small, then spend

**An open agent skill that brings that to AI video on Higgsfield: free tools do what they can, every credit is priced and waits for your ok.**

![Release](https://img.shields.io/github/v/release/rniedson/hfd)
![Works with](https://img.shields.io/badge/works%20with-Claude%20Code%20%7C%20Codex-D97757)
![Python](https://img.shields.io/badge/python-3.9%2B-3776AB)
![Dependencies](https://img.shields.io/badge/dependencies-none-2ea44f)
[![Tests](https://github.com/rniedson/hfd/actions/workflows/tests.yml/badge.svg)](https://github.com/rniedson/hfd/actions/workflows/tests.yml)
![Last commit](https://img.shields.io/github/last-commit/rniedson/hfd)
![Repo size](https://img.shields.io/github/repo-size/rniedson/hfd)
![License](https://img.shields.io/badge/code-MIT-blue)
![Unofficial](https://img.shields.io/badge/unofficial-not%20affiliated%20with%20Higgsfield-b45309)

[How it works](#how-it-works) · [Why use it](#why-use-it) · [Quick start](#quick-start) · [What's inside](#whats-inside) · [Site](https://rniedson.github.io/hfd/)

**English** · [Português](README.pt-BR.md)

</div>

> [!IMPORTANT]
> **Unofficial project**, not made, endorsed or supported by Higgsfield. For your account, credits or the connector,
> contact Higgsfield. See [Disclaimer](#disclaimer).

## How it works

The models on Higgsfield already do well with a plain request. This skill keeps your request as you said it and
spends its effort on the process around it: one step at a time, a cheap look before each expensive step, and every
credit in view.

| Step | What you see | What it costs | What you decide |
|---|---|---|---|
| 1. The plan | the idea, the shots, the model and the prompts, in words | nothing | change the idea while it is free |
| 2. One still per shot | an image of each shot, from a cheap image model | a few credits per image | whether the look, the people and the place are right |
| 3. One test shot | the riskiest shot as a short video at the lowest resolution | the price of one shot | whether the motion and the sound work |
| 4. The rest | the other shots, then the final resolution if you want it | the total you approved | — |

Before each step the skill shows the connector's price and waits for your "ok"; after it, what it cost and the total
so far. You choose once per project how much it asks: every step, one "ok" for the total, or a ceiling for the session
([modes](higgsfield-director/references/modes.md)). For one quick prompt or one image, the plan is the whole job.

https://github.com/user-attachments/assets/95668b75-fac8-459f-b26f-211d8e396daa

A 10 s fight made this way: four stills to choose the look (0.48 credits), a draft (30), then the final at 1080p (160).
[How it was made](docs/demo/README.md).

## Why use it

- **Nothing is spent by surprise.** Every generation is quoted first and waits for your "ok".
- **Mistakes are caught where they cost least**: on a still, not on the finished video.
- **Your request stays yours.** Camera, light and recipes come in only when you ask, or to fix what a preview showed.
- **Errors are found before any credit.** `hfd.py validate`, offline and free, checks model limits, continuity
  between shots and the 180° axis.
- **Today's prices, never stale ones.** No price is written in the skill; each day it reads the connector's free quotes.
- **Light.** Python's standard library only, nothing to install; the tests run on every change, with no network and no credits.

## Quick start

Requirements: Claude Code and/or Codex, Python 3.9+. For generation, a Higgsfield account.

**1. Install the skill** where you will use it. `install.sh` links `higgsfield-director/` into the project's skills
folder (`.claude/skills/` or `.agents/skills/`), so it loads only in that project; every session gets it only with
`--scope user`. It asks when both agents are installed, never overwrites, and prints how to remove the link
(`--dry-run` shows what it would do).

```bash
git clone https://github.com/rniedson/hfd.git
H="$PWD/hfd"
cd /path/to/your/project
"$H/install.sh"
```

Or as a plugin (use the plugin or the link, not both). Claude Code's, for this project; Codex's loads in every
Codex session:

```bash
claude plugin marketplace add rniedson/hfd --scope project && claude plugin install higgsfield-director@hfd --scope project
codex plugin marketplace add rniedson/hfd && codex plugin add higgsfield-director@hfd
```

**2. Connect Higgsfield** (optional; without it the skill plans only and gives you prompts to paste on the site):

| Agent | How |
|---|---|
| Claude Code | enable the **Higgsfield** connector on claude.ai, then open a new session |
| Codex | `codex mcp add higgsfield --url https://mcp.higgsfield.ai/mcp` then `codex mcp login higgsfield` |

**3. Ask in plain language**, or call it by name (`/higgsfield-director` in Claude Code, `$higgsfield-director` in Codex):

```text
Write the prompt for a 5 s video of a steaming cup of coffee, the camera slowly moving closer. It's for Reels.
Plan a 3-shot commercial on Higgsfield for a white sneaker, vertical, and tell me how much it costs. Don't generate yet.
I made a woman walking in Kling and her feet slide on the floor. How do I fix the prompt?
```

## What's inside

| | What it is |
|---|---|
| [`higgsfield-director/`](higgsfield-director/README.md) | the skill: `SKILL.md`, the guides it reads one step at a time, `hfd.py`, templates and tests. Also says which requests go to other skills |
| [Illustrated manual](docs/manual/README.md) | 11 parts and 185 schematic images on camera, lenses, light, styles, sound and continuity |
| [Examples](docs/examples.md) | real runs of the templates: a compiled shot, a budget, a continuity error, camera checks, optics |
| [Showcases](docs/showcases/README.md) | what the skill did on real requests, with the credits spent |
| [`blocking-studio/`](blocking-studio/README.md) | animated 3D storyboards with gray mannequins, with posable procedural hands, to plan a shot before spending credits |
| [Quality](docs/quality.md) | tests, routing checks and security properties, with their results |
| [CHANGELOG](CHANGELOG.md) · [CONTRIBUTING](CONTRIBUTING.md) · [SECURITY](SECURITY.md) · [PRIVACY](PRIVACY.md) · [TERMS](TERMS.md) | changes, how to contribute, how to report a problem, what the skill does with data, the terms of use |

## Local upscaling

Generate at 480p or 720p, approve the take, and enlarge it here to the delivery size with no credits. `hfd.py
upscale` does it, with the AI upscaler when it is installed and Lanczos when not, saying which ran. `budget --routes`
compares this with generating at the delivery resolution and with Higgsfield's paid upscaler. `compare` and
`upscale-page` put the result on the review page for you to judge by looking. The programs are installed separately
([THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)); the guides are
[workflow §8](higgsfield-director/references/workflow.md) and
[quality](higgsfield-director/references/quality.md).

Measured on 2026-12-01 on an Apple M1 (8 GB) with
[`upscale_bench.py`](higgsfield-director/scripts/upscale_bench.py), on synthetic clips of 48 frames. All the checks
passed, and the source and output sizes and frame counts matched:

| Case | Lanczos | AI (`realesr-animevideov3`) | AI, peak memory |
|---|---|---|---|
| 480p → 1080p, landscape and portrait | 0.05 s a frame | 0.65–0.71 s a frame | 0.6–0.8 GB |
| 720p → 1080p, landscape and portrait | 0.05 s a frame | 1.27–1.29 s a frame | 0.7–0.8 GB |
| 1080p → 2160p, landscape | 0.17 s a frame | 3.7 s a frame | 1.0 GB |

What looking at the frames showed:
- **Edges and fine patterns:** the AI made them cleaner than Lanczos.
- **Grain:** the AI erased it.
- **Small text:** from 480p, the AI **rewrote digits about 6 px tall**, where Lanczos left them soft but right. From
  1080p, the same digits were correct in both.

Small text and grain are the first things to check before delivering an AI upscale. Not yet tried: real people,
faces and hands, real logos, Intel Macs, Linux and Windows.

## Quality

```bash
cd higgsfield-director && python3 -m unittest discover -s tests -v
cd .. && python3 tools/check_repo.py
```

`hfd.py` has no network access and no dependencies; only `hfd.py upscale` and `compare` run other programs (FFmpeg,
and for `upscale` an AI upscaler when installed) on the operator's machine. Nothing is generated without a quoted total
and an explicit "ok", and an "ok" never carries over to the next request. Real people's faces or voices only with
consent declared by the operator. Results and the full list: [docs/quality.md](docs/quality.md).

## Disclaimer

- **Not an official Higgsfield product.** An independent project by Robson Niedson; "Higgsfield" only says which
  service the skill works with.
- **Credits are yours.** Every generation runs on your own Higgsfield account; you are responsible for what you approve.
- **Support is split.** Account, credits, billing and the connector belong to Higgsfield; issues here are about the
  skill and this documentation only.
- **Nothing comes to this project.** The skill has no telemetry and no server of its own. What leaves your computer
  goes to your agent's provider and, on your account, to Higgsfield ([PRIVACY.md](PRIVACY.md)).
- **No warranty**, as the [MIT License](LICENSE) says. Models and prices change: the live catalog and Higgsfield's own
  quotes always win.

## License

Code and skill text: [MIT](LICENSE), © 2026 Robson Niedson. The illustrated manual, the emblem and the plugin's icon
made from it: [CC BY-SA 4.0](docs/manual/LICENSE-DOCS.md). The demo, the reference images and the mannequins have the
license recorded in their own folders. Higgsfield, Kling, Seedance, Veo and other names are trademarks of their owners.
The local upscaling under way uses programs the operator installs separately, none bundled here: their licences and
how to install them are in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
