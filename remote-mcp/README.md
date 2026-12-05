# The remote MCP server: `remote-mcp/`

The plugin for ChatGPT and Codex names this server in its `mcp.json`: <https://mcp.niedson.com/mcp>. That directory
counts a plugin as more than skills only when it names a remote server; a local one does not count
([`tools/README.md`](../tools/README.md#the-plugin-for-the-plugin-directories)).

| Tool | What it does |
|---|---|
| `validate` | checks a project, given as JSON, before any credit is spent |
| `compile` | one prompt per shot and the parameters a generation needs |
| `budget` | the total in credits from quoted costs, attempts and a reserve |
| `optics` | field of view, frame width, depth of field, hyperfocal distance |
| `score` | a weighted score of a prompt or a result, with evidence per criterion |
| `models` | the dated model snapshot, by type, search terms or id |

They are the offline commands of [`hfd.py`](../higgsfield-director/scripts/hfd.py), called in the Worker with what the
call sends, since a remote server cannot read the user's files. Read-only and stateless: no generation, no credits, no
other service, no credential, no storage, no log of calls. What it receives is in [PRIVACY.md](../PRIVACY.md).

- [`src/remote_tools.py`](src/remote_tools.py): the server, standard library only. MCP over Streamable HTTP: one
  JSON-RPC message per `POST /mcp`, answered as `application/json`; a notification gets `202`; `GET /mcp` gets `405`.
  `GET /.well-known/openai-apps-challenge` returns the directory's domain token when the Worker has it as the secret
  `OPENAI_APPS_CHALLENGE`.
- [`src/entry.py`](src/entry.py): the Cloudflare Workers entry (Python Workers).
- [`build.py`](build.py): writes `dist/` (not committed): the two files above, the skill's `hfd.py`, and its data files
  embedded in `hfd_data.py`, so nothing here is a second copy to keep in step.
- [`wrangler.jsonc`](wrangler.jsonc): the Worker `ai-video-director-mcp`, on the custom domain `mcp.niedson.com`, with
  logs off.

```bash
python3 -m unittest discover -s remote-mcp/tests                 # the server, in plain Python
python3 remote-mcp/build.py                                      # remote-mcp/dist/
cd remote-mcp/dist && uv run --group dev pywrangler dev         # the Worker on this machine, before a deploy
cd remote-mcp/dist && uv run --group dev pywrangler deploy       # needs the maintainer's Cloudflare login
uv run --group dev pywrangler secret put OPENAI_APPS_CHALLENGE  # the token the directory gives, once
```

Measured on the first deploy (2026-12-05):

- `pywrangler` needs uv 0.13.4 or later. The dev group in [`pyproject.toml`](pyproject.toml) puts one in the project's
  environment, so the system's uv stays as it is.
- `pywrangler dev` does not show everything. On deploy, Cloudflare imports the module once to take a memory snapshot,
  and a file written during that import is gone when a request runs. So the data files go to disk on each tool call
  (`_ensure_data`), and a test removes them after the import to prove it.
