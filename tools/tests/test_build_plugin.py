import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from build_plugin import (ASSETS, BRANCH, CLAUDE, CODEX, EDITION, EDITION_LISTING, LISTING, MCP_FILE,  # noqa: E402
                          MCP_SCHEMA, NOT_IN_LISTING, PORTABLE, PORTABLE_KEYS, SCHEMA, SKILL, Error, build, commit,
                          component_files, left_out, listing_problems, rewrite_links, zip_plugin)
from public_boundary import published_files  # noqa: E402

BASE = ("https://github.com/example/hfd", "v9.9.9")
IN_PLUGIN = f"skills/{SKILL}"
# The plugin for ChatGPT and Codex has its own, neutral name (.codex-plugin/openai-listing.json).
OPENAI_NAME = json.loads((ROOT / LISTING).read_text(encoding="utf-8"))["name"]
OPENAI_IN = f"skills/{OPENAI_NAME}"
SANDBOX_NAME = "video-planner"
# The review cases the directory's first review of a plugin with an MCP server takes: five positive, three negative.
SANDBOX_REVIEW = {"test_cases": {
    "positive": [{"description": f"Case {i}", "prompt": f"Plan shot {i}.", "tools_triggered": "plan",
                  "expected_behavior": f"Plans shot {i}."} for i in range(1, 6)],
    "negative": [{"description": f"Refusal {i}", "prompt": f"Do unrelated thing {i}."} for i in range(1, 4)]}}
# A git that reads nobody's settings: a signing rule or a hook of the machine must not decide these tests.
GIT_ENV = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_NAME": "Test",
           "GIT_AUTHOR_EMAIL": "test@example.com", "GIT_COMMITTER_NAME": "Test",
           "GIT_COMMITTER_EMAIL": "test@example.com"}
CLAUDE_ICON = ".claude-plugin/icon.png"
SANDBOX_IN = f"skills/{SANDBOX_NAME}"
SANDBOX_TREE = sorted([CLAUDE_ICON, ".claude-plugin/plugin.json", "LICENSE", "README.md", "assets/icon.png", "plugin.json",
                       f"{SANDBOX_IN}/SKILL.md", f"{SANDBOX_IN}/data/x.json", f"{SANDBOX_IN}/scripts/run.sh", MCP_FILE])
# Claude's: the pre-production edition, its manifest and icon, the license; not the skill, no scripts, no components.
EDITION_NAME = json.loads((ROOT / EDITION_LISTING).read_text(encoding="utf-8"))["name"]
SANDBOX_EDITION = "shot-planner"
SANDBOX_EDITION_LISTING = {"name": SANDBOX_EDITION, "displayName": "Shot Planner", "description": "Plans shots.",
                           "keywords": ["planning"], "homepage": "https://example.com/edition"}
SANDBOX_CLAUDE = sorted([CLAUDE_ICON, ".claude-plugin/plugin.json", "LICENSE", "README.md",
                         f"skills/{SANDBOX_EDITION}/SKILL.md"])


def files_of(folder):
    return {f.relative_to(folder).as_posix(): f.read_bytes() for f in Path(folder).rglob("*") if f.is_file()}


def png(width, height):
    """The first bytes of a PNG of this size: all the build reads of a picture."""
    return b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + b"IHDR" + struct.pack(">II", width, height) + b"\x08\x06\0\0\0"


class Repository(unittest.TestCase):
    """The plugin built from this repository: the skill, a manifest for each directory, the icon and the license."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.out = self.tmp / "plugin"
        self.manifest, self.files = build(ROOT, self.out, "openai")
        self.root_claude = json.loads((ROOT / CLAUDE).read_text(encoding="utf-8"))
        self.root_codex = json.loads((ROOT / CODEX).read_text(encoding="utf-8"))

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_it_is_the_skill_its_readme_two_manifests_the_icon_and_the_license(self):
        skill = {p[len(SKILL) + 1:] for p in published_files(ROOT) if p.startswith(SKILL + "/")}
        expected = {f"{OPENAI_IN}/{rel}" for rel in skill - {"README.md"} if not left_out(rel)} | {
            "README.md", CLAUDE, CLAUDE_ICON, PORTABLE, "LICENSE", f"{ASSETS}/icon.png", MCP_FILE,
            *component_files(ROOT)}
        self.assertEqual(set(files_of(self.out)), expected)
        self.assertEqual(set(self.files), expected)
        self.assertTrue((self.out / OPENAI_IN / "SKILL.md").is_file())

    def test_claude_s_manifest_is_the_root_one_without_skills(self):
        built = json.loads((self.out / CLAUDE).read_text(encoding="utf-8"))
        self.assertEqual(built, self.manifest)
        self.assertNotIn("skills", built, "the skills/ folder is found by itself")
        self.assertEqual(built["icon"], "./" + CLAUDE_ICON)
        self.assertEqual({k: v for k, v in built.items() if k != "icon"},
                         {k: v for k, v in self.root_claude.items() if k not in ("icon", "skills")})

    def test_the_agent_plugins_manifest_is_made_from_codex_s(self):
        built = json.loads((self.out / PORTABLE).read_text(encoding="utf-8"))
        self.assertEqual(built["$schema"], SCHEMA)
        self.assertEqual(set(built) - {"$schema", "extensions"}, set(PORTABLE_KEYS) & set(self.root_codex))
        for key in PORTABLE_KEYS:
            if key in self.root_codex and key != "name":
                self.assertEqual(built[key], self.root_codex[key], key)
        self.assertEqual(built["name"], OPENAI_NAME)
        self.assertEqual(list(built["extensions"]), ["com.openai"])
        interface = built["extensions"]["com.openai"]["interface"]
        self.assertEqual({k: v for k, v in interface.items() if k not in ("logo", "composerIcon")},
                         {k: v for k, v in self.root_codex["interface"].items() if k not in ("logo", "composerIcon")})
        self.assertEqual((interface["logo"], interface["composerIcon"]), (f"./{ASSETS}/icon.png",) * 2)

    def test_the_two_manifests_have_the_same_version(self):
        built = json.loads((self.out / PORTABLE).read_text(encoding="utf-8"))
        self.assertEqual(built["version"], self.manifest["version"])
        self.assertEqual((self.manifest["name"], built["name"]), (SKILL, OPENAI_NAME))

    def test_no_name_or_description_for_chatgpt_and_codex_names_another_platform(self):
        listing = json.loads((ROOT / LISTING).read_text(encoding="utf-8"))
        built = json.loads((self.out / PORTABLE).read_text(encoding="utf-8"))
        skill = (self.out / OPENAI_IN / "SKILL.md").read_text(encoding="utf-8").partition("\n---\n")[0]
        self.assertIn(f"name: {json.dumps(OPENAI_NAME)}", skill)
        self.assertIn(json.dumps(listing["skill"]["description"]), skill)
        texts = {"plugin": json.dumps({k: built[k] for k in ("name", "description", "keywords")}), "skill": skill,
                 "openai.yaml": (self.out / OPENAI_IN / "agents/openai.yaml").read_text(encoding="utf-8")}
        texts.update({rel: (self.out / rel).read_text(encoding="utf-8").partition("\n---\n")[0]
                      for rel in component_files(ROOT)})
        self.assertEqual(listing_problems(texts), [])
        self.assertIn(f"{OPENAI_NAME} skill", (self.out / "commands/plan.md").read_text(encoding="utf-8"))
        self.assertEqual(listing_problems({"x": "Plan video on Higgsfield"}), ["x: 'higgsfield'"])

    def test_the_icon_and_the_license_are_the_repository_s(self):
        self.assertEqual((self.out / ASSETS / "icon.png").read_bytes(), (ROOT / self.root_claude["icon"]).read_bytes())
        self.assertEqual((self.out / CLAUDE_ICON).read_bytes(), (ROOT / self.root_claude["icon"]).read_bytes())
        self.assertEqual((self.out / "LICENSE").read_bytes(), (ROOT / "LICENSE").read_bytes())

    def test_the_icon_is_a_square_png(self):
        head = (self.out / ASSETS / "icon.png").read_bytes()[:24]
        self.assertEqual(head[:8], b"\x89PNG\r\n\x1a\n")
        width, height = struct.unpack(">II", head[16:24])
        self.assertEqual(width, height)

    def test_what_is_not_markdown_keeps_its_bytes(self):
        for rel, data in files_of(self.out / OPENAI_IN).items():
            if not rel.lower().endswith(".md") and rel != "agents/openai.yaml":
                self.assertEqual(data, (ROOT / SKILL / rel).read_bytes(), rel)

    def test_the_readme_reads_from_the_plugin_s_root(self):
        readme = (self.out / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("](../", readme)
        self.assertIn(f"]({OPENAI_IN}/SKILL.md)", readme)
        self.assertIn(f"{self.manifest['repository']}/blob/v{self.manifest['version']}/README.md#quick-start", readme)
        self.assertFalse((self.out / OPENAI_IN / "README.md").exists(), "one README, at the root")

    def test_the_tests_and_the_blind_test_runner_stay_out_and_their_links_go_to_github(self):
        self.assertFalse((self.out / OPENAI_IN / "tests").exists())
        self.assertFalse((self.out / OPENAI_IN / "scripts/calibrate_claude_code.sh").exists())
        self.assertTrue((ROOT / SKILL / "scripts/calibrate_claude_code.sh").is_file(), "still in the repository")
        readme = (self.out / "README.md").read_text(encoding="utf-8")
        self.assertIn(f"{self.manifest['repository']}/blob/v{self.manifest['version']}/{SKILL}/tests/README.md", readme)

    def test_claude_s_plugin_is_the_pre_production_edition(self):
        manifest, files = build(ROOT, self.tmp / "claude")
        here = f"skills/{EDITION_NAME}"
        self.assertEqual(set(files), {CLAUDE, CLAUDE_ICON, "LICENSE", "README.md", f"{here}/SKILL.md"})
        listing = json.loads((ROOT / EDITION_LISTING).read_text(encoding="utf-8"))
        built = json.loads((self.tmp / "claude" / CLAUDE).read_text(encoding="utf-8"))
        self.assertEqual(built, manifest)
        for key, value in listing.items():
            self.assertEqual(built[key], value, key)
        self.assertEqual(built["version"], self.root_claude["version"])
        for key in ("documentationUrl", "supportUrl", "privacyPolicyUrl", "icon", "mcpServers", "skills"):
            self.assertNotIn(key, built, "a listing field the directory warns about; the form asks for it")
        self.assertEqual((self.tmp / "claude" / CLAUDE_ICON).read_bytes(), (ROOT / self.root_claude["icon"]).read_bytes())
        self.assertEqual((self.tmp / "claude/README.md").read_text(encoding="utf-8"),
                         (ROOT / EDITION / "README.md").read_text(encoding="utf-8"))
        for f in files:
            self.assertFalse(f.endswith((".py", ".sh", ".json")) and f != CLAUDE, f)
        text = " ".join((self.tmp / "claude" / f).read_text(encoding="utf-8").lower()
                        for f in files if f.endswith((".md", ".json")))
        for word in NOT_IN_LISTING:
            self.assertNotRegex(text, r"(?<![a-z])" + word + r"(?![a-z])")

    def test_the_zip_names_the_remote_mcp_server_only(self):
        mcp = json.loads((self.out / MCP_FILE).read_text(encoding="utf-8"))
        listing = json.loads((ROOT / LISTING).read_text(encoding="utf-8"))
        # the upload refuses a server without extensions["com.openai"].auth.type (6.5.0, 2026-12-05); this one asks
        # for no credential
        self.assertEqual(mcp, {"$schema": MCP_SCHEMA, "mcpServers": {OPENAI_NAME: {
            "type": "streamable-http", "url": listing["mcp_url"],
            "extensions": {"com.openai": {"auth": {"type": "none"}}}}}})
        self.assertTrue(listing["mcp_url"].startswith("https://"))
        self.assertTrue((self.out / OPENAI_IN / "scripts/mcp_server.py").is_file(), "the local server stays in the skill")

    def test_the_zip_carries_the_review_cases_of_the_listing(self):
        listing = json.loads((ROOT / LISTING).read_text(encoding="utf-8"))
        built = json.loads((self.out / PORTABLE).read_text(encoding="utf-8"))
        self.assertEqual(built["extensions"]["com.openai"]["review"], listing["review"])
        cases = listing["review"]["test_cases"]
        self.assertEqual((len(cases["positive"]), len(cases["negative"])), (5, 3))

    def test_two_builds_are_the_same(self):
        build(ROOT, self.tmp / "again", "openai")
        self.assertEqual(files_of(self.out), files_of(self.tmp / "again"))

    def test_the_zip_is_the_plugin_without_claude_s_manifest(self):
        result = zip_plugin(ROOT, self.tmp / "plugin.zip")
        with zipfile.ZipFile(self.tmp / "plugin.zip") as z:
            names = z.namelist()
            self.assertEqual(sorted(names), sorted(f for f in self.files if not f.startswith(".claude-plugin/")))
            self.assertIn(PORTABLE, names, "the manifest is at the ZIP's root")
            self.assertIsNone(z.testzip())
            for name in names:
                self.assertEqual(z.read(name), (self.out / name).read_bytes(), name)
            modes = {i.filename: (i.external_attr >> 16) & 0o777 for i in z.infolist()}
        self.assertEqual(modes[f"{OPENAI_IN}/scripts/upscale_bench.py"], 0o755)
        self.assertEqual(modes[PORTABLE], 0o644)
        self.assertEqual((result["files"], result["version"]), (len(names), self.manifest["version"]))

    def test_two_zips_are_the_same_bytes_and_a_file_is_never_overwritten(self):
        zip_plugin(ROOT, self.tmp / "a.zip")
        zip_plugin(ROOT, self.tmp / "b.zip")
        self.assertEqual((self.tmp / "a.zip").read_bytes(), (self.tmp / "b.zip").read_bytes())
        with self.assertRaisesRegex(Error, "exists already"):
            zip_plugin(ROOT, self.tmp / "a.zip")


class Links(unittest.TestCase):
    """A link follows a file of the skill to its place in the plugin, and one that leaves the skill goes to GitHub."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        for rel in ("README.md", "docs/guide.md", "docs/shot.PNG", f"{SKILL}/references/a.md"):
            (self.tmp / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.tmp / rel).write_text("x", encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def rewrite(self, text, rel="references/a.md"):
        return rewrite_links(text, rel, self.tmp, BASE)

    def test_a_file_a_folder_and_a_picture_outside_the_skill(self):
        self.assertEqual(self.rewrite("[g](../../docs/guide.md#part)"),
                         "[g](https://github.com/example/hfd/blob/v9.9.9/docs/guide.md#part)")
        self.assertEqual(self.rewrite("[d](../../docs)"), "[d](https://github.com/example/hfd/tree/v9.9.9/docs)")
        self.assertEqual(self.rewrite("![s](../../docs/shot.PNG)"),
                         "![s](https://github.com/example/hfd/raw/v9.9.9/docs/shot.PNG)")
        self.assertEqual(self.rewrite("[top](../README.md)", rel="README.md"),
                         "[top](https://github.com/example/hfd/blob/v9.9.9/README.md)")

    def test_html_and_reference_definitions(self):
        self.assertEqual(self.rewrite('<img src="../../docs/shot.PNG" width="170">'),
                         '<img src="https://github.com/example/hfd/raw/v9.9.9/docs/shot.PNG" width="170">')
        self.assertEqual(self.rewrite("<a href='../../docs/guide.md'>g</a>"),
                         "<a href='https://github.com/example/hfd/blob/v9.9.9/docs/guide.md'>g</a>")
        self.assertEqual(self.rewrite("[g]: ../../docs/guide.md"),
                         "[g]: https://github.com/example/hfd/blob/v9.9.9/docs/guide.md")

    def test_the_readme_moves_to_the_root_and_its_links_follow(self):
        self.assertEqual(self.rewrite("[s](SKILL.md) and [a](references/a.md#part)", rel="README.md"),
                         f"[s]({IN_PLUGIN}/SKILL.md) and [a]({IN_PLUGIN}/references/a.md#part)")
        self.assertEqual(self.rewrite("[the folder](.)", rel="README.md"), f"[the folder]({IN_PLUGIN})")
        self.assertEqual(self.rewrite("[the guide](../README.md)"), "[the guide](../../../README.md)")

    def test_what_stays_as_written(self):
        for text in ("[skill](../SKILL.md)", "[a](a.md#part)", "[b](./a.md)", "[site](https://example.com/x)",
                     "[here](#part)", "`[g](../../docs/guide.md)`", "```\n[g](../../docs/guide.md)\n```",
                     "[m](mailto:a@b.c)"):
            self.assertEqual(self.rewrite(text), text)

    def test_a_link_to_nothing_or_out_of_the_repository_is_refused(self):
        with self.assertRaisesRegex(Error, "broken link"):
            self.rewrite("[g](../../docs/missing.md)")
        with self.assertRaisesRegex(Error, "leaves the repository"):
            self.rewrite("[g](../../../elsewhere.md)")


class Sandbox(unittest.TestCase):
    """A small repository of the same shape, in a git of its own."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.repo = self.tmp / "repo"
        self.env = mock.patch.dict(os.environ, GIT_ENV)
        self.env.start()
        common = {"name": "higgsfield-director", "version": "9.9.9", "description": "A test.", "license": "MIT",
                  "repository": "https://github.com/example/hfd"}
        self.write(CLAUDE, json.dumps({**common, "icon": "./docs/assets/icon.png", "skills": ["./higgsfield-director"]}))
        self.write(CODEX, json.dumps({**common, "skills": "./higgsfield-director", "interface": {
            "displayName": "Director", "shortDescription": "A test", "longDescription": "A longer test.",
            "developerName": "Test", "category": "Creativity", "capabilities": [], "defaultPrompt": ["Plan it."],
            "websiteURL": "https://example.com/", "brandColor": "#101217", "logo": "./docs/assets/icon.png",
            "composerIcon": "./docs/assets/icon.png"}}))
        self.write(LISTING, json.dumps({"name": SANDBOX_NAME, "skill": {
            "description": "Plans a video.", "display_name": "Video Planner", "short_description": "Plan a video",
            "default_prompt": "Plan my video."}, "mcp_url": "https://mcp.example.com/mcp", "review": SANDBOX_REVIEW}))
        self.write("LICENSE", "MIT\n")
        self.write("README.md", "# Top\n")
        (self.repo / "docs/assets").mkdir(parents=True)
        (self.repo / "docs/assets/icon.png").write_bytes(png(512, 512))
        self.write(f"{SKILL}/SKILL.md", "---\nname: higgsfield-director\ndescription: \"A test.\"\n---\n")
        self.write(f"{SKILL}/README.md", "# The skill\n\nSee the [top](../README.md) and [the data](data/x.json).\n")
        self.write(f"{SKILL}/data/x.json", "{}\n")
        self.write(f"{SKILL}/scripts/run.sh", "#!/bin/sh\n")
        os.chmod(self.repo / SKILL / "scripts/run.sh", 0o755)
        self.write(EDITION_LISTING, json.dumps(SANDBOX_EDITION_LISTING))
        self.write(f"{EDITION}/SKILL.md", f"---\nname: {SANDBOX_EDITION}\ndescription: \"Plans shots.\"\n---\n")
        self.write(f"{EDITION}/README.md", "# Shot Planner\n")
        self.git("init", "--quiet", "--initial-branch=main")
        self.save("first")

    def tearDown(self):
        self.env.stop()
        shutil.rmtree(self.tmp)

    def write(self, rel, text):
        f = self.repo / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")

    def edit(self, rel, **fields):
        data = json.loads((self.repo / rel).read_text())
        for key, value in fields.items():
            data.pop(key, None) if value is None else data.update({key: value})
        (self.repo / rel).write_text(json.dumps(data))

    def interface(self, **fields):
        data = json.loads((self.repo / CODEX).read_text())
        for key, value in fields.items():
            data["interface"].pop(key, None) if value is None else data["interface"].update({key: value})
        (self.repo / CODEX).write_text(json.dumps(data))

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.repo), *args], capture_output=True, text=True,
                              check=True).stdout.strip()

    def save(self, message):
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", message)


class Build(Sandbox):
    def test_the_tree(self):
        _, files = build(self.repo, self.tmp / "out", "openai")
        self.assertEqual(files, SANDBOX_TREE)
        manifest, files = build(self.repo, self.tmp / "claude")
        self.assertEqual(files, SANDBOX_CLAUDE)
        self.assertEqual((manifest["name"], manifest["displayName"]), (SANDBOX_EDITION, "Shot Planner"))
        self.assertEqual((self.tmp / "out/README.md").read_text(encoding="utf-8"),
                         "# The skill\n\nSee the [top](https://github.com/example/hfd/blob/v9.9.9/README.md) and "
                         f"[the data]({SANDBOX_IN}/data/x.json).\n")
        self.assertTrue(os.access(self.tmp / "out" / SANDBOX_IN / "scripts/run.sh", os.X_OK), "a script stays executable")
        self.assertFalse(os.access(self.tmp / "out" / SANDBOX_IN / "data/x.json", os.X_OK))
        self.assertEqual((self.tmp / "claude/README.md").read_text(), "# Shot Planner\n")

    def test_a_name_or_description_naming_a_platform_stops_the_build_for_chatgpt_and_codex(self):
        self.write(LISTING, json.dumps({"name": SANDBOX_NAME, "skill": {
            "description": "Plans video on Higgsfield.", "display_name": "Video Planner",
            "short_description": "Plan a video", "default_prompt": "Plan my video."},
            "mcp_url": "https://mcp.example.com/mcp", "review": SANDBOX_REVIEW}))
        with self.assertRaisesRegex(Error, "names another platform: SKILL.md name and description: 'higgsfield'"):
            build(self.repo, self.tmp / "out", "openai")
        self.assertFalse((self.tmp / "out").exists())
        build(self.repo, self.tmp / "claude")  # Claude's plugin is the edition, which does not read that listing

    def test_the_review_cases_are_five_and_three_complete_and_neutral(self):
        def review(change):
            data = json.loads(json.dumps(SANDBOX_REVIEW))
            change(data["test_cases"])
            self.edit(LISTING, review=data)
        for change, said in [
                (lambda c: c["positive"].pop(), "positive takes exactly 5 cases"),
                (lambda c: c["negative"].append(dict(c["negative"][0])), "negative takes exactly 3 cases"),
                (lambda c: c["positive"][1].pop("tools_triggered"), "positive case 2 has no tools_triggered"),
                (lambda c: c["negative"][2].update(prompt=" "), "negative case 3 has no prompt"),
                (lambda c: c.pop("negative"), "takes positive and negative cases"),
                (lambda c: c["positive"][0].update(prompt="Make it look like Sora."), "review.test_cases.positive 1")]:
            review(change)
            with self.assertRaisesRegex(Error, said):
                build(self.repo, self.tmp / "out", "openai")
            self.assertFalse((self.tmp / "out").exists())
        self.edit(LISTING, review=None)
        with self.assertRaisesRegex(Error, "takes positive and negative cases"):
            build(self.repo, self.tmp / "out", "openai")
        build(self.repo, self.tmp / "claude")  # Claude's plugin does not read the listing

    def test_a_new_file_git_would_publish_goes_in_and_an_ignored_one_does_not(self):
        self.write(f"{SKILL}/references/new.md", "# New\n")
        self.write(".gitignore", "__pycache__/\n")
        self.write(f"{SKILL}/scripts/__pycache__/run.pyc", "x")
        _, files = build(self.repo, self.tmp / "out", "openai")
        self.assertIn(f"{SANDBOX_IN}/references/new.md", files)
        self.assertFalse(any("__pycache__" in f for f in files), files)

    def test_a_folder_with_files_is_refused(self):
        (self.tmp / "out").mkdir()
        (self.tmp / "out/keep.txt").write_text("mine")
        with self.assertRaisesRegex(Error, "not a new or empty folder"):
            build(self.repo, self.tmp / "out")
        self.assertEqual((self.tmp / "out/keep.txt").read_text(), "mine")

    def test_a_manifest_inside_the_skill_is_refused(self):
        # It would give Claude's directory the folder, and turn every linked install into higgsfield-director@skills-dir.
        self.write(f"{SKILL}/.claude-plugin/plugin.json", "{}")
        with self.assertRaisesRegex(Error, "linked install"):
            build(self.repo, self.tmp / "out", "openai")
        self.assertFalse((self.tmp / "out").exists())

    def test_a_link_inside_the_skill_to_nothing_leaves_no_folder_half_written(self):
        self.write(f"{SKILL}/README.md", "[gone](references/gone.md)\n")
        (self.tmp / "out").mkdir()
        with self.assertRaisesRegex(Error, f"broken link {SANDBOX_IN}/references/gone.md"):
            build(self.repo, self.tmp / "out", "openai")
        self.assertEqual(list((self.tmp / "out").iterdir()), [])

    def test_a_skill_without_its_readme_is_refused(self):
        (self.repo / SKILL / "README.md").unlink()
        with self.assertRaisesRegex(Error, "README.md: missing"):
            build(self.repo, self.tmp / "out", "openai")

    def test_claude_s_manifest_must_say_where_the_icon_and_the_repository_are(self):
        for field, value, said in (("icon", None, "no icon"), ("icon", "./docs/assets/none.png", "not a file"),
                                   ("icon", "../outside.png", "not a file"), ("version", "", "no version"),
                                   ("repository", "https://example.com/hfd", "not a GitHub address")):
            self.edit(CLAUDE, **{field: value})
            with self.assertRaisesRegex(Error, said):
                build(self.repo, self.tmp / "out")
            self.git("checkout", "--", CLAUDE)

    def test_the_two_manifests_must_agree(self):
        self.edit(CODEX, version="9.9.8")
        with self.assertRaisesRegex(Error, "version is '9.9.9' in .claude-plugin/plugin.json and '9.9.8'"):
            build(self.repo, self.tmp / "out")

    def test_what_the_directory_of_chatgpt_and_codex_asked_of_the_listing(self):
        for fields, said in (({"shortDescription": "x" * 31}, "shortDescription has 31 characters, 30 at most"),
                             ({"displayName": "x" * 31}, "displayName has 31 characters"),
                             ({"logo": None}, "interface.logo is missing"),
                             ({"category": None}, "interface.category is missing"),
                             ({"defaultPrompt": ["a", "b", "c", "d"]}, "defaultPrompt takes 3 prompts"),
                             ({"defaultPrompt": ["x" * 129]}, "defaultPrompt takes 3 prompts"),
                             ({"capabilities": None}, "capabilities is a list"),
                             ({"websiteURL": "http://example.com/"}, "websiteURL is not an https address"),
                             ({"brandColor": "black"}, "brandColor is not #RRGGBB")):
            self.interface(**fields)
            with self.assertRaisesRegex(Error, said):
                build(self.repo, self.tmp / "out")
            self.assertFalse((self.tmp / "out").exists(), "refused before a file is written")
            self.git("checkout", "--", CODEX)

    def test_a_picture_of_the_listing_is_a_square_of_a_size_the_directory_takes(self):
        for width, height in ((512, 256), (32, 32), (5000, 5000)):
            (self.repo / "docs/assets/icon.png").write_bytes(png(width, height))
            with self.assertRaisesRegex(Error, f"{width} x {height} px is not a square"):
                build(self.repo, self.tmp / "out")

    def test_a_dark_logo_goes_in_beside_the_icon(self):
        (self.repo / "docs/assets/dark.png").write_bytes(png(256, 256))
        self.interface(logoDark="./docs/assets/dark.png")
        _, files = build(self.repo, self.tmp / "out", "openai")
        self.assertIn("assets/dark.png", files)
        built = json.loads((self.tmp / "out/plugin.json").read_text())
        self.assertEqual(built["extensions"]["com.openai"]["interface"]["logoDark"], "./assets/dark.png")

    def test_a_symbolic_link_is_refused(self):
        os.symlink("x.json", self.repo / SKILL / "data/link.json")
        with self.assertRaisesRegex(Error, "symbolic link"):
            build(self.repo, self.tmp / "out", "openai")

    def test_the_edition_is_text_named_by_its_listing_and_names_no_platform(self):
        def refused(said):
            with self.assertRaisesRegex(Error, said):
                build(self.repo, self.tmp / "claude")
            self.assertFalse((self.tmp / "claude").exists() and any((self.tmp / "claude").iterdir()))

        self.write(f"{EDITION}/references/plan.md", "Writes prompts for Higgsfield.\n")
        refused("names another platform: directory-edition/references/plan.md: 'higgsfield'")
        (self.repo / EDITION / "references/plan.md").unlink()
        self.write(f"{EDITION}/run.sh", "#!/bin/sh\n")
        refused("text only")
        (self.repo / EDITION / "run.sh").unlink()
        self.write(EDITION_LISTING, json.dumps({**SANDBOX_EDITION_LISTING, "name": "other-name"}))
        refused("its name is not 'other-name'")
        self.write(EDITION_LISTING, json.dumps({**SANDBOX_EDITION_LISTING, "extra": 1}))
        refused("takes exactly")
        self.write(EDITION_LISTING, json.dumps(SANDBOX_EDITION_LISTING))
        (self.repo / EDITION / "README.md").unlink()
        refused("README.md: missing")

    def test_the_zip(self):
        zip_plugin(self.repo, self.tmp / "p.zip")
        with zipfile.ZipFile(self.tmp / "p.zip") as z:
            self.assertEqual(sorted(z.namelist()), [f for f in SANDBOX_TREE if not f.startswith(".claude-plugin/")])
            self.assertEqual(json.loads(z.read("plugin.json"))["$schema"], SCHEMA)


class Commit(Sandbox):
    def tree(self, ref=BRANCH):
        return sorted(self.git("ls-tree", "-r", "--name-only", ref).splitlines())

    def test_the_first_commit_makes_the_branch(self):
        head = self.git("rev-parse", "HEAD")
        result = commit(self.repo)
        self.assertEqual((result["changed"], result["version"], result["built_from"]), (True, "9.9.9", head))
        self.assertEqual(result["commit"], self.git("rev-parse", BRANCH))
        self.assertEqual(self.tree(), SANDBOX_CLAUDE)
        self.assertEqual(self.git("log", "-1", "--format=%B", BRANCH),
                         f"{SANDBOX_EDITION} 9.9.9\n\nBuilt by tools/build_plugin.py from {head}.")
        self.assertEqual(self.git("rev-list", "--count", BRANCH), "1")
        self.assertEqual(self.git("show", f"{BRANCH}:README.md"), "# Shot Planner")

    def test_it_leaves_the_checkout_alone(self):
        commit(self.repo)
        self.assertEqual(self.git("rev-parse", "--abbrev-ref", "HEAD"), "main")
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertFalse((self.repo / "plugin.json").exists())

    def test_nothing_new_makes_no_commit(self):
        first = commit(self.repo)
        again = commit(self.repo)
        self.assertEqual((again["changed"], again["commit"]), (False, first["commit"]))
        self.assertEqual(self.git("rev-list", "--count", BRANCH), "1")

    def test_a_change_is_the_next_commit(self):
        first = commit(self.repo)
        self.write(f"{EDITION}/SKILL.md", f"---\nname: {SANDBOX_EDITION}\ndescription: \"Plans.\"\n---\nBody.\n")
        self.save("second")
        second = commit(self.repo)
        self.assertTrue(second["changed"])
        self.assertEqual(self.git("rev-parse", f"{BRANCH}^"), first["commit"])
        self.assertIn("Body.", self.git("show", f"{BRANCH}:skills/{SANDBOX_EDITION}/SKILL.md"))

    def test_a_change_outside_the_plugin_makes_no_commit(self):
        first = commit(self.repo)
        self.write("README.md", "# Top, edited\n")
        self.save("only the top")
        self.assertEqual(commit(self.repo)["commit"], first["commit"])

    def test_uncommitted_changes_are_refused(self):
        for rel, text in ((f"{SKILL}/data/x.json", '{"a": 2}\n'), (CODEX, None), ("docs/assets/icon.png", None)):
            if text is None:
                with open(self.repo / rel, "ab") as f:
                    f.write(b"\n")
            else:
                self.write(rel, text)
            with self.assertRaisesRegex(Error, "commit or stash"):
                commit(self.repo)
            self.git("checkout", "--", rel)
        self.assertEqual(self.git("branch", "--list", BRANCH), "")

    def test_another_branch_name(self):
        commit(self.repo, "plugin-preview")
        self.assertEqual(self.tree("plugin-preview"), SANDBOX_CLAUDE)
        self.assertEqual(self.git("branch", "--list", BRANCH), "")


if __name__ == "__main__":
    unittest.main()
