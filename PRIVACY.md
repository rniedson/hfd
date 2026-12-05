# Privacy policy

**Publisher:** Robson Niedson (GitHub `rniedson`), for Higgsfield Director, an independent and unofficial open-source
project: <https://github.com/rniedson/hfd>. **Contact:** <https://github.com/rniedson/hfd/issues>. **Effective:**
2026-12-05.

Higgsfield Director is a skill: text your agent reads, and a few scripts it runs on your own computer. This policy
covers the skill as this repository distributes it: the linked folder, the plugin from the marketplace here, and the
plugins made for the plugin directories (Claude's, and the one ChatGPT and Codex share). It is not affiliated with
Higgsfield, Anthropic or OpenAI.

## Summary

- **Personal data we collect:** none. The project has no account, no telemetry and no analytics. Its one server, the
  remote MCP server of the plugin for ChatGPT and Codex (below), computes an answer to each tool call and keeps
  nothing; nothing you write, plan or generate is stored by the publisher.
- **Purposes:** none, since nothing is collected. What the skill handles on your computer serves only the task you ask
  for.
- **Recipients:** your requests go to the AI agent you use and, when you approve a generation, to the generation
  service you connected, each under its own policy (table below). A tool call to the remote MCP server passes through
  Cloudflare, which runs it.
- **Retention:** the publisher retains nothing: the remote server keeps no copy of a call and writes no log.
  Files the skill writes stay on your computer until you delete them; the one sign-in it can store is deleted by
  `connector.py logout`.
- **Your controls:** you choose what to put in a request; nothing is generated or spent without your explicit "ok";
  you can delete the project files at any time, revoke and delete the stored sign-in with `connector.py logout`, and
  uninstall the plugin or the skill.

## Personal data

The skill asks for no personal data and collects none. What you put in a brief or a prompt is yours to choose, and
the skill's rule is that a real person's face or voice is used only with that person's consent, which you declare.
The publisher receives no metadata either: no IP address, timestamp, usage count or query.

## Where your data goes

| Data | Recipient | Under whose terms |
|---|---|---|
| Your requests, and the files the agent reads to answer them | the model behind the AI agent you use, as in any session | your agent's provider |
| Free price quotes and catalog reads | the generation service you connected (Higgsfield), through its connector, on your account | that service |
| The prompts, parameters and reference media of a generation | the same, and only after you were shown the cost and said "ok" | that service |
| The requests of `connector.py` (below) | the same service's connector server, on your account | that service |
| The arguments of a call to the remote MCP server (a project, an evaluation, numbers, a model query) | the server at `mcp.niedson.com`, on Cloudflare Workers, which answers and keeps nothing | the publisher, and Cloudflare as the infrastructure that runs it |
| Your project: briefs, scripts, sketches, images, quotes, the review page, your preferences | nobody: it stays in your project folder | you |

## Retention

- **The publisher:** retains nothing, because it receives nothing.
- **Your computer:** the files listed under "What the skill writes on your computer" stay there until you delete them.
  The stored sign-in stays until you run `connector.py logout`, which revokes it with the service and deletes the file.
- **Other services:** what reaches your agent's provider or the generation service is retained under their policies.

## Your controls

- Nothing is generated and no credit is spent without a shown cost and your explicit "ok"; an "ok" never carries over
  to the next request.
- Delete any file the skill wrote; nothing else holds a copy.
- `connector.py logout` revokes and deletes the stored sign-in; not signing in means the script never connects.
- Uninstall the plugin or remove the skill's folder at any time.
- Ask a question or request a change in an [issue](https://github.com/rniedson/hfd/issues).

## The remote MCP server

The plugin for ChatGPT and Codex names a remote MCP server, <https://mcp.niedson.com/mcp>, run by the publisher on
Cloudflare Workers ([`remote-mcp/`](remote-mcp/README.md)). Its tools validate a project, compile its prompts, total a
budget, work out optics, score a result and read the dated model snapshot.

- **What it receives:** the arguments your agent sends with a call: the project or evaluation as JSON, numbers, a
  model query. Do not put personal data in a project; the skill never asks you to.
- **What it does with them:** computes the answer in memory and returns it. It does not generate, spend credits, call
  any other service, ask for a credential or set a cookie.
- **What it keeps:** nothing. The Worker writes no log of calls (its logs are turned off) and has no storage.
  Cloudflare handles the network traffic, including the IP address a request comes from, under its own privacy policy
  (<https://www.cloudflare.com/privacypolicy/>).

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
([SECURITY.md](SECURITY.md)). This policy changes by pull request, so its history is the repository's; a change that
would make the project receive data would be announced in the CHANGELOG before it ships. Last reviewed on
2026-12-05, for version 6.3.0.
