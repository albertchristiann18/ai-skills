# ai-skills

Personal Claude Code setup, shared by every repo on the laptop: model routing per kind of work,
shell/git guardrails, and the `/dev` workflow. `~/.claude/{agents,rules,hooks,skills}` hold
symlinks into this repo; other repos get nothing added.

| Work | Model | Where |
|---|---|---|
| Planning, docs, config | Opus 5.5 | main session |
| Exploration | Haiku | `agents/prompts/explorer.md` |
| Source-code changes | Sonnet 5.5 | `agents/prompts/implementer.md` |

**Agents** (`agents/`): `agents/prompts/<name>.md` holds each agent's prompt text, shared by both tools. `agents/claude/<name>.md` is only the YAML frontmatter (Claude Code settings); `agents/codex/<name>.toml` is only Codex settings. The installer generates `~/.claude/agents/<name>.md` (frontmatter + prompt) and `~/.codex/agents/<name>.toml` (settings + prompt as `developer_instructions`) as regular, self-contained files. Edit prompts only in `agents/prompts/`, then re-run `setup/install.sh`.

**Rules** (`rules/`)
- `model-routing.md` — tells the main session when to delegate.
- `shell-and-git.md` — never `cd`; directory flags; which git commands auto-approve, prompt, or are denied.
- `code-reuse.md` — search for an existing helper before writing a new one.
- `context-files.md` — size budgets for `CLAUDE.md`, `SKILL.md`, rules, agents.

**Hooks** (`hooks/`)
- `require-sonnet-for-code.sh` — blocks source-code Edit/Write/NotebookEdit unless the acting model (main session or subagent) is Sonnet 5.5. Non-code files and the scratchpad pass.
- `git-read-autoapprove.py` — auto-approves Bash commands made only of read-only git + safe utils.
- `no-cd-guard.py` — denies a `cd` anywhere in a Bash command.
- Official hook contracts for Claude Code and Codex, with sources: `references/hooks.md`.

**Skills** (`skills/`)
- `dev` — `/dev <Feature>`: plan → spec → tickets → build → review, resuming from files. Design: `docs/dev-design.md`.
- `dev-tickets`, `dev-tdd`, `dev-review`, `dev-build` — the stages `/dev` calls.
- `note` — curated topic notes in the vault (by repo location); sole copy of the note rules. `/dev` records through it.
- `interface-design`, `shadcn` — UI work.

`/dev` also uses Matt Pocock's global skills (`wayfinder`, `to-spec`, `research`, `grilling`, `domain-modeling`): `npx skills add mattpocock/skills -g`.

## Install

Prerequisites: `git`, `uv`, `envsubst` (from gettext, `brew install gettext`), Python 3.11+ (uv fetches it if missing), Claude Code and/or Codex.

```sh
git clone <this-repo-url> <ai-skills>
<ai-skills>/setup/install.sh --dry-run   # prints every action; changes nothing
<ai-skills>/setup/install.sh             # does it
```

`<ai-skills>` means the folder you cloned this repo into; any location works.

Flags: `--claude` or `--codex` limits it to one tool (default both). The rules, agents and hooks are always linked into `~/.claude`, even with `--codex`, because both tools read them. Claude links every `skills/*/`; Codex gets only `session-handover`.

Before any change the script runs a preflight (uv, Python, tomli-w, and that the live configs parse) and aborts on failure.

Sync later: `git pull && setup/install.sh`. The script is safe to re-run: a link that is already right is skipped, and a real file in the way is moved to `~/.config/ai-skills/backup/<timestamp>/` first.

What it does:
- Symlinks `rules/*.md`, `hooks/*` (not tests), `skills/*`, the status lines and `scripts/resolve-information` into `~/.claude`, `~/.codex`, `~/.local/bin`.
- Generates the global instruction files `~/.claude/CLAUDE.md` and `~/.codex/AGENTS.md` (regular files, not links) from one shared template, `setup/instructions.template.md`, filled with each tool's own values from `setup/claude/instructions.vars` and `setup/codex/instructions.vars` (`KEY=value` lines, `\n` = newline). Both files cover the same topics in the same order and never mention the other tool, except that both tell the agent to read a repo's `CLAUDE.md` / `.claude/rules/`. Edit the template or the vars, never the generated files. The installer fails on a placeholder without a value or a value never used.
- Generates `~/.claude/agents/<name>.md` from `agents/claude/*.md` + `agents/prompts/*.md`, and `~/.codex/agents/<name>.toml` from `agents/codex/*.toml` + `agents/prompts/*.md` (regular files, not links); fails if a prompt is missing or empty, a Claude file has no closing frontmatter, or a prompt contains `'''` (Codex).
- Builds `~/.claude/settings.json`, `~/.codex/config.toml` and `~/.codex/hooks.json` by merging, later wins: **live file < repo template (`setup/{claude,codex}/*.template.*`) < local override**. Templates are rendered with `envsubst '$HOME'` only.
- Creates empty local overrides in `~/.config/ai-skills/` if missing: `claude-settings.local.json`, `codex-config.local.toml`, `codex-hooks.local.json`.
- The templates enable the ponytail plugin for both Claude and Codex. Claude only: its status band is hidden on first install (`/ponytail band on` shows it; stays your local choice).
- Claude: installs the ponytail plugin automatically (`claude plugin install ponytail@ponytail --marketplace DietrichGebert/ponytail`, needs Claude Code 2.1.292+) when the `claude` CLI exists and `claude plugin list` does not show it. `enabledPlugins` alone does not install it. A failure only warns.
- Codex (manual, no documented CLI install): open `/plugins` in Codex and install `ponytail` from the `ponytail` marketplace, then start a new session.

Merge rules (`setup/merge_config.py`): objects merge recursively, arrays are unioned (order kept, duplicates removed), scalars: later wins. Trade-offs:
- A key removed from the template stays in the live file, and arrays only grow.
- A changed hook entry in the template leaves the old entry in the live file, so both run. Remove the old one by hand or via the override.
- The TOML rewrite drops comments and formatting in `config.toml` (a backup is kept).
- An existing symlink at a link target is replaced without a backup (only the pointer is replaced).
- A live config that is a symlink is written through to its target (backup of the content first, atomic replace).

The template holds only shareable keys; machine-specific and company-specific settings stay in the live file or in a local override.

Local-only changes (extra permissions, trusted projects, private MCP servers) go in the override files. Do not put them in the templates, because this repo is public.

A Claude agent can be overridden whole: if `~/.config/ai-skills/agents/<name>.md` exists, the installer symlinks `~/.claude/agents/<name>.md` to it instead of generating the agent. The repo's `lookup` agent lists no MCP servers; a private version with them goes in that override path (a symlink into a private notes repo works).

Not installed by the script (do these by hand):
- herdr hook scripts (`~/.claude/hooks/herdr-agent-state.sh`, `~/.codex/herdr-agent-state.sh`) and their hook entries. Herdr manages them in the live files.
- `~/.codex/rules/*.rules`.
- Company skills, installed from the private vault.
- Matt Pocock skills: `npx skills add mattpocock/skills -g`.
- Graphify: `graphify install`.
- `~/.config/ai-skills/information-roots.json`, mapping workspace roots to information directories (paths absolute or home-relative):

  ```json
  {
    "~/workspaces/group-a": "~/knowledge-base/group-a",
    "~/workspaces/group-b": "~/knowledge-base/group-b"
  }
  ```

  `~/.local/bin/resolve-information "<checkout-root>"` prints `<information>`. See `rules/knowledge-map.md` for scope naming.
- Codex: the status-line MCP server runs with `/opt/homebrew/bin/python3.14`; edit `setup/codex/config.template.toml` and `hooks.template.json` if your Python lives elsewhere. See `statusline/README.md` for turning the status line on in Codex.
- Plugin choices (`enabledPlugins` beyond the official ones, marketplaces) stay in the live file.

New dependency (flagged): `tomli-w`, to write TOML. The installer pulls it on the fly (`uv run --no-project --with tomli-w`); nothing is installed globally. Tests: `uv run --no-project --with tomli-w --with pytest pytest setup/test_merge_config.py`.

Optional: the ponytail plugin as the `implementer` persona, `"env": { "PONYTAIL_SUBAGENT_MATCHER": "^implementer$" }`. Restart Claude Code and Codex after installing.

## Known gaps

- Code written through shell commands (`sed -i`, heredocs) isn't seen by the Sonnet hook; only the rule covers it.
- If a subagent's transcript can't be found, the Sonnet hook allows the edit (fail-open).
