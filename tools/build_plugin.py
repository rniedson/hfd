#!/usr/bin/env python3
"""build_plugin — the plugin as the plugin directories take it: the skill alone, with a manifest for each directory.

The repository's root is already a plugin (`.claude-plugin/plugin.json` and `.codex-plugin/plugin.json`), and it carries
everything that sits beside the skill: the manual, the demo, the blocking studio. Claude's plugin directory reads and
scans one folder of one branch, and the directory that ChatGPT and Codex share takes a ZIP. A manifest inside
`higgsfield-director/` would give them that folder, but it would also make every linked install load as a plugin
(`higgsfield-director@skills-dir`) instead of a skill. So the plugin is built here, from the files the repository
publishes:

    python3 tools/build_plugin.py --out DIR     # write the plugin to a new or empty folder, to read or to validate
    python3 tools/build_plugin.py --commit      # commit it to the local branch `plugin`, which Claude's directory follows
    python3 tools/build_plugin.py --zip FILE    # the ZIP the directory of ChatGPT and Codex takes

What goes in for Claude's directory (`--for claude`, the default, and the branch): the pre-production edition of
`directory-edition/` (EDITION), not the skill. Claude's directory refused 6.5.1 on 2026-12-05 by its policy on
plugins whose main purpose is generating media or drafting generation jobs, so its plugin plans, budgets and hands
off, and stops before any prompt or generation:
  - `skills/<the edition's name>/`: every published Markdown file of `directory-edition/` but its README;
  - `README.md`: the edition's README, at the plugin's root;
  - `.claude-plugin/plugin.json` and `.claude-plugin/icon.png`: the root manifest without `skills` and the listing
    fields, with the name, display name, description and keywords of `directory-edition/listing.json`, and its icon;
  - `LICENSE`.

What goes in for ChatGPT and Codex (`--for openai` and the ZIP):
  - `skills/<the neutral name>/`: every published file of `higgsfield-director/` but its README, its tests and the
    blind-test runner (LEFT_OUT);
  - `README.md`: that README, at the plugin's root;
  - `.claude-plugin/plugin.json` and `.claude-plugin/icon.png`: the root manifest without `skills`, and its icon;
  - `plugin.json`: the Agent Plugins manifest ChatGPT and Codex read, made from `.codex-plugin/plugin.json`, with its
    `interface` under `extensions["com.openai"]`;
  - `assets/`: the pictures its manifest names;
  - `LICENSE`.
The ZIP is the plugin for ChatGPT and Codex without `.claude-plugin/`. A link in the skill's Markdown that leaves the skill's folder
becomes the address of the same file on GitHub, at the version's tag (`v<version>`), so build from the tagged checkout.
Standard library only. It never touches the network, `--commit` never pushes and `--zip` never uploads.
"""
import argparse
import json
import os
import posixpath
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from public_boundary import published_files  # noqa: E402

SKILL = "higgsfield-director"
CLAUDE = ".claude-plugin/plugin.json"   # Claude's manifest: the same path at the root and in the plugin
CODEX = ".codex-plugin/plugin.json"     # at the root: Codex's manifest, with the interface ChatGPT and Codex show
PORTABLE = "plugin.json"                # in the plugin: the Agent Plugins manifest made from it
SCHEMA = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
ASSETS = "assets"
LICENSE = "LICENSE"
README = "README.md"
BRANCH = "plugin"
ONLY_CLAUDE = ".claude-plugin/"         # left out of the ZIP
# Files of the skill's folder that stay out of the plugin. Claude's plugin directory accepts a script only from a
# Verified organization, and on 2026-12-05 its check refused the blind-test runner and would have refused the tests
# (read as reading a credential from the machine). Neither is needed to use the skill; links to them go to GitHub.
LEFT_OUT = ("scripts/calibrate_claude_code.sh", "tests/")
# Claude's directory takes no script or program at all from an organization that is not Verified: after the two above,
# it blocked scripts/connector.py on 2026-12-05. So its plugin (FOR["claude"]) is the skill's text only, which
# works without hfd.py (SKILL.md says how), and the ZIP for ChatGPT and Codex keeps the scripts.
FOR = {"claude": LEFT_OUT + ("scripts/",), "openai": LEFT_OUT}
# Claude's directory refused 6.5.1 on 2026-12-05 by its policy, with two findings: "AI media generation is the main
# purpose" and "Drafts generation jobs your service renders" (a dated record of that check, which is the authority).
# Its plugin is therefore an edition of its own, written in this folder: pre-production and budget only, text only,
# named by its listing. The build stops if a text of the edition names a platform the listing words flag.
EDITION = "directory-edition"
EDITION_LISTING = f"{EDITION}/listing.json"
EDITION_KEYS = ("name", "displayName", "description", "keywords", "homepage")

CODE = re.compile(r"(```.*?```|`[^`\n]*`)", re.S)
# Where a link's target is written, as tools/check_repo.py reads them: an inline link or image, a reference
# definition, and the src, href and poster attributes of HTML. Group 1 is what comes before the target, group 2 the
# target.
TARGETS = (re.compile(r"(\]\(\s*<?)([^)\s<>]+)"),
           re.compile(r"(^\s{0,3}\[[^\]]+\]:\s*<?)([^\s>]+)", re.M),
           re.compile(r"""((?:src|href|poster)\s*=\s*["'])([^"']+)"""))
ABSOLUTE = re.compile(r"^[a-z][a-z0-9+.-]*:", re.I)
INLINE_LINK = re.compile(r"\[([^\]\n]*)\]\(\s*<?([^)\s<>]+)>?\s*\)")
# Listing fields Claude's directory reads but Claude Code does not: its check warns on each, so its plugin leaves them
# out (the submission form asks for them) and keeps its icon where the directory looks by default.
# The plugin's own components at the repository's root, copied to the plugin's root as they are: slash commands and
# agents, Markdown only (no tool grant, no shell line), which both directories accept from anyone.
COMPONENTS = ("commands", "agents")
# The local MCP server of the repository's plugin (mcp_server.py). Claude's directory takes a local server only from a
# Verified organization and the directory of ChatGPT and Codex only from approved partners (2026-12-05), so neither
# directory's plugin declares it. The ZIP's root mcp.json (Agent Plugins format) names the remote server of
# remote-mcp/ instead, at the listing's mcp_url: that directory counts only a remote server (its finding on 6.4.0).
MCP_FILE = "mcp.json"
# The portable mcp.json and the review cases, as developers.openai.com/plugins/build/plugins and deploy/submission gave
# them on 2026-12-05 (a dated record; the directory's check on upload is the authority): a remote server is
# "streamable-http"; its first review takes exactly five positive and three negative cases, under
# extensions["com.openai"].review.test_cases, and a positive case names the tools it triggers and the expected behavior.
MCP_SCHEMA = "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json"
# Each server declares its authentication under its own extensions["com.openai"].auth; the upload refused 6.5.0 without
# it ("Declare extensions.com.openai.auth.type for the MCP server", 2026-12-05). The remote server asks for no
# credential (remote-mcp/README.md), so its type is "none".
MCP_AUTH = {"type": "none"}
TEST_CASES = {"positive": (5, ("description", "prompt", "tools_triggered", "expected_behavior")),
              "negative": (3, ("description", "prompt"))}
# The directory of ChatGPT and Codex flags a name or description that "references another AI assistant, model, or
# platform" (its finding on 6.2.0, 2026-12-05). Its plugin takes a neutral name and descriptions from this file, and the
# build stops if a name or description it writes still holds one of the words below. A dated record of that finding,
# not a list of every platform: add a word when the directory names another.
LISTING = ".codex-plugin/openai-listing.json"
NOT_IN_LISTING = ("higgsfield", "kling", "seedance", "veo", "wan 2", "minimax", "nano banana", "soul", "sora", "runway",
                  "midjourney", "chatgpt", "claude", "anthropic", "openai", "codex", "gpt", "gemini")
CLAUDE_LISTING_ONLY = ("documentationUrl", "supportUrl", "privacyPolicyUrl", "termsOfServiceUrl", "icon", "mcpServers")
PICTURES = {".gif", ".jpeg", ".jpg", ".png", ".svg", ".webp"}

# What the directory of ChatGPT and Codex asked of a manifest on 2026-12-05 (the Agent Plugins schema 1.0.0 and
# https://developers.openai.com/plugins/deploy/submission.md). A dated record, not a current fact: the directory's own
# check on upload is the authority, and this one only saves a round trip. Change it when that check says otherwise.
PORTABLE_KEYS = ("name", "version", "description", "author", "homepage", "repository", "license", "keywords")
NAME = re.compile(r"^(?!.*(?:--|\.\.))[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?$")
INTERFACE_REQUIRED = ("displayName", "shortDescription", "longDescription", "developerName", "category", "logo",
                      "composerIcon")
INTERFACE_LENGTHS = {"displayName": 30, "shortDescription": 30, "longDescription": 4000, "developerName": 80}
INTERFACE_URLS = ("websiteURL", "supportURL", "privacyPolicyURL", "termsOfServiceURL")
INTERFACE_PICTURES = ("composerIcon", "logo", "composerIconDark", "logoDark")
LISTING_PICTURES = {".jpeg", ".jpg", ".png", ".svg", ".webp"}
PROMPTS, PROMPT_LENGTH, CAPABILITIES, CAPABILITY_LENGTH, KEYWORDS, URL_LENGTH = 3, 128, 20, 120, 25, 1024
PICTURE_SIDE, PICTURE_BYTES = (48, 4096), 5 * 1024 * 1024


class Error(Exception):
    pass


def place(rel, folder=SKILL):
    """Where a file of the skill's folder goes in the plugin, whose skill folder is `folder`."""
    return README if rel == README else f"skills/{folder}/{rel}"


def left_out(rel, target="openai"):
    """Whether a file of the skill's folder stays out of the plugin made for `target` (claude or openai)."""
    return any(rel == x or (x.endswith("/") and rel.startswith(x)) for x in FOR[target])


def skill_files(root, target="openai"):
    """The skill's files the repository publishes, as paths inside the skill's folder."""
    prefix = SKILL + "/"
    files = [p[len(prefix):] for p in published_files(root) if p.startswith(prefix) and not left_out(p[len(prefix):], target)]
    for rel in files:
        if (Path(root) / SKILL / rel).is_symlink():
            raise Error(f"{prefix}{rel}: a symbolic link cannot go into the plugin; commit the file itself")
        if rel.startswith(ONLY_CLAUDE):
            raise Error(f"{prefix}{rel}: a manifest inside the skill's folder makes a linked install load as a plugin; "
                        "the plugin's manifests are written by this build")
    for needed in ("SKILL.md", README):
        if needed not in files:
            raise Error(f"{prefix}{needed}: missing")
    return sorted(files)


def _read(root, rel):
    try:
        data = json.loads((Path(root) / rel).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Error(f"{rel}: unreadable ({e})")
    if not isinstance(data, dict):
        raise Error(f"{rel}: not an object")
    return data


def _picture(root, value, where):
    """The file of the repository a manifest names as a picture."""
    root = Path(root).resolve()
    if not isinstance(value, str) or not value:
        raise Error(f"{where}: no path")
    f = (root / value).resolve()
    if root not in f.parents or not f.is_file():
        raise Error(f"{where}: {value!r} is not a file of this repository")
    return f


def claude_manifest(root):
    """Claude's manifest for the plugin, and the pictures it names (file name in the plugin: file in the repository)."""
    data = _read(root, CLAUDE)
    for key in ("name", "version", "repository", "icon"):
        if not isinstance(data.get(key), str) or not data[key]:
            raise Error(f"{CLAUDE}: no {key}")
    if not data["repository"].startswith("https://github.com/"):
        raise Error(f"{CLAUDE}: repository is not a GitHub address, and the plugin's links go there")
    icon = _picture(root, data["icon"], f"{CLAUDE}: icon")
    manifest = {k: v for k, v in data.items() if k != "skills"}
    manifest["icon"] = f"./.claude-plugin/icon{icon.suffix.lower()}"
    return manifest, {icon.name: icon}


def portable_manifest(root):
    """The Agent Plugins manifest ChatGPT and Codex read, from Codex's manifest at the root, and its pictures."""
    data = _read(root, CODEX)
    interface = dict(data.get("interface") or {})
    pictures = {}
    for key in INTERFACE_PICTURES:
        if key in interface:
            f = _picture(root, interface[key], f"{CODEX}: interface.{key}")
            pictures[f.name] = f
            interface[key] = f"./{ASSETS}/{f.name}"
    manifest = {"$schema": SCHEMA}
    manifest.update({k: data[k] for k in PORTABLE_KEYS if k in data})
    manifest["extensions"] = {"com.openai": {"interface": interface}}
    return manifest, pictures


def openai_listing(root):
    """The neutral name and descriptions of the plugin for ChatGPT and Codex."""
    data = _read(root, LISTING)
    skill = data.get("skill")
    if not isinstance(data.get("name"), str) or not NAME.match(data["name"]) or not isinstance(skill, dict):
        raise Error(f"{LISTING}: a name (lowercase letters, digits and single hyphens) and a skill object")
    if not isinstance(data.get("mcp_url"), str) or not data["mcp_url"].startswith("https://"):
        raise Error(f"{LISTING}: mcp_url must be the https address of the remote MCP server")
    for key in ("description", "display_name", "short_description", "default_prompt"):
        if not isinstance(skill.get(key), str) or not skill[key]:
            raise Error(f"{LISTING}: skill.{key} missing")
    if len(skill["description"]) > 1024:
        raise Error(f"{LISTING}: skill.description has {len(skill['description'])} characters, 1024 at most")
    cases = (data.get("review") or {}).get("test_cases")
    if not isinstance(cases, dict) or set(cases) != set(TEST_CASES):
        raise Error(f"{LISTING}: review.test_cases takes {' and '.join(TEST_CASES)} cases")
    for kind, (count, required) in TEST_CASES.items():
        if not isinstance(cases[kind], list) or len(cases[kind]) != count:
            raise Error(f"{LISTING}: review.test_cases.{kind} takes exactly {count} cases")
        for i, case in enumerate(cases[kind], 1):
            missing = [k for k in required if not isinstance(case, dict) or not isinstance(case.get(k), str)
                       or not case[k].strip()]
            if missing:
                raise Error(f"{LISTING}: review.test_cases.{kind} case {i} has no {', '.join(missing)}")
    return data


def edition(root):
    """The listing of Claude's edition and its files, as paths inside `directory-edition/`."""
    data = _read(root, EDITION_LISTING)
    if set(data) != set(EDITION_KEYS):
        raise Error(f"{EDITION_LISTING}: takes exactly {', '.join(EDITION_KEYS)}")
    if not isinstance(data["name"], str) or not 1 <= len(data["name"]) <= 64 or not NAME.match(data["name"]):
        raise Error(f"{EDITION_LISTING}: name is not lowercase letters, digits, dots and single hyphens (64 at most)")
    for key in ("displayName", "description"):
        if not isinstance(data[key], str) or not data[key].strip():
            raise Error(f"{EDITION_LISTING}: no {key}")
    if not isinstance(data["homepage"], str) or not data["homepage"].startswith("https://"):
        raise Error(f"{EDITION_LISTING}: homepage is not an https address")
    keywords = data["keywords"]
    if not isinstance(keywords, list) or not keywords or len(keywords) > KEYWORDS or any(
            not isinstance(k, str) or not k for k in keywords):
        raise Error(f"{EDITION_LISTING}: keywords is a list of 1 to {KEYWORDS} words")
    prefix = EDITION + "/"
    files = sorted(p[len(prefix):] for p in published_files(root)
                   if p.startswith(prefix) and p != EDITION_LISTING)
    for rel in files:
        if (Path(root) / EDITION / rel).is_symlink():
            raise Error(f"{prefix}{rel}: a symbolic link cannot go into the plugin; commit the file itself")
        if not rel.endswith(".md"):
            raise Error(f"{prefix}{rel}: Claude's edition is text only (Markdown); the directory takes no script or "
                        "program from an organization that is not Verified")
    for needed in ("SKILL.md", README):
        if needed not in files:
            raise Error(f"{prefix}{needed}: missing")
    head = (Path(root) / EDITION / "SKILL.md").read_text(encoding="utf-8").partition("\n---\n")[0]
    if f"\nname: {data['name']}\n" not in head + "\n":
        raise Error(f"{prefix}SKILL.md: its name is not {data['name']!r}, the name of {EDITION_LISTING}")
    return data, files


def frontmatter_set(text, key, value):
    """The Markdown text with `key:` of its YAML frontmatter set to `value`, a JSON-quoted string."""
    head, sep, body = text.partition("\n---\n")
    if not text.startswith("---\n") or not sep:
        raise Error("no frontmatter")
    lines = head.split("\n")
    found = [i for i, line in enumerate(lines) if line.startswith(key + ":")]
    if len(found) != 1:
        raise Error(f"frontmatter: {key} appears {len(found)} times")
    lines[found[0]] = f"{key}: {json.dumps(value, ensure_ascii=False)}"
    return "\n".join(lines) + sep + body


def listing_problems(texts):
    """The names and descriptions, by where they are, that still hold a word the directory flags."""
    problems = []
    for where, text in texts.items():
        low = (text or "").lower()
        for word in NOT_IN_LISTING:
            if re.search(r"(?<![a-z])" + re.escape(word) + r"(?![a-z])", low):
                problems.append(f"{where}: {word!r}")
    return problems


def _side(f):
    """The width and height of a PNG, or None for another format."""
    head = f.read_bytes()[:24]
    return struct.unpack(">II", head[16:24]) if head[:8] == b"\x89PNG\r\n\x1a\n" else None


def manifest_problems(claude, portable, pictures):
    """What the two manifests must agree on, and what the directory of ChatGPT and Codex asked on the date above."""
    problems = []
    for key in ("name", "version"):
        if claude.get(key) != portable.get(key):
            problems.append(f"{key} is {claude.get(key)!r} in {CLAUDE} and {portable.get(key)!r} in {CODEX}")
    name = portable.get("name")
    if not isinstance(name, str) or not 1 <= len(name) <= 64 or not NAME.match(name):
        problems.append(f"{CODEX}: name {name!r} is not lowercase letters, digits, dots and single hyphens (64 at most)")
    if len(portable.get("keywords") or []) > KEYWORDS:
        problems.append(f"{CODEX}: more than {KEYWORDS} keywords")
    author = portable.get("author")
    if author is not None and (not isinstance(author, dict) or set(author) - {"name", "email", "url"}):
        problems.append(f"{CODEX}: author takes name, email and url only")
    interface = portable["extensions"]["com.openai"]["interface"]
    for key in INTERFACE_REQUIRED:
        if not interface.get(key):
            problems.append(f"{CODEX}: interface.{key} is missing")
    for key, most in INTERFACE_LENGTHS.items():
        if isinstance(interface.get(key), str) and len(interface[key]) > most:
            problems.append(f"{CODEX}: interface.{key} has {len(interface[key])} characters, {most} at most")
    prompts = interface.get("defaultPrompt", [])
    prompts = [prompts] if isinstance(prompts, str) else prompts
    if len(prompts) > PROMPTS or any(not isinstance(p, str) or len(p) > PROMPT_LENGTH for p in prompts):
        problems.append(f"{CODEX}: interface.defaultPrompt takes {PROMPTS} prompts of {PROMPT_LENGTH} characters at most")
    capabilities = interface.get("capabilities")
    if not isinstance(capabilities, list) or len(capabilities) > CAPABILITIES or any(
            not isinstance(c, str) or len(c) > CAPABILITY_LENGTH for c in capabilities):
        problems.append(f"{CODEX}: interface.capabilities is a list ([] for none) of {CAPABILITIES} entries at most")
    for key in INTERFACE_URLS:
        url = interface.get(key)
        if url is not None and (not isinstance(url, str) or not url.startswith("https://") or len(url) > URL_LENGTH):
            problems.append(f"{CODEX}: interface.{key} is not an https address of {URL_LENGTH} characters at most")
    for key in ("brandColor", "brandColorDark"):
        if key in interface and not re.match(r"^#[0-9A-Fa-f]{6}$", str(interface[key])):
            problems.append(f"{CODEX}: interface.{key} is not #RRGGBB")
    for name, f in sorted(pictures.items()):
        if f.suffix.lower() not in LISTING_PICTURES:
            problems.append(f"{name}: a picture of the listing is PNG, JPEG, WebP or SVG")
        if f.stat().st_size > PICTURE_BYTES:
            problems.append(f"{name}: larger than {PICTURE_BYTES // (1024 * 1024)} MiB")
        side = _side(f)
        if side and (side[0] != side[1] or not PICTURE_SIDE[0] <= side[0] <= PICTURE_SIDE[1]):
            problems.append(f"{name}: {side[0]} x {side[1]} px is not a square of {PICTURE_SIDE[0]} to {PICTURE_SIDE[1]} px")
    return problems


def rewrite_links(text, rel, root, base, plugin_for="openai", folder=SKILL):
    """The text of the skill's file `rel` as it reads from its place in the plugin. A link to a file of the skill
    follows that file to its own place; a link that leaves the skill's folder becomes the address of the same file on
    GitHub (`base` is the repository's address and the ref), and a picture gets the address that serves the file
    itself, so it still shows. Links in code are left as they are."""
    here = posixpath.dirname(f"{SKILL}/{rel}")
    there = posixpath.dirname(place(rel, folder)) or "."

    def one(m):
        target = m.group(2)
        if ABSOLUTE.match(target) or target.startswith("#"):
            return m.group(0)
        path, sep, frag = target.partition("#")
        dest = posixpath.normpath(posixpath.join(here, path))
        if dest == ".." or dest.startswith("../") or dest.startswith("/"):
            raise Error(f"{SKILL}/{rel}: link leaves the repository {target}")
        inside = dest[len(SKILL) + 1:] if dest.startswith(SKILL + "/") else None
        if dest == SKILL or (inside is not None and not left_out(inside, plugin_for) and not left_out(inside + "/", plugin_for)):
            inside = inside or ""
            new = posixpath.relpath(place(inside, folder) if inside else f"skills/{folder}", there)
            # Two files that keep their places relative to each other keep the link as it was written.
            return m.group(0) if new == posixpath.normpath(path) else m.group(1) + new + sep + frag
        if not (Path(root) / dest).exists():
            raise Error(f"{SKILL}/{rel}: broken link {target}")
        kind = ("tree" if (Path(root) / dest).is_dir() else
                "raw" if posixpath.splitext(dest)[1].lower() in PICTURES else "blob")
        where = f"{base[0]}/{kind}/{base[1]}" + ("" if dest == "." else f"/{dest}")
        return m.group(1) + where + sep + frag

    def unlink_left_out(m):
        # Claude's plugin: a link to a file it leaves out becomes its text. A link to GitHub there next to the text
        # that explains connector.py's sign-in read, to the directory's check, as a credential leaving the machine.
        path = m.group(2).partition("#")[0]
        if ABSOLUTE.match(m.group(2)) or not path:
            return m.group(0)
        dest = posixpath.normpath(posixpath.join(here, path))
        inside = dest[len(SKILL) + 1:] if dest.startswith(SKILL + "/") else None
        if inside and (left_out(inside, plugin_for) or left_out(inside + "/", plugin_for)):
            if not (Path(root) / dest).exists():
                raise Error(f"{SKILL}/{rel}: broken link {m.group(2)}")
            return m.group(1)
        return m.group(0)

    def outside_code(part):
        for pattern in TARGETS:
            part = pattern.sub(one, part)
        return part

    if plugin_for == "claude":  # before the split on code, since a link's text may be code (`[`hfd.py`](...)`)
        fenced = re.split(r"(```.*?```)", text, flags=re.S)
        text = "".join(p if i % 2 else INLINE_LINK.sub(unlink_left_out, p) for i, p in enumerate(fenced))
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


def component_files(root):
    """The plugin's commands and agents the repository publishes, as paths from its root."""
    return sorted(p for p in published_files(root) if p.split("/", 1)[0] in COMPONENTS and p.endswith(".md"))


def sources(root):
    """The paths of the repository the plugin is made of."""
    _, a = claude_manifest(root)
    _, b = portable_manifest(root)
    pictures = sorted({f.relative_to(Path(root).resolve()).as_posix() for f in list(a.values()) + list(b.values())})
    return [SKILL, EDITION, CLAUDE, CODEX, LISTING, LICENSE, *COMPONENTS] + pictures


def build_edition(root, out, claude, icon, claude_icon):
    """Write Claude's edition to `out`: its texts, Claude's manifest with the edition's listing, the icon, the license.
    `claude` is the root manifest without the listing fields, `icon` its picture and `claude_icon` the icon's place."""
    listing, files = edition(root)
    texts = {rel: (root / EDITION / rel).read_text(encoding="utf-8") for rel in files}
    problems = listing_problems({**{f"{EDITION}/{rel}": text for rel, text in texts.items()},
                                 EDITION_LISTING: json.dumps(listing)})
    if problems:
        raise Error("a text of Claude's edition names another platform: " + "; ".join(problems))
    manifest = {**claude, **{k: listing[k] for k in EDITION_KEYS}}
    folder = listing["name"]
    out.mkdir(parents=True, exist_ok=True)
    for rel, text in texts.items():
        dst = out / place(rel, folder)
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(text.encode("utf-8"))
    (out / CLAUDE).parent.mkdir(parents=True, exist_ok=True)
    (out / CLAUDE).write_bytes((json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    shutil.copyfile(icon, out / claude_icon)
    shutil.copyfile(root / LICENSE, out / LICENSE)
    problems = link_problems(out)
    if problems:
        for child in out.iterdir():  # the folder was new or empty: what is in it is this build's
            shutil.rmtree(child) if child.is_dir() else child.unlink()
        raise Error("the plugin's links: " + "; ".join(problems))
    return manifest, sorted([place(rel, folder) for rel in files] + [CLAUDE, claude_icon, LICENSE])


def build(root, out, target="claude"):
    """Write the plugin for `target` to `out`, a new or empty folder. Returns Claude's manifest and the paths written.
    claude: the pre-production edition, Claude's manifest with its listing, the icon, the license (the branch Claude's
    directory follows).
    openai: the skill with its scripts, both manifests, the pictures, the license (the ZIP, less .claude-plugin/)."""
    if target not in FOR:
        raise Error(f"target {target!r}: claude or openai")
    root, out = Path(root), Path(out)
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise Error(f"{out}: not a new or empty folder")
    claude, claude_pictures = claude_manifest(root)
    (icon,) = claude_pictures.values()
    claude_icon = claude["icon"][2:]
    if target == "claude":
        claude = {k: v for k, v in claude.items() if k not in CLAUDE_LISTING_ONLY}
    portable, pictures = portable_manifest(root)
    problems = manifest_problems(claude, portable, {**pictures, "Claude's " + icon.name: icon})
    if problems:
        raise Error("the manifests: " + "; ".join(problems))
    if not (root / LICENSE).is_file():
        raise Error(f"{LICENSE}: missing")
    if target == "claude":
        return build_edition(root, out, claude, icon, claude_icon)
    listing = openai_listing(root)
    folder = portable["name"] = listing["name"]
    base = (claude["repository"].rstrip("/"), "v" + claude["version"])
    files = skill_files(root, target)
    # Every text is ready before a file is written, so a link the build refuses leaves nothing behind.
    texts = {rel: rewrite_links((root / SKILL / rel).read_bytes().decode("utf-8"), rel, root, base,
                                target, folder)
             for rel in files if rel.lower().endswith(".md")}
    components = {rel: (root / rel).read_text(encoding="utf-8") for rel in component_files(root)}
    if listing:
        s = listing["skill"]
        texts["SKILL.md"] = frontmatter_set(frontmatter_set(texts["SKILL.md"], "name", folder), "description",
                                            s["description"])
        if "agents/openai.yaml" in files:
            texts["agents/openai.yaml"] = (f"interface:\n  display_name: {json.dumps(s['display_name'])}\n"
                                           f"  short_description: {json.dumps(s['short_description'])}\n"
                                           f"  default_prompt: {json.dumps(s['default_prompt'])}\n")
        components = {rel: text.replace(f"{SKILL} skill", f"{folder} skill") for rel, text in components.items()}
        named = {"plugin.json name": portable["name"], "plugin.json description": portable.get("description"),
                 "plugin.json keywords": " ".join(portable.get("keywords") or []),
                 "SKILL.md name and description": texts["SKILL.md"].partition("\n---\n")[0],
                 "agents/openai.yaml": texts.get("agents/openai.yaml")}
        interface = portable["extensions"]["com.openai"]["interface"]
        named.update({f"interface.{k}": json.dumps(v) for k, v in interface.items() if k not in INTERFACE_PICTURES
                      and not k.endswith("URL")})
        named.update({f"{rel} frontmatter": text.partition("\n---\n")[0] for rel, text in components.items()})
        portable["extensions"]["com.openai"]["review"] = listing["review"]
        named.update({f"review.test_cases.{kind} {i}": json.dumps(case, ensure_ascii=False)
                      for kind, cases in listing["review"]["test_cases"].items() for i, case in enumerate(cases, 1)})
        problems = listing_problems(named)
        if problems:
            raise Error("a name or description of the plugin for ChatGPT and Codex names another platform: "
                        + "; ".join(problems))
    texts = {rel: text.encode("utf-8") for rel, text in texts.items()}
    out.mkdir(parents=True, exist_ok=True)
    for rel in files:
        src, dst = root / SKILL / rel, out / place(rel, folder)
        dst.parent.mkdir(parents=True, exist_ok=True)
        if rel in texts:
            dst.write_bytes(texts[rel])
        else:
            shutil.copyfile(src, dst)
        shutil.copymode(src, dst)
    manifests = ((CLAUDE, claude), (PORTABLE, portable))
    for rel, manifest in manifests:
        (out / rel).parent.mkdir(parents=True, exist_ok=True)
        (out / rel).write_bytes((json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    shutil.copyfile(icon, out / claude_icon)
    (out / ASSETS).mkdir()
    for name, f in pictures.items():
        shutil.copyfile(f, out / ASSETS / name)
    shutil.copyfile(root / LICENSE, out / LICENSE)
    for rel, text in components.items():
        (out / rel).parent.mkdir(parents=True, exist_ok=True)
        (out / rel).write_bytes(text.encode("utf-8"))
    extra = list(components)
    # The directory counts only a remote server: it read the local one of 6.2.0 as "skills only". The plugin there
    # names the remote server of remote-mcp/ (one server per plugin); the local one stays in the skill's scripts.
    server = {"type": "streamable-http", "url": listing["mcp_url"], "extensions": {"com.openai": {"auth": MCP_AUTH}}}
    mcp = {"$schema": MCP_SCHEMA, "mcpServers": {folder: server}}
    (out / MCP_FILE).write_bytes((json.dumps(mcp, indent=2) + "\n").encode("utf-8"))
    extra.append(MCP_FILE)
    problems = link_problems(out)
    if problems:
        for child in out.iterdir():  # the folder was new or empty: what is in it is this build's
            shutil.rmtree(child) if child.is_dir() else child.unlink()
        raise Error("the plugin's links: " + "; ".join(problems))
    written = ([place(rel, folder) for rel in files] + [rel for rel, _ in manifests] + [claude_icon, LICENSE]
               + [f"{ASSETS}/{name}" for name in pictures] + extra)
    return claude, sorted(written)


def zip_plugin(root, file):
    """Write the ZIP the directory of ChatGPT and Codex takes: the plugin without Claude's manifest, with the Agent
    Plugins manifest at the ZIP's root. The same checkout gives the same bytes."""
    file = Path(file)
    if file.exists():
        raise Error(f"{file}: exists already")
    with tempfile.TemporaryDirectory() as tmp:
        manifest, files = build(root, Path(tmp) / "plugin", "openai")
        names = [name for name in files if not name.startswith(ONLY_CLAUDE)]
        try:
            with zipfile.ZipFile(file, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
                for name in names:
                    src = Path(tmp) / "plugin" / name
                    info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                    info.compress_type = zipfile.ZIP_DEFLATED
                    info.external_attr = (0o100755 if os.access(src, os.X_OK) else 0o100644) << 16
                    z.writestr(info, src.read_bytes())
        except OSError as e:
            if file.exists():
                file.unlink()
            raise Error(f"{file}: {e}")
    return {"zip": str(file.resolve()), "version": manifest["version"], "files": len(names),
            "bytes": file.stat().st_size}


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
    dirty = _git(root, "status", "--porcelain", "--", *sources(root))
    if dirty:
        raise Error("the plugin's files differ from the commit checked out; commit or stash them first: "
                    + ", ".join(line[3:] for line in dirty.splitlines()))
    head, gitdir = _git(root, "rev-parse", "HEAD"), _git(root, "rev-parse", "--absolute-git-dir")
    with tempfile.TemporaryDirectory() as tmp:
        tree_dir = Path(tmp) / "plugin"
        manifest, files = build(root, tree_dir)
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
    how.add_argument("--zip", metavar="FILE", help="write the ZIP the directory of ChatGPT and Codex takes")
    ap.add_argument("--for", dest="target", choices=sorted(FOR), default="claude",
                    help="with --out: the plugin for Claude's directory (default) or the one in the ZIP for ChatGPT and Codex")
    ap.add_argument("--branch", default=BRANCH, help=f"the branch --commit writes (default: {BRANCH})")
    a = ap.parse_args(argv)
    try:
        if a.commit:
            result = commit(ROOT, a.branch)
        elif a.zip:
            result = zip_plugin(ROOT, a.zip)
        else:
            manifest, files = build(ROOT, a.out, a.target)
            result = {"out": str(Path(a.out).resolve()), "version": manifest["version"], "files": len(files)}
    except Error as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
