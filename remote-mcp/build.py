#!/usr/bin/env python3
"""build — the folder Cloudflare deploys: the Worker's entry, remote_tools.py, the skill's hfd.py, and its data files
embedded in hfd_data.py, all taken from the repository as it is, so nothing here is a second copy to keep in step.

    python3 remote-mcp/build.py            # writes remote-mcp/dist/ (not committed), with its own wrangler.jsonc
    cd remote-mcp/dist && uv run pywrangler deploy

Standard library only; it never touches the network.
"""
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SKILL = ROOT / "higgsfield-director"
DATA = ("models.json", "weights.json")


def build(out=HERE / "dist"):
    # only src/ is rewritten whole: the environments uv and wrangler keep beside it stay, so a rebuild downloads nothing
    if (out / "src").exists():
        shutil.rmtree(out / "src")
    (out / "src").mkdir(parents=True)
    for f in ("entry.py", "remote_tools.py"):
        shutil.copyfile(HERE / "src" / f, out / "src" / f)
    shutil.copyfile(SKILL / "scripts" / "hfd.py", out / "src" / "hfd.py")
    # each data file as its text, in a Python string literal: JSON is not Python (null, true, false)
    files = {name: (SKILL / "data" / name).read_text(encoding="utf-8") for name in DATA}
    version = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))["version"]
    (out / "src" / "hfd_data.py").write_text(
        '"""Written by remote-mcp/build.py from the skill\'s data/ folder; not edited by hand."""\n'
        f"VERSION = {version!r}\nFILES = {files!r}\n", encoding="utf-8")
    shutil.copyfile(HERE / "wrangler.jsonc", out / "wrangler.jsonc")
    shutil.copyfile(HERE / "pyproject.toml", out / "pyproject.toml")
    return out


if __name__ == "__main__":
    print(json.dumps({"out": str(build())}))
    sys.exit(0)
