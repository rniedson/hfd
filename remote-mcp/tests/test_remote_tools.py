import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parent
sys.path[:0] = [str(HERE / "src"), str(ROOT / "higgsfield-director" / "scripts")]
import remote_tools as rt  # noqa: E402

PROJECT = json.loads((ROOT / "higgsfield-director/templates/project.json").read_text(encoding="utf-8"))
EVALUATION = json.loads((ROOT / "higgsfield-director/templates/evaluation.json").read_text(encoding="utf-8"))


def post(message):
    status, headers, body = rt.handle_http("POST", "/mcp", json.dumps(message))
    return status, headers, json.loads(body) if body else None


def call(name, **arguments):
    status, _, out = post({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                           "params": {"name": name, "arguments": arguments}})
    assert status == 200
    return out["result"]


class Transport(unittest.TestCase):
    def test_initialize_list_ping_and_a_notification(self):
        s, h, out = post({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                          "params": {"protocolVersion": "2025-06-18"}})
        self.assertEqual((s, h["Content-Type"]), (200, "application/json"))
        self.assertEqual(out["result"]["protocolVersion"], "2025-06-18")
        self.assertEqual(out["result"]["serverInfo"]["name"], "ai-video-director")
        s, _, out = post({"jsonrpc": "2.0", "id": 2, "method": "initialize", "params": {"protocolVersion": "1999"}})
        self.assertEqual(out["result"]["protocolVersion"], rt.VERSIONS[0])
        self.assertEqual(post({"jsonrpc": "2.0", "method": "notifications/initialized"})[:1], (202,))
        names = [t["name"] for t in post({"jsonrpc": "2.0", "id": 3, "method": "tools/list"})[2]["result"]["tools"]]
        self.assertEqual(names, ["validate", "compile", "budget", "optics", "score", "models"])
        self.assertEqual(post({"jsonrpc": "2.0", "id": 4, "method": "ping"})[2]["result"], {})
        self.assertEqual(post({"jsonrpc": "2.0", "id": 5, "method": "resources/list"})[2]["error"]["code"], -32601)

    def test_http_edges(self):
        self.assertEqual(rt.handle_http("GET", "/mcp", "")[0], 405)
        self.assertEqual(rt.handle_http("POST", "/other", "{}")[0], 404)
        self.assertEqual(rt.handle_http("POST", "/mcp", "not json")[0], 400)
        self.assertEqual(rt.handle_http("POST", "/mcp", "x" * (rt.MAX_BODY + 1))[0], 413)
        self.assertEqual(json.loads(rt.handle_http("GET", "/", "")[2])["mcp"], "/mcp")
        self.assertEqual(post([{"jsonrpc": "2.0", "id": 1, "method": "ping"}])[2]["error"]["code"], -32600)

    def test_the_domain_challenge(self):
        self.assertEqual(rt.handle_http("GET", rt.CHALLENGE, "")[0], 404, "no token, no page")
        self.assertEqual(rt.handle_http("GET", rt.CHALLENGE, "", {"OPENAI_APPS_CHALLENGE": "abc"})[1:],
                         ({"Content-Type": "text/plain", "Cache-Control": "no-store"}, "abc"))

    def test_every_tool_is_read_only_and_closed_world(self):
        for t in rt.TOOLS:
            self.assertTrue(t["annotations"]["readOnlyHint"])
            self.assertFalse(t["annotations"]["openWorldHint"])
            self.assertFalse(t["inputSchema"]["additionalProperties"])


class Tools(unittest.TestCase):
    def test_validate_compile_and_score_take_json(self):
        r = call("validate", project=PROJECT)
        self.assertFalse(r["isError"])
        self.assertEqual(r["structuredContent"]["errors"], [])
        r = call("compile", project=PROJECT)
        self.assertEqual(len(r["structuredContent"]["shots"]), len(PROJECT["shots"]))
        self.assertIn("score", call("score", evaluation=EVALUATION)["structuredContent"])

    def test_a_project_with_errors_is_an_answer(self):
        r = call("validate", project={"title": "x", "shots": []})
        self.assertFalse(r["isError"])
        self.assertTrue(r["structuredContent"]["errors"])

    def test_budget_optics_and_models(self):
        out = call("budget", shots=2, test_cost=1000, final_cost=2000)["structuredContent"]
        self.assertEqual(len(out["shots"]), 2)
        self.assertIn("horizontal_fov_degrees", call("optics", focal_mm=35, distance_m=3)["structuredContent"])
        listing = call("models", type="video")["structuredContent"]
        self.assertGreater(listing["count"], 0)
        some = listing["models"][0]["id"]
        self.assertEqual(call("models", id=some)["structuredContent"]["id"], some)

    def test_refusals(self):
        for name, args, said in (("upscale", {}, "unknown tool"), ("validate", {}, "is required"),
                                 ("validate", {"project": "x"}, "must be an object"),
                                 ("validate", {"project": {}, "path": "/etc/passwd"}, "unknown argument"),
                                 ("optics", {"focal_mm": -1, "distance_m": 3}, "out of range"),
                                 ("models", {"type": "music"}, "not accepted"),
                                 ("budget", {"shots": 2}, "give a project"),
                                 ("models", {"id": "no-such-model"}, "not in the snapshot")):
            r = call(name, **args)
            self.assertTrue(r["isError"], (name, args))
            self.assertIn(said, json.loads(r["content"][0]["text"])["error"])


class Review(unittest.TestCase):
    """The review cases of the plugin for ChatGPT and Codex (.codex-plugin/openai-listing.json) are about this server:
    the tools they name are its tools, and the figures they expect are the ones it computes."""
    CASES = json.loads((ROOT / ".codex-plugin/openai-listing.json").read_text(encoding="utf-8"))["review"]["test_cases"]

    def test_each_positive_case_names_tools_of_this_server(self):
        for case in self.CASES["positive"]:
            for name in case["tools_triggered"].split(","):
                self.assertIn(name.strip(), rt.BY_NAME, case["description"])

    def test_the_figures_a_case_expects_are_the_server_s(self):
        expected = {c["tools_triggered"]: c["expected_behavior"] for c in self.CASES["positive"]}
        o = rt.run("optics", {"focal_mm": 35, "distance_m": 3, "aperture": 2.8})
        for figure in (f"{round(o['horizontal_fov_degrees'])} degrees", f"{round(o['frame_width_m'])} m wide",
                       f"{o['focus_from_m']:.1f} m to {o['focus_to_m']:.1f} m"):
            self.assertIn(figure, expected["optics"])
        b = rt.run("budget", {"shots": 4, "test_cost": 1000, "final_cost": 2000, "attempts": 2})
        for figure in (f"{b['base']:.0f}", f"{b['reserve_pct']:.0f}%", f"{b['reserve']:.0f}", f"{b['total']:.0f}"):
            self.assertIn(figure, expected["budget"])


class Bundle(unittest.TestCase):
    def test_the_bundle_embeds_the_data_and_takes_nothing_else(self):
        sys.path.insert(0, str(HERE))
        import build
        with tempfile.TemporaryDirectory() as d:
            out = build.build(Path(d) / "dist")
            self.assertEqual(sorted(p.name for p in (out / "src").iterdir()),
                             ["entry.py", "hfd.py", "hfd_data.py", "remote_tools.py"])
            self.assertEqual((out / "src/hfd.py").read_bytes(),
                             (ROOT / "higgsfield-director/scripts/hfd.py").read_bytes())
            # the module must load as Python (JSON's null once broke the Worker at start) and give back each file whole
            spec = importlib.util.spec_from_file_location("hfd_data_built", out / "src/hfd_data.py")
            data = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(data)
            self.assertEqual(sorted(data.FILES), ["models.json", "weights.json"])
            for name, text in data.FILES.items():
                self.assertEqual(text, (ROOT / "higgsfield-director/data" / name).read_text(encoding="utf-8"))
            self.assertEqual(data.VERSION, json.loads((ROOT / ".claude-plugin/plugin.json").read_text())["version"])
            # the bundle answers alone, as the Worker runs it: only its src/ on the path, the data from hfd_data. The
            # data folder is removed after the import, as Cloudflare's memory snapshot loses what the import wrote.
            probe = ("import json, shutil, remote_tools as rt\n"
                     "shutil.rmtree(rt.DATA, ignore_errors=True)\n"
                     "s, h, b = rt.handle_http('POST', '/mcp', json.dumps({'jsonrpc': '2.0', 'id': 1, "
                     "'method': 'tools/call', 'params': {'name': 'models', 'arguments': {'type': 'video'}}}))\n"
                     "r = json.loads(b)['result']\n"
                     "print(json.dumps([s, r['isError'], r['structuredContent']['count'] > 0, rt._version()]))\n")
            run = subprocess.run([sys.executable, "-I", "-c", f"import sys; sys.path.insert(0, {str(out / 'src')!r})\n"
                                  + probe], capture_output=True, text=True, cwd=d, timeout=60)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(json.loads(run.stdout), [200, False, True, data.VERSION])


if __name__ == "__main__":
    unittest.main()
