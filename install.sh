#!/usr/bin/env bash
# Higgsfield Director PRO: link the skill into Claude Code or Codex. Plain bash; nothing is installed or overwritten.
#
#   ./install.sh                     from a clone: detect the agent, link the skill into this project
#   curl -fsSL https://raw.githubusercontent.com/rniedson/hfd/main/install.sh | bash
#                                    the same, cloning the repository first (into ~/hfd, or --dir)
#
# Options:
#   --agent claude|codex   the agent, when both are installed or to skip the detection
#   --scope project|user   project (the default): .claude/skills/ (Claude Code) or .agents/skills/ (Codex) in the
#                          project; user: the same folders in your home, loaded by every session, only when asked
#   --project DIR          the project (default: the current folder; never your home folder)
#   --dir DIR              where to clone when the script does not run from a clone (default: $HFD_HOME or ~/hfd)
#   --plugin               install it as a plugin instead, with the agent's own command and the clone's manifests
#   --yes                  ask nothing: take the defaults, and stop where a choice is needed
#   --dry-run              say what would be done, change nothing
#   -h, --help             this text
set -euo pipefail

REPO_URL="https://github.com/rniedson/hfd.git"
NAME="higgsfield-director"
MARKET="hfd"
PLUGIN_ID="$NAME@$MARKET"
AGENT="" SCOPE="" PROJECT="$PWD" CLONE_DIR="${HFD_HOME:-$HOME/hfd}" PLUGIN=0 YES=0 DRY=0

die() { echo "install.sh: $*" >&2; exit 1; }
usage() { sed -n '2,17p' "$0" 2>/dev/null | sed 's/^# \{0,1\}//'; }

while [ $# -gt 0 ]; do
  case "$1" in
    --agent) AGENT="${2:-}"; shift 2 ;;
    --scope) SCOPE="${2:-}"; shift 2 ;;
    --project) PROJECT="${2:-}"; shift 2 ;;
    --dir) CLONE_DIR="${2:-}"; shift 2 ;;
    --plugin) PLUGIN=1; shift ;;
    --yes) YES=1; shift ;;
    --dry-run) DRY=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) die "unknown option: $1 (see --help)" ;;
  esac
done
case "$AGENT" in ""|claude|codex) ;; *) die "--agent is claude or codex, not '$AGENT'" ;; esac
case "$SCOPE" in ""|project|user) ;; *) die "--scope is project or user, not '$SCOPE'" ;; esac

# A question on the terminal (also under curl | bash, whose standard input is the script). Without a terminal, or
# with --yes, the answer is the default.
ask() {
  local question="$1" default="$2" answer=""
  if [ "$YES" = 0 ] && { : </dev/tty; } 2>/dev/null; then
    printf '%s ' "$question" >/dev/tty
    read -r answer </dev/tty || answer=""
  fi
  echo "${answer:-$default}"
}

# 1. The skill folder: next to this script in a clone, otherwise in a clone made now.
SRC=""
if [ -f "${BASH_SOURCE[0]:-}" ]; then
  here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
  [ -f "$here/$NAME/SKILL.md" ] && SRC="$here/$NAME"
fi
CLONED=""
if [ -z "$SRC" ]; then
  if [ -f "$CLONE_DIR/$NAME/SKILL.md" ]; then
    CLONED="using the clone already in $CLONE_DIR"
  elif [ -e "$CLONE_DIR" ]; then
    die "$CLONE_DIR exists and is not a clone of $REPO_URL; choose another folder with --dir"
  elif [ "$DRY" = 1 ]; then
    CLONED="would clone $REPO_URL into $CLONE_DIR"
  else
    command -v git >/dev/null 2>&1 || die "git is needed to clone $REPO_URL"
    git clone --quiet --depth 1 "$REPO_URL" "$CLONE_DIR"
    CLONED="cloned $REPO_URL into $CLONE_DIR"
  fi
  SRC="$(cd "$(dirname "$CLONE_DIR")" 2>/dev/null && pwd -P)/$(basename "$CLONE_DIR")/$NAME"
fi
ROOT="$(dirname "$SRC")"

# 2. The agent.
if [ -z "$AGENT" ]; then
  has_claude=0 has_codex=0
  command -v claude >/dev/null 2>&1 && has_claude=1
  command -v codex >/dev/null 2>&1 && has_codex=1
  if [ "$has_claude" = 1 ] && [ "$has_codex" = 1 ]; then
    case "$(ask 'Claude Code and Codex are both installed. Link the skill for which? [claude/codex]' '')" in
      claude|c) AGENT=claude ;;
      codex|x) AGENT=codex ;;
      *) die "Claude Code and Codex are both installed: say which with --agent claude or --agent codex" ;;
    esac
  elif [ "$has_claude" = 1 ]; then AGENT=claude
  elif [ "$has_codex" = 1 ]; then AGENT=codex
  else die "neither claude nor codex is on the PATH: install one, or say which with --agent"
  fi
fi

# 3. The scope: this project, unless every session is asked for (--scope user, or u at the question). What is linked
#    for every session loads in every session, so it is never the default.
PROJECT="$(cd "$PROJECT" 2>/dev/null && pwd -P)" || die "no such project folder"
NOT_PLUGIN_EVERYWHERE="a Codex plugin loads in every Codex session: say so with --scope user, or link the skill for this project without --plugin"
if [ "$AGENT" = codex ] && [ "$PLUGIN" = 1 ] && [ "$SCOPE" != user ]; then
  # Codex keeps its plugins in ~/.codex/config.toml: a plugin is there for every session or not at all.
  [ -z "$SCOPE" ] || die "$NOT_PLUGIN_EVERYWHERE"
  case "$(ask 'A Codex plugin loads in every Codex session. Install it for every session? [y/N]' n)" in
    y|Y|yes) SCOPE=user ;;
    *) die "$NOT_PLUGIN_EVERYWHERE" ;;
  esac
fi
if [ -z "$SCOPE" ]; then
  case "$(ask "Link the skill for this project only (p, $PROJECT) or for every session (u)? [p/u, default p]" project)" in
    p|P|project) SCOPE=project ;;
    u|U|user) SCOPE=user ;;
    *) die "answer p (this project) or u (every session), or use --scope" ;;
  esac
fi
# In the home folder, a project's skills folder is every session's skills folder.
if [ "$SCOPE" = project ] && [ "$PROJECT" = "$(cd "$HOME" 2>/dev/null && pwd -P)" ]; then
  die "$PROJECT is your home folder, where a project's skills load in every session: run this from the project's folder or name it with --project DIR (or use --scope user, if every session is what you want)"
fi

# 4. The link's place, and the agent's plugin manifest in the clone.
if [ "$AGENT" = codex ]; then
  # Codex reads a project's skills from .agents/skills/, in the folder it starts in and up to the repository's root.
  if [ "$SCOPE" = project ]; then DEST="$PROJECT/.agents/skills/$NAME"; else DEST="$HOME/.agents/skills/$NAME"; fi
  LABEL="Codex"
  CONNECT="codex mcp add higgsfield --url https://mcp.higgsfield.ai/mcp, then codex mcp login higgsfield"
  MANIFEST="$ROOT/.codex-plugin/plugin.json"
  INSTALLED="${CODEX_HOME:-$HOME/.codex}/config.toml"
  REMOVE_PLUGIN="codex plugin remove $PLUGIN_ID, then codex plugin marketplace remove $MARKET"
  UPDATE_PLUGIN="git -C \"$ROOT\" pull, then codex plugin add $PLUGIN_ID again (Codex keeps a copy)"
else
  if [ "$SCOPE" = project ]; then DEST="$PROJECT/.claude/skills/$NAME"; else DEST="$HOME/.claude/skills/$NAME"; fi
  LABEL="Claude Code"
  CONNECT="enable the Higgsfield connector on claude.ai, then open a new session"
  MANIFEST="$ROOT/.claude-plugin/plugin.json"
  INSTALLED="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/plugins/installed_plugins.json"
  REMOVE_PLUGIN="claude plugin uninstall $PLUGIN_ID, then claude plugin marketplace remove $MARKET"
  UPDATE_PLUGIN="git -C \"$ROOT\" pull, then claude plugin update $PLUGIN_ID"
fi
# The plugin and the link are two ways to the same skill: both at once load it twice.
plugin_installed() { [ -f "$INSTALLED" ] && grep -q "$PLUGIN_ID" "$INSTALLED"; }
# A clone made before the manifests has none; a dry run without the clone cannot tell.
has_manifest() { [ -f "$MANIFEST" ] || { [ "$DRY" = 1 ] && [ ! -d "$ROOT" ]; }; }

# The source of a marketplace named hfd that is already added, if there is one.
known_market() {
  if [ "$AGENT" = codex ]; then
    [ -f "$INSTALLED" ] || return 0
    awk -v want="[marketplaces.$MARKET]" '$0 == want {on = 1; next} /^\[/ {on = 0}
      on && $1 == "source" {sub(/^[^=]*= *"/, ""); sub(/"$/, ""); print; exit}' "$INSTALLED"
  else
    local f="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/plugins/known_marketplaces.json"
    [ -f "$f" ] && command -v python3 >/dev/null 2>&1 || return 0
    python3 -c 'import json, sys
s = json.load(open(sys.argv[1])).get(sys.argv[2], {}).get("source", {})
print(s.get("path") or s.get("repo") or s.get("url") or "")' "$f" "$MARKET" 2>/dev/null || true
  fi
}

run() {
  local out
  out="$("$@" 2>&1)" || die "this command failed: $* (in $PWD)
$out"
}

if [ "$PLUGIN" = 1 ]; then
  # 5. The plugin, through the agent's own command: never over a link that is already there.
  has_manifest || die "$MANIFEST is missing: this clone predates the plugin manifests (git -C \"$ROOT\" pull), or install without --plugin"
  if [ -L "$DEST" ] || [ -e "$DEST" ]; then
    die "the skill is already linked at $DEST; a plugin too would load it twice (remove the link first: rm \"$DEST\")"
  fi
  # A marketplace named hfd from somewhere else (another clone, or GitHub): Claude Code would point it here without a
  # word, and Codex would keep the old one and still exit 0. Stop and say which.
  known="$(known_market || true)"
  if plugin_installed; then
    STATE="already installed"
  elif [ -n "$known" ] && [ "$known" != "$ROOT" ]; then
    die "a marketplace named $MARKET is already added from $known; install from there, or remove it first ($AGENT plugin marketplace remove $MARKET)"
  elif [ "$DRY" = 1 ]; then
    STATE="would install"
  elif [ "$AGENT" = codex ]; then
    run codex plugin marketplace add "$ROOT"
    run codex plugin add "$PLUGIN_ID"
    STATE="installed"
  else
    # This project's plugin goes in its local settings (.claude/settings.local.json): the path is this machine's.
    if [ "$SCOPE" = project ]; then cscope=local; else cscope=user; fi
    cd "$PROJECT"
    run claude plugin marketplace add "$ROOT" --scope "$cscope"
    run claude plugin install "$PLUGIN_ID" --scope "$cscope"
    STATE="installed"
  fi
else
  # 5. The link: never over something that is already there, nor beside the plugin.
  if plugin_installed; then
    die "$PLUGIN_ID is already installed as a plugin ($INSTALLED); a link too would load the skill twice (keep the plugin, or remove it first: $REMOVE_PLUGIN)"
  fi
  STATE="linked"
  if [ -L "$DEST" ]; then
    [ "$(readlink "$DEST")" = "$SRC" ] || die "$DEST already exists and points to $(readlink "$DEST"); not overwritten (remove it first: rm \"$DEST\")"
    STATE="already linked"
  elif [ -e "$DEST" ]; then
    die "$DEST already exists and is not a link; not overwritten"
  elif [ "$DRY" = 1 ]; then
    STATE="would link"
  else
    mkdir -p "$(dirname "$DEST")"
    ln -s "$SRC" "$DEST"
  fi
fi

# 6. What was done, and how to undo it.
if [ "$SCOPE" = project ]; then where="project ($PROJECT)"; else where="user (every session)"; fi
echo "Higgsfield Director PRO: install"
echo
[ -z "$CLONED" ] || echo "  Source:   $CLONED"
echo "  Agent:    $LABEL"
echo "  Scope:    $where"
if [ "$PLUGIN" = 1 ]; then
  echo "  Plugin:   $PLUGIN_ID, from the marketplace in $ROOT ($STATE)"
  echo
  echo "  To remove:            $REMOVE_PLUGIN"
  echo "  To update:            $UPDATE_PLUGIN"
else
  echo "  Link:     $DEST -> $SRC ($STATE)"
  echo
  echo "  To remove:            rm \"$DEST\"   (no trailing slash: it deletes only the link)"
  if has_manifest; then
    echo "  As a plugin instead:  remove the link, then $ROOT/install.sh --plugin"
  fi
fi
echo "  To connect Higgsfield: $CONNECT"
echo "  Sessions already open may need a restart to see the skill."
