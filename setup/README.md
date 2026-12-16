# Install guide

## Prerequisites

- macOS with [Homebrew](https://brew.sh). If a tool below is missing, `install.sh` runs `brew install` for it. Without Homebrew it prints the command and continues; it stops only if `envsubst` or `uv` is missing (also in a dry run, since the preflight needs `uv`).
- The script installs for you: `git`, `node` (gives `npx`), `uv`, `gettext` (gives `envsubst`).
- You install yourself: Claude Code and/or Codex. The script only prints a notice when the CLI is missing.

## Run it

```sh
git clone <this-repo-url> <ai-skills>
<ai-skills>/setup/install.sh --dry-run   # prints every action; changes nothing
<ai-skills>/setup/install.sh             # does it
```

- `--claude` or `--codex` limits it to one tool (default both). Rules and agents are always linked into `~/.claude`. Hooks are not linked; the settings run them straight from the repo.
- Safe to re-run: a link that is already right is skipped, and a skill that is already installed is skipped. A real file in the way is moved to `~/.config/ai-skills/backup/<timestamp>/` first.
- Sync later: `git pull && setup/install.sh`.
- Before any change the installer checks `uv`, Python 3.11+ (`uv` fetches it) and that the live configs parse, and stops if they don't.
- Restart Claude Code and Codex afterwards.

## What gets installed

- Rules, agents, hooks and the `resolve-information` script, linked or generated from this repo.
- Skills: Claude gets every `skills/*/`; Codex gets only `session-handover` from this repo, plus the third-party skills below.
- Generated `~/.claude/CLAUDE.md` and `~/.codex/AGENTS.md`, the status lines, and merged `settings.json`, `config.toml` and `hooks.json`.
- Third-party skills, each skipped when already present:
  - the ponytail plugin (Claude only; Codex needs a manual `/plugins` install),
  - Matt Pocock's skills (`npx -y skills add mattpocock/skills -g -a <claude-code|codex> -s '*' -y`, once per chosen tool). Skipped for both tools once `~/.agents/.skill-lock.json` lists the source; to add a second tool later, run the command by hand,
  - Cloudflare's security-audit skill (cloned to `~/.config/ai-skills/vendor/`, copied into each tool's `skills/`),
  - the humanizer and doc-coauthoring skills (downloaded to `~/.config/ai-skills/vendor/writer-skills/`, text appended to the generated `writer` agent only, for both tools; never committed),
  - graphify (`uv tool install graphifyy`, then `graphify install` per tool).

A failed third-party install only prints a warning with the command to run by hand. The full list of what the script does, and what it leaves to you, is in the main `README.md`.
