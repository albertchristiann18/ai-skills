#!/usr/bin/env bash
# Rebuild the Claude Code + Codex setup from this repo. Re-runnable.
#   setup/install.sh [--dry-run] [--claude] [--codex]
# No flag for a tool means both. --dry-run changes nothing: it prints every action and
# diffs the merged configs against the live ones (key paths only, never values).
set -euo pipefail

DRY=0
DO_CLAUDE=0
DO_CODEX=0
for arg in "$@"; do
  case "$arg" in
    --dry-run) DRY=1 ;;
    --claude) DO_CLAUDE=1 ;;
    --codex) DO_CODEX=1 ;;
    -h | --help)
      sed -n '2,5p' "$0"
      exit 0
      ;;
    *)
      echo "unknown flag: $arg" >&2
      exit 2
      ;;
  esac
done
if [ "$DO_CLAUDE" = 0 ] && [ "$DO_CODEX" = 0 ]; then
  DO_CLAUDE=1
  DO_CODEX=1
fi

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CFG="$HOME/.config/ai-skills"
BACKUP="$CFG/backup/$(date +%Y%m%d-%H%M%S)"
N_OK=0
N_LINK=0
N_RELINK=0
N_BACKUP=0
N_CFG_CHANGED=0

for tool in envsubst uv; do
  command -v "$tool" >/dev/null || {
    echo "missing prerequisite: $tool" >&2
    exit 1
  }
done
TMP="$(mktemp -d "${TMPDIR:-/tmp}/ai-skills-install.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT

short() { printf '%s' "${1/#$HOME/\~}"; }
say() {
  if [ "$DRY" = 1 ]; then echo "[dry-run] $*"; else echo "$*"; fi
}
mc() { uv run --no-project --quiet --python '>=3.11' --with tomli-w python "$REPO/setup/merge_config.py" "$@"; }

# backup MODE PATH: move (mv) or copy (cp, following a symlink) an existing file/dir into the backup tree.
backup() {
  local mode="$1" path="$2" dest
  dest="$BACKUP/${path#"$HOME"/}"
  say "back up $(short "$path") -> $(short "$dest")"
  N_BACKUP=$((N_BACKUP + 1))
  [ "$DRY" = 1 ] && return 0
  (umask 077 && mkdir -p "$(dirname "$dest")")
  chmod 700 "$CFG/backup" "$BACKUP"
  if [ "$mode" = mv ]; then mv -- "$path" "$dest"; else cp -RpL -- "$path" "$dest"; fi
}

# preflight: prove uv, Python and tomli-w work, and that live configs parse, before any change.
preflight() {
  local live
  : >"$TMP/empty-a.json"
  : >"$TMP/empty-b.json"
  printf 'k = "v"\n[t]\nitems = ["a"]\n' >"$TMP/pre-a.toml"
  printf '[t]\nitems = ["b"]\n' >"$TMP/pre-b.toml"
  [ "$(mc diff "$TMP/empty-a.json" "$TMP/empty-b.json")" = IDENTICAL ] || {
    echo "preflight failed: merge tool diff" >&2
    exit 1
  }
  mc merge "$TMP/pre-out.toml" "$TMP/pre-a.toml" "$TMP/pre-b.toml"
  [ "$(mc diff "$TMP/pre-out.toml" "$TMP/pre-out.toml")" = IDENTICAL ] || {
    echo "preflight failed: toml round-trip" >&2
    exit 1
  }
  for live in "$HOME/.claude/settings.json" "$HOME/.codex/config.toml" "$HOME/.codex/hooks.json"; do
    [ -e "$live" ] || continue
    mc diff "$live" "$live" >/dev/null || {
      echo "preflight failed: $(short "$live") does not parse; fix it first" >&2
      exit 1
    }
  done
}

# link SRC DEST: DEST becomes a symlink to SRC. Real files/dirs are backed up first.
link() {
  local src="$1" dest="$2"
  if [ -L "$dest" ] && [ "$(readlink "$dest")" = "$src" ]; then
    N_OK=$((N_OK + 1))
    return 0
  fi
  if [ -L "$dest" ]; then
    say "relink $(short "$dest") (was -> $(short "$(readlink "$dest")"))"
    N_RELINK=$((N_RELINK + 1))
    [ "$DRY" = 1 ] || rm -- "$dest"
  elif [ -e "$dest" ]; then
    backup mv "$dest"
  fi
  say "link $(short "$dest") -> $(short "$src")"
  N_LINK=$((N_LINK + 1))
  [ "$DRY" = 1 ] && return 0
  mkdir -p "$(dirname "$dest")"
  ln -s "$src" "$dest"
}

# override FILE CONTENT: local, untracked override file; created if missing.
override() {
  local file="$1" content="$2"
  [ -e "$file" ] && return 0
  say "create local override $(short "$file")"
  [ "$DRY" = 1 ] && return 0
  mkdir -p "$(dirname "$file")"
  printf '%s' "$content" >"$file"
}

# config NAME TEMPLATE LIVE OVERRIDE: live < rendered template < override.
config() {
  local name="$1" tpl="$2" live="$3" over="$4" ext d result
  ext="${name##*.}"
  d="$TMP/$name"
  mkdir -p "$d"
  envsubst '$HOME' <"$tpl" >"$d/rendered.$ext"
  mc merge "$d/out.$ext" "$live" "$d/rendered.$ext" "$over"
  result="$(mc diff "$live" "$d/out.$ext")"
  if [ "$result" = IDENTICAL ]; then
    echo "config $name: IDENTICAL"
    return 0
  fi
  N_CFG_CHANGED=$((N_CFG_CHANGED + 1))
  say "config $name: differs at these keys (values not shown):"
  printf '%s\n' "$result" | sed 's/^/    /'
  [ "$DRY" = 1 ] && return 0
  local target="$live" mode=600 tmpf
  if [ -L "$live" ]; then
    target="$(realpath "$live")"
    echo "config $name: $(short "$live") is a symlink; writing through to $(short "$target")"
  fi
  if [ -e "$target" ]; then
    backup cp "$live"
    mode="$(stat -f %Lp "$target" 2>/dev/null || stat -c %a "$target")"
  fi
  mkdir -p "$(dirname "$target")"
  tmpf="$(mktemp "$(dirname "$target")/.ai-skills.XXXXXX")"
  cat "$d/out.$ext" >"$tmpf"
  chmod "$mode" "$tmpf"
  mv -f -- "$tmpf" "$target"
}

shared() {
  echo "== shared: rules, agents, hooks, resolve-information"
  local f
  for f in "$REPO"/rules/*.md; do
    [ -e "$f" ] || continue
    link "$f" "$HOME/.claude/rules/$(basename "$f")"
  done
  for f in "$REPO"/agents/claude/*.md; do
    [ -e "$f" ] || continue
    link "$f" "$HOME/.claude/agents/$(basename "$f")"
  done
  for f in "$REPO"/hooks/*; do
    [ -f "$f" ] || continue
    case "$(basename "$f")" in test_*) continue ;; esac
    link "$f" "$HOME/.claude/hooks/$(basename "$f")"
  done
  link "$REPO/scripts/resolve-information" "$HOME/.local/bin/resolve-information"
}

# ponytail_band: hide the ponytail status band on first install only; a later `/ponytail band on` stays.
ponytail_band() {
  local marker="$CFG/.ponytail-band-initialized" band="$HOME/.claude/.ponytail-band"
  [ -e "$marker" ] && return 0
  if [ -e "$band" ]; then
    say "ponytail band: $(short "$band") exists, left as is; create marker $(short "$marker")"
  else
    say "ponytail band: write off to $(short "$band"); create marker $(short "$marker")"
  fi
  [ "$DRY" = 1 ] && return 0
  mkdir -p "$(dirname "$band")" "$CFG"
  [ -e "$band" ] || printf 'off\n' >"$band"
  : >"$marker"
}

# ponytail_plugin: `enabledPlugins` alone does not install a third-party plugin, so install it via the CLI.
# Installed check = `claude plugin list` output (authoritative; the cache dir can outlive an uninstall).
# A failed install only warns.
ponytail_plugin() {
  local cmd="claude plugin install ponytail@ponytail --marketplace DietrichGebert/ponytail" listed
  if ! command -v claude >/dev/null; then
    echo "claude CLI not found; install ponytail later with: $cmd"
    return 0
  fi
  listed="$(claude plugin list 2>/dev/null || true)"
  if [[ "$listed" == *ponytail@ponytail* ]]; then
    say "ponytail plugin: already installed, skipped"
    return 0
  fi
  say "install ponytail plugin: $cmd"
  [ "$DRY" = 1 ] && return 0
  $cmd || echo "warning: ponytail plugin install failed; run manually: $cmd" >&2
}

install_claude() {
  echo "== claude"
  local d
  for d in "$REPO"/skills/*/; do
    [ -e "$d" ] || continue
    link "${d%/}" "$HOME/.claude/skills/$(basename "$d")"
  done
  link "$REPO/statusline/claude-statusline.sh" "$HOME/.claude/statusline.sh"
  link "$REPO/setup/claude/CLAUDE.md" "$HOME/.claude/CLAUDE.md"
  override "$CFG/claude-settings.local.json" $'{}\n'
  ponytail_plugin
  ponytail_band
  config settings.json "$REPO/setup/claude/settings.template.json" \
    "$HOME/.claude/settings.json" "$CFG/claude-settings.local.json"
}

# codex_agent TOML: build ~/.codex/agents/<name>.toml as a regular file = the Codex settings in
# agents/codex/<name>.toml + developer_instructions = the body of agents/claude/<name>.md (YAML
# frontmatter stripped) as a TOML multi-line literal string. Fails loudly; never writes broken TOML.
codex_agent() {
  local src="$1" name md dest out
  name="$(basename "$src" .toml)"
  md="$REPO/agents/claude/$name.md"
  dest="$HOME/.codex/agents/$name.toml"
  out="$TMP/agent-$name.toml"
  [ -f "$md" ] || {
    echo "codex agent $name: no matching $(short "$md")" >&2
    exit 1
  }
  [ "$(head -n 1 "$md")" = "---" ] || {
    echo "codex agent $name: $(short "$md") has no YAML frontmatter" >&2
    exit 1
  }
  if grep -q '^developer_instructions' "$src"; then
    echo "codex agent $name: remove developer_instructions from $(short "$src"); install.sh fills it from the .md" >&2
    exit 1
  fi
  if awk 'NR == 1 { next } !done { if ($0 == "---") done = 1; next } index($0, "'"'''"'") { bad = 1 } END { exit !bad }' "$md"; then
    echo "codex agent $name: body of $(short "$md") contains ''' which would break the TOML literal string" >&2
    exit 1
  fi
  {
    cat "$src"
    printf "developer_instructions = '''\n"
    awk 'NR == 1 { next } !done { if ($0 == "---") done = 1; next } { print }' "$md"
    printf "'''\n"
  } >"$out"
  if [ -f "$dest" ] && [ ! -L "$dest" ] && cmp -s "$out" "$dest"; then
    N_OK=$((N_OK + 1))
    return 0
  fi
  if [ -L "$dest" ]; then
    say "replace symlink $(short "$dest") with generated file"
    [ "$DRY" = 1 ] || rm -- "$dest"
  elif [ -e "$dest" ]; then
    backup mv "$dest"
  fi
  say "generate $(short "$dest") from $(short "$src") + $(short "$md")"
  N_LINK=$((N_LINK + 1))
  [ "$DRY" = 1 ] && return 0
  mkdir -p "$(dirname "$dest")"
  cp -- "$out" "$dest"
}

install_codex() {
  echo "== codex"
  local f
  link "$REPO/skills/session-handover" "$HOME/.codex/skills/session-handover"
  link "$REPO/statusline/codex-statusline.py" "$HOME/.codex/statusline.py"
  link "$REPO/setup/codex/AGENTS.md" "$HOME/.codex/AGENTS.md"
  for f in "$REPO"/agents/codex/*.toml; do
    [ -e "$f" ] || continue
    codex_agent "$f"
  done
  override "$CFG/codex-config.local.toml" ""
  override "$CFG/codex-hooks.local.json" $'{}\n'
  config config.toml "$REPO/setup/codex/config.template.toml" \
    "$HOME/.codex/config.toml" "$CFG/codex-config.local.toml"
  config hooks.json "$REPO/setup/codex/hooks.template.json" \
    "$HOME/.codex/hooks.json" "$CFG/codex-hooks.local.json"
}

preflight
shared
[ "$DO_CLAUDE" = 1 ] && install_claude
[ "$DO_CODEX" = 1 ] && install_codex

echo "== summary: $N_OK links already right, $N_LINK to create, $N_RELINK to repoint, $N_BACKUP backups, $N_CFG_CHANGED configs changed"
[ "$DRY" = 1 ] && echo "(dry run: nothing was changed)"
exit 0
