import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "install.sh"
SKILL = ROOT / "higgsfield-director"
BASH = shutil.which("bash") or "/bin/bash"


class Install(unittest.TestCase):
    """install.sh in a throwaway home and project, with stand-ins for the agents on the PATH."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.home, self.project, self.bin = self.tmp / "home", self.tmp / "project", self.tmp / "bin"
        for d in (self.home, self.project, self.bin):
            d.mkdir()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def agents(self, *names, fail=False):
        """Stand-ins that write each call (folder and arguments) to calls.log; with fail, they say why and fail."""
        for name in names:
            stub = self.bin / name
            end = 'echo "no network here" >&2; exit 1' if fail else "exit 0"
            stub.write_text(f'#!/bin/sh\necho "$(pwd -P)|{name} $*" >> "{self.tmp}/calls.log"\n{end}\n')
            stub.chmod(0o755)

    def calls(self):
        log = self.tmp / "calls.log"
        return log.read_text().splitlines() if log.exists() else []

    def installed(self, path, text):
        f = self.home / path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text)

    def run_install(self, *args):
        env = {"HOME": str(self.home), "PATH": f"{self.bin}:/usr/bin:/bin"}
        return subprocess.run([BASH, str(SCRIPT), "--yes", *args], cwd=self.project, env=env, capture_output=True,
                              text=True, stdin=subprocess.DEVNULL, timeout=30)

    def assertLinked(self, link):
        self.assertTrue(link.is_symlink(), link)
        self.assertEqual(Path(os.readlink(link)), SKILL)

    def test_executable(self):
        self.assertTrue(os.access(SCRIPT, os.X_OK))

    def test_claude_project_when_it_has_a_claude_folder(self):
        self.agents("claude"); (self.project / ".claude").mkdir()
        r = self.run_install()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertLinked(self.project / ".claude/skills/higgsfield-director")
        self.assertFalse((self.home / ".claude").exists())
        self.assertIn("To remove:", r.stdout)

    def test_claude_project_by_default_even_without_a_claude_folder(self):
        self.agents("claude")
        r = self.run_install()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertLinked(self.project / ".claude/skills/higgsfield-director")
        self.assertFalse((self.home / ".claude").exists())

    def test_claude_scope_user_by_flag(self):
        self.agents("claude"); (self.project / ".claude").mkdir()
        self.assertEqual(self.run_install("--scope", "user").returncode, 0)
        self.assertLinked(self.home / ".claude/skills/higgsfield-director")
        self.assertFalse((self.project / ".claude/skills").exists())

    def test_codex_project_by_default(self):
        self.agents("codex")
        r = self.run_install()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertLinked(self.project / ".agents/skills/higgsfield-director")
        self.assertFalse((self.home / ".agents").exists())
        self.assertIn("codex mcp add higgsfield", r.stdout)

    def test_codex_scope_user_by_flag(self):
        self.agents("codex")
        r = self.run_install("--scope", "user")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertLinked(self.home / ".agents/skills/higgsfield-director")
        self.assertFalse((self.project / ".agents").exists())

    def test_the_home_folder_is_not_a_project(self):
        self.agents("claude", "codex")
        for agent in ("claude", "codex"):
            r = self.run_install("--agent", agent, "--project", str(self.home))
            self.assertEqual(r.returncode, 1)
            self.assertIn("home folder", r.stderr)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_both_agents_need_a_choice(self):
        self.agents("claude", "codex")
        r = self.run_install()
        self.assertEqual(r.returncode, 1)
        self.assertIn("--agent", r.stderr)
        self.assertEqual(self.run_install("--agent", "codex").returncode, 0)
        self.assertLinked(self.project / ".agents/skills/higgsfield-director")

    def test_no_agent(self):
        r = self.run_install()
        self.assertEqual(r.returncode, 1)
        self.assertIn("neither claude nor codex", r.stderr)

    def test_second_run_is_already_linked(self):
        self.agents("claude")
        self.assertEqual(self.run_install().returncode, 0)
        r = self.run_install()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("already linked", r.stdout)

    def test_another_link_is_not_overwritten(self):
        self.agents("claude")
        link = self.project / ".claude/skills/higgsfield-director"
        link.parent.mkdir(parents=True); link.symlink_to(self.tmp)
        r = self.run_install()
        self.assertEqual(r.returncode, 1)
        self.assertIn("not overwritten", r.stderr)
        self.assertEqual(Path(os.readlink(link)), self.tmp)

    def test_a_folder_is_not_overwritten(self):
        self.agents("claude")
        folder = self.project / ".claude/skills/higgsfield-director"
        folder.mkdir(parents=True)
        r = self.run_install()
        self.assertEqual(r.returncode, 1)
        self.assertIn("not a link", r.stderr)
        self.assertTrue(folder.is_dir() and not folder.is_symlink())

    def test_dry_run_changes_nothing(self):
        self.agents("claude")
        r = self.run_install("--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("would link", r.stdout)
        self.assertFalse((self.home / ".claude").exists())
        self.assertFalse((self.project / ".claude").exists())

    def test_link_mentions_the_plugin(self):
        self.agents("claude")
        r = self.run_install()
        self.assertIn("install.sh --plugin", r.stdout)

    def test_plugin_claude_user(self):
        self.agents("claude")
        r = self.run_install("--plugin", "--scope", "user")
        self.assertEqual(r.returncode, 0, r.stderr)
        root = str(SKILL.parent)
        self.assertEqual([c.split("|", 1)[1] for c in self.calls()],
                         [f"claude plugin marketplace add {root} --scope user",
                          "claude plugin install higgsfield-director@hfd --scope user"])
        self.assertFalse((self.home / ".claude/skills").exists())
        self.assertIn("claude plugin uninstall higgsfield-director@hfd", r.stdout)

    def test_plugin_claude_project_by_default_goes_in_local_settings(self):
        self.agents("claude")
        r = self.run_install("--plugin")
        self.assertEqual(r.returncode, 0, r.stderr)
        calls = self.calls()
        self.assertTrue(all(c.startswith(f"{self.project.resolve()}|") for c in calls), calls)
        self.assertTrue(all(c.endswith("--scope local") for c in calls), calls)
        self.assertFalse((self.project / ".claude/skills").exists())

    def test_plugin_codex(self):
        self.agents("codex")
        r = self.run_install("--plugin", "--scope", "user")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual([c.split("|", 1)[1] for c in self.calls()],
                         [f"codex plugin marketplace add {SKILL.parent}", "codex plugin add higgsfield-director@hfd"])
        self.assertFalse((self.home / ".agents").exists())

    def test_plugin_codex_only_when_every_session_is_asked_for(self):
        self.agents("codex")
        for args in ((), ("--scope", "project")):
            r = self.run_install("--plugin", *args)
            self.assertEqual(r.returncode, 1)
            self.assertIn("--scope user", r.stderr)
        self.assertEqual(self.calls(), [])

    def test_plugin_not_beside_a_link(self):
        self.agents("claude")
        self.assertEqual(self.run_install().returncode, 0)
        r = self.run_install("--plugin")
        self.assertEqual(r.returncode, 1)
        self.assertIn("load it twice", r.stderr)
        self.assertEqual(self.calls(), [])

    def test_link_not_beside_the_plugin(self):
        self.agents("codex")
        self.installed(".codex/config.toml", '[plugins."higgsfield-director@hfd"]\nenabled = true\n')
        r = self.run_install()
        self.assertEqual(r.returncode, 1)
        self.assertIn("load the skill twice", r.stderr)
        self.assertFalse((self.home / ".agents").exists())
        self.assertFalse((self.project / ".agents").exists())

    def test_plugin_already_installed(self):
        self.agents("claude")
        self.installed(".claude/plugins/installed_plugins.json", '{"plugins": {"higgsfield-director@hfd": []}}')
        r = self.run_install("--plugin")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("already installed", r.stdout)
        self.assertEqual(self.calls(), [])

    def test_plugin_not_over_another_marketplace_named_hfd(self):
        self.agents("claude")
        self.installed(".claude/plugins/known_marketplaces.json",
                       '{"hfd": {"source": {"source": "directory", "path": "/elsewhere/hfd"}}}')
        r = self.run_install("--plugin")
        self.assertEqual(r.returncode, 1)
        self.assertIn("already added from /elsewhere/hfd", r.stderr)
        self.assertEqual(self.calls(), [])

    def test_plugin_codex_not_over_another_marketplace_named_hfd(self):
        self.agents("codex")
        self.installed(".codex/config.toml", '[marketplaces.hfd]\nsource_type = "git"\nsource = "rniedson/hfd"\n')
        r = self.run_install("--plugin", "--scope", "user")
        self.assertEqual(r.returncode, 1)
        self.assertIn("already added from rniedson/hfd", r.stderr)
        self.assertEqual(self.calls(), [])

    def test_plugin_same_marketplace_again(self):
        self.agents("claude")
        self.installed(".claude/plugins/known_marketplaces.json",
                       f'{{"hfd": {{"source": {{"source": "directory", "path": "{SKILL.parent}"}}}}}}')
        r = self.run_install("--plugin")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(self.calls()), 2)

    def test_plugin_dry_run_calls_nothing(self):
        self.agents("claude")
        r = self.run_install("--plugin", "--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("would install", r.stdout)
        self.assertEqual(self.calls(), [])

    def test_plugin_command_failure_is_shown(self):
        self.agents("claude", fail=True)
        r = self.run_install("--plugin")
        self.assertEqual(r.returncode, 1)
        self.assertIn("this command failed: claude plugin marketplace add", r.stderr)
        self.assertIn("no network here", r.stderr)

    def test_unknown_option(self):
        r = self.run_install("--force")
        self.assertEqual(r.returncode, 1)
        self.assertIn("unknown option", r.stderr)


if __name__ == "__main__":
    unittest.main()
