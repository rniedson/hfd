# The helper: `scripts/`

[`hfd.py`](hfd.py) is one Python file: Python 3.9 or later, standard library only, no network access. It checks a
project before any credit is spent and turns it into what the connector needs. **It never generates and never
spends:** generation goes through the Higgsfield connector, after a quote and the operator's "ok".

```mermaid
flowchart LR
    T[templates/project.json] -->|copy| P[project.json<br/>in your project folder]
    P --> V{hfd.py validate}
    V -- errors --> P
    V -- zero errors --> C[hfd.py compile<br/>prompt + parameters<br/>per shot]
    C --> Q[connector quote<br/>free]
    Q --> B[hfd.py budget<br/>total + reserve]
    B --> OK{operator ok?}
    OK -- yes --> G([generate on Higgsfield])
    P --> E[hfd.py export<br/>script · shot list · subtitles]
    classDef gold fill:#bca271,stroke:#8a7448,color:#101217
    class Q,OK gold
```

| Command | What it does |
|---|---|
| `validate PROJECT` | structure, camera text, dialogue length, timeline, continuity, the 180° axis, model limits |
| `compile PROJECT [--text]` | one prompt per shot, joined only from the fields filled in, plus connector-ready `parameters` |
| `budget [PROJECT] [--reserve N]` | total credits from real quotes, attempts and a reserve (20% unless given); refuses to guess a price |
| `compare ORIGINAL CANDIDATE... --out DIR [--crop name:x0,y0,x1,y1]` | the sheets to judge an upscaled take by looking: start, middle and end frames side by side, 1:1 crops, a flicker pair; `upscale`'s checks and two numbers beside them; `verdict` stays empty |
| `upscale-page UPSCALE_JSON --out PAGE.html [--compare C] [--routes R --route NAME] [--spent N] [--verdict V] [--approval A]` | the review page's section for an upscaled take, written from the reports: videos, sheets, sizes, backend and model, time, checks, estimated and actual savings apart, verdict and approval (`pending` until given), errors and limitations |
| `budget --routes ROUTES` | the routes to the delivery resolution side by side (native, upscaled here by AI or Lanczos, Higgsfield's paid upscaler): credits from quotes, what each saves against native, and local time apart, from a measured `seconds_per_frame` only |
| `upscale_bench.py --out DIR [--frames 48] [--backends lanczos,auto] [--skip-4k]` (its own script) | the benchmark of `upscale` on synthetic clips drawn by ffmpeg: each clip made at the delivery size as the truth, shrunk and compressed like a generated take, brought back by each backend and measured against the truth (time, seconds a frame, peak memory, size, PSNR, SSIM, temporal PSNR, the checks); `results.json` and `results.md` under `--out` |
| `export PROJECT DIR` | `script.md`, `shots.csv`, and `subtitles.srt` when a shot has dialogue |
| `optics F D N` | field of view, frame width, depth of field, hyperfocal distance |
| `score EVALUATION` | a weighted score with evidence per criterion; a critical failure blocks |
| `models [--type T] [--search S] [--id ID]` | read the model snapshot |
| `models --import LIST... --out FILE` | build a fresh snapshot from the connector's lists, written only to `--out` |
| `prices [--plan] [--import ANSWERS]` | the day's price table in `.higgsfield-director/prices.json`: the free quotes to ask for, their import with what changed since the last table (only the credits, in the plan's order, with `--plan-file`), or reading it; `budget --prices` plans the shots without a quote from it |
| `preferences [--mode M]` | read or store how the operator wants to work (`follow`, `price`, `ceiling`); refuses a spending field |
| `crop SHEET DIR NAME:x0,y0,x1,y1...` | write the ffmpeg commands that cut a sketch sheet into frames; runs nothing |
| `upscale TAKE --out NEW [--target 1080p] [--backend auto\|realesrgan\|lanczos] [--dry-run] [--force]` | enlarge an approved take locally to the delivery size (aspect ratio kept), copy its audio, and check size, frames, duration and audio against the source; runs ffmpeg and, if installed, the AI upscaler; spends no credits |
| `blind`, `result` | draw X, Y and the order for a blind test, and build its record; only when the operator asks for one |

`--snapshot FILE` swaps the model snapshot for one job. Exit code `1`: the project has errors, listed in `errors`. Exit code `2`: usage, file or input in the wrong format,
with the message in `error`, never a traceback. Output is JSON.

## A plain shot, compiled

A shot that gives only a subject and an action gets a prompt with only those, and the parameters apart:

```json
{"title": "Plain request", "model": "cinematic_studio_video_4_0", "mode": "t2v", "aspect_ratio": "16:9",
 "shots": [{"id": "T01", "duration": 5, "subject": "A baker in a neighbourhood bakery",
            "action": "At dawn, the baker takes the first batch of bread rolls out of the oven"}]}
```

```text
$ python3 hfd.py compile plain.json --text
## T01
A baker in a neighbourhood bakery. At dawn, the baker takes the first batch of bread rolls out of the oven.

parameters: {"model": "cinematic_studio_video_4_0", "duration": 5, "aspect_ratio": "16:9", "generate_audio": false}
```

`validate` on the same file: zero errors, zero warnings.

## The MCP server

[`mcp_server.py`](mcp_server.py) gives the agent the offline commands of `hfd.py` as MCP tools, over stdio:
`validate`, `compile`, `budget`, `prices` (read the table or plan its quotes), `models`, `optics`, `score` and
`export`. The agent calls a tool instead of writing a shell command; each call runs `hfd.py` with the arguments as a
list, never a shell line, and refuses an unknown tool or argument and a value that starts with `-`. Pass the project
folder as `cwd`. It never touches the network, generates or spends; `connector.py` and `hfd.py upscale` stay commands.
The plugin from this repository's marketplace starts it by itself, in Claude Code and in Codex. The plugin in the
directory of ChatGPT and Codex names a remote server instead, with the tools that need no file of the user's, each
taking the project as JSON: it lives outside the skill, in the repository's `remote-mcp/` folder.

## The connector script

[`connector.py`](connector.py) is the one script here that uses the network. It makes the day's free quotes by
talking to the Higgsfield connector's server itself, so the agent spends no tokens on them
([`models.md`](../references/models.md#who-makes-the-quotes)). Python 3.9 or later, standard library only.

| Command | What it does |
|---|---|
| `login [--port N] [--no-browser]` | the operator's own sign-in, once, in the browser; kept in `~/.config/higgsfield-director/connector.json`, which only the operator can read, never in a project |
| `prices [--type T] [--models M] [--duration S] [--file F]` | `hfd.py prices --plan`, one quote per request, `hfd.py prices --import`; prints the summary and what changed |
| `status` | whether a sign-in is stored and renews itself, and whether the server still has the tools the script uses |
| `logout` | revokes the sign-in and deletes the file |

It reads the sign-in endpoints from the server each time, and calls only the free tools in `ALLOWED`
(`estimate_video_cost`, `estimate_image_cost`, `models_explore`); any other is refused in code. It never prints the
sign-in.

## The blind-test runner

[`calibrate_claude_code.sh`](calibrate_claude_code.sh) runs one request in two new Claude Code sessions, with and
without the skill, and saves each side's `params.json`. Each session may read, write its own files, run `python3`,
read the model catalog and ask for quotes, and nothing else, so neither side can generate. It is for a blind test the
operator asks for ([`calibration.md`](../references/calibration.md)); it stops if the skill is installed for the whole
user, because the "without" side would see it.
