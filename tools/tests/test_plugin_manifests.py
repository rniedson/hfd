import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from check_repo import MANIFESTS, MARKETPLACE, latest_version, manifest_problems  # noqa: E402


class Manifests(unittest.TestCase):
    """The plugin manifests (#71): one per agent, the version of the latest release, the skill where it is."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        for rel in (*MANIFESTS, MARKETPLACE, "CHANGELOG.md", "higgsfield-director/SKILL.md"):
            (self.tmp / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / rel, self.tmp / rel)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def edit(self, rel, **fields):
        f = self.tmp / rel
        data = json.loads(f.read_text())
        data.update(fields)
        f.write_text(json.dumps(data))

    def test_the_repository_passes(self):
        self.assertEqual(manifest_problems(ROOT), [])

    def test_latest_version_skips_unreleased(self):
        (self.tmp / "CHANGELOG.md").write_text("# Changelog\n\n## Unreleased\n\n## [7.1.0] — 2027-01-01\n\n## [7.0.0]\n")
        self.assertEqual(latest_version(self.tmp), "7.1.0")

    def test_a_release_without_the_manifests(self):
        (self.tmp / "CHANGELOG.md").write_text("## Unreleased\n\n## [9.0.0] — 2027-01-01\n")
        problems = manifest_problems(self.tmp)
        self.assertEqual(len(problems), 2, problems)
        self.assertTrue(all("is not 9.0.0" in p for p in problems), problems)

    def test_a_missing_manifest(self):
        (self.tmp / ".codex-plugin/plugin.json").unlink()
        self.assertEqual(manifest_problems(self.tmp), [".codex-plugin/plugin.json: missing"])

    def test_a_skills_path_without_the_skill(self):
        self.edit(".claude-plugin/plugin.json", skills=["./skills"])
        self.assertIn("has no SKILL.md", " ".join(manifest_problems(self.tmp)))

    def test_another_name(self):
        self.edit(".codex-plugin/plugin.json", name="hfd")
        self.assertIn("not 'higgsfield-director'", " ".join(manifest_problems(self.tmp)))

    def test_the_marketplace_lists_the_plugin_at_the_root(self):
        self.edit(MARKETPLACE, plugins=[{"name": "higgsfield-director", "source": "./higgsfield-director"}])
        self.assertIn("does not list higgsfield-director", " ".join(manifest_problems(self.tmp)))


if __name__ == "__main__":
    unittest.main()
