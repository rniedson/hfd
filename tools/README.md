# Repository checks: `tools/`

The scripts that keep the repository publishable. They read files and never touch the network; the ones that write
are `aggregate_calibration.py --write`, which rewrites the scoreboard, and `build_plugin.py`, which writes the plugin
to the folder or the branch it is given. None of them is part of the skill. Run them before every pull request
([CONTRIBUTING.md](../CONTRIBUTING.md#run-the-checks)); CI runs them again.

```mermaid
flowchart LR
    PR([pull request]) --> T[tests job<br/>skill tests on<br/>Python 3.9 to 3.13]
    PR --> R[repository job]
    R --> BT[tools/tests<br/>the guard's own tests]
    R --> CR[check_repo.py --require-yaml]
    CR --> PB[public_boundary.py<br/>what may be published]
    CR --> AG[aggregate_calibration.py<br/>the scoreboard is current]
    CR --> AP[aggregate_prices.py<br/>the price page is current]
    T & BT & CR --> OK{all green?}
    OK -- yes --> M([the maintainer reviews and merges])
    classDef gold fill:#bca271,stroke:#8a7448,color:#101217
    class M gold
```

| Script | What it does |
|---|---|
| [check_repo.py](check_repo.py) | the skill's frontmatter; every guide cited by `SKILL.md`; valid JSON; links and anchors of every published Markdown file; the calibration records; English names and text; and the public boundary below |
| [public_boundary.py](public_boundary.py) | the guard: decides by path, by content and by a file's first bytes which files may be in a public repository |
| [aggregate_calibration.py](aggregate_calibration.py) | adds up the blind-round records of [`calibration/`](../calibration/README.md) into its scoreboard; `check_repo` fails if the scoreboard is out of date |
| [aggregate_prices.py](aggregate_prices.py) | adds a week's price table to [`price-history/`](../price-history/README.md) and redraws its page (the index chart and the table); refuses a second record in the same week; `check_repo` fails if the page is out of date |
| [build_plugin.py](build_plugin.py) | builds the plugin the two plugin directories take: for Claude's, the pre-production edition of [`directory-edition/`](../directory-edition/README.md); for ChatGPT and Codex, the skill with both manifests; each with the icon and the license; `--out` writes it to a folder, `--commit` to the local branch `plugin` that Claude's directory follows, `--zip` to the ZIP the directory of ChatGPT and Codex takes ([below](#the-plugin-for-the-plugin-directories)) |
| [tests/](tests/) | 26 tests: 20 of the guard (what must pass and what must be refused, one test per hole a review found) and 6 of the price record |

```bash
python3 tools/check_repo.py                      # ok: skill, JSON, links, anchors, calibration, prices, language, README language links, install.sh and public/private boundary
python3 -m unittest discover -s tools/tests      # the guard's tests
python3 tools/aggregate_calibration.py --write   # rewrite the scoreboard after adding a record
python3 tools/aggregate_prices.py --add <prices.json>   # add this week's price table and redraw its page
python3 tools/build_plugin.py --out <new-folder>        # the plugin for the plugin directories, to read or validate
```

## What the guard lets through

```mermaid
flowchart TD
    F["a file git would publish<br/>(tracked, or new and not ignored)"] --> SL{a symbolic link?}
    SL -- yes --> X([refused])
    SL -- no --> L{top-level folder<br/>reviewed?}
    L -- no --> X
    L -- yes --> P{"a project, client or<br/>personal folder in the path?"}
    P -- yes --> X
    P -- no --> MD{"media?<br/>by its name or by its first bytes"}
    MD -- no --> TX{"a path of this machine<br/>in the text or the metadata?"}
    MD -- yes --> AL{in an allowed place?}
    AL -- no --> X
    AL -- yes --> TX
    TX -- yes --> X
    TX -- no --> OK([published])
```

| Media allowed | Where | Why |
|---|---|---|
| `.gif`, `.png`, `.svg` | `docs/manual/visual/` and `docs/assets/` | the manual's own schematic images |
| `.jpg`, `.png` | `lessons-learned/tests/` and `examples/` | frames of the skill's own tests and the example references: generic scenes, stills only |
| exactly three files | `docs/demo/` | the README's demo, by the maintainer's decision |

Anything else that looks like a production is refused: a video outside the demo, even renamed `.jpg` or saved with no
extension; a `review.html`; a folder named `project`, `client` or `projetos`, at any depth and as one word of a longer
name; a path from someone's machine, in a text file or inside an image. A production's material stays in the operator's project
folder ([AGENTS.md](../AGENTS.md)).

## The plugin for the plugin directories

The repository's root is a plugin already (`.claude-plugin/plugin.json` and `.codex-plugin/plugin.json`), and
installing it from the marketplace here brings everything beside the skill: the manual, the demo, the blocking studio.
The two public directories get a plugin built by `build_plugin.py`: Claude's plugin directory reads and scans one
folder of one branch, and the directory that ChatGPT and Codex share takes a ZIP.

**Claude's directory gets an edition of its own.** Its policy refused 6.5.1 on 2026-12-05 ("AI media generation is the
main purpose"; "Drafts generation jobs your service renders"), so `--for claude` and `--commit` build the
pre-production edition written in [`directory-edition/`](../directory-edition/README.md): its `SKILL.md` as
`skills/<name>/SKILL.md`, its README at the root, and Claude's root manifest with the name, display name,
description, keywords and homepage of `directory-edition/listing.json`, plus the icon and the license. It is text
only and names no platform; the build stops otherwise. The rest of this section is the plugin in the ZIP for ChatGPT
and Codex.

```mermaid
flowchart LR
    S[higgsfield-director/<br/>every published file] --> B[build_plugin.py]
    M[.claude-plugin/plugin.json<br/>.codex-plugin/plugin.json] --> B
    I[docs/assets/icon.png] --> B
    L[LICENSE] --> B
    B -->|--out DIR| V[a folder to read<br/>and to validate]
    B -->|--commit| P[(branch plugin<br/>local)]
    B -->|--zip FILE| Z[(a ZIP)]
    P -->|the maintainer pushes| D([Claude's plugin directory<br/>follows the branch])
    Z -->|the maintainer uploads| O([the directory of<br/>ChatGPT and Codex])
    classDef gold fill:#bca271,stroke:#8a7448,color:#101217
    class D,O gold
```

| In the plugin | Where it comes from |
|---|---|
| `skills/higgsfield-director/` | `higgsfield-director/`, every file the repository publishes there but its README |
| `README.md` | that README, at the plugin's root, where both directories read it |
| `.claude-plugin/plugin.json` | the root manifest, without `skills` (the `skills/` folder is found by itself); not in the ZIP |
| `plugin.json` | the Agent Plugins manifest ChatGPT and Codex read, made from `.codex-plugin/plugin.json`: its fields, and its `interface` under `extensions["com.openai"]` |
| `mcp.json` | only in the ZIP: the remote MCP server of [`remote-mcp/`](../remote-mcp/README.md), at the `mcp_url` of `.codex-plugin/openai-listing.json`, declared with no authentication (`extensions["com.openai"].auth.type` `none`) |
| `assets/icon.png` | the picture the manifests name (`docs/assets/icon.png`, rendered from `icon.svg`) |
| `LICENSE` | the repository's |

- **Why not a manifest inside `higgsfield-director/`.** It would give the directories that folder with no build, but a
  skill folder that holds `.claude-plugin/plugin.json` loads as the plugin `higgsfield-director@skills-dir` once it is
  linked into `.claude/skills/`, which is how `install.sh` installs it (measured with Claude Code 2.1.336, on
  2026-12-05). The build refuses a manifest there.
- **One plugin, two manifests.** The plugin's name and version are the same in both, and the build stops when the two
  root manifests disagree. What ChatGPT and Codex show (label, descriptions, category, prompts, colour, logo, the
  support and privacy addresses) is written once, in the `interface` of `.codex-plugin/plugin.json`.
- **Links.** A link in the skill's Markdown follows a file of the skill to its place in the plugin, and one that leaves
  the skill's folder becomes the address of the same file on GitHub at the version's tag (`v<version>`; a picture gets
  the address that serves the file). So the plugin is built from the tagged checkout, and it has no link that leaves
  it or points at nothing: the build stops on one.
- **A neutral listing for ChatGPT and Codex.** That directory flags a name or description that names another AI
  assistant, model or platform, so its plugin takes its name (`ai-video-director`) and the skill's description and
  labels from `.codex-plugin/openai-listing.json`, and the build stops on a word it flagged. The skill's text and the
  Claude plugin keep their own.
- **A remote MCP server for ChatGPT and Codex.** That directory counts a plugin as more than skills only when its
  `mcp.json` names a remote server; it ignored the local one (its finding on 6.4.0, 2026-12-05). So the ZIP names the
  server of [`remote-mcp/`](../remote-mcp/README.md), deployed before the upload, and the local `mcp_server.py` stays
  in the skill's scripts. The five positive and three negative cases its first review of such a plugin takes are in
  `.codex-plugin/openai-listing.json` (`review.test_cases`); the build copies them into the ZIP's `plugin.json`, where
  the dashboard shows them read-only, and stops when they are not five and three or a case lacks a required field.
- **The directories' own rules.** Claude's (sizes, file types, the icon's format) are not copied here, because they
  change without this repository noticing: `claude plugin validate --profile directory --strict <folder>` runs the
  checks the installed Claude Code knows. The directory of ChatGPT and Codex has no such command, so the build holds
  what its submission page asked of a manifest on 2026-12-05 (lengths, required fields, the pictures' size) as a dated
  record, to save a round trip; its own check on upload is the authority. Both directories run more: a scan of the
  skill and a person's review.
- **Submitting** is the maintainer's step, under the maintainer's own account and verified identity.
  - Claude: [claude.ai/directory/manage](https://claude.ai/directory/manage), with the repository, the branch
    `plugin`, and no plugin path (the plugin is the branch's root). The repository and the folder of a submission
    cannot be changed afterwards; the branch can.
  - ChatGPT and Codex: [platform.openai.com/plugins](https://platform.openai.com/plugins), uploading the ZIP. An
    update is a new ZIP with a higher version, uploaded to the same plugin.
