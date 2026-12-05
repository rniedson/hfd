"""remote_tools — the offline tools of hfd.py as a remote MCP server over Streamable HTTP, stateless.

The plugin directory of ChatGPT and Codex counts a plugin as more than skills only when its mcp.json names a remote
server, so this one runs on Cloudflare Workers at https://mcp.niedson.com/mcp (src/entry.py adapts it). A remote
server cannot read the user's files, so each tool takes the project or the evaluation as JSON in its arguments.

What it does not do: generate, spend credits, call a generation service, store or log what it is sent, or ask for any
credential. Every tool is a computation on its arguments. Standard library only; tested with plain Python.

    handle_http(method, path, body_text, env=None) -> (status, headers, body_text)
"""
import json
import tempfile
from pathlib import Path

import hfd

try:  # the Worker's bundle embeds the skill's data files (build.py writes hfd_data.py)
    import hfd_data
except ImportError:  # in the repository, hfd.py finds them in the skill's data/ folder
    hfd_data = None

DATA = Path(tempfile.gettempdir()) / "ai-video-director-data"
if hfd_data is not None:
    hfd.DATA, hfd.MODELS = DATA, DATA / "models.json"


def _ensure_data():
    """Write the embedded data files where hfd.py reads them, if they are not there. Called on each tool call, not at
    import: Cloudflare imports the module once at deploy for a memory snapshot, and a file written then is gone when a
    request runs (the models tool came back empty on the first deploy, while wrangler dev, with no snapshot, worked)."""
    if hfd_data is None:
        return
    for name, text in hfd_data.FILES.items():
        path = DATA / name
        if not path.exists():
            DATA.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")

NAME = "ai-video-director"
VERSIONS = ("2026-07-28", "2025-11-25", "2025-06-18", "2025-03-26")
CHALLENGE = "/.well-known/openai-apps-challenge"
MAX_BODY = 1024 * 1024
JSON_HEADERS = {"Content-Type": "application/json", "Cache-Control": "no-store"}

PROJECT = {"type": "object", "description": "the project as JSON (the shape of templates/project.json of the skill)"}
READ_ONLY = {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}


def _tool(name, title, description, properties, required=()):
    return {"name": name, "title": title, "description": description, "annotations": READ_ONLY,
            "inputSchema": {"type": "object", "properties": properties, "required": list(required),
                            "additionalProperties": False}}


TOOLS = [
    _tool("validate", "Validate a video project",
          "Check a video project before any credit is spent: structure, camera text, dialogue length, timeline, "
          "continuity, the 180-degree axis and the model's limits from the dated snapshot. Returns errors and warnings.",
          {"project": PROJECT}, ["project"]),
    _tool("compile", "Compile the prompts of a project",
          "One prompt per shot, joined only from the fields the project fills in, with the parameters a generation "
          "needs. Returns the project's errors instead when it has any.", {"project": PROJECT}, ["project"]),
    _tool("budget", "Total a budget in credits",
          "The total in credits from the shots' quoted costs, attempts and a reserve; it refuses to guess a price. "
          "Give a project whose shots carry test_cost and final_cost, or a number of shots with a test and a final "
          "cost.",
          {"project": PROJECT, "shots": {"type": "integer", "minimum": 1, "maximum": 10000},
           "test_cost": {"type": "number", "minimum": 0}, "final_cost": {"type": "number", "minimum": 0},
           "attempts": {"type": "integer", "minimum": 1, "maximum": 20},
           "reserve": {"type": "number", "minimum": 0, "maximum": 100}}),
    _tool("optics", "Work out lens optics",
          "Field of view, frame width, depth of field and hyperfocal distance for a focal length in mm, a distance in "
          "m and an aperture, on a full-frame sensor. It describes the look; it is not a model parameter.",
          {"focal_mm": {"type": "number", "exclusiveMinimum": 0, "maximum": 2000},
           "distance_m": {"type": "number", "exclusiveMinimum": 0, "maximum": 100000},
           "aperture": {"type": "number", "exclusiveMinimum": 0, "maximum": 128}}, ["focal_mm", "distance_m"]),
    _tool("score", "Score a generated result",
          "A weighted score of a prompt or a generated result, with evidence per criterion; a critical failure "
          "blocks it.", {"evaluation": {"type": "object", "description": "the evaluation as JSON (the shape of "
                                                                         "templates/evaluation.json of the skill)"}},
          ["evaluation"]),
    _tool("models", "Read the model snapshot",
          "The dated snapshot of generation models: by type, by search terms, or one model by id. The snapshot has a "
          "date; a live catalog wins over it.",
          {"type": {"type": "string", "enum": ["video", "image", "audio", "3d"]},
           "search": {"type": "string", "maxLength": 200}, "id": {"type": "string", "maxLength": 200}}),
]
BY_NAME = {t["name"]: t for t in TOOLS}


class Refused(Exception):
    pass


def _check(name, args):
    tool = BY_NAME.get(name)
    if tool is None:
        raise Refused(f"unknown tool {name!r}")
    if not isinstance(args, dict):
        raise Refused("arguments must be an object")
    props = tool["inputSchema"]["properties"]
    for key, value in args.items():
        spec = props.get(key)
        if spec is None:
            raise Refused(f"{name}: unknown argument {key!r}")
        kind = spec["type"]
        ok = {"object": isinstance(value, dict), "string": isinstance(value, str),
              "integer": isinstance(value, int) and not isinstance(value, bool),
              "number": isinstance(value, (int, float)) and not isinstance(value, bool)}[kind]
        if not ok:
            raise Refused(f"{name}: {key} must be a{'n' if kind[0] in 'aeiou' else ''} {kind}")
        if kind in ("integer", "number"):
            if ("minimum" in spec and value < spec["minimum"]) or ("maximum" in spec and value > spec["maximum"]) \
                    or ("exclusiveMinimum" in spec and value <= spec["exclusiveMinimum"]):
                raise Refused(f"{name}: {key} is out of range")
        if kind == "string" and (len(value) > spec.get("maxLength", 10 ** 6)
                                 or ("enum" in spec and value not in spec["enum"])):
            raise Refused(f"{name}: {key} is not accepted")
    for key in tool["inputSchema"]["required"]:
        if key not in args:
            raise Refused(f"{name}: {key} is required")


def _models(a):
    ns = type("A", (), {"import_files": None, "out": None, "snapshot": None, "id": a.get("id"),
                        "type": a.get("type"), "search": a.get("search")})()
    return hfd._models_cli(ns)


def run(name, args):
    """The result of a tool, as hfd.py gives it."""
    _check(name, args)
    _ensure_data()
    if name == "validate":
        return hfd.validate(args["project"])
    if name == "compile":
        return hfd.compile_project(args["project"])
    if name == "budget":
        reserve = args.get("reserve", 20.0)
        if "project" in args:
            return hfd.budget(args["project"].get("shots"), reserve, args.get("attempts"))
        if not {"shots", "test_cost", "final_cost"} <= set(args):
            raise Refused("budget: give a project, or shots, test_cost and final_cost")
        n = args.get("attempts", 2)
        return hfd.budget([{"id": f"T{i + 1:02}", "test_cost": args["test_cost"], "final_cost": args["final_cost"],
                            "attempts": n} for i in range(args["shots"])], reserve)
    if name == "optics":
        return hfd.optics(args["focal_mm"], args["distance_m"], args.get("aperture", 2.8))
    if name == "score":
        return hfd.score(args["evaluation"])
    return _models(args)


def call(name, args):
    try:
        out = run(name, args)
    except Refused as e:
        return {"content": [{"type": "text", "text": json.dumps({"error": str(e)})}], "isError": True}
    except hfd.Error as e:
        return {"content": [{"type": "text", "text": json.dumps({"error": str(e)})}], "isError": True}
    text = json.dumps(out, ensure_ascii=False)
    result = {"content": [{"type": "text", "text": text}], "isError": False}
    if isinstance(out, dict):
        result["structuredContent"] = out
    return result


def answer(msg):
    """The JSON-RPC answer to one message, or None for a notification."""
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or not isinstance(msg.get("method"), str):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "invalid request"}}
    method, mid = msg["method"], msg.get("id")
    if "id" not in msg:
        return None
    params = msg.get("params") if isinstance(msg.get("params"), dict) else {}
    if method == "initialize":
        asked = params.get("protocolVersion")
        result = {"protocolVersion": asked if asked in VERSIONS else VERSIONS[0],
                  "capabilities": {"tools": {"listChanged": False}},
                  "serverInfo": {"name": NAME, "title": "AI Video Director", "version": _version()},
                  "instructions": "Offline tools for planning AI-generated video: validate a project, compile its "
                                  "prompts, total a budget, work out optics, score a result, read a dated model "
                                  "snapshot. They never generate or spend credits, and keep nothing they are sent."}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        result = call(params.get("name"), params.get("arguments") or {})
    else:
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"method not found: {method}"}}
    return {"jsonrpc": "2.0", "id": mid, "result": result}


def _version():
    return getattr(hfd_data, "VERSION", None) or "dev"


def handle_http(method, path, body_text, env=None):
    """(status, headers, body) for one HTTP request. POST /mcp takes one JSON-RPC message."""
    env = env or {}
    if path == CHALLENGE:
        token = env.get("OPENAI_APPS_CHALLENGE")
        if method != "GET" or not token:
            return 404, {"Content-Type": "text/plain"}, "not found"
        return 200, {"Content-Type": "text/plain", "Cache-Control": "no-store"}, token
    if path in ("/", ""):
        info = {"name": NAME, "mcp": "/mcp", "tools": [t["name"] for t in TOOLS],
                "source": "https://github.com/rniedson/hfd", "privacy": "https://rniedson.github.io/hfd/privacy/"}
        return 200, JSON_HEADERS, json.dumps(info)
    if path != "/mcp":
        return 404, {"Content-Type": "text/plain"}, "not found"
    if method != "POST":
        return 405, {"Allow": "POST", "Content-Type": "text/plain"}, "method not allowed"
    if len(body_text or "") > MAX_BODY:
        return 413, JSON_HEADERS, json.dumps({"jsonrpc": "2.0", "id": None,
                                              "error": {"code": -32600, "message": "request too large"}})
    try:
        msg = json.loads(body_text or "")
    except ValueError:
        return 400, JSON_HEADERS, json.dumps({"jsonrpc": "2.0", "id": None,
                                              "error": {"code": -32700, "message": "parse error"}})
    out = answer(msg)
    if out is None:
        return 202, {}, ""
    return 200, JSON_HEADERS, json.dumps(out, ensure_ascii=False)
