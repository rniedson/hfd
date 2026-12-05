import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
SERVER = SKILL / "scripts" / "mcp_server.py"
sys.path.insert(0, str(SKILL / "scripts"))
import mcp_server  # noqa: E402


def talk(*messages, cwd=None):
    """Send JSON-RPC messages to the server over stdio and return its answers by id."""
    text = "".join(json.dumps(m) + "\n" for m in messages)
    p = subprocess.run([sys.executable, str(SERVER)], input=text, capture_output=True, text=True, timeout=120,
                       cwd=cwd or SKILL)
    return {a["id"]: a for a in map(json.loads, p.stdout.splitlines())}


def tool(i, name, **arguments):
    return {"jsonrpc": "2.0", "id": i, "method": "tools/call", "params": {"name": name, "arguments": arguments}}


class Protocol(unittest.TestCase):
    def test_initialize_list_and_ping(self):
        out = talk({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
                   {"jsonrpc": "2.0", "method": "notifications/initialized"},
                   {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
                   {"jsonrpc": "2.0", "id": 3, "method": "ping"},
                   {"jsonrpc": "2.0", "id": 4, "method": "resources/list"})
        self.assertEqual(sorted(out), [1, 2, 3, 4], "a notification gets no answer")
        self.assertEqual(out[1]["result"]["serverInfo"]["name"], "higgsfield-director")
        self.assertIn("tools", out[1]["result"]["capabilities"])
        names = [t["name"] for t in out[2]["result"]["tools"]]
        self.assertEqual(names, ["validate", "compile", "budget", "prices", "models", "optics", "score", "export"])
        self.assertEqual(out[3]["result"], {})
        self.assertEqual(out[4]["error"]["code"], -32601)

    def test_a_line_that_is_not_json(self):
        p = subprocess.run([sys.executable, str(SERVER)], input="not json\n", capture_output=True, text=True)
        self.assertEqual(json.loads(p.stdout)["error"]["code"], -32700)

    def test_only_export_writes(self):
        for t in mcp_server.TOOLS:
            self.assertEqual(t["annotations"]["readOnlyHint"], t["name"] != "export", t["name"])
            self.assertFalse(t["annotations"]["openWorldHint"], "no tool reaches the network")


class Tools(unittest.TestCase):
    def result(self, name, **arguments):
        r = talk(tool(1, name, **arguments))[1]["result"]
        text = r["content"][0]["text"]
        return r["isError"], json.loads(text)

    def test_validate_and_compile_a_template(self):
        error, out = self.result("validate", project="templates/project.json", cwd=str(SKILL))
        self.assertFalse(error)
        self.assertEqual(out["errors"], [])
        error, out = self.result("compile", project="templates/project.json", cwd=str(SKILL))
        self.assertFalse(error)
        self.assertIn("shots", json.dumps(out))

    def test_a_project_with_errors_is_an_answer(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "p.json").write_text(json.dumps({"title": "x", "shots": []}))
            error, out = self.result("validate", project="p.json", cwd=d)
        self.assertFalse(error, "exit code 1 lists the project's errors; it is not a failure of the tool")
        self.assertTrue(out["errors"])

    def test_optics_and_budget(self):
        error, out = self.result("optics", focal_mm=35, distance_m=3, aperture=2.8)
        self.assertFalse(error)
        self.assertIn("horizontal_fov_degrees", out)
        error, out = self.result("budget", shots=3, test_cost=1000, final_cost=2000)
        self.assertFalse(error)
        self.assertIn("total", json.dumps(out))

    def test_export_writes_where_it_is_told(self):
        with tempfile.TemporaryDirectory() as d:
            error, _ = self.result("export", project=str(SKILL / "templates/project.json"), folder="out", cwd=d)
            self.assertFalse(error)
            self.assertTrue(Path(d, "out", "script.md").is_file())


class Refusals(unittest.TestCase):
    def refused(self, name, **arguments):
        r = talk(tool(1, name, **arguments))[1]["result"]
        self.assertTrue(r["isError"], arguments)
        return json.loads(r["content"][0]["text"])["error"]

    def test_what_is_refused_before_hfd_runs(self):
        self.assertIn("unknown tool", self.refused("upscale", take="a.mp4"))
        self.assertIn("unknown argument", self.refused("validate", project="p.json", shell="rm -rf ~"))
        self.assertIn("is required", self.refused("validate"))
        self.assertIn("may not start with '-'", self.refused("validate", project="--help"))
        self.assertIn("must be a number", self.refused("optics", focal_mm="35", distance_m=3))
        self.assertIn("must be one of", self.refused("models", type="music"))
        self.assertIn("give a project", self.refused("budget", shots=2))
        self.assertIn("absolute path", self.refused("validate", project="p.json", cwd="relative/folder"))

    def test_arguments_become_a_list_never_a_shell_line(self):
        argv = mcp_server.arguments("validate", {"project": "a b; rm -rf ~", "snapshot": "s.json"})
        self.assertEqual(argv, ["validate", "--snapshot", "s.json", "a b; rm -rf ~"])


if __name__ == "__main__":
    unittest.main()
