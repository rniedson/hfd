#!/usr/bin/env python3
"""build_plugin — the plugin as Claude's plugin directory takes it: the skill's folder alone, with its manifest.

The repository's root is already a plugin (`.claude-plugin/plugin.json`), and it carries everything that sits beside the
skill: the manual, the demo, the blocking studio. The directory reads and scans one folder. A manifest inside
`higgsfield-director/` would give it that folder, but it would also make every linked install load as a plugin
(`higgsfield-director@skills-dir`) instead of a skill. So the folder the directory follows is built here, from the
files the repository publishes, and kept on a branch of its own:

    python3 tools/build_plugin.py --out DIR     # write the plugin to a new or empty folder, to read or to validate
    python3 tools/build_plugin.py --commit      # commit it to the local branch `plugin`; prints the push command

What goes in:
  - every published file of `higgsfield-director/`, at the plugin's root, so `SKILL.md` is at the root;
  - `.claude-plugin/plugin.json`: the root manifest without `skills`, and with the icon's path in the plugin;
  - `.claude-plugin/icon.png`: the file the root manifest's `icon` names;
  - `LICENSE`.
A link in the skill's Markdown that leaves the skill's folder becomes the address of the same file on GitHub, at the
version's tag (`v<version>`), so build from the tagged checkout. Standard library only. It never touches the network,
and `--commit` never pushes.
"""
import argparse
import json
import os
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from public_boundary import published_files  # noqa: E402

SKILL = "higgsfield-director"
MANIFEST = ".claude-plugin/plugin.json"
ICON = ".claude-plugin/icon.png"
LICENSE = "LICENSE"
BRANCH = "plugin"
ADDED = (MANIFEST, ICON, LICENSE)

CODE = re.compile(r"(```.*?```|`[^`\n]*`)", re.S)
# Where a link's target is written, as tools/check_repo.py reads them: an inline link or image, a reference
# definition, and the src, href and poster attributes of HTML. Group 1 is what comes before the target, group 2 the
# target.
TARGETS = (re.compile(r"(\]\(\s*<?)([^)\s<>]+)"),
           re.compile(r"(^\s{0,3}\[[^\]]+\]:\s*<?)([^\s>]+)", re.M),
           re.compile(r"""((?:src|href|poster)\s*=\s*["'])([^"']+)"""))
ABSOLUTE = re.compile(r"^[a-z][a-z0-9+.-]*:", re.I)
PICTURES = {".gif", ".jpeg", ".jpg", ".png", ".svg", ".webp"}


class Error(Exception):
    pass


def skill_files(root):
    """The skill's files the repository publishes, as paths inside the skill's folder."""
    prefix = SKILL + "/"
    files = [p[len(prefix):] for p in published_files(root) if p.startswith(prefix)]
    for rel in files:
        if (Path(root) / SKILL / rel).is_symlink():
            raise Error(f"{prefix}{rel}: a symbolic link cannot go into the plugin; commit the file itself")
        if rel == LICENSE or rel.startswith(".claude-plugin/"):
            raise Error(f"{prefix}{rel}: the build writes this path in the plugin; a manifest inside the skill's "
                        "folder would also make a linked install load as a plugin")
    if "SKILL.md" not in files:
        raise Error(f"{prefix}SKILL.md: missing")
    return sorted(files)


def plugin_manifest(root):
    """The plugin's manifest, and the icon's file in the repository."""
    root = Path(root)
    try:
        data = json.loads((root / MANIFEST).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Error(f"{MANIFEST}: unreadable ({e})")
    for key in ("name", "version", "repository", "icon"):
        if not isinstance(data.get(key), str) or not data[key]:
            raise Error(f"{MANIFEST}: no {key}")
    if not data["repository"].startswith("https://github.com/"):
        raise Error(f"{MANIFEST}: repository is not a GitHub address, and the plugin's links go there")
    icon = (root / data["icon"]).resolve()
    if root.resolve() not in icon.parents or not icon.is_file():
        raise Error(f"{MANIFEST}: icon {data['icon']!r} is not a file of this repository")
    manifest = {k: v for k, v in data.items() if k != "skills"}
    manifest["icon"] = "./" + ICON
    return manifest, icon


def rewrite_links(text, rel, root, base):
    """The text of the skill's file `rel` with every link that leaves the skill's folder turned into the address of the
    same file on GitHub: `base` is the repository's address and the ref. A picture gets the address that serves the
    file itself, so it still shows. Links in code are left as they are."""
    here = posixpath.dirname(f"{SKILL}/{rel}")

    def one(m):
        target = m.group(2)
        if ABSOLUTE.match(target) or target.startswith("#"):
            return m.group(0)
        path, sep, frag = target.partition("#")
        dest = posixpath.normpath(posixpath.join(here, path))
        if dest == SKILL or dest.startswith(SKILL + "/"):
            return m.group(0)
        if dest == ".." or dest.startswith("../") or dest.startswith("/"):
            raise Error(f"{SKILL}/{rel}: link leaves the repository {target}")
        if not (Path(root) / dest).exists():
            raise Error(f"{SKILL}/{rel}: broken link {target}")
        kind = ("tree" if (Path(root) / dest).is_dir() else
                "raw" if posixpath.splitext(dest)[1].lower() in PICTURES else "blob")
        where = f"{base[0]}/{kind}/{base[1]}" + ("" if dest == "." else f"/{dest}")
        return m.group(1) + where + sep + frag

    def outside_code(part):
        for pattern in TARGETS:
            part = pattern.sub(one, part)
        return part

    parts = CODE.split(text)
    return "".join(part if i % 2 else outside_code(part) for i, part in enumerate(parts))


def link_problems(out):
    """Relative links of the built plugin's Markdown that leave it or point at nothing."""
    from check_repo import link_targets
    out, problems = Path(out).resolve(), []
    for f in sorted(out.rglob("*.md")):
        name = f.relative_to(out).as_posix()
        text = re.sub(r"`[^`\n]*`", "", re.sub(r"```.*?```", "", f.read_text(encoding="utf-8"), flags=re.S))
        for target in link_targets(text):
            if ABSOLUTE.match(target):
                continue
            path = target.partition("#")[0]
            dest = (f.parent / path).resolve() if path else f
            if out not in dest.parents and dest != out:
                problems.append(f"{name}: link leaves the plugin {target}")
            elif not dest.exists():
                problems.append(f"{name}: broken link {target}")
    return problems


def build(root, out):
    """Write the plugin to `out`, a new or empty folder. Returns its manifest and the paths written."""
    root, out = Path(root), Path(out)
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise Error(f"{out}: not a new or empty folder")
    manifest, icon = plugin_manifest(root)
    if not (root / LICENSE).is_file():
        raise Error(f"{LICENSE}: missing")
    base = (manifest["repository"].rstrip("/"), "v" + manifest["version"])
    files = skill_files(root)
    # Every text is ready before a file is written, so a link the build refuses leaves nothing behind.
    texts = {rel: rewrite_links((root / SKILL / rel).read_bytes().decode("utf-8"), rel, root, base).encode("utf-8")
             for rel in files if rel.lower().endswith(".md")}
    out.mkdir(parents=True, exist_ok=True)
    for rel in files:
        src, dst = root / SKILL / rel, out / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if rel in texts:
            dst.write_bytes(texts[rel])
        else:
            shutil.copyfile(src, dst)
        shutil.copymode(src, dst)
    (out / MANIFEST).parent.mkdir()
    (out / MANIFEST).write_bytes((json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    shutil.copyfile(icon, out / ICON)
    shutil.copyfile(root / LICENSE, out / LICENSE)
    problems = link_problems(out)
    if problems:
        for child in out.iterdir():  # the folder was new or empty: what is in it is this build's
            shutil.rmtree(child) if child.is_dir() else child.unlink()
        raise Error("the plugin's links: " + "; ".join(problems))
    return manifest, sorted(files + list(ADDED))


def _git(root, *args, env=None, cwd=None):
    p = subprocess.run(["git", *(() if cwd else ("-C", str(root))), *args], capture_output=True, text=True,
                       env=env, cwd=cwd)
    if p.returncode:
        raise Error(f"git {args[0]}: {(p.stderr or p.stdout).strip()[:300]}")
    return p.stdout.strip()


def _ref(root, name):
    p = subprocess.run(["git", "-C", str(root), "rev-parse", "--verify", "--quiet", name + "^{commit}"],
                       capture_output=True, text=True)
    return p.stdout.strip() if p.returncode == 0 else None


def commit(root, branch=BRANCH):
    """Build the plugin from the checkout and make it the next commit of the local `branch`. Nothing is pushed."""
    root = Path(root)
    manifest, icon = plugin_manifest(root)
    sources = [SKILL, MANIFEST, icon.relative_to(root.resolve()).as_posix(), LICENSE]
    dirty = _git(root, "status", "--porcelain", "--", *sources)
    if dirty:
        raise Error("the plugin's files differ from the commit checked out; commit or stash them first: "
                    + ", ".join(line[3:] for line in dirty.splitlines()))
    head, gitdir = _git(root, "rev-parse", "HEAD"), _git(root, "rev-parse", "--absolute-git-dir")
    with tempfile.TemporaryDirectory() as tmp:
        tree_dir = Path(tmp) / "plugin"
        _, files = build(root, tree_dir)
        env = {**os.environ, "GIT_DIR": gitdir, "GIT_WORK_TREE": str(tree_dir),
               "GIT_INDEX_FILE": str(Path(tmp) / "index")}
        _git(root, "add", "--all", "--force", ".", env=env, cwd=str(tree_dir))
        tree = _git(root, "write-tree", env=env, cwd=str(tree_dir))
    parent = _ref(root, f"refs/heads/{branch}") or _ref(root, f"refs/remotes/origin/{branch}")
    if parent and _git(root, "rev-parse", parent + "^{tree}") == tree:
        return {"branch": branch, "commit": parent, "changed": False, "version": manifest["version"],
                "files": len(files)}
    message = f"{manifest['name']} {manifest['version']}\n\nBuilt by tools/build_plugin.py from {head}."
    new = _git(root, "commit-tree", tree, *(("-p", parent) if parent else ()), "-m", message)
    _git(root, "update-ref", f"refs/heads/{branch}", new)
    return {"branch": branch, "commit": new, "changed": True, "version": manifest["version"], "files": len(files),
            "built_from": head, "push": f"git push origin {branch}"}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="build_plugin.py", description=__doc__.split("\n\n")[0])
    how = ap.add_mutually_exclusive_group(required=True)
    how.add_argument("--out", metavar="DIR", help="write the plugin to this new or empty folder")
    how.add_argument("--commit", action="store_true", help="commit the plugin to the local branch; pushes nothing")
    ap.add_argument("--branch", default=BRANCH, help=f"the branch --commit writes (default: {BRANCH})")
    a = ap.parse_args(argv)
    try:
        if a.commit:
            result = commit(ROOT, a.branch)
        else:
            manifest, files = build(ROOT, a.out)
            result = {"out": str(Path(a.out).resolve()), "version": manifest["version"], "files": len(files)}
    except Error as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
