import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from build_plugin import ADDED, BRANCH, ICON, MANIFEST, SKILL, Error, build, commit, rewrite_links  # noqa: E402
from public_boundary import published_files  # noqa: E402

BASE = ("https://github.com/example/hfd", "v9.9.9")
# A git that reads nobody's settings: a signing rule or a hook of the machine must not decide these tests.
GIT_ENV = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_NAME": "Test",
           "GIT_AUTHOR_EMAIL": "test@example.com", "GIT_COMMITTER_NAME": "Test",
           "GIT_COMMITTER_EMAIL": "test@example.com"}


def files_of(folder):
    return {f.relative_to(folder).as_posix(): f.read_bytes() for f in Path(folder).rglob("*") if f.is_file()}


class Repository(unittest.TestCase):
    """The plugin built from this repository: the skill's folder, its manifest, its icon and the license."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.manifest, self.files = build(ROOT, self.tmp / "plugin")
        self.out = self.tmp / "plugin"

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_it_is_the_skill_folder_and_three_files(self):
        skill = {p[len(SKILL) + 1:] for p in published_files(ROOT) if p.startswith(SKILL + "/")}
        self.assertEqual(set(files_of(self.out)), skill | set(ADDED))
        self.assertEqual(set(self.files), skill | set(ADDED))
        self.assertTrue((self.out / "SKILL.md").is_file(), "the skill is at the plugin's root")
        self.assertFalse((self.out / "skills").exists(), "a skills/ folder would hide the SKILL.md at the root")

    def test_the_manifest_is_the_root_one_without_skills(self):
        root = json.loads((ROOT / MANIFEST).read_text(encoding="utf-8"))
        built = json.loads((self.out / MANIFEST).read_text(encoding="utf-8"))
        self.assertEqual(built, self.manifest)
        self.assertNotIn("skills", built)
        self.assertEqual(built["icon"], "./" + ICON)
        self.assertEqual({k: v for k, v in built.items() if k != "icon"},
                         {k: v for k, v in root.items() if k not in ("icon", "skills")})

    def test_the_icon_and_the_license_are_the_repository_s(self):
        root = json.loads((ROOT / MANIFEST).read_text(encoding="utf-8"))
        self.assertEqual((self.out / ICON).read_bytes(), (ROOT / root["icon"]).read_bytes())
        self.assertEqual((self.out / "LICENSE").read_bytes(), (ROOT / "LICENSE").read_bytes())

    def test_the_icon_is_a_square_png(self):
        head = (self.out / ICON).read_bytes()[:24]
        self.assertEqual(head[:8], b"\x89PNG\r\n\x1a\n")
        width, height = struct.unpack(">II", head[16:24])
        self.assertEqual(width, height)

    def test_what_is_not_markdown_keeps_its_bytes(self):
        for rel, data in files_of(self.out).items():
            if rel not in ADDED and not rel.lower().endswith(".md"):
                self.assertEqual(data, (ROOT / SKILL / rel).read_bytes(), rel)

    def test_no_link_leaves_the_plugin(self):
        readme = (self.out / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("](../", readme)
        self.assertIn(f"{self.manifest['repository']}/blob/v{self.manifest['version']}/README.md#quick-start", readme)

    def test_two_builds_are_the_same(self):
        build(ROOT, self.tmp / "again")
        self.assertEqual(files_of(self.out), files_of(self.tmp / "again"))


class Links(unittest.TestCase):
    """A link that leaves the skill's folder goes to the same file on GitHub, at the version's tag."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        for rel in ("README.md", "docs/guide.md", "docs/shot.PNG", f"{SKILL}/references/a.md"):
            (self.tmp / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.tmp / rel).write_text("x", encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def rewrite(self, text, rel="references/a.md"):
        return rewrite_links(text, rel, self.tmp, BASE)

    def test_a_file_a_folder_and_a_picture(self):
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

    def test_what_stays_as_written(self):
        for text in ("[skill](../SKILL.md)", "[a](a.md#part)", "[site](https://example.com/x)", "[here](#part)",
                     "`[g](../../docs/guide.md)`", "```\n[g](../../docs/guide.md)\n```", "mailto:[m](mailto:a@b.c)"):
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
        self.write(MANIFEST, json.dumps({
            "name": "higgsfield-director", "version": "9.9.9", "description": "A test.", "license": "MIT",
            "repository": "https://github.com/example/hfd", "icon": "./docs/assets/icon.png",
            "skills": ["./higgsfield-director"]}))
        self.write("LICENSE", "MIT\n")
        self.write("README.md", "# Top\n")
        (self.repo / "docs/assets").mkdir(parents=True)
        shutil.copy(ROOT / "docs/assets/icon.png", self.repo / "docs/assets/icon.png")
        self.write(f"{SKILL}/SKILL.md", "---\nname: higgsfield-director\ndescription: \"A test.\"\n---\n")
        self.write(f"{SKILL}/README.md", "# The skill\n\nSee the [top](../README.md) and [the data](data/x.json).\n")
        self.write(f"{SKILL}/data/x.json", "{}\n")
        self.write(f"{SKILL}/scripts/run.sh", "#!/bin/sh\n")
        os.chmod(self.repo / SKILL / "scripts/run.sh", 0o755)
        self.git("init", "--quiet", "--initial-branch=main")
        self.save("first")

    def tearDown(self):
        self.env.stop()
        shutil.rmtree(self.tmp)

    def write(self, rel, text):
        f = self.repo / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")

    def git(self, *args):
        return subprocess.run(["git", "-C", str(self.repo), *args], capture_output=True, text=True,
                              check=True).stdout.strip()

    def save(self, message):
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", message)


class Build(Sandbox):
    def test_the_tree(self):
        _, files = build(self.repo, self.tmp / "out")
        self.assertEqual(files, sorted([".claude-plugin/icon.png", ".claude-plugin/plugin.json", "LICENSE",
                                        "README.md", "SKILL.md", "data/x.json", "scripts/run.sh"]))
        self.assertEqual((self.tmp / "out/README.md").read_text(encoding="utf-8"),
                         "# The skill\n\nSee the [top](https://github.com/example/hfd/blob/v9.9.9/README.md) and "
                         "[the data](data/x.json).\n")
        self.assertTrue(os.access(self.tmp / "out/scripts/run.sh", os.X_OK), "a script stays executable")
        self.assertFalse(os.access(self.tmp / "out/data/x.json", os.X_OK))

    def test_a_new_file_git_would_publish_goes_in_and_an_ignored_one_does_not(self):
        self.write(f"{SKILL}/references/new.md", "# New\n")
        self.write(".gitignore", "__pycache__/\n")
        self.write(f"{SKILL}/scripts/__pycache__/run.pyc", "x")
        _, files = build(self.repo, self.tmp / "out")
        self.assertIn("references/new.md", files)
        self.assertFalse(any("__pycache__" in f for f in files), files)

    def test_a_folder_with_files_is_refused(self):
        (self.tmp / "out").mkdir()
        (self.tmp / "out/keep.txt").write_text("mine")
        with self.assertRaisesRegex(Error, "not a new or empty folder"):
            build(self.repo, self.tmp / "out")
        self.assertEqual((self.tmp / "out/keep.txt").read_text(), "mine")

    def test_a_manifest_inside_the_skill_is_refused(self):
        # It would give the directory the folder, and turn every linked install into higgsfield-director@skills-dir.
        self.write(f"{SKILL}/.claude-plugin/plugin.json", "{}")
        with self.assertRaisesRegex(Error, "linked install"):
            build(self.repo, self.tmp / "out")
        self.assertFalse((self.tmp / "out").exists())

    def test_a_link_inside_the_skill_to_nothing_leaves_no_folder_half_written(self):
        self.write(f"{SKILL}/README.md", "[gone](references/gone.md)\n")
        (self.tmp / "out").mkdir()
        with self.assertRaisesRegex(Error, "broken link references/gone.md"):
            build(self.repo, self.tmp / "out")
        self.assertEqual(list((self.tmp / "out").iterdir()), [])

    def test_the_manifest_must_say_where_the_icon_and_the_repository_are(self):
        for field, value, said in (("icon", None, "no icon"), ("icon", "./docs/assets/none.png", "not a file"),
                                   ("icon", "../outside.png", "not a file"), ("version", "", "no version"),
                                   ("repository", "https://example.com/hfd", "not a GitHub address")):
            data = json.loads((self.repo / MANIFEST).read_text())
            data.pop(field) if value is None else data.update({field: value})
            (self.repo / MANIFEST).write_text(json.dumps(data))
            with self.assertRaisesRegex(Error, said):
                build(self.repo, self.tmp / "out")
            self.git("checkout", "--", MANIFEST)

    def test_a_symbolic_link_is_refused(self):
        os.symlink("x.json", self.repo / SKILL / "data/link.json")
        with self.assertRaisesRegex(Error, "symbolic link"):
            build(self.repo, self.tmp / "out")


class Commit(Sandbox):
    def tree(self, ref=BRANCH):
        return sorted(self.git("ls-tree", "-r", "--name-only", ref).splitlines())

    def test_the_first_commit_makes_the_branch(self):
        head = self.git("rev-parse", "HEAD")
        result = commit(self.repo)
        self.assertEqual((result["changed"], result["version"], result["built_from"]), (True, "9.9.9", head))
        self.assertEqual(result["commit"], self.git("rev-parse", BRANCH))
        self.assertEqual(self.tree(), sorted([".claude-plugin/icon.png", ".claude-plugin/plugin.json", "LICENSE",
                                              "README.md", "SKILL.md", "data/x.json", "scripts/run.sh"]))
        self.assertEqual(self.git("log", "-1", "--format=%B", BRANCH),
                         f"higgsfield-director 9.9.9\n\nBuilt by tools/build_plugin.py from {head}.")
        self.assertEqual(self.git("rev-list", "--count", BRANCH), "1")
        self.assertIn("100755", self.git("ls-tree", BRANCH, "scripts/run.sh"))
        self.assertIn("blob/v9.9.9/README.md", self.git("show", f"{BRANCH}:README.md"))

    def test_it_leaves_the_checkout_alone(self):
        commit(self.repo)
        self.assertEqual(self.git("rev-parse", "--abbrev-ref", "HEAD"), "main")
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertFalse((self.repo / "SKILL.md").exists())

    def test_nothing_new_makes_no_commit(self):
        first = commit(self.repo)
        again = commit(self.repo)
        self.assertEqual((again["changed"], again["commit"]), (False, first["commit"]))
        self.assertEqual(self.git("rev-list", "--count", BRANCH), "1")

    def test_a_change_is_the_next_commit(self):
        first = commit(self.repo)
        self.write(f"{SKILL}/data/x.json", '{"a": 1}\n')
        self.save("second")
        second = commit(self.repo)
        self.assertTrue(second["changed"])
        self.assertEqual(self.git("rev-parse", f"{BRANCH}^"), first["commit"])
        self.assertEqual(self.git("show", f"{BRANCH}:data/x.json"), '{"a": 1}')

    def test_a_change_outside_the_plugin_makes_no_commit(self):
        first = commit(self.repo)
        self.write("README.md", "# Top, edited\n")
        self.save("only the top")
        self.assertEqual(commit(self.repo)["commit"], first["commit"])

    def test_uncommitted_changes_are_refused(self):
        self.write(f"{SKILL}/data/x.json", '{"a": 2}\n')
        with self.assertRaisesRegex(Error, "commit or stash"):
            commit(self.repo)
        self.assertEqual(self.git("branch", "--list", BRANCH), "")

    def test_another_branch_name(self):
        commit(self.repo, "plugin-preview")
        self.assertEqual(self.tree("plugin-preview")[:2], [".claude-plugin/icon.png", ".claude-plugin/plugin.json"])
        self.assertEqual(self.git("branch", "--list", BRANCH), "")


if __name__ == "__main__":
    unittest.main()
