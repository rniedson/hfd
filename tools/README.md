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
| [build_plugin.py](build_plugin.py) | builds the plugin Claude's plugin directory takes: the skill's folder with its manifest, its icon and the license; `--out` writes it to a folder, `--commit` to the local branch `plugin` ([below](#the-plugin-for-claudes-plugin-directory)) |
| [tests/](tests/) | 26 tests: 20 of the guard (what must pass and what must be refused, one test per hole a review found) and 6 of the price record |

```bash
python3 tools/check_repo.py                      # ok: skill, JSON, links, anchors, calibration, prices, language, README language links, install.sh and public/private boundary
python3 -m unittest discover -s tools/tests      # the guard's tests
python3 tools/aggregate_calibration.py --write   # rewrite the scoreboard after adding a record
python3 tools/aggregate_prices.py --add <prices.json>   # add this week's price table and redraw its page
python3 tools/build_plugin.py --out <new-folder>        # the plugin for Claude's plugin directory, to read or validate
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

## The plugin for Claude's plugin directory

The repository's root is a plugin already (`.claude-plugin/plugin.json`), and installing it from the marketplace here
brings everything beside the skill: the manual, the demo, the blocking studio. Claude's plugin directory reads and scans
one folder of one branch, so it gets the skill alone, built by `build_plugin.py`:

```mermaid
flowchart LR
    S[higgsfield-director/<br/>every published file] --> B[build_plugin.py]
    M[.claude-plugin/plugin.json<br/>the root manifest] --> B
    I[docs/assets/icon.png] --> B
    L[LICENSE] --> B
    B -->|--out DIR| V[claude plugin validate<br/>--profile directory --strict]
    B -->|--commit| P[(branch plugin<br/>local)]
    P -->|the maintainer pushes| D([the plugin directory follows it])
    classDef gold fill:#bca271,stroke:#8a7448,color:#101217
    class D gold
```

| In the plugin | Where it comes from |
|---|---|
| `SKILL.md`, `README.md`, `references/`, `scripts/`, `templates/`, `data/`, `tests/`, `agents/` at its root | `higgsfield-director/`, every file the repository publishes there |
| `.claude-plugin/plugin.json` | the root manifest, without `skills` (a `SKILL.md` at a plugin's root is its skill) and with the icon's path in the plugin |
| `.claude-plugin/icon.png` | the file the root manifest's `icon` names (`docs/assets/icon.png`, rendered from `icon.svg`) |
| `LICENSE` | the repository's |

- **Why not a manifest inside `higgsfield-director/`.** It would give the directory that folder with no build, but a
  skill folder that holds `.claude-plugin/plugin.json` loads as the plugin `higgsfield-director@skills-dir` once it is
  linked into `.claude/skills/`, which is how `install.sh` installs it (measured with Claude Code 2.1.336, on
  2026-12-05). The build refuses a manifest there.
- **Links.** A link in the skill's Markdown that leaves the skill's folder becomes the address of the same file on
  GitHub at the version's tag (`v<version>`; a picture gets the address that serves the file). So the plugin is built
  from the tagged checkout, and it has no link that leaves it or points at nothing: the build stops on one.
- **The directory's own rules** (sizes, file types, the icon's format) are not copied here, because they change
  without this repository noticing. `claude plugin validate --profile directory --strict <folder>` runs the checks
  the installed Claude Code knows; the directory runs more, with a safety scan and a person's review.
- **Submitting** is the maintainer's step, at [claude.ai/directory/manage](https://claude.ai/directory/manage): the
  repository, the branch `plugin`, and no plugin path (the plugin is the branch's root). The repository and the folder
  of a submission cannot be changed afterwards; the branch can.
