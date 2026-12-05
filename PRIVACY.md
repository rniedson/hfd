# Privacy

Higgsfield Director is a skill: text your agent reads and a few scripts it runs on your own computer. This page says
what it does with data. It covers the skill as this repository distributes it: the linked folder, the plugin from the
marketplace here, and the plugin made for the plugin directories (Claude's, and the one ChatGPT and Codex share). It
is an independent, unofficial project, not affiliated with Higgsfield.

**The project receives nothing.** The skill has no telemetry, no analytics and no server of its own. Nothing you
write, plan or generate is sent to the maintainer, or to anyone the maintainer chose.

## Where your data goes

| Data | Where it goes | Who handles it |
|---|---|---|
| Your requests, and the files the agent reads to answer them | to the model behind your agent, as in any session | your agent's provider, under its own terms |
| Free quotes and catalog reads | to Higgsfield, through your agent's Higgsfield connector, on your account | Higgsfield, under its own terms and privacy policy |
| The prompts, parameters and reference media of a generation | the same, and only after you were shown the cost and said "ok" | Higgsfield |
| The requests of `connector.py` (below) | to the Higgsfield connector's server, on your account | Higgsfield |
| Your project: briefs, scripts, sketches, images, quotes, the review page, your preferences | nowhere: it stays in your project folder | you |

The skill asks for no personal data. What you put in a brief or a prompt is yours to choose, and the skill's rule is
that a real person's face or voice is used only with that person's consent, which you declare.

## The one script that uses the network

[`scripts/connector.py`](higgsfield-director/scripts/README.md#the-connector-script) makes the day's price quotes
without the model. It runs only when you or your agent start it.

- **Where it connects.** To the Higgsfield connector's server (`https://mcp.higgsfield.ai/mcp`, or the address in
  `HFD_CONNECTOR_URL` if you set one) and to the sign-in endpoints that server publishes. The script holds no other
  address.
- **The sign-in is yours.** `connector.py login` opens your browser on Higgsfield's sign-in page; you sign in there,
  and the script never sees your password. It registers itself with the sign-in server as "higgsfield-director (local
  quotes)" and asks for the scopes `openid email offline_access`. It keeps the access and refresh tokens and does not
  read or store your e-mail address. While it waits for the browser it listens on `127.0.0.1` only.
- **What it sends.** For each quote: the model's id, a fixed placeholder prompt ("price check") and the parameters
  that set the price (aspect ratio, duration, audio, resolution or tier). Never your prompt, a file or anything else
  of your project. It calls only the free tools in its `ALLOWED` list, which generate nothing, and refuses any other
  in code.
- **What it stores.** The sign-in, in `~/.config/higgsfield-director/connector.json` (or under `XDG_CONFIG_HOME`), a
  file only your user can read, never in a project and never printed. `connector.py logout` revokes it and deletes the
  file.

## What the skill writes on your computer

- In the folder you work in: `.higgsfield-director/preferences.json` (how you want to work; it never authorizes
  spending), `.higgsfield-director/prices.json` (the day's price table), and what you ask for: the project file, the
  exports, the review page, the frames of a result, an upscaled take.
- Outside it: only the sign-in file above.
- `hfd.py` has no network access. `hfd.py upscale` and `compare` run FFmpeg and, when you installed one, an AI
  upscaler, on the files you name. To look at a result, the agent saves the take or the image you generated into your
  project folder and runs FFmpeg on it, and Whisper, when you installed it, to check a generated line of dialogue.
  The skill installs and downloads no program ([THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)).

## Other parts of this repository

- **The blocking studio** (`blocking-studio/`, not in the plugin made for the directories) plays and renders a scene on
  your machine. Its pages load the Three.js library from a public CDN (`cdn.jsdelivr.net`) when they open; your scene
  is not sent anywhere.
- **A calibration record** is public only if you choose to send one. `hfd.py result` writes the allowlisted fields
  and nothing else (no request text, prompt, image, name, link or path), and you read the record before opening the
  pull request ([CONTRIBUTING.md](CONTRIBUTING.md#contribute-a-calibration-result)).
- **The blind-test runner** (`scripts/calibrate_claude_code.sh`) starts two Claude Code sessions with the request you
  give it; those sessions can read the catalog and ask for quotes, and cannot generate.

## Questions and changes

Ask in an [issue](https://github.com/rniedson/hfd/issues); report a vulnerability in private
([SECURITY.md](SECURITY.md)). This page changes by pull request, so its history is the repository's. Last reviewed on
2026-12-05, for version 6.1.0.
