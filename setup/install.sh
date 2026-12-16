#!/usr/bin/env bash
# Rebuild the Claude Code + Codex setup from this repo. Re-runnable.
#   setup/install.sh [--dry-run] [--claude] [--codex]
# No flag for a tool means both. --dry-run changes nothing: it prints every action and
# diffs the merged configs against the live ones (key paths only, never values).
# A file ~/.config/ai-skills/agents/<name>.md replaces the generated Claude agent <name>: the
# installer symlinks ~/.claude/agents/<name>.md to it (private versions, e.g. `lookup`).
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

# prereqs: install missing tools with Homebrew before the check below. A failure only warns, so the
# check keeps its current message. gettext is keg-only, so its bin dir is put on PATH for this run.
# In a dry run the check still runs as before. The claude/codex CLIs are never installed here.
prereqs() {
  local p="" t pkgs=() cmd
  [ "$DRY" = 1 ] && p="[dry-run] "
  [ "$DO_CLAUDE" = 1 ] && ! command -v claude >/dev/null && echo "claude CLI not found; install Claude Code first"
  [ "$DO_CODEX" = 1 ] && ! command -v codex >/dev/null && echo "codex CLI not found; install Codex first"
  for t in git:git node:node uv:uv envsubst:gettext python3:python; do
    command -v "${t%%:*}" >/dev/null || pkgs+=("${t#*:}")
  done
  [ "${#pkgs[@]}" = 0 ] && return 0
  cmd="brew install ${pkgs[*]}"
  if ! command -v brew >/dev/null; then
    echo "brew not found; install Homebrew (https://brew.sh), then run: $cmd"
    return 0
  fi
  echo "${p}install missing prerequisites: $cmd"
  [ "$DRY" = 1 ] && return 0
  $cmd || echo "warning: prerequisite install failed; run manually: $cmd" >&2
  [ -d "$(brew --prefix gettext 2>/dev/null)/bin" ] && PATH="$(brew --prefix gettext)/bin:$PATH"
  return 0
}
prereqs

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
# subst: filter that replaces the <ai-skills> token with the real repo path. The definition line in
# the instructions template is written as <ai-skills:token> and comes out as the literal <ai-skills>.
subst() {
  local r
  r="$(printf '%s' "$REPO" | sed 's/[|&\\]/\\&/g')"
  sed -e "s|<ai-skills>|$r|g" -e 's|<ai-skills:token>|<ai-skills>|g'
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
  envsubst '$HOME' <"$tpl" | subst >"$d/rendered.$ext"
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

# agent_prompt NAME KIND: print the path of agents/prompts/<name>.md; fails loudly if missing or empty.
agent_prompt() {
  local p="$REPO/agents/prompts/$1.md"
  [ -s "$p" ] || {
    echo "$2 agent $1: $(short "$p") is missing or empty" >&2
    exit 1
  }
  printf '%s' "$p"
}

# generate OUT DEST FROM...: install the built file OUT as a regular file at DEST (replaces a symlink,
# backs up a different file). FROM is only for the message.
generate() {
  local out="$1" dest="$2"
  shift 2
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
  say "generate $(short "$dest") from $*"
  N_LINK=$((N_LINK + 1))
  [ "$DRY" = 1 ] && return 0
  mkdir -p "$(dirname "$dest")"
  cp -- "$out" "$dest"
}

# writer_skills_fetch: download the two third-party skills appended to the writer agent into
# $CFG/vendor/writer-skills/ (never committed; doc-coauthoring has no licence file). Files are pinned to a
# commit SHA and cached under a name containing it, so changing a pin below triggers a fresh download.
# A failed download only warns; the writer is then built without that skill.
HUMANIZER_SHA=a7d8ee075f06e624024beac0d4485b179a5e16ab
ANTHROPIC_SKILLS_SHA=c82f95bc9d46711013adb11f692bcd915f559ce0
WRITER_SKILLS_DIR="$CFG/vendor/writer-skills"
HUMANIZER_FILE="$WRITER_SKILLS_DIR/humanizer-$HUMANIZER_SHA.md"
HUMANIZER_LICENSE_FILE="$WRITER_SKILLS_DIR/humanizer-$HUMANIZER_SHA.LICENSE"
DOC_COAUTHORING_FILE="$WRITER_SKILLS_DIR/doc-coauthoring-$ANTHROPIC_SKILLS_SHA.md"
writer_skills_fetch() {
  local base_h="https://raw.githubusercontent.com/blader/humanizer/$HUMANIZER_SHA"
  local base_a="https://raw.githubusercontent.com/anthropics/skills/$ANTHROPIC_SKILLS_SHA"
  local pair url dest
  for pair in "$base_h/SKILL.md|$HUMANIZER_FILE" "$base_h/LICENSE|$HUMANIZER_LICENSE_FILE" \
    "$base_a/skills/doc-coauthoring/SKILL.md|$DOC_COAUTHORING_FILE"; do
    url="${pair%%|*}"
    dest="${pair#*|}"
    [ -s "$dest" ] && continue
    say "download writer skill file: $url"
    [ "$DRY" = 1 ] && continue
    mkdir -p "$WRITER_SKILLS_DIR"
    if curl -fsSL --proto '=https' --proto-redir '=https' --max-time 60 "$url" -o "$TMP/dl-$(basename "$dest")" &&
      [ -s "$TMP/dl-$(basename "$dest")" ]; then
      mv -f -- "$TMP/dl-$(basename "$dest")" "$dest"
    else
      echo "warning: download of $url failed; the writer is built without it. Retry later: curl -fsSL $url -o $dest" >&2
    fi
  done
}

# writer_extra NAME: for the writer agent only, print the third-party skill section (frontmatter stripped,
# CRs removed) to append after its prompt. Prints nothing for other agents or for a skill not downloaded.
writer_extra() {
  [ "$1" = writer ] || return 0
  local printed=0
  if [ -s "$HUMANIZER_FILE" ]; then
    printf '\n## Writing skills (third-party, appended at install)\n'
    printed=1
    printf '\n### humanizer\n\nSource: https://github.com/blader/humanizer (commit %s).\n' "$HUMANIZER_SHA"
    if [ -s "$HUMANIZER_LICENSE_FILE" ]; then
      printf '\nLicence text from the source:\n\n'
      tr -d '\r' <"$HUMANIZER_LICENSE_FILE" | sed 's/^/    /'
    else
      printf '\nMIT licence, see source.\n'
    fi
    printf '\n'
    writer_strip_frontmatter "$HUMANIZER_FILE"
  fi
  if [ -s "$DOC_COAUTHORING_FILE" ]; then
    [ "$printed" = 1 ] || printf '\n## Writing skills (third-party, appended at install)\n'
    printf '\n### doc-coauthoring\n\nSource: https://github.com/anthropics/skills/tree/%s/skills/doc-coauthoring\n\n' "$ANTHROPIC_SKILLS_SHA"
    writer_strip_frontmatter "$DOC_COAUTHORING_FILE"
  fi
}

# writer_strip_frontmatter FILE: print FILE without CRs and without leading ---...--- blocks (repeated too).
writer_strip_frontmatter() {
  tr -d '\r' <"$1" |
    awk 's==0 && /^[[:space:]]*$/ {next} s==0 && /^---$/ {s=1; next} s==1 {if (/^---$/) s=0; next} {s=2; print}'
}

# claude_agent MD: build ~/.claude/agents/<name>.md as a regular file = the frontmatter-only
# agents/claude/<name>.md + a blank line + the prompt agents/prompts/<name>.md.
claude_agent() {
  local src="$1" name prompt out
  name="$(basename "$src" .md)"
  # A private override wins: link to it instead of generating.
  if [ -e "$CFG/agents/$name.md" ]; then
    link "$CFG/agents/$name.md" "$HOME/.claude/agents/$name.md"
    return 0
  fi
  prompt="$(agent_prompt "$name" claude)"
  out="$TMP/claude-agent-$name.md"
  { [ "$(head -n 1 "$src")" = "---" ] && [ "$(grep -c '^---$' "$src")" -ge 2 ]; } || {
    echo "claude agent $name: $(short "$src") has no closing YAML frontmatter" >&2
    exit 1
  }
  {
    cat "$src"
    printf '\n'
    cat "$prompt"
  } | subst >"$out"
  writer_extra "$name" >>"$out"
  generate "$out" "$HOME/.claude/agents/$name.md" "$(short "$src") + $(short "$prompt")"
}

shared() {
  echo "== shared: rules, agents, hooks, resolve-information, run-pytest"
  local f
  for f in "$REPO"/rules/*.md; do
    [ -e "$f" ] || continue
    link "$f" "$HOME/.claude/rules/$(basename "$f")"
  done
  for f in "$REPO"/agents/claude/*.md; do
    [ -e "$f" ] || continue
    claude_agent "$f"
  done
  link "$REPO/scripts/resolve-information" "$HOME/.local/bin/resolve-information"
  link "$REPO/scripts/run-pytest" "$HOME/.local/bin/run-pytest"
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

# cloudflare_skill: clone Cloudflare's security-audit skill once, then copy it into each target tool's
# skills dir. Never overwrites a target that already has a SKILL.md. Failures only warn.
cloudflare_skill() {
  local dir="$CFG/vendor/security-audit-skill" url="https://github.com/cloudflare/security-audit-skill.git" t
  local targets=()
  [ "$DO_CLAUDE" = 1 ] && [ ! -e "$HOME/.claude/skills/security-audit/SKILL.md" ] && targets+=("$HOME/.claude/skills/security-audit")
  [ "$DO_CODEX" = 1 ] && [ ! -e "$HOME/.codex/skills/security-audit/SKILL.md" ] && targets+=("$HOME/.codex/skills/security-audit")
  if [ "${#targets[@]}" = 0 ]; then
    say "security-audit skill: already installed, skipped"
    return 0
  fi
  if [ ! -d "$dir/skills/security-audit" ]; then
    if ! command -v git >/dev/null; then
      echo "git not found; install the security-audit skill later: git clone --depth 1 $url $dir, then cp -rL <clone>/skills/security-audit into the tools' skills dirs"
      return 0
    fi
    say "install security-audit skill: git clone --depth 1 $url $(short "$dir")"
    if [ "$DRY" != 1 ]; then
      mkdir -p "$(dirname "$dir")"
      git clone --depth 1 "$url" "$dir" || {
        echo "warning: security-audit clone failed; run manually: git clone --depth 1 $url $dir" >&2
        return 0
      }
    fi
  fi
  for t in "${targets[@]}"; do
    say "install security-audit skill: cp -rL $(short "$dir")/skills/security-audit $(short "$t")"
    [ "$DRY" = 1 ] && continue
    { mkdir -p "$t" && cp -rL "$dir/skills/security-audit/." "$t"; } ||
      echo "warning: security-audit copy to $(short "$t") failed" >&2
  done
}

# mattpocock_skills: one global `skills` CLI run per chosen agent. Failures only warn.
mattpocock_skills() {
  local agents=() a cmd shown
  [ "$DO_CLAUDE" = 1 ] && agents+=(claude-code)
  [ "$DO_CODEX" = 1 ] && agents+=(codex)
  if ! command -v npx >/dev/null; then
    echo "npx not found; install the Matt Pocock skills later with: npx -y skills add mattpocock/skills -g -a <claude-code|codex> -s '*' -y"
    return 0
  fi
  # shortcut: skip check reads the skills CLI's undocumented global lock file; switch to an official list command if one appears
  if grep -q 'mattpocock/skills' "$HOME/.agents/.skill-lock.json" 2>/dev/null; then
    say "Matt Pocock skills: already installed, skipped"
    return 0
  fi
  for a in "${agents[@]}"; do
    cmd=(npx -y skills add mattpocock/skills -g -a "$a" -s '*' -y)
    shown="$(printf '%q ' "${cmd[@]}")"
    say "install Matt Pocock skills: $shown"
    [ "$DRY" = 1 ] && continue
    "${cmd[@]}" || echo "warning: Matt Pocock skills install failed; run manually: $shown" >&2
  done
}

# graphify_skills: install the graphify CLI with uv if missing, then register its skill per tool.
# In a dry run with graphify absent, both commands are only printed. Failures only warn.
graphify_skills() {
  local cmds=() c
  [ "$DO_CLAUDE" = 1 ] && [ ! -e "$HOME/.claude/skills/graphify/SKILL.md" ] && cmds+=("graphify install")
  [ "$DO_CODEX" = 1 ] && [ ! -e "$HOME/.codex/skills/graphify/SKILL.md" ] && cmds+=("graphify install --platform codex")
  if [ "${#cmds[@]}" = 0 ]; then
    say "graphify skill: already installed, skipped"
    return 0
  fi
  if ! command -v graphify >/dev/null; then
    say "install graphify: uv tool install graphifyy"
    if [ "$DRY" = 1 ]; then
      for c in "${cmds[@]}"; do say "install graphify skill: $c"; done
      return 0
    fi
    uv tool install graphifyy || {
      echo "warning: graphify install failed; run manually: uv tool install graphifyy" >&2
      return 0
    }
    PATH="$(uv tool dir --bin):$PATH"
  fi
  for c in "${cmds[@]}"; do
    say "install graphify skill: $c"
    [ "$DRY" = 1 ] && continue
    $c || echo "warning: graphify skill install failed; run manually: $c" >&2
  done
}

install_claude() {
  echo "== claude"
  local d
  for d in "$REPO"/skills/*/; do
    [ -e "$d" ] || continue
    link "${d%/}" "$HOME/.claude/skills/$(basename "$d")"
  done
  link "$REPO/statusline/claude-statusline.sh" "$HOME/.claude/statusline.sh"
  instructions "$REPO/setup/claude/instructions.vars" "$HOME/.claude/CLAUDE.md"
  override "$CFG/claude-settings.local.json" $'{}\n'
  ponytail_plugin
  ponytail_band
  config settings.json "$REPO/setup/claude/settings.template.json" \
    "$HOME/.claude/settings.json" "$CFG/claude-settings.local.json"
}

# codex_agent TOML: build ~/.codex/agents/<name>.toml as a regular file = the Codex settings in
# agents/codex/<name>.toml + developer_instructions = the prompt agents/prompts/<name>.md as a TOML
# multi-line literal string. Fails loudly; never writes broken TOML.
codex_agent() {
  local src="$1" name md out extra
  name="$(basename "$src" .toml)"
  md="$(agent_prompt "$name" codex)"
  out="$TMP/agent-$name.toml"
  if grep -q '^developer_instructions' "$src"; then
    echo "codex agent $name: remove developer_instructions from $(short "$src"); install.sh fills it from the prompt" >&2
    exit 1
  fi
  if grep -q "'''" "$md"; then
    echo "codex agent $name: $(short "$md") contains ''' which would break the TOML literal string" >&2
    exit 1
  fi
  extra="$(writer_extra "$name")"
  if [[ "$extra" == *"'''"* ]]; then
    echo "codex agent $name: appended skill text contains ''' which would break the TOML literal string" >&2
    exit 1
  fi
  if printf '%s' "$extra" | LC_ALL=C grep -q $'[\001-\010\013-\037\177]'; then
    echo "codex agent $name: appended skill text contains control characters, which would break the TOML literal string" >&2
    exit 1
  fi
  {
    cat "$src"
    printf "developer_instructions = '''\n\n"
    cat "$md"
  } | subst >"$out"
  # appended after subst: third-party text must not get <ai-skills> tokens replaced
  [ -z "$extra" ] || printf '%s\n' "$extra" >>"$out"
  printf "'''\n" >>"$out"
  generate "$out" "$HOME/.codex/agents/$name.toml" "$(short "$src") + $(short "$md")"
}

# instructions VARS DEST: render setup/instructions.template.md with the KEY=value lines of VARS
# (\n in a value = newline) into DEST as a regular file, then appends any further args (files) under
# "# Included rules". Fails loudly on a placeholder without a
# value, or a value never used; never writes a half-rendered file.
instructions() {
  local vars="$1" dest="$2" tpl="$REPO/setup/instructions.template.md" out
  out="$TMP/instructions-$(basename "$(dirname "$vars")").md"
  awk '
    FNR == NR {
      if ($0 ~ /^#/ || $0 !~ /=/) next
      i = index($0, "=")
      v = substr($0, i + 1)
      gsub(/\\n/, "\n", v)
      val[substr($0, 1, i - 1)] = v
      next
    }
    {
      line = $0
      res = ""
      while ((s = index(line, "@@")) > 0) {
        rest = substr(line, s + 2)
        e = index(rest, "@@")
        key = substr(rest, 1, e - 1)
        if (e == 0 || !(key in val)) {
          printf "unfilled placeholder on template line %d: %s\n", FNR, substr(line, s) > "/dev/stderr"
          bad = 1
          exit 1
        }
        used[key] = 1
        res = res substr(line, 1, s - 1) val[key]
        line = substr(rest, e + 2)
      }
      print res line
    }
    END {
      if (bad) exit 1
      for (k in val) if (!(k in used)) { printf "unused variable: %s\n", k > "/dev/stderr"; unused = 1 }
      if (unused) exit 1
    }
  ' "$vars" "$tpl" >"$out" || {
    echo "instructions $(short "$dest"): rendering $(short "$tpl") with $(short "$vars") failed" >&2
    exit 1
  }
  if [ "$#" -gt 2 ]; then
    local inc
    printf '\n# Included rules\n' >>"$out"
    for inc in "${@:3}"; do
      if [ ! -s "$inc" ]; then
        echo "instructions $(short "$dest"): included file $(short "$inc") is missing or empty" >&2
        exit 1
      fi
      printf '\n## %s\n\n' "${inc#"$REPO"/}" >>"$out"
      # drop a YAML frontmatter block on line 1
      awk 'NR == 1 && $0 == "---" { fm = 1; next } fm && $0 == "---" { fm = 0; next } !fm' "$inc" >>"$out"
    done
  fi
  subst <"$out" >"$out.sub" && mv -- "$out.sub" "$out"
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
  say "generate $(short "$dest") from $(short "$tpl") + $(short "$vars")"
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
  link "$REPO/setup/codex/run-pytest.rules" "$HOME/.codex/rules/run-pytest.rules"
  # Codex loads only AGENTS.md, so the always-needed files are pasted in.
  instructions "$REPO/setup/codex/instructions.vars" "$HOME/.codex/AGENTS.md" \
    "$REPO/rules/user-preferences.md" "$REPO/rules/shell-and-git.md" "$REPO/references/review-redaction.md"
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
writer_skills_fetch
shared
[ "$DO_CLAUDE" = 1 ] && install_claude
[ "$DO_CODEX" = 1 ] && install_codex
echo "== third-party skills"
cloudflare_skill
mattpocock_skills
graphify_skills

echo "== summary: $N_OK links already right, $N_LINK to create, $N_RELINK to repoint, $N_BACKUP backups, $N_CFG_CHANGED configs changed"
[ "$DRY" = 1 ] && echo "(dry run: nothing was changed)"
exit 0
