#!/usr/bin/env python3
"""mcp_server — the offline tools of hfd.py as an MCP server over stdio, for Claude Code and Codex.

The agent calls a tool instead of writing a shell command: validate a project, compile its prompts, total a budget,
read the day's price table or the model snapshot, work out optics, score an evaluation, export the script. Each tool
runs `hfd.py` with the arguments it is given, as a list (no shell), and returns its JSON.

    python3 mcp_server.py        # speaks MCP (JSON-RPC 2.0, one message per line) on stdin and stdout

What it does not do: touch the network, generate, spend credits, or call Higgsfield. `connector.py` (the quotes, with
the operator's sign-in) and `hfd.py upscale` (local video files) stay commands the operator runs. Paths are relative to
the `cwd` a tool is given, or to the folder the server was started in; give the project folder as `cwd`, since a
plugin's server may start in the plugin's own folder. Standard library only (Python 3.9+).
"""
import json
import os
import subprocess
import sys
from pathlib import Path

HFD = Path(__file__).resolve().parent / "hfd.py"
PROTOCOL = "2025-06-18"


def _version():
    """The plugin's version, from the manifest beside the skill wherever it was installed; none is written here."""
    here = Path(__file__).resolve().parent
    for manifest in (here.parents[1] / ".claude-plugin/plugin.json", here.parents[2] / ".claude-plugin/plugin.json",
                     here.parents[2] / "plugin.json"):
        try:
            return json.loads(manifest.read_text(encoding="utf-8"))["version"]
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return "unknown"


# The skill folder's name: higgsfield-director here, the plugin's own name in the ZIP for ChatGPT and Codex.
NAME = Path(__file__).resolve().parents[1].name
SERVER = {"name": NAME, "version": _version()}
TIMEOUT = 120

CWD = {"type": "string", "description": "the operator's project folder (absolute); paths are relative to it"}
SNAPSHOT = {"type": "string", "description": "a models snapshot to use instead of the skill's data/models.json"}


def _tool(name, description, properties, required=(), read_only=True):
    return {"name": name, "description": description,
            "inputSchema": {"type": "object", "properties": {**properties, "cwd": CWD}, "required": list(required),
                            "additionalProperties": False},
            "annotations": {"readOnlyHint": read_only, "destructiveHint": False, "openWorldHint": False}}


TOOLS = [
    _tool("validate", "Check a project file before any credit is spent: structure, camera text, dialogue length, "
          "timeline, continuity, the 180-degree axis, model limits. Returns errors and warnings.",
          {"project": {"type": "string", "description": "the project.json"}, "snapshot": SNAPSHOT}, ["project"]),
    _tool("compile", "One prompt per shot, joined only from the fields filled in, plus the parameters ready for the "
          "connector's quote and generation.",
          {"project": {"type": "string"}, "text": {"type": "boolean", "description": "only the prompts, to copy"},
           "snapshot": SNAPSHOT}, ["project"]),
    _tool("budget", "The total in credits from real quotes, attempts and a reserve; refuses to guess a price. Give a "
          "project, or shots with a test and a final cost.",
          {"project": {"type": "string"}, "shots": {"type": "integer", "minimum": 1},
           "test_cost": {"type": "number", "minimum": 0}, "final_cost": {"type": "number", "minimum": 0},
           "attempts": {"type": "integer", "minimum": 1}, "reserve": {"type": "number", "minimum": 0},
           "prices": {"type": "boolean", "description": "fill the shots without a price from today's table"},
           "snapshot": SNAPSHOT}),
    _tool("prices", "Read the day's price table of the project, or list the free estimate requests that make it "
          "(plan). It never asks the connector for anything itself.",
          {"plan": {"type": "boolean"}, "type": {"type": "string", "enum": ["video", "image", "all"]},
           "models": {"type": "string", "description": "comma-separated model ids"},
           "file": {"type": "string", "description": "the table (default .higgsfield-director/prices.json)"},
           "snapshot": SNAPSHOT}),
    _tool("models", "Read the model snapshot: by type, by a search term, or one model by id. The snapshot is dated; the "
          "live catalog wins.",
          {"type": {"type": "string", "enum": ["video", "image", "audio", "3d"]}, "search": {"type": "string"},
           "id": {"type": "string"}, "snapshot": SNAPSHOT}),
    _tool("optics", "Field of view, frame width, depth of field and hyperfocal distance for a focal length, a distance "
          "and an aperture.",
          {"focal_mm": {"type": "number", "exclusiveMinimum": 0}, "distance_m": {"type": "number", "exclusiveMinimum": 0},
           "aperture": {"type": "number", "exclusiveMinimum": 0}}, ["focal_mm", "distance_m"]),
    _tool("score", "A weighted score of a generated result, with evidence per criterion; a critical failure blocks.",
          {"evaluation": {"type": "string", "description": "the evaluation.json"}}, ["evaluation"]),
    _tool("export", "Write script.md, shots.csv and, when a shot has dialogue, subtitles.srt for a project, into a "
          "folder.", {"project": {"type": "string"}, "folder": {"type": "string"}, "snapshot": SNAPSHOT},
          ["project", "folder"], read_only=False),
]
BY_NAME = {t["name"]: t for t in TOOLS}


class Refused(Exception):
    pass


def arguments(name, args):
    """The hfd.py command line for a tool call, checked against the tool's schema."""
    tool = BY_NAME.get(name)
    if tool is None:
        raise Refused(f"unknown tool {name!r}")
    if not isinstance(args, dict):
        raise Refused("arguments must be an object")
    props = tool["inputSchema"]["properties"]
    for key, value in args.items():
        if key not in props:
            raise Refused(f"{name}: unknown argument {key!r}")
        kind = props[key].get("type")
        ok = {"string": isinstance(value, str), "boolean": isinstance(value, bool),
              "integer": isinstance(value, int) and not isinstance(value, bool),
              "number": isinstance(value, (int, float)) and not isinstance(value, bool)}[kind]
        if not ok:
            raise Refused(f"{name}: {key} must be a {kind}")
        if kind == "string" and (value.startswith("-") or "\0" in value):
            raise Refused(f"{name}: {key} may not start with '-'")
        if "enum" in props[key] and value not in props[key]["enum"]:
            raise Refused(f"{name}: {key} must be one of {', '.join(props[key]['enum'])}")
    for key in tool["inputSchema"]["required"]:
        if key not in args:
            raise Refused(f"{name}: {key} is required")
    a = args
    opt = lambda key, flag: [flag, str(a[key])] if key in a else []  # noqa: E731
    snap = opt("snapshot", "--snapshot")
    if name == "validate":
        return ["validate", *snap, a["project"]]
    if name == "compile":
        return ["compile", *snap, *(["--text"] if a.get("text") else []), a["project"]]
    if name == "budget":
        if "project" not in a and not {"shots", "test_cost", "final_cost"} <= set(a):
            raise Refused("budget: give a project, or shots, test_cost and final_cost")
        return ["budget", *opt("shots", "--shots"), *opt("test_cost", "--test-cost"),
                *opt("final_cost", "--final-cost"), *opt("attempts", "--attempts"), *opt("reserve", "--reserve"),
                *(["--prices"] if a.get("prices") else []), *snap, *([a["project"]] if "project" in a else [])]
    if name == "prices":
        return ["prices", *(["--plan"] if a.get("plan") else []), *opt("type", "--type"), *opt("models", "--models"),
                *opt("file", "--file"), *snap]
    if name == "models":
        return ["models", *snap, *opt("type", "--type"), *opt("search", "--search"), *opt("id", "--id")]
    if name == "optics":
        return ["optics", str(a["focal_mm"]), str(a["distance_m"]), *([str(a["aperture"])] if "aperture" in a else [])]
    if name == "score":
        return ["score", a["evaluation"]]
    return ["export", *snap, a["project"], a["folder"]]


def call(name, args):
    """Run hfd.py for a tool call and give the MCP result."""
    try:
        argv = arguments(name, args)
        cwd = args.get("cwd") or os.getcwd()
        if not os.path.isabs(cwd) or not os.path.isdir(cwd):
            raise Refused(f"cwd {cwd!r} is not an absolute path to a folder")
    except Refused as e:
        return {"content": [{"type": "text", "text": json.dumps({"error": str(e)})}], "isError": True}
    try:
        p = subprocess.run([sys.executable, str(HFD), *argv], cwd=cwd, capture_output=True, text=True,
                           timeout=TIMEOUT, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return {"content": [{"type": "text", "text": json.dumps({"error": f"hfd.py took over {TIMEOUT} s"})}],
                "isError": True}
    text = (p.stdout or "").strip() or (p.stderr or "").strip()
    # Exit code 1 is a project with errors: an answer, listed in "errors". Exit code 2 is a usage or input error.
    return {"content": [{"type": "text", "text": text}], "isError": p.returncode not in (0, 1)}


def handle(msg):
    """The answer to one JSON-RPC message, or None for a notification."""
    method, mid = msg.get("method"), msg.get("id")
    if mid is None:
        return None
    if method == "initialize":
        version = (msg.get("params") or {}).get("protocolVersion") or PROTOCOL
        result = {"protocolVersion": version, "capabilities": {"tools": {"listChanged": False}}, "serverInfo": SERVER,
                  "instructions": f"The offline tools of the {NAME} skill. They never generate or spend "
                                  "credits; pass the operator's project folder as cwd."}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        params = msg.get("params") or {}
        result = call(params.get("name"), params.get("arguments") or {})
    else:
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"method not found: {method}"}}
    return {"jsonrpc": "2.0", "id": mid, "result": result}


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            out = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}
        else:
            out = handle(msg) if isinstance(msg, dict) else \
                {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "invalid request"}}
        if out is not None:
            sys.stdout.write(json.dumps(out) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
